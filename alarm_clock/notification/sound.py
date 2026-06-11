"""Platform-specific alarm sounds with terminal bell fallback."""

from __future__ import annotations

import logging
import platform
import shutil
import subprocess
import sys
from pathlib import Path

from alarm_clock.utils.subprocess_helpers import run_quiet_command

logger = logging.getLogger(__name__)

MACOS_SOUNDS = (
    "/System/Library/Sounds/Ping.aiff",
    "/System/Library/Sounds/Glass.aiff",
    "/System/Library/Sounds/Submarine.aiff",
)

LINUX_SOUNDS = (
    "/usr/share/sounds/freedesktop/stereo/alarm-clock-elapsed.oga",
    "/usr/share/sounds/freedesktop/stereo/complete.oga",
    "/usr/share/sounds/freedesktop/stereo/bell.oga",
)


def ring_terminal_bell() -> None:
    """Write ASCII BEL to the best available terminal stream."""
    target = sys.stdout if sys.stdout.isatty() else sys.stderr
    target.write("\a")
    target.flush()


def _run_command(command: list[str]) -> bool:
    return run_quiet_command(command)


def _spawn_command(command: list[str]) -> bool:
    """Start a sound command without waiting for completion."""
    try:
        subprocess.Popen(
            command,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        return True
    except OSError as exc:
        logger.debug("Sound spawn failed (%s): %s", command[0], exc)
        return False


def _first_existing_path(candidates: tuple[str, ...]) -> Path | None:
    """Return the first sound file that exists on disk."""
    for candidate in candidates:
        path = Path(candidate)
        if path.exists():
            return path
    return None


def _play_macos_sound(*, blocking: bool = True) -> bool:
    """Play a macOS system sound via ``afplay``."""
    if not shutil.which("afplay"):
        return False
    sound = _first_existing_path(MACOS_SOUNDS)
    if sound is None:
        return False
    command = ["afplay", str(sound)]
    if blocking:
        return _run_command(command)
    return _spawn_command(command)


def _play_windows_sound() -> bool:
    """Play the Windows exclamation beep."""
    try:
        import winsound

        winsound.MessageBeep(winsound.MB_ICONEXCLAMATION)
        return True
    except Exception as exc:
        logger.debug("Windows sound failed: %s", exc)
        return False


def _play_linux_sound(*, blocking: bool = True) -> bool:
    """Play a Linux sound via ``paplay`` or ``aplay``."""
    sound = _first_existing_path(LINUX_SOUNDS)
    if sound is None:
        return False
    if shutil.which("paplay"):
        command = ["paplay", str(sound)]
        return _run_command(command) if blocking else _spawn_command(command)
    if shutil.which("aplay") and sound.suffix == ".wav":
        command = ["aplay", str(sound)]
        return _run_command(command) if blocking else _spawn_command(command)
    return False


def play_alarm_sound(*, blocking: bool = True) -> bool:
    """Play a platform alarm sound when available."""
    system = platform.system()
    if system == "Darwin":
        return _play_macos_sound(blocking=blocking)
    if system == "Windows":
        return _play_windows_sound()
    if system == "Linux":
        return _play_linux_sound(blocking=blocking)
    return False


def play_alarm_sound_async() -> bool:
    """Start alarm sound without blocking (for repeating alerts)."""
    return play_alarm_sound(blocking=False)
