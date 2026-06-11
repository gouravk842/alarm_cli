"""Tests for headless background alarm firing."""

from datetime import UTC, datetime

from alarm_clock.core.models import Alarm
from alarm_clock.notification.background import fire_background_alarm
from alarm_clock.notification.base import AlarmFireResult


def _alarm() -> Alarm:
    return Alarm(
        id=1,
        label="Background",
        fire_at_utc=datetime(2026, 6, 11, 7, 0, tzinfo=UTC),
    )


def test_headless_fire_auto_dismisses(monkeypatch, tmp_path) -> None:
    monkeypatch.setattr("sys.stdin.isatty", lambda: False)
    monkeypatch.setattr("sys.stdout.isatty", lambda: False)
    monkeypatch.setattr(
        "alarm_clock.notification.background.log_path",
        lambda config_dir=None: tmp_path / "daemon.log",
    )
    monkeypatch.setattr(
        "alarm_clock.notification.background._run_headless_alert",
        lambda _alarm: None,
    )

    result = fire_background_alarm(_alarm())

    assert result == AlarmFireResult.dismiss()
    assert (tmp_path / "daemon.log").exists()
    assert "Background" in (tmp_path / "daemon.log").read_text(encoding="utf-8")


def test_headless_fire_repeats_sound_and_notification(monkeypatch, tmp_path) -> None:
    from alarm_clock.notification.background import _run_headless_alert

    monkeypatch.setattr(
        "alarm_clock.notification.background.log_path",
        lambda config_dir=None: tmp_path / "daemon.log",
    )

    sounds: list[int] = []
    notifications: list[int] = []
    clock = {"now": 0.0}

    def monotonic_fn() -> float:
        return clock["now"]

    def sleep_fn(seconds: float) -> None:
        clock["now"] += seconds

    monkeypatch.setattr(
        "alarm_clock.notification.background.send_system_notification",
        lambda _alarm: notifications.append(1) or True,
    )
    monkeypatch.setattr(
        "alarm_clock.notification.background.play_alarm_sound_async",
        lambda: sounds.append(1) or True,
    )
    monkeypatch.setattr(
        "alarm_clock.notification.background.get_app_config",
        lambda: __import__(
            "alarm_clock.storage.config_store", fromlist=["AppConfig"]
        ).AppConfig(),
    )

    _run_headless_alert(
        _alarm(),
        duration_seconds=0.15,
        interval_seconds=0.05,
        notify_repeat_every=1.0,
        sleep_fn=sleep_fn,
        monotonic_fn=monotonic_fn,
    )

    assert len(sounds) >= 2
    assert len(notifications) >= 1
    log_text = (tmp_path / "daemon.log").read_text(encoding="utf-8")
    assert "OS notification sent" in log_text
    assert "Alarm sound repeated" in log_text
