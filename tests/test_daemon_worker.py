"""Tests for the background worker loop."""

from datetime import UTC, datetime, timedelta

import alarm_clock.daemon.worker as worker_module
from alarm_clock.core.manager import AlarmManager
from alarm_clock.daemon.worker import run_worker
from alarm_clock.storage.json_store import AlarmStore


def test_worker_runs_until_scheduler_stops(tmp_path, monkeypatch) -> None:
    store = AlarmStore(path=tmp_path / "alarms.json")
    manager = AlarmManager(store=store)
    manager.load()
    manager.add(
        label="Later",
        fire_at_utc=datetime(2026, 6, 10, 13, 0, tzinfo=UTC),
    )

    tick_count = {"value": 0}

    class FakeScheduler:
        def __init__(self, *_args, **_kwargs):
            self._running = True
            self.poll_interval = 0.01

        def tick(self):
            tick_count["value"] += 1
            self.stop()

        def stop(self):
            self._running = False

    monkeypatch.setattr(worker_module, "AlarmScheduler", FakeScheduler)
    monkeypatch.setattr(worker_module, "write_pid", lambda *_args, **_kwargs: None)
    monkeypatch.setattr(worker_module, "remove_pid", lambda *_args, **_kwargs: None)
    monkeypatch.setattr(worker_module.time, "sleep", lambda *_args, **_kwargs: None)
    monkeypatch.setattr(worker_module.signal, "signal", lambda *_args, **_kwargs: None)

    run_worker(manager=manager)

    assert tick_count["value"] == 1
