"""Terminal alarm notifications."""

from __future__ import annotations

from alarm_clock.core.models import Alarm
from alarm_clock.notification.base import AlarmFireResult
from alarm_clock.notification.system import send_system_notification
from alarm_clock.storage.config_store import get_app_config
from alarm_clock.ui.alarm_screen import show_alarm_screen


def fire_terminal_alarm(alarm: Alarm) -> AlarmFireResult:
    """Show the alarm screen with repeating sound until dismissed or snoozed."""
    settings = get_app_config()
    if settings.notifications_enabled:
        send_system_notification(alarm)
    return show_alarm_screen(alarm)
