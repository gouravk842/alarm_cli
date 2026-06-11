"""Parse user-facing time strings into UTC datetimes."""

from __future__ import annotations

import re
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

_TIME_WITH_MINUTES = re.compile(
    r"^\s*(?P<hour>\d{1,2})(?::(?P<minute>\d{2}))?\s*(?P<ampm>am|pm)?\s*$",
    re.IGNORECASE,
)

SUPPORTED_FORMATS = (
    "07:30",
    "7:30",
    "7:30 AM",
    "7:30am",
    "19:00",
    "7pm",
    "7 pm",
)


class TimeParseError(ValueError):
    """Raised when a time string cannot be parsed."""


def resolve_timezone(tz_name: str | None) -> ZoneInfo:
    """Resolve a timezone name, falling back to system local time or UTC."""
    if not tz_name:
        local_tz = datetime.now().astimezone().tzinfo
        if isinstance(local_tz, ZoneInfo):
            return local_tz
        return ZoneInfo("UTC")
    try:
        return ZoneInfo(tz_name)
    except Exception as exc:
        raise TimeParseError(f"Unknown timezone {tz_name!r}. Example: US/Eastern") from exc


def parse_time_components(time_str: str) -> tuple[int, int]:
    """Parse a time string into 24-hour hour and minute components."""
    match = _TIME_WITH_MINUTES.match(time_str.strip())
    if not match:
        raise TimeParseError(_invalid_message(time_str))

    hour = int(match.group("hour"))
    minute = int(match.group("minute") or 0)
    ampm = (match.group("ampm") or "").lower()

    if minute < 0 or minute > 59:
        raise TimeParseError(_invalid_message(time_str))

    hour = _normalize_hour(hour, ampm, has_explicit_ampm=bool(ampm))
    if hour is None or hour > 23:
        raise TimeParseError(_invalid_message(time_str))

    return hour, minute


def parse_alarm_time(time_str: str, tz_name: str | None = None) -> datetime:
    """Parse a one-time alarm and return the next UTC fire time."""
    from alarm_clock.utils.recurrence import initial_fire_utc

    return initial_fire_utc(time_str, repeat=None, tz_name=tz_name)


def _normalize_hour(hour: int, ampm: str, *, has_explicit_ampm: bool) -> int | None:
    if has_explicit_ampm:
        if hour < 1 or hour > 12:
            return None
        if ampm == "am":
            return 0 if hour == 12 else hour
        return 12 if hour == 12 else hour + 12

    if hour < 0 or hour > 23:
        return None
    return hour


def _invalid_message(time_str: str) -> str:
    examples = ", ".join(SUPPORTED_FORMATS[:4])
    return f"Invalid time {time_str!r}. Expected formats like: {examples}"


def format_local_time(
    fire_at_utc: datetime,
    tz_name: str | None = None,
    *,
    with_zone: bool = False,
) -> str:
    """Format a UTC fire time in a local timezone for display."""
    tz = resolve_timezone(tz_name)
    local = fire_at_utc.astimezone(tz)
    if with_zone:
        return local.strftime("%H:%M %Z")
    return local.strftime("%H:%M")


def format_utc_time(fire_at_utc: datetime) -> str:
    """Format a UTC timestamp for CLI confirmation output."""
    return fire_at_utc.astimezone(UTC).strftime("%Y-%m-%d %H:%M UTC")


def local_schedule_time(
    fire_at_utc: datetime,
    tz_name: str | None = None,
) -> tuple[int, int]:
    """Return the hour/minute used for recurring schedule calculations."""
    tz = resolve_timezone(tz_name)
    local = fire_at_utc.astimezone(tz)
    return local.hour, local.minute


def describe_next_fire(fire_at_utc: datetime, tz_name: str | None = None) -> str:
    """Return a friendly label such as ``today``, ``tomorrow``, or ``Mon``."""
    tz = resolve_timezone(tz_name)
    local = fire_at_utc.astimezone(tz)
    today = datetime.now(tz).date()
    fire_date = local.date()
    if fire_date == today:
        return "today"
    if fire_date == today + timedelta(days=1):
        return "tomorrow"
    return local.strftime("%a")


def format_relative_delta(target_utc: datetime, *, now_utc: datetime | None = None) -> str:
    """Format a coarse relative delta for list/set output (no seconds)."""
    now = now_utc or datetime.now(UTC)
    delta = target_utc - now
    if delta.total_seconds() <= 0:
        return "now"

    total_seconds = int(delta.total_seconds())
    days, remainder = divmod(total_seconds, 86400)
    hours, remainder = divmod(remainder, 3600)
    minutes, _ = divmod(remainder, 60)

    if days:
        return f"{days}d {hours}h {minutes}m"
    if hours:
        return f"{hours}h {minutes}m"
    return f"{minutes}m"
