"""Tests for Alarm serialization."""

from datetime import UTC, datetime

from alarm_clock.core.models import Alarm, active_alarms


def test_alarm_roundtrip_dict() -> None:
    fire_at = datetime(2026, 6, 11, 7, 30, tzinfo=UTC)
    created_at = datetime(2026, 6, 10, 12, 0, tzinfo=UTC)
    alarm = Alarm(
        id=1,
        label="Morning standup",
        fire_at_utc=fire_at,
        repeat="weekdays",
        status="active",
        snooze_minutes=10,
        created_at_utc=created_at,
    )

    restored = Alarm.from_dict(alarm.to_dict())

    assert restored.id == 1
    assert restored.label == "Morning standup"
    assert restored.fire_at_utc == fire_at
    assert restored.repeat == "weekdays"
    assert restored.status == "active"
    assert restored.snooze_minutes == 10
    assert restored.created_at_utc == created_at


def test_alarm_parses_naive_datetime_as_utc() -> None:
    alarm = Alarm.from_dict(
        {
            "id": 2,
            "label": "Test",
            "fire_at_utc": "2026-06-11T07:30:00",
            "status": "paused",
        }
    )
    assert alarm.fire_at_utc.tzinfo is not None
    assert alarm.fire_at_utc.hour == 7
    assert alarm.status == "paused"


def test_active_alarms_filters_fired_and_paused() -> None:
    alarms = [
        Alarm(id=1, label="Active", fire_at_utc=datetime(2026, 6, 11, 7, 0, tzinfo=UTC)),
        Alarm(
            id=2,
            label="Snoozed",
            fire_at_utc=datetime(2026, 6, 11, 8, 0, tzinfo=UTC),
            status="snoozed",
        ),
        Alarm(
            id=3,
            label="Paused",
            fire_at_utc=datetime(2026, 6, 11, 9, 0, tzinfo=UTC),
            status="paused",
        ),
        Alarm(
            id=4,
            label="Fired",
            fire_at_utc=datetime(2026, 6, 11, 10, 0, tzinfo=UTC),
            status="fired",
        ),
    ]

    assert [alarm.id for alarm in active_alarms(alarms)] == [1, 2]
