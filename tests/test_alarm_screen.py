"""Tests for the interactive alarm fire screen."""

import threading
from datetime import UTC, datetime

from alarm_clock.core.models import Alarm
from alarm_clock.notification.base import AlarmFireResult
from alarm_clock.ui.alarm_screen import show_alarm_screen


def _alarm() -> Alarm:
    return Alarm(
        id=1,
        label="Wake up",
        fire_at_utc=datetime(2026, 6, 11, 6, 0, tzinfo=UTC),
        snooze_minutes=5,
    )


def test_show_alarm_screen_dismiss_with_d() -> None:
    keys = iter(["d"])

    result = show_alarm_screen(
        _alarm(),
        read_key=lambda: next(keys),
        ring_bell=lambda: None,
    )

    assert result == AlarmFireResult.dismiss()


def test_show_alarm_screen_dismiss_with_any_key() -> None:
    keys = iter(["x"])

    result = show_alarm_screen(
        _alarm(),
        read_key=lambda: next(keys),
        ring_bell=lambda: None,
    )

    assert result == AlarmFireResult.dismiss()


def test_show_alarm_screen_snooze_with_s() -> None:
    keys = iter(["s"])

    result = show_alarm_screen(
        _alarm(),
        read_key=lambda: next(keys),
        ring_bell=lambda: None,
    )

    assert result == AlarmFireResult.snooze(5)


def test_show_alarm_screen_adjust_snooze_before_snooze() -> None:
    keys = iter(["+", "+", "s"])

    result = show_alarm_screen(
        _alarm(),
        read_key=lambda: next(keys),
        ring_bell=lambda: None,
    )

    assert result == AlarmFireResult.snooze(7)


def test_show_alarm_screen_repeats_bell_until_dismiss() -> None:
    rings: list[int] = []
    stop = threading.Event()

    def read_key() -> str:
        stop.wait(1.05)
        return "d"

    show_alarm_screen(
        _alarm(),
        read_key=read_key,
        ring_bell=lambda: rings.append(1),
        use_alternate_screen=False,
    )

    assert len(rings) >= 2
