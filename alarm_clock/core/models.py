"""Core alarm data model."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any, Literal, Optional

AlarmStatus = Literal["active", "paused", "snoozed", "fired"]


def utc_now() -> datetime:
    return datetime.now(UTC)


@dataclass
class Alarm:
    id: int
    label: str
    fire_at_utc: datetime
    repeat: Optional[str] = None
    status: AlarmStatus = "active"
    snooze_minutes: int = 5
    schedule_hour: Optional[int] = None
    schedule_minute: Optional[int] = None
    timezone: Optional[str] = None
    created_at_utc: datetime = field(default_factory=utc_now)

    def to_dict(self) -> dict[str, Any]:
        payload = {
            "id": self.id,
            "label": self.label,
            "fire_at_utc": _format_dt(self.fire_at_utc),
            "repeat": self.repeat,
            "status": self.status,
            "snooze_minutes": self.snooze_minutes,
            "created_at_utc": _format_dt(self.created_at_utc),
        }
        if self.schedule_hour is not None:
            payload["schedule_hour"] = self.schedule_hour
        if self.schedule_minute is not None:
            payload["schedule_minute"] = self.schedule_minute
        if self.timezone is not None:
            payload["timezone"] = self.timezone
        return payload

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Alarm:
        return cls(
            id=int(data["id"]),
            label=str(data["label"]),
            fire_at_utc=_parse_dt(data["fire_at_utc"]),
            repeat=data.get("repeat"),
            status=data.get("status", "active"),
            snooze_minutes=int(data.get("snooze_minutes", 5)),
            schedule_hour=_optional_int(data.get("schedule_hour")),
            schedule_minute=_optional_int(data.get("schedule_minute")),
            timezone=data.get("timezone"),
            created_at_utc=_parse_dt(data.get("created_at_utc") or _format_dt(utc_now())),
        )


def _format_dt(value: datetime) -> str:
    if value.tzinfo is None:
        value = value.replace(tzinfo=UTC)
    return value.astimezone(UTC).isoformat()


def _parse_dt(value: str | datetime) -> datetime:
    if isinstance(value, datetime):
        parsed = value
    else:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=UTC)
    return parsed.astimezone(UTC)


def _optional_int(value: Any) -> Optional[int]:
    if value is None:
        return None
    return int(value)
