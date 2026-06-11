"""Tests for platform alarm sounds."""

from alarm_clock.notification.sound import play_alarm_sound, ring_terminal_bell


def test_play_alarm_sound_returns_false_when_unsupported(monkeypatch) -> None:
    monkeypatch.setattr("alarm_clock.notification.sound.platform.system", lambda: "OpenBSD")
    assert play_alarm_sound() is False


def test_play_alarm_sound_macos(monkeypatch) -> None:
    monkeypatch.setattr("alarm_clock.notification.sound.platform.system", lambda: "Darwin")
    monkeypatch.setattr("alarm_clock.notification.sound.shutil.which", lambda cmd: cmd == "afplay")
    monkeypatch.setattr(
        "alarm_clock.notification.sound._first_existing_path",
        lambda _paths: __import__("pathlib").Path("/System/Library/Sounds/Ping.aiff"),
    )
    monkeypatch.setattr("alarm_clock.notification.sound._run_command", lambda _cmd: True)
    assert play_alarm_sound() is True


def test_play_alarm_sound_async_spawns_nonblocking(monkeypatch) -> None:
    from alarm_clock.notification.sound import play_alarm_sound_async

    monkeypatch.setattr("alarm_clock.notification.sound.platform.system", lambda: "Darwin")
    monkeypatch.setattr("alarm_clock.notification.sound.shutil.which", lambda cmd: cmd == "afplay")
    monkeypatch.setattr(
        "alarm_clock.notification.sound._first_existing_path",
        lambda _paths: __import__("pathlib").Path("/System/Library/Sounds/Ping.aiff"),
    )
    monkeypatch.setattr("alarm_clock.notification.sound._spawn_command", lambda _cmd: True)
    monkeypatch.setattr(
        "alarm_clock.notification.sound._run_command",
        lambda _cmd: (_ for _ in ()).throw(AssertionError("should not block")),
    )
    assert play_alarm_sound_async() is True


def test_ring_terminal_bell_writes_bell_character(capsys) -> None:
    ring_terminal_bell()
    captured = capsys.readouterr()
    assert "\a" in captured.out or "\a" in captured.err
