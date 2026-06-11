"""Foreground alarm scheduling loop."""

from __future__ import annotations

import sys
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Optional, Union

from alarm_clock.core.manager import AlarmManager
from alarm_clock.core.models import Alarm, utc_now
from alarm_clock.notification.base import AlarmFireResult
from alarm_clock.notification.terminal import fire_terminal_alarm
from alarm_clock.utils.recurrence import next_fire_utc
from alarm_clock.utils.time_parser import format_relative_delta

SleepFn = Callable[[float], None]
NowFn = Callable[[], datetime]
FireFn = Callable[[Alarm], Union[AlarmFireResult, None]]


@dataclass
class AlarmScheduler:
    """Poll for due alarms and invoke a fire handler."""

    manager: AlarmManager
    on_fire: FireFn = fire_terminal_alarm
    poll_interval: float = 1.0
    now_fn: NowFn = field(default_factory=lambda: utc_now)
    sleep_fn: SleepFn = field(default_factory=lambda: time.sleep)
    _running: bool = False

    def run(self, *, live: bool = False) -> None:
        """Run until interrupted by Ctrl+C."""
        if live:
            from alarm_clock.ui.live import LiveRunDisplay

            LiveRunDisplay(self).run()
            return

        self._running = True
        try:
            while self._running:
                self.tick(show_status=True)
                self.sleep_fn(self.poll_interval)
        except KeyboardInterrupt:
            self._running = False
            sys.stdout.write("\n")
            sys.stdout.flush()

    def tick(self, *, show_status: bool = False) -> list[Alarm]:
        """Run one scheduler cycle and return alarms that fired."""
        self.manager.reload()
        fired = self._process_due()
        if show_status:
            self._render_status()
        return fired

    def stop(self) -> None:
        self._running = False

    def _process_due(self) -> list[Alarm]:
        now = self.now_fn()
        due = [
            alarm
            for alarm in self.manager.alarms
            if alarm.status in {"active", "snoozed"} and alarm.fire_at_utc <= now
        ]
        fired: list[Alarm] = []
        for alarm in sorted(due, key=lambda item: item.fire_at_utc):
            result = self.on_fire(alarm)
            self._handle_fire_result(alarm, result)
            fired.append(alarm)
        return fired

    def _handle_fire_result(
        self,
        alarm: Alarm,
        result: AlarmFireResult | None,
    ) -> None:
        if result is not None and not result.dismissed:
            self._snooze(alarm, result.snooze_minutes)
            return
        self._complete_fire(alarm, now=self.now_fn())

    def _snooze(self, alarm: Alarm, minutes: int) -> None:
        alarm.fire_at_utc = self.now_fn() + timedelta(minutes=minutes)
        alarm.status = "snoozed"
        alarm.snooze_minutes = minutes
        self.manager.update(alarm)

    def _complete_fire(self, alarm: Alarm, *, now: datetime) -> None:
        if alarm.repeat:
            next_time = next_fire_utc(alarm, after=now, tz_name=alarm.timezone)
            if next_time is None:
                alarm.status = "fired"
            else:
                alarm.fire_at_utc = next_time
                alarm.status = "active"
        else:
            alarm.status = "fired"

        self.manager.update(alarm)

    def _render_status(self) -> None:
        active = [
            alarm
            for alarm in self.manager.alarms
            if alarm.status in {"active", "snoozed"}
        ]
        if not active:
            line = (
                f"⏰  Alarm Clock running  ·  0 alarm(s) active  "
                f"[Ctrl+C to quit]"
            )
        else:
            next_alarm = min(active, key=lambda item: item.fire_at_utc)
            countdown = format_relative_delta(next_alarm.fire_at_utc, now_utc=self.now_fn())
            line = (
                f"⏰  Alarm Clock running  ·  {len(active)} alarm(s) active  ·  "
                f"Next: {next_alarm.label} in {countdown}  [Ctrl+C to quit]"
            )
        sys.stdout.write("\r" + line + " " * 8)
        sys.stdout.flush()

    def next_alarm(self) -> Optional[Alarm]:
        active = [
            alarm
            for alarm in self.manager.alarms
            if alarm.status in {"active", "snoozed"}
        ]
        if not active:
            return None
        return min(active, key=lambda item: item.fire_at_utc)
