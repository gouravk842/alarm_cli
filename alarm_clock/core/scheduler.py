"""Alarm scheduling loop shared by foreground and background modes."""

from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Optional, Union

from alarm_clock.core.manager import AlarmManager
from alarm_clock.core.models import Alarm, active_alarms, utc_now
from alarm_clock.notification.base import AlarmFireResult
from alarm_clock.notification.terminal import fire_terminal_alarm
from alarm_clock.utils.recurrence import next_fire_utc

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

    def tick(self) -> list[Alarm]:
        """Run one scheduler cycle and return alarms that fired."""
        self.manager.reload()
        return self._process_due()

    def stop(self) -> None:
        """Request the scheduler loop to exit."""
        self._running = False

    def _process_due(self) -> list[Alarm]:
        """Fire every due alarm in chronological order."""
        now = self.now_fn()
        due = [
            alarm
            for alarm in active_alarms(self.manager.alarms)
            if alarm.fire_at_utc <= now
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
        """Apply dismiss, snooze, or recurring re-arm logic after firing."""
        if result is not None and not result.dismissed:
            self._snooze(alarm, result.snooze_minutes)
            return
        self._complete_fire(alarm, now=self.now_fn())

    def _snooze(self, alarm: Alarm, minutes: int) -> None:
        """Push the alarm forward and mark it as snoozed."""
        alarm.fire_at_utc = self.now_fn() + timedelta(minutes=minutes)
        alarm.status = "snoozed"
        alarm.snooze_minutes = minutes
        self.manager.update(alarm)

    def _complete_fire(self, alarm: Alarm, *, now: datetime) -> None:
        """Mark one-shot alarms fired or re-arm recurring alarms."""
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

    def next_alarm(self) -> Optional[Alarm]:
        """Return the soonest active or snoozed alarm, if any."""
        queued = active_alarms(self.manager.alarms)
        if not queued:
            return None
        return min(queued, key=lambda item: item.fire_at_utc)
