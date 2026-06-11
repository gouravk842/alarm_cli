"""Tests for the foreground live display."""

from datetime import UTC, datetime, timedelta
from pathlib import Path

from alarm_clock.core.manager import AlarmManager
from alarm_clock.core.scheduler import AlarmScheduler
from alarm_clock.notification.base import AlarmFireResult
from alarm_clock.storage.json_store import AlarmStore
from alarm_clock.ui.live import LiveRunDisplay


def test_live_display_restarts_after_alarm_fires(tmp_path: Path, monkeypatch) -> None:
    store = AlarmStore(path=tmp_path / "alarms.json")
    manager = AlarmManager(store=store)
    manager.load()

    now = datetime(2026, 6, 10, 12, 0, tzinfo=UTC)
    manager.add(label="First", fire_at_utc=now)
    manager.add(label="Second", fire_at_utc=now + timedelta(minutes=5))

    fired_labels: list[str] = []

    def on_fire(alarm):
        fired_labels.append(alarm.label)
        return AlarmFireResult.dismiss()

    scheduler = AlarmScheduler(
        manager=manager,
        on_fire=on_fire,
        now_fn=lambda: now,
        sleep_fn=lambda _: scheduler.stop(),
    )

    sessions = {"count": 0}

    class FakeLive:
        def __init__(self, *_args, **_kwargs):
            sessions["count"] += 1

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return None

        def update(self, _renderable):
            return None

    monkeypatch.setattr("alarm_clock.ui.live.Live", FakeLive)

    LiveRunDisplay(scheduler).run()

    assert fired_labels == ["First"]
    assert sessions["count"] == 2
