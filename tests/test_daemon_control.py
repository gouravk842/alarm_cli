"""Tests for daemon PID file management."""

import os
from pathlib import Path

from alarm_clock.daemon.control import (
    cleanup_stale_pid,
    get_daemon_state,
    is_process_alive,
    read_pid,
    remove_pid,
    write_pid,
)


def test_read_write_pid(tmp_path: Path) -> None:
    path = tmp_path / "daemon.pid"
    write_pid(4242, path)
    assert read_pid(path) == 4242
    remove_pid(path)
    assert read_pid(path) is None


def test_stale_pid_is_removed(tmp_path: Path) -> None:
    path = tmp_path / "daemon.pid"
    write_pid(999999, path)

    removed = cleanup_stale_pid(path)

    assert removed is True
    assert not path.exists()


def test_get_daemon_state_running(tmp_path: Path, monkeypatch) -> None:
    path = tmp_path / "daemon.pid"
    write_pid(os.getpid(), path)

    state = get_daemon_state(path)

    assert state.running is True
    assert state.pid == os.getpid()


def test_is_process_alive_current_pid() -> None:
    assert is_process_alive(os.getpid()) is True
    assert is_process_alive(999999) is False


def test_ensure_daemon_running_when_already_running(tmp_path: Path, monkeypatch) -> None:
    path = tmp_path / "daemon.pid"
    write_pid(os.getpid(), path)
    launched = {"value": False}

    monkeypatch.setattr(
        "alarm_clock.daemon.control.launch_daemon",
        lambda **_kwargs: launched.update(value=True),
    )

    from alarm_clock.daemon.control import ensure_daemon_running

    result = ensure_daemon_running(config_dir=tmp_path)

    assert result.already_running is True
    assert result.started is False
    assert result.pid == os.getpid()
    assert launched["value"] is False


def test_stop_daemon_if_running_noop_when_stopped(tmp_path: Path) -> None:
    from alarm_clock.daemon.control import stop_daemon_if_running

    result = stop_daemon_if_running(config_dir=tmp_path)

    assert result.stopped is False
    assert result.still_running is False
