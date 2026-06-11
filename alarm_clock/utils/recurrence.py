"""Validate, describe, and schedule alarm recurrence patterns."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from alarm_clock.core.models import Alarm
from alarm_clock.utils.time_parser import (
    TimeParseError,
    format_local_time,
    parse_time_components,
    resolve_timezone,
)

PRESET_PATTERNS = {"daily", "weekdays", "weekends"}
DAY_NAMES = {"mon", "tue", "wed", "thu", "fri", "sat", "sun"}
WEEKDAY_TO_NAME = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")


def normalize_repeat(repeat: str | None) -> str | None:
    """Validate and normalize a repeat pattern from CLI input."""
    if repeat is None:
        return None

    value = repeat.strip().lower()
    if not value:
        return None

    if value in PRESET_PATTERNS:
        return value

    days = [part.strip() for part in value.split(",") if part.strip()]
    if not days:
        raise TimeParseError(
            f"Invalid repeat pattern {repeat!r}. Use daily, weekdays, weekends, or mon,wed,fri"
        )

    invalid = [day for day in days if day not in DAY_NAMES]
    if invalid:
        raise TimeParseError(
            f"Invalid day(s) in repeat pattern: {', '.join(invalid)}. "
            f"Use: {', '.join(sorted(DAY_NAMES))}"
        )

    return ",".join(days)


def format_repeat(repeat: str | None) -> str:
    """Return a short human-readable repeat label."""
    if not repeat:
        return "once"
    if repeat == "weekdays":
        return "Mon-Fri"
    if repeat == "weekends":
        return "Sat-Sun"
    if repeat == "daily":
        return "daily"
    return repeat


def _allowed_days(repeat: str) -> set[str]:
    if repeat == "daily":
        return set(DAY_NAMES)
    if repeat == "weekdays":
        return {"mon", "tue", "wed", "thu", "fri"}
    if repeat == "weekends":
        return {"sat", "sun"}
    return set(repeat.split(","))


def _day_name(moment: datetime, tz_name: str | None = None) -> str:
    tz = resolve_timezone(tz_name)
    return WEEKDAY_TO_NAME[moment.astimezone(tz).weekday()]


def schedule_time(alarm: Alarm, tz_name: str | None = None) -> tuple[int, int]:
    """Return the local hour/minute that define a recurring alarm."""
    if alarm.schedule_hour is not None and alarm.schedule_minute is not None:
        return alarm.schedule_hour, alarm.schedule_minute
    tz = resolve_timezone(tz_name)
    local = alarm.fire_at_utc.astimezone(tz)
    return local.hour, local.minute


def initial_fire_utc(
    time_str: str,
    *,
    repeat: str | None = None,
    tz_name: str | None = None,
    now_utc: datetime | None = None,
) -> datetime:
    """Compute the first UTC fire time for a new alarm."""
    hour, minute = parse_time_components(time_str)
    tz = resolve_timezone(tz_name)
    now_local = (now_utc or datetime.now(UTC)).astimezone(tz)
    candidate_local = now_local.replace(hour=hour, minute=minute, second=0, microsecond=0)

    if repeat is None:
        if candidate_local <= now_local:
            candidate_local += timedelta(days=1)
        return candidate_local.astimezone(UTC)

    allowed = _allowed_days(repeat)
    if candidate_local <= now_local:
        candidate_local += timedelta(days=1)

    for _ in range(400):
        if _day_name(candidate_local, tz_name) in allowed:
            return candidate_local.astimezone(UTC)
        candidate_local += timedelta(days=1)

    raise TimeParseError(f"Could not find a valid next occurrence for repeat={repeat!r}")


def next_fire_utc(
    alarm: Alarm,
    *,
    after: datetime | None = None,
    tz_name: str | None = None,
) -> datetime | None:
    """Return the next UTC fire time after ``after`` for a recurring alarm."""
    if not alarm.repeat:
        return None

    after = after or datetime.now(UTC)
    tz = resolve_timezone(tz_name)
    after_local = after.astimezone(tz)
    hour, minute = schedule_time(alarm, tz_name)
    allowed = _allowed_days(alarm.repeat)

    candidate_local = after_local.replace(hour=hour, minute=minute, second=0, microsecond=0)
    if candidate_local <= after_local:
        candidate_local += timedelta(days=1)

    for _ in range(400):
        if _day_name(candidate_local, tz_name) in allowed:
            return candidate_local.astimezone(UTC)
        candidate_local += timedelta(days=1)

    return None


def reconcile_missed_alarms(
    alarms: list[Alarm],
    *,
    now_utc: datetime | None = None,
    tz_name: str | None = None,
) -> list[str]:
    """Skip or reschedule alarms that became due while the scheduler was offline."""
    now = now_utc or datetime.now(UTC)
    messages: list[str] = []

    for alarm in alarms:
        if alarm.status in {"paused", "fired"}:
            continue
        if alarm.fire_at_utc > now:
            continue

        if alarm.status == "snoozed":
            continue

        alarm_tz = alarm.timezone

        if not alarm.repeat:
            alarm.status = "fired"
            messages.append(
                f"Alarm #{alarm.id} ({alarm.label}) was missed and marked as fired."
            )
            continue

        next_time = next_fire_utc(alarm, after=now, tz_name=alarm_tz)
        if next_time is None:
            alarm.status = "fired"
            messages.append(
                f"Alarm #{alarm.id} ({alarm.label}) could not be rescheduled and was marked as fired."
            )
            continue

        alarm.fire_at_utc = next_time
        alarm.status = "active"
        when = format_local_time(next_time, tz_name or alarm.timezone, with_zone=True)
        messages.append(
            f"Alarm #{alarm.id} ({alarm.label}) was missed; rescheduled to {when}."
        )

    return messages
