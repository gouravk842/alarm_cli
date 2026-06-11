"""Background-friendly alarm firing."""

from __future__ import annotations

import sys
import time
from datetime import UTC, datetime

from alarm_clock.core.models import Alarm
from alarm_clock.daemon.control import log_path
from alarm_clock.notification.base import AlarmFireResult
from alarm_clock.notification.sound import play_alarm_sound_async
from alarm_clock.notification.system import send_system_notification
from alarm_clock.notification.terminal import fire_terminal_alarm
from alarm_clock.storage.config_store import get_app_config
from alarm_clock.utils.time_parser import format_local_time

# Headless alerts repeat for this long before auto-dismiss.
BACKGROUND_ALERT_SECONDS = 60.0
ALERT_INTERVAL = 1.0
NOTIFY_REPEAT_EVERY = 10.0


def _append_log(message: str) -> None:
    """Append a timestamped line to the daemon log."""
    timestamp = datetime.now(UTC).strftime("%Y-%m-%d %H:%M:%S UTC")
    path = log_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(f"[{timestamp}] {message}\n")


def _run_headless_alert(
    alarm: Alarm,
    *,
    duration_seconds: float = BACKGROUND_ALERT_SECONDS,
    interval_seconds: float = ALERT_INTERVAL,
    notify_repeat_every: float = NOTIFY_REPEAT_EVERY,
    sleep_fn=time.sleep,
    monotonic_fn=time.monotonic,
) -> None:
    """Repeat sound and OS notifications until the alert window ends."""
    settings = get_app_config()
    deadline = monotonic_fn() + duration_seconds
    notified = False
    sound_count = 0
    last_notify_at = 0.0

    while True:
        now = monotonic_fn()
        if settings.notifications_enabled and (
            not notified or now - last_notify_at >= notify_repeat_every
        ):
            if send_system_notification(alarm):
                if not notified:
                    _append_log("OS notification sent")
                    notified = True
                last_notify_at = now

        if settings.sound_enabled and play_alarm_sound_async():
            sound_count += 1

        if now >= deadline:
            break
        sleep_fn(min(interval_seconds, max(deadline - now, 0)))

    if sound_count:
        _append_log(f"Alarm sound repeated {sound_count} time(s)")
    if not notified and settings.notifications_enabled:
        _append_log("OS notification unavailable (install plyer or use macOS/Linux notify tools)")


def fire_background_alarm(alarm: Alarm) -> AlarmFireResult:
    """Fire interactively when attached to a TTY, otherwise alert repeatedly."""
    local_time = format_local_time(alarm.fire_at_utc, alarm.timezone, with_zone=True)
    if sys.stdin.isatty() and sys.stdout.isatty():
        return fire_terminal_alarm(alarm)

    _append_log(f"ALARM FIRED: #{alarm.id} {alarm.label} @ {local_time}")
    _run_headless_alert(alarm)
    return AlarmFireResult.dismiss()
