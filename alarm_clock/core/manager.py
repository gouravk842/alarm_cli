"""Alarm CRUD backed by JSON storage."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional

from alarm_clock.core.models import Alarm, AlarmStatus, utc_now
from alarm_clock.storage.config_store import get_app_config
from alarm_clock.storage.json_store import AlarmStore
from alarm_clock.utils.recurrence import reconcile_missed_alarms
from alarm_clock.utils.time_parser import local_schedule_time
from alarm_clock.utils.timezone_config import resolve_timezone_name


@dataclass
class AlarmManager:
    """In-memory alarm collection synchronized with ``AlarmStore``."""

    store: AlarmStore = field(default_factory=AlarmStore)
    alarms: list[Alarm] = field(default_factory=list)
    _next_id: int = 1

    def load(self) -> None:
        """Load alarms from disk into memory."""
        self.alarms, self._next_id = self.store.load()

    def save(self) -> None:
        """Persist the in-memory alarm list."""
        self.store.save(self.alarms, next_id=self._next_id)

    def reload(self) -> None:
        """Re-read alarms from disk (used by the scheduler each tick)."""
        self.load()

    def reconcile_missed(self, *, tz_name: str | None = None) -> list[str]:
        """Reschedule or mark fired alarms that became due while offline."""
        messages = reconcile_missed_alarms(self.alarms, tz_name=tz_name)
        if messages:
            self.save()
        return messages

    def add(
        self,
        *,
        label: str,
        fire_at_utc: datetime,
        repeat: Optional[str] = None,
        status: AlarmStatus = "active",
        snooze_minutes: int | None = None,
        schedule_hour: Optional[int] = None,
        schedule_minute: Optional[int] = None,
        tz_name: str | None = None,
        timezone: str | None = None,
    ) -> Alarm:
        """Create a new alarm, assign an ID, and persist it."""
        if schedule_hour is None or schedule_minute is None:
            schedule_hour, schedule_minute = local_schedule_time(fire_at_utc, tz_name)

        stored_timezone = resolve_timezone_name(timezone if timezone is not None else tz_name)
        resolved_snooze = (
            snooze_minutes
            if snooze_minutes is not None
            else get_app_config().default_snooze_minutes
        )

        alarm = Alarm(
            id=self._next_id,
            label=label,
            fire_at_utc=fire_at_utc,
            repeat=repeat,
            status=status,
            snooze_minutes=resolved_snooze,
            schedule_hour=schedule_hour,
            schedule_minute=schedule_minute,
            timezone=stored_timezone,
            created_at_utc=utc_now(),
        )
        self._next_id += 1
        self.alarms.append(alarm)
        self.save()
        return alarm

    def get(self, alarm_id: int) -> Optional[Alarm]:
        """Return an alarm by ID, or ``None`` when missing."""
        for alarm in self.alarms:
            if alarm.id == alarm_id:
                return alarm
        return None

    def list_all(self, include_inactive: bool = False) -> list[Alarm]:
        """Return alarms for display; fired alarms are hidden by default."""
        if include_inactive:
            return list(self.alarms)
        return [alarm for alarm in self.alarms if alarm.status != "fired"]

    def delete(self, alarm_id: int) -> bool:
        """Delete one alarm. Returns ``False`` when the ID does not exist."""
        before = len(self.alarms)
        self.alarms = [alarm for alarm in self.alarms if alarm.id != alarm_id]
        if len(self.alarms) == before:
            return False
        self.save()
        return True

    def delete_all(self) -> int:
        """Delete every alarm and return how many were removed."""
        count = len(self.alarms)
        self.alarms.clear()
        self.save()
        return count

    def update(self, alarm: Alarm) -> None:
        """Replace an existing alarm after scheduler or CLI changes."""
        for index, existing in enumerate(self.alarms):
            if existing.id == alarm.id:
                self.alarms[index] = alarm
                self.save()
                return
        raise KeyError(f"Alarm {alarm.id} not found")


def default_manager() -> AlarmManager:
    """Return a manager loaded from the default storage location."""
    manager = AlarmManager()
    manager.load()
    return manager
