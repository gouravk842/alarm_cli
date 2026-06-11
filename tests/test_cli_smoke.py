"""Smoke tests for the Typer CLI."""

from datetime import UTC, datetime
from pathlib import Path

from typer.testing import CliRunner

from alarm_clock.cli import app
from alarm_clock.storage.config_store import reset_app_config_cache
from alarm_clock.storage.json_store import AlarmStore


def _isolate_config(tmp_path: Path, monkeypatch) -> Path:
    config_dir = tmp_path / ".config" / "alarm-clock"
    config_dir.mkdir(parents=True)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / ".config"))
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    reset_app_config_cache()
    return config_dir


def test_cli_set_and_list(tmp_path: Path, monkeypatch) -> None:
    _isolate_config(tmp_path, monkeypatch)
    monkeypatch.setattr(
        "alarm_clock.cli.commands.ensure_daemon_running",
        lambda **_: __import__(
            "alarm_clock.daemon.control", fromlist=["DaemonLaunchResult"]
        ).DaemonLaunchResult(started=True, already_running=False, pid=1234),
    )

    runner = CliRunner()
    result = runner.invoke(
        app,
        ["set", "07:30", "--label", "CLI test", "--tz", "UTC"],
    )

    assert result.exit_code == 0, result.output
    assert "created" in result.output.lower()
    assert "CLI test" in result.output
    assert "Background daemon started" in result.output

    list_result = runner.invoke(app, ["list", "--tz", "UTC"])
    assert list_result.exit_code == 0, list_result.output
    assert "CLI test" in list_result.output


def test_cli_set_skips_daemon_with_no_daemon_flag(tmp_path: Path, monkeypatch) -> None:
    _isolate_config(tmp_path, monkeypatch)
    called = {"value": False}

    def fail_if_called(**_kwargs):
        called["value"] = True
        raise AssertionError("ensure_daemon_running should not run")

    monkeypatch.setattr("alarm_clock.cli.commands.ensure_daemon_running", fail_if_called)

    runner = CliRunner()
    result = runner.invoke(
        app,
        ["set", "07:30", "--label", "No daemon", "--tz", "UTC", "--no-daemon"],
    )

    assert result.exit_code == 0, result.output
    assert called["value"] is False
    assert "Background daemon not started" in result.output


def test_cli_config_show(tmp_path: Path, monkeypatch) -> None:
    config_dir = _isolate_config(tmp_path, monkeypatch)
    (config_dir / "config.toml").write_text("default_snooze_minutes = 8\n", encoding="utf-8")
    reset_app_config_cache()

    runner = CliRunner()
    result = runner.invoke(app, ["config", "show"])

    assert result.exit_code == 0, result.output
    assert "default_snooze_minutes" in result.output
    assert "8" in result.output


def test_cli_delete_alarm(tmp_path: Path, monkeypatch) -> None:
    config_dir = _isolate_config(tmp_path, monkeypatch)
    store = AlarmStore(path=config_dir / "alarms.json")

    from alarm_clock.core.manager import AlarmManager

    manager = AlarmManager(store=store)
    manager.load()
    manager.add(
        label="Delete me",
        fire_at_utc=datetime(2026, 6, 11, 8, 0, tzinfo=UTC),
    )

    runner = CliRunner()
    result = runner.invoke(app, ["delete", "1"])

    assert result.exit_code == 0, result.output
    assert "deleted" in result.output.lower()
    reloaded = AlarmManager(store=store)
    reloaded.load()
    assert reloaded.alarms == []
