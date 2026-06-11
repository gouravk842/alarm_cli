"""Tests for timezone configuration and display."""

from datetime import UTC, datetime

import pytest

from alarm_clock.core.manager import AlarmManager
from alarm_clock.core.models import Alarm
from alarm_clock.storage.json_store import AlarmStore
from alarm_clock.utils.recurrence import initial_fire_utc
from alarm_clock.utils.time_parser import TimeParseError, format_local_time, format_utc_time
from alarm_clock.utils.timezone_config import (
    default_timezone_name,
    format_timezone_label,
    resolve_timezone_name,
)


def test_resolve_timezone_name_validates() -> None:
    assert resolve_timezone_name("UTC") == "UTC"


def test_resolve_timezone_name_rejects_invalid() -> None:
    with pytest.raises(TimeParseError):
        resolve_timezone_name("Not/AZone")


def test_initial_fire_respects_explicit_timezone() -> None:
    # 09:00 US/Eastern on a winter date
    now_utc = datetime(2026, 1, 15, 15, 0, tzinfo=UTC)  # 10:00 EST
    fire_at = initial_fire_utc(
        "09:00",
        repeat=None,
        tz_name="US/Eastern",
        now_utc=now_utc,
    )
    assert fire_at == datetime(2026, 1, 16, 14, 0, tzinfo=UTC)  # next day 09:00 EST


def test_alarm_stores_timezone(tmp_path) -> None:
    store = AlarmStore(path=tmp_path / "alarms.json")
    manager = AlarmManager(store=store)
    manager.load()

    alarm = manager.add(
        label="East coast",
        fire_at_utc=datetime(2026, 6, 11, 13, 30, tzinfo=UTC),
        timezone="US/Eastern",
        schedule_hour=9,
        schedule_minute=30,
    )

    reloaded = AlarmManager(store=store)
    reloaded.load()
    saved = reloaded.get(alarm.id)

    assert saved is not None
    assert saved.timezone == "US/Eastern"


def test_format_local_time_with_zone() -> None:
    fire_at = datetime(2026, 6, 11, 13, 30, tzinfo=UTC)
    rendered = format_local_time(fire_at, "US/Eastern", with_zone=True)
    assert "09:30" in rendered
    assert "EDT" in rendered or "EST" in rendered


def test_format_utc_time() -> None:
    fire_at = datetime(2026, 6, 11, 13, 30, tzinfo=UTC)
    assert format_utc_time(fire_at) == "2026-06-11 13:30 UTC"


def test_format_timezone_label_fallback() -> None:
    label = format_timezone_label(None)
    assert label == (default_timezone_name() or "local system time")
