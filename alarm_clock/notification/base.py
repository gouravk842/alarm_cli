"""Result of the interactive alarm fire screen."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class AlarmFireResult:
    dismissed: bool = True
    snooze_minutes: int = 5

    @classmethod
    def dismiss(cls) -> AlarmFireResult:
        return cls(dismissed=True)

    @classmethod
    def snooze(cls, minutes: int) -> AlarmFireResult:
        return cls(dismissed=False, snooze_minutes=max(1, minutes))
