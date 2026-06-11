"""Tests for OS notification helpers."""

from datetime import UTC, datetime

from alarm_clock.core.models import Alarm
from alarm_clock.notification.system import notification_available, send_system_notification


def _alarm() -> Alarm:
    return Alarm(
        id=1,
        label="Standup",
        fire_at_utc=datetime(2026, 6, 11, 9, 0, tzinfo=UTC),
        timezone="UTC",
    )


def test_send_system_notification_without_plyer_or_fallback(monkeypatch) -> None:
    import builtins

    original_import = builtins.__import__

    def fake_import(name, *args, **kwargs):
        if name == "plyer" or name.startswith("plyer."):
            raise ImportError("no plyer")
        return original_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", fake_import)
    monkeypatch.setattr("alarm_clock.notification.system.platform.system", lambda: "OpenBSD")
    assert send_system_notification(_alarm()) is False


def test_notification_available_without_plyer_or_fallback(monkeypatch) -> None:
    import builtins

    original_import = builtins.__import__

    def fake_import(name, *args, **kwargs):
        if name == "plyer" or name.startswith("plyer."):
            raise ImportError("no plyer")
        return original_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", fake_import)
    monkeypatch.setattr("alarm_clock.notification.system.platform.system", lambda: "OpenBSD")
    assert notification_available() is False


def test_send_system_notification_with_plyer(monkeypatch) -> None:
    calls: list[dict] = []

    class FakeNotification:
        @staticmethod
        def notify(**kwargs):
            calls.append(kwargs)

    class FakePlyer:
        notification = FakeNotification()

    monkeypatch.setitem(__import__("sys").modules, "plyer", FakePlyer())
    assert send_system_notification(_alarm()) is True
    assert calls[0]["title"] == "Alarm Clock"
    assert "Standup" in calls[0]["message"]


def test_send_system_notification_macos_fallback(monkeypatch) -> None:
    import builtins

    original_import = builtins.__import__
    commands: list[list[str]] = []

    def fake_import(name, *args, **kwargs):
        if name == "plyer" or name.startswith("plyer."):
            raise ImportError("no plyer")
        return original_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", fake_import)
    monkeypatch.setattr("alarm_clock.notification.system.platform.system", lambda: "Darwin")
    monkeypatch.setattr("alarm_clock.notification.system.shutil.which", lambda cmd: cmd)
    monkeypatch.setattr(
        "alarm_clock.notification.system._run_command",
        lambda command: commands.append(command) or True,
    )

    assert send_system_notification(_alarm()) is True
    assert commands[0][0] == "osascript"
    assert "Standup" in commands[0][-1]


def test_notification_available_macos_without_plyer(monkeypatch) -> None:
    import builtins

    original_import = builtins.__import__

    def fake_import(name, *args, **kwargs):
        if name == "plyer" or name.startswith("plyer."):
            raise ImportError("no plyer")
        return original_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", fake_import)
    monkeypatch.setattr("alarm_clock.notification.system.platform.system", lambda: "Darwin")
    monkeypatch.setattr("alarm_clock.notification.system.shutil.which", lambda cmd: cmd)
    assert notification_available() is True
