"""Tests for UI formatting helpers."""

from datetime import UTC, datetime, timedelta

from alarm_clock.ui.formatting import format_countdown, format_status_badge


def test_format_status_badges() -> None:
    assert "green" in format_status_badge("active")
    assert "yellow" in format_status_badge("paused")
    assert "dim" in format_status_badge("fired")
    assert "cyan" in format_status_badge("snoozed")


def test_format_countdown_with_seconds() -> None:
    now = datetime(2026, 6, 10, 12, 0, 0, tzinfo=UTC)
    target = now + timedelta(hours=2, minutes=14, seconds=3)
    assert format_countdown(target, now_utc=now) == "2h 14m 03s"


def test_format_countdown_minutes_only() -> None:
    now = datetime(2026, 6, 10, 12, 0, 0, tzinfo=UTC)
    target = now + timedelta(seconds=45)
    assert format_countdown(target, now_utc=now) == "45s"
