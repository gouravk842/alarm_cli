"""Atomic JSON persistence for alarms."""

from __future__ import annotations

import json
import os
import tempfile
import warnings
from contextlib import suppress
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from alarm_clock.core.models import Alarm

ALARMS_FILENAME = "alarms.json"
SCHEMA_VERSION = 1


def get_config_dir() -> Path:
    """Return the config directory (respects HOME and XDG_CONFIG_HOME at call time)."""
    xdg_config_home = os.environ.get("XDG_CONFIG_HOME")
    if xdg_config_home:
        return Path(xdg_config_home) / "alarm-clock"
    return Path.home() / ".config" / "alarm-clock"


@dataclass
class AlarmStore:
    """Read and write alarms to a JSON file with atomic updates."""

    path: Path = field(default_factory=lambda: get_config_dir() / ALARMS_FILENAME)

    def load(self) -> tuple[list[Alarm], int]:
        """Return alarms and the next ID to assign."""
        if not self.path.exists():
            return [], 1

        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError) as exc:
            warnings.warn(
                f"Could not read {self.path}: {exc}. Starting with an empty alarm list.",
                stacklevel=2,
            )
            return [], 1

        if not isinstance(raw, dict):
            warnings.warn(
                f"Invalid alarm file format in {self.path}. Starting fresh.",
                stacklevel=2,
            )
            return [], 1

        next_id = int(raw.get("next_id", 1))
        alarm_rows = raw.get("alarms", [])
        if not isinstance(alarm_rows, list):
            warnings.warn(
                f"Invalid alarms list in {self.path}. Starting fresh.",
                stacklevel=2,
            )
            return [], 1

        alarms: list[Alarm] = []
        for row in alarm_rows:
            try:
                alarms.append(Alarm.from_dict(row))
            except (KeyError, TypeError, ValueError) as exc:
                warnings.warn(
                    f"Skipping invalid alarm entry in {self.path}: {exc}",
                    stacklevel=2,
                )

        if alarms:
            next_id = max(next_id, max(alarm.id for alarm in alarms) + 1)

        return alarms, next_id

    def save(self, alarms: list[Alarm], next_id: Optional[int] = None) -> None:
        """Persist alarms atomically via write-temp-then-rename."""
        self.path.parent.mkdir(parents=True, exist_ok=True)

        if next_id is None:
            next_id = (max((alarm.id for alarm in alarms), default=0) + 1) or 1

        payload = {
            "version": SCHEMA_VERSION,
            "next_id": next_id,
            "alarms": [alarm.to_dict() for alarm in alarms],
        }
        encoded = json.dumps(payload, indent=2, sort_keys=True) + "\n"

        directory = self.path.parent
        fd, temp_path = tempfile.mkstemp(prefix=".alarms-", suffix=".tmp", dir=directory)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                handle.write(encoded)
                handle.flush()
                os.fsync(handle.fileno())
            # Atomic on POSIX: readers never see a partially written file.
            os.replace(temp_path, self.path)
        except Exception:
            with suppress(OSError):
                os.unlink(temp_path)
            raise
