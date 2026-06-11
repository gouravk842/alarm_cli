"""Tests for recurrence pattern validation and scheduling."""

from datetime import UTC, datetime

import pytest

from alarm_clock.core.manager import AlarmManager
from alarm_clock.core.models import Alarm
from alarm_clock.storage.json_store import AlarmStore
from alarm_clock.utils.recurrence import (
    format_repeat,
    initial_fire_utc,
    next_fire_utc,
    normalize_repeat,
    reconcile_missed_alarms,
)
from alarm_clock.utils.time_parser import TimeParseError


def test_normalize_presets() -> None:
    assert normalize_repeat("daily") == "daily"
    assert normalize_repeat("WEEKDAYS") == "weekdays"
    assert normalize_repeat("weekends") == "weekends"


def test_normalize_specific_days() -> None:
    assert normalize_repeat("mon,wed,fri") == "mon,wed,fri"


def test_invalid_repeat_raises() -> None:
    with pytest.raises(TimeParseError):
        normalize_repeat("mon,foo")


def test_format_repeat() -> None:
    assert format_repeat(None) == "once"
    assert format_repeat("weekdays") == "Mon-Fri"
    assert format_repeat("mon,wed") == "mon,wed"


def test_next_fire_daily() -> None:
    first = datetime(2026, 6, 10, 7, 0, tzinfo=UTC)
    alarm = Alarm(
        id=1,
        label="Daily",
        fire_at_utc=first,
        repeat="daily",
        schedule_hour=7,
        schedule_minute=0,
    )
    after = datetime(2026, 6, 10, 7, 1, tzinfo=UTC)

    nxt = next_fire_utc(alarm, after=after, tz_name="UTC")

    assert nxt == datetime(2026, 6, 11, 7, 0, tzinfo=UTC)


def test_next_fire_weekdays_skips_weekend() -> None:
    alarm = Alarm(
        id=1,
        label="Weekday",
        fire_at_utc=datetime(2026, 6, 12, 7, 0, tzinfo=UTC),
        repeat="weekdays",
        schedule_hour=7,
        schedule_minute=0,
    )
    after = datetime(2026, 6, 12, 7, 5, tzinfo=UTC)

    nxt = next_fire_utc(alarm, after=after, tz_name="UTC")

    assert nxt == datetime(2026, 6, 15, 7, 0, tzinfo=UTC)


def test_initial_fire_weekdays_from_friday_evening() -> None:
    friday_evening = datetime(2026, 6, 12, 20, 0, tzinfo=UTC)
    fire_at = initial_fire_utc(
        "06:00",
        repeat="weekdays",
        tz_name="UTC",
        now_utc=friday_evening,
    )

    assert fire_at == datetime(2026, 6, 15, 6, 0, tzinfo=UTC)


def test_initial_fire_custom_days() -> None:
    saturday = datetime(2026, 6, 13, 10, 0, tzinfo=UTC)
    fire_at = initial_fire_utc(
        "08:00",
        repeat="mon,wed,fri",
        tz_name="UTC",
        now_utc=saturday,
    )

    assert fire_at == datetime(2026, 6, 15, 8, 0, tzinfo=UTC)


def test_next_fire_one_shot_returns_none() -> None:
    alarm = Alarm(
        id=1,
        label="Once",
        fire_at_utc=datetime(2026, 6, 10, 7, 0, tzinfo=UTC),
    )
    assert next_fire_utc(alarm) is None


def test_reconcile_missed_one_shot() -> None:
    alarm = Alarm(
        id=1,
        label="Missed",
        fire_at_utc=datetime(2026, 6, 10, 6, 0, tzinfo=UTC),
        status="active",
    )
    now = datetime(2026, 6, 10, 8, 0, tzinfo=UTC)

    messages = reconcile_missed_alarms([alarm], now_utc=now, tz_name="UTC")

    assert alarm.status == "fired"
    assert any("marked as fired" in message for message in messages)


def test_reconcile_missed_recurring() -> None:
    alarm = Alarm(
        id=2,
        label="Daily",
        fire_at_utc=datetime(2026, 6, 10, 6, 0, tzinfo=UTC),
        repeat="daily",
        schedule_hour=6,
        schedule_minute=0,
        status="active",
    )
    now = datetime(2026, 6, 10, 8, 0, tzinfo=UTC)

    messages = reconcile_missed_alarms([alarm], now_utc=now, tz_name="UTC")

    assert alarm.status == "active"
    assert alarm.fire_at_utc == datetime(2026, 6, 11, 6, 0, tzinfo=UTC)
    assert any("rescheduled" in message for message in messages)


def test_reconcile_keeps_due_snoozed_alarm() -> None:
    alarm = Alarm(
        id=3,
        label="Snoozed",
        fire_at_utc=datetime(2026, 6, 10, 7, 50, tzinfo=UTC),
        status="snoozed",
    )
    now = datetime(2026, 6, 10, 8, 0, tzinfo=UTC)

    messages = reconcile_missed_alarms([alarm], now_utc=now, tz_name="UTC")

    assert messages == []
    assert alarm.status == "snoozed"


def test_recurring_snooze_keeps_schedule_time(tmp_path) -> None:
    store = AlarmStore(path=tmp_path / "alarms.json")
    manager = AlarmManager(store=store)
    manager.load()

    alarm = manager.add(
        label="Weekday",
        fire_at_utc=datetime(2026, 6, 12, 7, 0, tzinfo=UTC),
        repeat="weekdays",
        schedule_hour=7,
        schedule_minute=0,
    )
    alarm.fire_at_utc = datetime(2026, 6, 12, 7, 10, tzinfo=UTC)
    alarm.status = "snoozed"
    manager.update(alarm)

    after = datetime(2026, 6, 12, 7, 11, tzinfo=UTC)
    nxt = next_fire_utc(alarm, after=after, tz_name="UTC")

    assert nxt == datetime(2026, 6, 15, 7, 0, tzinfo=UTC)
