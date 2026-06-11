"""Coordinate OS notifications and alarm sounds."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from alarm_clock.core.models import Alarm
from alarm_clock.notification.sound import play_alarm_sound, ring_terminal_bell
from alarm_clock.notification.system import send_system_notification
from alarm_clock.storage.config_store import AppConfig, get_app_config


@dataclass(frozen=True)
class AnnouncementResult:
    notification: bool
    sound: bool
    bell: bool


def announce_alarm(
    alarm: Alarm,
    *,
    allow_terminal_bell: bool = True,
    config: Optional[AppConfig] = None,
) -> AnnouncementResult:
    """Best-effort OS notification and sound when an alarm fires."""
    settings = config or get_app_config()
    notification = (
        send_system_notification(alarm) if settings.notifications_enabled else False
    )
    sound = play_alarm_sound() if settings.sound_enabled else False
    bell = False
    if not sound and allow_terminal_bell:
        ring_terminal_bell()
        bell = True
    return AnnouncementResult(notification=notification, sound=sound, bell=bell)
