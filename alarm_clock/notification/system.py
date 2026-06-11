"""Cross-platform OS desktop notifications."""

from __future__ import annotations

import logging
import platform
import shutil
import subprocess
from typing import Optional

from alarm_clock.core.models import Alarm
from alarm_clock.utils.time_parser import format_local_time

logger = logging.getLogger(__name__)


def _escape_applescript(value: str) -> str:
    return value.replace("\\", "\\\\").replace('"', '\\"')


def _run_command(command: list[str]) -> bool:
    try:
        subprocess.run(
            command,
            check=False,
            timeout=5,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        return True
    except (OSError, subprocess.SubprocessError) as exc:
        logger.debug("Notification command failed (%s): %s", command[0], exc)
        return False


def _notification_message(alarm: Alarm) -> tuple[str, str]:
    local_time = format_local_time(alarm.fire_at_utc, alarm.timezone, with_zone=True)
    return "Alarm Clock", f"{alarm.label} — {local_time}"


def _send_via_plyer(alarm: Alarm) -> bool:
    try:
        from plyer import notification
    except ImportError:
        logger.debug("plyer not installed; skipping plyer notification")
        return False

    title, message = _notification_message(alarm)
    try:
        notification.notify(
            title=title,
            message=message,
            app_name="alarm-clock-cli",
            timeout=10,
        )
        return True
    except Exception as exc:  # pragma: no cover - platform dependent
        logger.debug("plyer notification failed: %s", exc)
        return False


def _send_macos_notification(alarm: Alarm) -> bool:
    if not shutil.which("osascript"):
        return False

    title, message = _notification_message(alarm)
    script = (
        f'display notification "{_escape_applescript(message)}" '
        f'with title "{_escape_applescript(title)}" sound name "Ping"'
    )
    return _run_command(["osascript", "-e", script])


def _send_linux_notification(alarm: Alarm) -> bool:
    if not shutil.which("notify-send"):
        return False

    title, message = _notification_message(alarm)
    return _run_command(["notify-send", title, message, "--urgency=critical"])


def _send_via_platform_fallback(alarm: Alarm) -> bool:
    system = platform.system()
    if system == "Darwin":
        return _send_macos_notification(alarm)
    if system == "Linux":
        return _send_linux_notification(alarm)
    return False


def send_system_notification(alarm: Alarm) -> bool:
    """Send a native notification using plyer or a platform fallback."""
    if _send_via_plyer(alarm):
        return True
    return _send_via_platform_fallback(alarm)


def notification_available() -> bool:
    if _plyer_available():
        return True
    system = platform.system()
    if system == "Darwin" and shutil.which("osascript"):
        return True
    if system == "Linux" and shutil.which("notify-send"):
        return True
    return False


def _plyer_available() -> bool:
    try:
        import plyer  # noqa: F401

        return True
    except ImportError:
        return False
