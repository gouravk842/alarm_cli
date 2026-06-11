"""Tests for JSON alarm storage."""

import json
import warnings
from datetime import UTC, datetime
from pathlib import Path

from alarm_clock.core.manager import AlarmManager
from alarm_clock.core.models import Alarm
from alarm_clock.storage.json_store import AlarmStore, get_config_dir


def _sample_alarm(alarm_id: int = 1) -> Alarm:
    return Alarm(
        id=alarm_id,
        label="Wake up",
        fire_at_utc=datetime(2026, 6, 11, 6, 0, tzinfo=UTC),
        repeat="weekdays",
    )


def test_save_and_load_roundtrip(tmp_path: Path) -> None:
    store = AlarmStore(path=tmp_path / "alarms.json")
    alarms = [_sample_alarm(1), _sample_alarm(2)]
    alarms[1].id = 2
    alarms[1].label = "Standup"

    store.save(alarms, next_id=3)
    loaded, next_id = store.load()

    assert next_id == 3
    assert len(loaded) == 2
    assert loaded[0].label == "Wake up"
    assert loaded[1].label == "Standup"
    assert loaded[0].fire_at_utc.tzinfo is not None


def test_missing_file_returns_empty(tmp_path: Path) -> None:
    store = AlarmStore(path=tmp_path / "missing.json")
    alarms, next_id = store.load()
    assert alarms == []
    assert next_id == 1


def test_corrupt_file_returns_empty(tmp_path: Path) -> None:
    path = tmp_path / "alarms.json"
    path.write_text("{not valid json", encoding="utf-8")
    store = AlarmStore(path=path)

    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        alarms, next_id = store.load()

    assert alarms == []
    assert next_id == 1
    assert any("Could not read" in str(item.message) for item in caught)


def test_atomic_write_replaces_file(tmp_path: Path) -> None:
    path = tmp_path / "alarms.json"
    store = AlarmStore(path=path)
    store.save([_sample_alarm()])

    raw = json.loads(path.read_text(encoding="utf-8"))
    assert raw["version"] == 1
    assert raw["next_id"] == 2
    assert len(raw["alarms"]) == 1
    assert raw["alarms"][0]["label"] == "Wake up"


def test_manager_persists_across_instances(tmp_path: Path) -> None:
    path = tmp_path / "alarms.json"
    store = AlarmStore(path=path)

    manager = AlarmManager(store=store)
    manager.load()
    created = manager.add(
        label="Tea",
        fire_at_utc=datetime(2026, 6, 11, 16, 0, tzinfo=UTC),
    )

    other = AlarmManager(store=store)
    other.load()

    assert len(other.alarms) == 1
    assert other.alarms[0].id == created.id
    assert other.alarms[0].label == "Tea"
    assert other._next_id == 2


def test_manager_delete(tmp_path: Path) -> None:
    store = AlarmStore(path=tmp_path / "alarms.json")
    manager = AlarmManager(store=store)
    manager.load()
    alarm = manager.add(
        label="Remove me",
        fire_at_utc=datetime(2026, 6, 11, 8, 0, tzinfo=UTC),
    )

    assert manager.delete(alarm.id) is True
    assert manager.alarms == []

    reloaded = AlarmManager(store=store)
    reloaded.load()
    assert reloaded.alarms == []


def test_get_config_dir_honors_xdg_config_home(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "xdg-config"))
    assert get_config_dir() == tmp_path / "xdg-config" / "alarm-clock"
