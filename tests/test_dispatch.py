"""Tests for alarm announcement dispatch."""

from datetime import UTC, datetime

from alarm_clock.core.models import Alarm
from alarm_clock.notification.dispatch import announce_alarm


def _alarm() -> Alarm:
    return Alarm(
        id=1,
        label="Tea",
        fire_at_utc=datetime(2026, 6, 11, 16, 0, tzinfo=UTC),
    )


def test_announce_alarm_uses_sound_before_bell(monkeypatch) -> None:
    monkeypatch.setattr(
        "alarm_clock.notification.dispatch.send_system_notification",
        lambda _alarm: True,
    )
    monkeypatch.setattr("alarm_clock.notification.dispatch.play_alarm_sound", lambda: True)
    monkeypatch.setattr(
        "alarm_clock.notification.dispatch.ring_terminal_bell",
        lambda: (_ for _ in ()).throw(AssertionError("bell should not run")),
    )

    result = announce_alarm(_alarm())

    assert result.notification is True
    assert result.sound is True
    assert result.bell is False


def test_announce_alarm_falls_back_to_bell(monkeypatch) -> None:
    bell_called = {"value": False}
    monkeypatch.setattr(
        "alarm_clock.notification.dispatch.send_system_notification",
        lambda _alarm: False,
    )
    monkeypatch.setattr("alarm_clock.notification.dispatch.play_alarm_sound", lambda: False)
    monkeypatch.setattr(
        "alarm_clock.notification.dispatch.ring_terminal_bell",
        lambda: bell_called.update(value=True),
    )

    result = announce_alarm(_alarm())

    assert result.notification is False
    assert result.sound is False
    assert result.bell is True
    assert bell_called["value"] is True
