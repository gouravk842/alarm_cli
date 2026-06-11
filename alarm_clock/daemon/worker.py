"""Background daemon worker loop."""

from __future__ import annotations

import os
import signal
import time

from alarm_clock.core.manager import AlarmManager
from alarm_clock.core.scheduler import AlarmScheduler
from alarm_clock.daemon.control import remove_pid, write_pid
from alarm_clock.notification.background import fire_background_alarm


def run_worker(*, manager: AlarmManager | None = None) -> None:
    """Run the detached scheduler until SIGTERM or SIGINT."""
    manager = manager or AlarmManager()
    manager.load()
    manager.reconcile_missed()

    scheduler = AlarmScheduler(manager=manager, on_fire=fire_background_alarm)
    scheduler._running = True

    def _shutdown(*_args: object) -> None:
        scheduler.stop()

    signal.signal(signal.SIGTERM, _shutdown)
    signal.signal(signal.SIGINT, _shutdown)

    write_pid(os.getpid())
    try:
        while scheduler._running:
            scheduler.tick()
            time.sleep(scheduler.poll_interval)
    finally:
        remove_pid()


def main() -> None:
    """Entry point for ``python -m alarm_clock.daemon``."""
    run_worker()
