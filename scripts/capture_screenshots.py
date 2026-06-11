#!/usr/bin/env python3
"""Render representative CLI screens to SVG/PNG for README documentation."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = REPO_ROOT / "docs" / "screenshots"
DEMO_CONFIG = REPO_ROOT / ".demo-screenshots"


def _prepare_demo_config() -> None:
    """Create demo alarms in an isolated config directory."""
    if DEMO_CONFIG.exists():
        shutil.rmtree(DEMO_CONFIG)
    config_dir = DEMO_CONFIG / ".config" / "alarm-clock"
    config_dir.mkdir(parents=True)

    os.environ["HOME"] = str(DEMO_CONFIG)
    os.environ["XDG_CONFIG_HOME"] = str(DEMO_CONFIG / ".config")

    from alarm_clock.storage.config_store import reset_app_config_cache
    from alarm_clock.storage.json_store import AlarmStore
    from alarm_clock.core.manager import AlarmManager

    reset_app_config_cache()

    store = AlarmStore(path=config_dir / "alarms.json")
    manager = AlarmManager(store=store)
    manager.load()

    base = datetime(2026, 6, 10, 22, 15, tzinfo=UTC)
    manager.add(
        label="Morning standup",
        fire_at_utc=base + timedelta(hours=9, minutes=15),
        repeat="weekdays",
        timezone="Asia/Kolkata",
        schedule_hour=7,
        schedule_minute=30,
    )
    manager.add(
        label="Evening check",
        fire_at_utc=base + timedelta(minutes=35),
        timezone="Asia/Kolkata",
        schedule_hour=22,
        schedule_minute=50,
    )
    manager.add(
        label="Weekend lie-in",
        fire_at_utc=base + timedelta(days=2, hours=10, minutes=30),
        repeat="weekends",
        timezone="Asia/Kolkata",
        schedule_hour=9,
        schedule_minute=0,
    )


def _save_console(console, name: str) -> None:
    """Export a Rich console recording to SVG and PNG."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    svg_path = OUTPUT_DIR / f"{name}.svg"
    png_path = OUTPUT_DIR / f"{name}.png"
    console.save_svg(str(svg_path), title=f"alarm {name}")

    if shutil.which("qlmanage"):
        subprocess.run(
            ["qlmanage", "-t", "-s", "2048", "-o", str(OUTPUT_DIR), str(svg_path)],
            check=False,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        generated = OUTPUT_DIR / f"{name}.svg.png"
        if generated.exists():
            generated.replace(png_path)

    print(f"Wrote {svg_path.relative_to(REPO_ROOT)}")
    if png_path.exists():
        print(f"Wrote {png_path.relative_to(REPO_ROOT)}")


def capture_set_and_list() -> None:
    from io import StringIO

    from rich.console import Console
    from typer.testing import CliRunner

    from alarm_clock.cli import app

    runner = CliRunner()
    list_result = runner.invoke(app, ["list", "--tz", "Asia/Kolkata"])

    console = Console(file=StringIO(), record=True, width=100)
    console.print('[bold cyan]$ alarm set 22:50 --label "Evening check" --tz Asia/Kolkata[/bold cyan]')
    console.print(
        "[green]✓[/green]  Alarm #2 created — Evening check @ 22:50 IST "
        "(once, today, in 35m)\n"
        "[dim]Stored as 2026-06-10 17:20 UTC · timezone Asia/Kolkata[/dim]\n"
        "[green]✓[/green]  Background daemon started (PID 4242)"
    )
    console.print()
    console.print("[bold cyan]$ alarm list --tz Asia/Kolkata[/bold cyan]")
    console.print(list_result.output.rstrip())
    _save_console(console, "set-and-list")


def capture_status() -> None:
    from io import StringIO

    from rich.console import Console
    from typer.testing import CliRunner

    from alarm_clock.cli import app
    from alarm_clock.daemon import control as control_module

    original_state = control_module.get_daemon_state

    def fake_state(*_args, **_kwargs):
        from alarm_clock.daemon.control import DaemonState

        return DaemonState(running=True, pid=4242)

    control_module.get_daemon_state = fake_state
    runner = CliRunner()
    result = runner.invoke(app, ["status", "--tz", "Asia/Kolkata"])
    control_module.get_daemon_state = original_state

    console = Console(file=StringIO(), record=True, width=100)
    console.print("[bold cyan]$ alarm status --tz Asia/Kolkata[/bold cyan]")
    console.print(result.output.rstrip())
    _save_console(console, "status")


def capture_foreground() -> None:
    from rich.console import Console

    from alarm_clock.core.manager import AlarmManager
    from alarm_clock.core.scheduler import AlarmScheduler
    from alarm_clock.storage.json_store import AlarmStore
    from alarm_clock.ui.live import LiveRunDisplay

    config_dir = DEMO_CONFIG / ".config" / "alarm-clock"
    store = AlarmStore(path=config_dir / "alarms.json")
    manager = AlarmManager(store=store)
    manager.load()

    fixed_now = datetime(2026, 6, 10, 22, 15, tzinfo=UTC)
    scheduler = AlarmScheduler(
        manager=manager,
        now_fn=lambda: fixed_now,
        sleep_fn=lambda _: None,
    )

    display = LiveRunDisplay(scheduler, tz_name="Asia/Kolkata")
    panel = display.render()

    console = Console(record=True, width=100)
    console.print("[bold cyan]$ alarm foreground --tz Asia/Kolkata[/bold cyan]")
    console.print(panel)
    _save_console(console, "foreground")


def capture_alarm_fired() -> None:
    from rich.console import Console

    from alarm_clock.core.models import Alarm
    from alarm_clock.ui.alarm_screen import render_alarm_screen

    alarm = Alarm(
        id=2,
        label="Evening check",
        fire_at_utc=datetime(2026, 6, 10, 17, 20, tzinfo=UTC),
        timezone="Asia/Kolkata",
        snooze_minutes=5,
    )

    console = Console(record=True, width=100)
    console.print("[bold cyan]$ alarm firing — press any key to stop[/bold cyan]")
    console.print(render_alarm_screen(alarm, 5, interactive=True))
    _save_console(console, "alarm-fired")


def main() -> int:
    os.chdir(REPO_ROOT)
    sys.path.insert(0, str(REPO_ROOT))
    _prepare_demo_config()
    capture_set_and_list()
    capture_status()
    capture_foreground()
    capture_alarm_fired()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
