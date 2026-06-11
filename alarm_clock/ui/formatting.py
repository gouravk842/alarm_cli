"""Formatting helpers for countdown and status display."""

from __future__ import annotations

from datetime import UTC, datetime

from alarm_clock.core.models import AlarmStatus

STATUS_BADGES: dict[AlarmStatus, tuple[str, str]] = {
    "active": ("ACTIVE", "bold green"),
    "paused": ("PAUSED", "bold yellow"),
    "fired": ("FIRED", "dim"),
    "snoozed": ("SNOOZED", "bold cyan"),
}


def format_status_badge(status: AlarmStatus) -> str:
    """Return a Rich markup badge for an alarm status."""
    label, style = STATUS_BADGES.get(status, (status.upper(), "white"))
    return f"[{style}]{label}[/{style}]"


def format_countdown(target_utc: datetime, *, now_utc: datetime | None = None) -> str:
    """Human-readable countdown with seconds, e.g. ``2h 14m 03s``."""
    now = now_utc or datetime.now(UTC)
    delta = target_utc - now
    if delta.total_seconds() <= 0:
        return "now"

    total_seconds = int(delta.total_seconds())
    days, remainder = divmod(total_seconds, 86400)
    hours, remainder = divmod(remainder, 3600)
    minutes, seconds = divmod(remainder, 60)

    if days:
        return f"{days}d {hours}h {minutes:02d}m {seconds:02d}s"
    if hours:
        return f"{hours}h {minutes:02d}m {seconds:02d}s"
    if minutes:
        return f"{minutes}m {seconds:02d}s"
    return f"{seconds}s"
