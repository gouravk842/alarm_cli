"""Cross-platform OS desktop notifications."""

from __future__ import annotations

import logging
import platform
import shutil

from alarm_clock.core.models import Alarm
from alarm_clock.utils.subprocess_helpers import run_quiet_command
from alarm_clock.utils.time_parser import format_local_time

logger = logging.getLogger(__name__)


def _escape_applescript(value: str) -> str:
    """Escape user text embedded in AppleScript string literals."""
    return value.replace("\\", "\\\\").replace('"', '\\"')


def _run_command(command: list[str]) -> bool:
    return run_quiet_command(command)


def _notification_message(alarm: Alarm) -> tuple[str, str]:
    """Build the title and body shown in desktop notifications."""
    local_time = format_local_time(alarm.fire_at_utc, alarm.timezone, with_zone=True)
    return "Alarm Clock", f"{alarm.label} — {local_time}"


def _send_via_plyer(alarm: Alarm) -> bool:
    """Send a notification through plyer when installed."""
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
    """Send a native macOS notification via ``osascript``."""
    if not shutil.which("osascript"):
        return False

    title, message = _notification_message(alarm)
    script = (
        f'display notification "{_escape_applescript(message)}" '
        f'with title "{_escape_applescript(title)}" sound name "Ping"'
    )
    return _run_command(["osascript", "-e", script])


def _send_linux_notification(alarm: Alarm) -> bool:
    """Send a native Linux notification via ``notify-send``."""
    if not shutil.which("notify-send"):
        return False

    title, message = _notification_message(alarm)
    return _run_command(["notify-send", title, message, "--urgency=critical"])


def _send_via_platform_fallback(alarm: Alarm) -> bool:
    """Try built-in OS tools when plyer is unavailable."""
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
    """Return whether any notification backend is available on this system."""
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
