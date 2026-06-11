"""Tests for config.toml loading."""

from datetime import UTC, datetime
from pathlib import Path

import pytest

from alarm_clock.core.manager import AlarmManager
from alarm_clock.core.models import Alarm
from alarm_clock.notification.dispatch import announce_alarm
from alarm_clock.storage.config_store import AppConfig, ConfigError, load_config, reset_app_config_cache
from alarm_clock.storage.json_store import AlarmStore


def test_load_config_defaults_when_missing(tmp_path: Path) -> None:
    config = load_config(tmp_path / "missing.toml")
    assert config.default_snooze_minutes == 5
    assert config.sound_enabled is True
    assert config.notifications_enabled is True
    assert config.timezone is None


def test_load_config_from_file(tmp_path: Path) -> None:
    path = tmp_path / "config.toml"
    path.write_text(
        """
default_snooze_minutes = 10
sound_enabled = false
notifications_enabled = true
timezone = "UTC"
""".strip(),
        encoding="utf-8",
    )

    config = load_config(path)

    assert config.default_snooze_minutes == 10
    assert config.sound_enabled is False
    assert config.notifications_enabled is True
    assert config.timezone == "UTC"


def test_load_config_invalid_snooze(tmp_path: Path) -> None:
    path = tmp_path / "config.toml"
    path.write_text("default_snooze_minutes = 0\n", encoding="utf-8")

    with pytest.raises(ConfigError, match="between 1 and 60"):
        load_config(path)


def test_load_config_invalid_timezone(tmp_path: Path) -> None:
    path = tmp_path / "config.toml"
    path.write_text('timezone = "Not/AZone"\n', encoding="utf-8")

    with pytest.raises(ConfigError, match="Unknown timezone"):
        load_config(path)


def test_announce_alarm_respects_sound_toggle() -> None:
    alarm = Alarm(
        id=1,
        label="Quiet",
        fire_at_utc=datetime(2026, 6, 11, 7, 0, tzinfo=UTC),
    )
    config = AppConfig(sound_enabled=False, notifications_enabled=False)

    result = announce_alarm(alarm, allow_terminal_bell=False, config=config)

    assert result.notification is False
    assert result.sound is False
    assert result.bell is False


def test_manager_uses_default_snooze_from_config(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(
        "alarm_clock.core.manager.get_app_config",
        lambda: AppConfig(default_snooze_minutes=12),
    )

    store = AlarmStore(path=tmp_path / "alarms.json")
    manager = AlarmManager(store=store)
    manager.load()
    alarm = manager.add(
        label="Configured snooze",
        fire_at_utc=datetime(2026, 6, 11, 7, 0, tzinfo=UTC),
    )

    assert alarm.snooze_minutes == 12


def test_get_app_config_is_cached(tmp_path: Path, monkeypatch) -> None:
    reset_app_config_cache()
    path = tmp_path / "config.toml"
    path.write_text("default_snooze_minutes = 7\n", encoding="utf-8")
    monkeypatch.setattr("alarm_clock.storage.config_store.config_path", lambda *_: path)

    from alarm_clock.storage.config_store import get_app_config

    reset_app_config_cache()
    assert get_app_config().default_snooze_minutes == 7
    path.write_text("default_snooze_minutes = 9\n", encoding="utf-8")
    assert get_app_config().default_snooze_minutes == 7
    reset_app_config_cache()
    assert get_app_config().default_snooze_minutes == 9
