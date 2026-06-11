"""Tests for time string parsing."""

from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from alarm_clock.utils.time_parser import TimeParseError, parse_alarm_time


def test_parse_24h_time() -> None:
    utc = parse_alarm_time("19:00", tz_name="UTC")
    assert utc.hour == 19
    assert utc.minute == 0
    assert utc.tzinfo == UTC


def test_parse_12h_pm() -> None:
    utc = parse_alarm_time("7:30 PM", tz_name="UTC")
    assert utc.hour == 19
    assert utc.minute == 30


def test_parse_12h_am_midnight() -> None:
    utc = parse_alarm_time("12:00 AM", tz_name="UTC")
    assert utc.hour == 0
    assert utc.minute == 0


def test_parse_12h_pm_noon() -> None:
    utc = parse_alarm_time("12:00 PM", tz_name="UTC")
    assert utc.hour == 12
    assert utc.minute == 0


def test_parse_compact_pm() -> None:
    utc = parse_alarm_time("7pm", tz_name="UTC")
    assert utc.hour == 19


def test_no_ampm_treated_as_24h() -> None:
    utc = parse_alarm_time("7:30", tz_name="UTC")
    assert utc.hour == 7
    assert utc.minute == 30


def test_time_already_passed_schedules_tomorrow() -> None:
    tz = ZoneInfo("UTC")
    now = datetime.now(tz)
    past_hour = (now.hour - 1) % 24
    utc = parse_alarm_time(f"{past_hour:02d}:15", tz_name="UTC")
    assert utc > now.astimezone(UTC)
    assert utc - now.astimezone(UTC) <= timedelta(days=1, minutes=1)


def test_invalid_time_raises() -> None:
    with pytest.raises(TimeParseError, match="Invalid time"):
        parse_alarm_time("25:00", tz_name="UTC")

    with pytest.raises(TimeParseError, match="Invalid time"):
        parse_alarm_time("abc", tz_name="UTC")


def test_invalid_timezone_raises() -> None:
    with pytest.raises(TimeParseError, match="Unknown timezone"):
        parse_alarm_time("07:30", tz_name="Not/AZone")
