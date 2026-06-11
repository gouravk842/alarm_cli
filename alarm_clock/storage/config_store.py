"""Load and validate user configuration from TOML."""

from __future__ import annotations

import tomllib
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

from alarm_clock.storage.json_store import get_config_dir
from alarm_clock.utils.time_parser import TimeParseError
from alarm_clock.utils.timezone_config import resolve_timezone_name

CONFIG_FILENAME = "config.toml"


class ConfigError(ValueError):
    """Raised when config.toml contains invalid values."""


@dataclass(frozen=True)
class AppConfig:
    """Effective user defaults loaded from config.toml."""

    default_snooze_minutes: int = 5
    sound_enabled: bool = True
    notifications_enabled: bool = True
    timezone: str | None = None


def config_path(config_dir: Path | None = None) -> Path:
    """Return the path to config.toml."""
    return (config_dir or get_config_dir()) / CONFIG_FILENAME


def _parse_bool(value: Any, field_name: str) -> bool:
    if isinstance(value, bool):
        return value
    raise ConfigError(f"{field_name} must be true or false, got {value!r}")


def _parse_snooze(value: Any) -> int:
    if not isinstance(value, int) or isinstance(value, bool):
        raise ConfigError("default_snooze_minutes must be an integer")
    if value < 1 or value > 60:
        raise ConfigError("default_snooze_minutes must be between 1 and 60")
    return value


def _parse_timezone(value: Any) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str) or not value.strip():
        raise ConfigError("timezone must be a non-empty string when set")
    try:
        return resolve_timezone_name(value.strip())
    except TimeParseError as exc:
        raise ConfigError(str(exc)) from exc


def _settings_table(raw: dict[str, Any]) -> dict[str, Any]:
    """Support both flat config.toml and ``[alarm_clock]`` tables."""
    if "alarm_clock" in raw and isinstance(raw["alarm_clock"], dict):
        return raw["alarm_clock"]
    return raw


def load_config(path: Path | None = None) -> AppConfig:
    """Load config.toml or return defaults when the file is missing."""
    file_path = path or config_path()
    if not file_path.exists():
        return AppConfig()

    try:
        raw = tomllib.loads(file_path.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as exc:
        raise ConfigError(f"Invalid TOML in {file_path}: {exc}") from exc
    except OSError as exc:
        raise ConfigError(f"Could not read {file_path}: {exc}") from exc

    if not isinstance(raw, dict):
        raise ConfigError(f"Invalid config format in {file_path}")

    settings = _settings_table(raw)
    return AppConfig(
        default_snooze_minutes=(
            _parse_snooze(settings["default_snooze_minutes"])
            if "default_snooze_minutes" in settings
            else 5
        ),
        sound_enabled=(
            _parse_bool(settings["sound_enabled"], "sound_enabled")
            if "sound_enabled" in settings
            else True
        ),
        notifications_enabled=(
            _parse_bool(settings["notifications_enabled"], "notifications_enabled")
            if "notifications_enabled" in settings
            else True
        ),
        timezone=(
            _parse_timezone(settings["timezone"]) if "timezone" in settings else None
        ),
    )


@lru_cache(maxsize=1)
def get_app_config() -> AppConfig:
    """Return cached configuration for the process lifetime."""
    return load_config()


def reset_app_config_cache() -> None:
    """Clear cached config (used by tests and after file edits)."""
    get_app_config.cache_clear()
