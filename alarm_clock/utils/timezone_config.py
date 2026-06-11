"""Timezone helpers for storage, validation, and display."""

from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

from alarm_clock.utils.time_parser import TimeParseError, resolve_timezone


def default_timezone_name() -> str | None:
    """Return the system IANA timezone name when available."""
    local_tz = datetime.now().astimezone().tzinfo
    if isinstance(local_tz, ZoneInfo):
        return local_tz.key
    return None


def resolve_timezone_name(tz_name: str | None) -> str | None:
    """Validate and normalize a timezone name for persistence."""
    if tz_name is None:
        return default_timezone_name()
    resolve_timezone(tz_name)
    return tz_name


def format_timezone_label(tz_name: str | None) -> str:
    """Return a human-readable timezone label for CLI output."""
    if tz_name:
        return tz_name
    detected = default_timezone_name()
    return detected or "local system time"


def effective_timezone(
    *,
    override: str | None = None,
    alarm_timezone: str | None = None,
    config_timezone: str | None = None,
) -> str | None:
    """Pick the timezone used for display or recurrence calculations."""
    return override or alarm_timezone or config_timezone or default_timezone_name()
