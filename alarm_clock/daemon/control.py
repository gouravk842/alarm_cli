"""PID file and process management for the background daemon."""

from __future__ import annotations

import os
import signal
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

from alarm_clock.storage.json_store import get_config_dir

PID_FILENAME = "daemon.pid"
LOG_FILENAME = "daemon.log"


def pid_path(config_dir: Path | None = None) -> Path:
    """Return the daemon PID file path."""
    return (config_dir or get_config_dir()) / PID_FILENAME


def log_path(config_dir: Path | None = None) -> Path:
    """Return the daemon log file path."""
    return (config_dir or get_config_dir()) / LOG_FILENAME


def read_pid(path: Path | None = None) -> int | None:
    """Read a PID from disk, returning ``None`` when missing or invalid."""
    file_path = path or pid_path()
    if not file_path.exists():
        return None
    try:
        value = file_path.read_text(encoding="utf-8").strip()
        return int(value)
    except (OSError, ValueError):
        return None


def write_pid(process_id: int, path: Path | None = None) -> None:
    """Write the current daemon PID to disk."""
    file_path = path or pid_path()
    file_path.parent.mkdir(parents=True, exist_ok=True)
    file_path.write_text(str(process_id), encoding="utf-8")


def remove_pid(path: Path | None = None) -> None:
    """Delete the PID file when the daemon exits."""
    file_path = path or pid_path()
    if file_path.exists():
        file_path.unlink()


def is_process_alive(process_id: int) -> bool:
    """Return whether ``process_id`` refers to a running process."""
    if process_id <= 0:
        return False
    try:
        os.kill(process_id, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        # Process exists but belongs to another user.
        return True
    return True


def cleanup_stale_pid(path: Path | None = None) -> bool:
    """Remove a PID file when its process is not running."""
    file_path = path or pid_path()
    process_id = read_pid(file_path)
    if process_id is None:
        if file_path.exists():
            file_path.unlink()
            return True
        return False
    if not is_process_alive(process_id):
        file_path.unlink()
        return True
    return False


@dataclass(frozen=True)
class DaemonState:
    """Snapshot of whether the background daemon is running."""

    running: bool
    pid: int | None = None
    stale_pid_removed: bool = False


@dataclass(frozen=True)
class DaemonLaunchResult:
    """Outcome of attempting to start the background daemon."""

    started: bool
    already_running: bool
    pid: int | None = None
    failed: bool = False
    stale_pid_removed: bool = False


@dataclass(frozen=True)
class DaemonStopResult:
    """Outcome of attempting to stop the background daemon."""

    stopped: bool = False
    pid: int | None = None
    still_running: bool = False
    stale_pid_removed: bool = False


def get_daemon_state(path: Path | None = None) -> DaemonState:
    """Inspect the PID file and whether the referenced process is alive."""
    file_path = path or pid_path()
    process_id = read_pid(file_path)
    if process_id is None:
        return DaemonState(running=False)

    if is_process_alive(process_id):
        return DaemonState(running=True, pid=process_id)

    file_path.unlink()
    return DaemonState(running=False, pid=process_id, stale_pid_removed=True)


def launch_daemon(*, config_dir: Path | None = None) -> subprocess.Popen[bytes]:
    """Start the background worker as a detached subprocess."""
    config = config_dir or get_config_dir()
    config.mkdir(parents=True, exist_ok=True)
    log_file = log_path(config)
    log_handle = open(log_file, "a", encoding="utf-8")

    command = [sys.executable, "-m", "alarm_clock.daemon"]
    return subprocess.Popen(
        command,
        stdin=subprocess.DEVNULL,
        stdout=log_handle,
        stderr=subprocess.STDOUT,
        start_new_session=True,
        close_fds=True,
    )


def ensure_daemon_running(*, config_dir: Path | None = None) -> DaemonLaunchResult:
    """Start the background daemon when it is not already running."""
    import time

    file_path = pid_path(config_dir)
    state = get_daemon_state(file_path)
    if state.stale_pid_removed:
        state = get_daemon_state(file_path)

    if state.running:
        return DaemonLaunchResult(
            started=False,
            already_running=True,
            pid=state.pid,
            stale_pid_removed=state.stale_pid_removed,
        )

    process = launch_daemon(config_dir=config_dir)
    # Give the worker time to write daemon.pid before we inspect it.
    time.sleep(0.2)

    if process.poll() is not None:
        return DaemonLaunchResult(
            started=False,
            already_running=False,
            failed=True,
            stale_pid_removed=state.stale_pid_removed,
        )

    refreshed = get_daemon_state(file_path)
    pid = refreshed.pid or process.pid
    return DaemonLaunchResult(
        started=True,
        already_running=False,
        pid=pid,
        stale_pid_removed=state.stale_pid_removed,
    )


def stop_daemon_if_running(*, config_dir: Path | None = None) -> DaemonStopResult:
    """Stop the background daemon when switching to foreground mode."""
    import time

    file_path = pid_path(config_dir)
    state = get_daemon_state(file_path)
    if not state.running or state.pid is None:
        return DaemonStopResult(stale_pid_removed=state.stale_pid_removed)

    pid = state.pid
    stop_daemon_process(pid)
    for _ in range(20):
        if not get_daemon_state(file_path).running:
            return DaemonStopResult(
                stopped=True,
                pid=pid,
                stale_pid_removed=state.stale_pid_removed,
            )
        time.sleep(0.1)

    return DaemonStopResult(
        pid=pid,
        still_running=True,
        stale_pid_removed=state.stale_pid_removed,
    )


def stop_daemon_process(process_id: int) -> None:
    """Send SIGTERM to the daemon worker."""
    os.kill(process_id, signal.SIGTERM)
