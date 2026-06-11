"""Notification layer exports."""

from alarm_clock.notification.background import fire_background_alarm
from alarm_clock.notification.dispatch import announce_alarm
from alarm_clock.notification.sound import play_alarm_sound, ring_terminal_bell
from alarm_clock.notification.system import notification_available, send_system_notification
from alarm_clock.notification.terminal import fire_terminal_alarm

__all__ = [
    "announce_alarm",
    "fire_background_alarm",
    "fire_terminal_alarm",
    "notification_available",
    "play_alarm_sound",
    "ring_terminal_bell",
    "send_system_notification",
]
