"""Tests for the foreground alarm scheduler."""

from datetime import UTC, datetime, timedelta
from pathlib import Path

from alarm_clock.core.manager import AlarmManager
from alarm_clock.core.scheduler import AlarmScheduler
from alarm_clock.notification.base import AlarmFireResult
from alarm_clock.storage.json_store import AlarmStore


def test_scheduler_fires_due_one_shot_alarm(tmp_path: Path) -> None:
    store = AlarmStore(path=tmp_path / "alarms.json")
    manager = AlarmManager(store=store)
    manager.load()

    now = datetime(2026, 6, 10, 12, 0, tzinfo=UTC)
    manager.add(
        label="Due",
        fire_at_utc=now - timedelta(seconds=30),
    )

    fired_labels: list[str] = []

    def on_fire(alarm):
        fired_labels.append(alarm.label)

    scheduler = AlarmScheduler(
        manager=manager,
        on_fire=on_fire,
        now_fn=lambda: now,
        sleep_fn=lambda _: None,
    )

    fired = scheduler.tick()

    assert len(fired) == 1
    assert fired_labels == ["Due"]
    assert manager.get(1) is not None
    assert manager.get(1).status == "fired"


def test_scheduler_skips_paused_alarms(tmp_path: Path) -> None:
    store = AlarmStore(path=tmp_path / "alarms.json")
    manager = AlarmManager(store=store)
    manager.load()

    now = datetime(2026, 6, 10, 12, 0, tzinfo=UTC)
    alarm = manager.add(
        label="Paused",
        fire_at_utc=now - timedelta(minutes=1),
        status="paused",
    )

    fired: list[int] = []
    scheduler = AlarmScheduler(
        manager=manager,
        on_fire=lambda item: fired.append(item.id),
        now_fn=lambda: now,
        sleep_fn=lambda _: None,
    )

    scheduler.tick()

    assert fired == []
    assert manager.get(alarm.id).status == "paused"


def test_scheduler_rearms_daily_alarm(tmp_path: Path) -> None:
    store = AlarmStore(path=tmp_path / "alarms.json")
    manager = AlarmManager(store=store)
    manager.load()

    now = datetime(2026, 6, 10, 7, 0, tzinfo=UTC)
    manager.add(
        label="Daily",
        fire_at_utc=now,
        repeat="daily",
        schedule_hour=7,
        schedule_minute=0,
    )

    scheduler = AlarmScheduler(
        manager=manager,
        on_fire=lambda _alarm: AlarmFireResult.dismiss(),
        now_fn=lambda: now,
        sleep_fn=lambda _: None,
    )

    scheduler.tick()
    updated = manager.get(1)

    assert updated is not None
    assert updated.status == "active"
    assert updated.fire_at_utc == datetime(2026, 6, 11, 7, 0, tzinfo=UTC)


def test_scheduler_snooze_rearms_alarm(tmp_path: Path) -> None:
    store = AlarmStore(path=tmp_path / "alarms.json")
    manager = AlarmManager(store=store)
    manager.load()

    now = datetime(2026, 6, 10, 7, 0, tzinfo=UTC)
    manager.add(label="Snooze me", fire_at_utc=now)

    scheduler = AlarmScheduler(
        manager=manager,
        on_fire=lambda _alarm: AlarmFireResult.snooze(10),
        now_fn=lambda: now,
        sleep_fn=lambda _: None,
    )

    scheduler.tick()
    updated = manager.get(1)

    assert updated is not None
    assert updated.status == "snoozed"
    assert updated.snooze_minutes == 10
    assert updated.fire_at_utc == now + timedelta(minutes=10)


def test_next_alarm_picks_earliest(tmp_path: Path) -> None:
    store = AlarmStore(path=tmp_path / "alarms.json")
    manager = AlarmManager(store=store)
    manager.load()

    now = datetime(2026, 6, 10, 12, 0, tzinfo=UTC)
    manager.add(label="Later", fire_at_utc=now + timedelta(hours=2))
    manager.add(label="Sooner", fire_at_utc=now + timedelta(minutes=5))

    scheduler = AlarmScheduler(
        manager=manager,
        on_fire=lambda _alarm: None,
        now_fn=lambda: now,
        sleep_fn=lambda _: None,
    )

    nxt = scheduler.next_alarm()
    assert nxt is not None
    assert nxt.label == "Sooner"
