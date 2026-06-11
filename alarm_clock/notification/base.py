"""Result returned by interactive and headless alarm fire handlers."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class AlarmFireResult:
    """Describe whether the user dismissed or snoozed a fired alarm."""

    dismissed: bool = True
    snooze_minutes: int = 5

    @classmethod
    def dismiss(cls) -> AlarmFireResult:
        """Build a dismiss result."""
        return cls(dismissed=True)

    @classmethod
    def snooze(cls, minutes: int) -> AlarmFireResult:
        """Build a snooze result with a clamped duration."""
        return cls(dismissed=False, snooze_minutes=max(1, minutes))
