"""Alarm management commands."""

from __future__ import annotations

from typing import Annotated, Optional

import typer
from rich.console import Console

from alarm_clock.cli.context import get_cli_timezone
from alarm_clock.core.manager import default_manager
from alarm_clock.daemon.control import ensure_daemon_running, log_path
from alarm_clock.ui.tables import render_alarm_table
from alarm_clock.utils.recurrence import format_repeat, initial_fire_utc, normalize_repeat
from alarm_clock.utils.time_parser import (
    TimeParseError,
    describe_next_fire,
    format_local_time,
    format_relative_delta,
    format_utc_time,
    parse_time_components,
)
from alarm_clock.utils.timezone_config import format_timezone_label

commands_app = typer.Typer(help="Manage alarms (set, list, delete, …)")
console = Console()


def _available_ids() -> str:
    """Return a comma-separated list of alarm IDs for error messages."""
    manager = default_manager()
    if not manager.alarms:
        return "none"
    return ", ".join(str(alarm.id) for alarm in manager.alarms)


@commands_app.command("set")
def set_alarm(
    ctx: typer.Context,
    time: Annotated[str, typer.Argument(help="Alarm time, e.g. 07:30, 7:30 AM, 7pm")],
    label: Annotated[str, typer.Option("--label", "-l", help="Human-readable label")] = "Alarm",
    repeat: Annotated[
        Optional[str],
        typer.Option(
            "--repeat",
            "-r",
            help="Recurrence: daily, weekdays, weekends, or mon,wed,fri",
        ),
    ] = None,
    tz: Annotated[
        Optional[str],
        typer.Option("--tz", help="Timezone for this alarm, e.g. US/Eastern"),
    ] = None,
    no_daemon: Annotated[
        bool,
        typer.Option(
            "--no-daemon",
            help="Do not auto-start the background daemon after creating the alarm",
        ),
    ] = False,
) -> None:
    """Create a new alarm."""
    effective_tz = get_cli_timezone(ctx, tz)
    try:
        repeat_pattern = normalize_repeat(repeat)
        fire_at_utc = initial_fire_utc(time, repeat=repeat_pattern, tz_name=effective_tz)
        hour, minute = parse_time_components(time)
    except TimeParseError as exc:
        console.print(f"[red]Error:[/red] {exc}")
        raise typer.Exit(code=1) from exc

    manager = default_manager()
    alarm = manager.add(
        label=label,
        fire_at_utc=fire_at_utc,
        repeat=repeat_pattern,
        schedule_hour=hour,
        schedule_minute=minute,
        timezone=effective_tz,
    )

    when = describe_next_fire(fire_at_utc, effective_tz)
    local_time = format_local_time(fire_at_utc, effective_tz, with_zone=True)
    countdown = format_relative_delta(fire_at_utc)
    repeat_label = format_repeat(repeat_pattern)
    tz_label = format_timezone_label(effective_tz)

    console.print(
        f"[green]✓[/green]  Alarm #{alarm.id} created — {label} @ {local_time} "
        f"({repeat_label}, {when}, in {countdown})"
    )
    console.print(f"[dim]Stored as {format_utc_time(fire_at_utc)} · timezone {tz_label}[/dim]")

    if no_daemon:
        console.print("[dim]Background daemon not started (--no-daemon).[/dim]")
        return

    result = ensure_daemon_running()
    if result.stale_pid_removed:
        console.print("[dim]Removed stale daemon PID file.[/dim]")
    if result.failed:
        console.print(
            "[yellow]Alarm saved, but daemon failed to start.[/yellow] "
            f"Check {log_path()} or run [bold]alarm background[/bold]."
        )
        return
    if result.started and result.pid is not None:
        console.print(f"[green]✓[/green]  Background daemon started (PID {result.pid})")
    elif result.already_running and result.pid is not None:
        console.print(f"[dim]Background daemon already running (PID {result.pid})[/dim]")


@commands_app.command("list")
def list_alarms(
    ctx: typer.Context,
    all_: Annotated[
        bool,
        typer.Option("--all", help="Include fired and disabled alarms"),
    ] = False,
    tz: Annotated[
        Optional[str],
        typer.Option("--tz", help="Display all times in this timezone"),
    ] = None,
    utc: Annotated[
        bool,
        typer.Option("--utc", help="Include a UTC column in the table"),
    ] = False,
) -> None:
    """List all alarms."""
    manager = default_manager()
    alarms = manager.list_all(include_inactive=all_)
    display_tz = get_cli_timezone(ctx, tz)
    render_alarm_table(alarms, tz_name=display_tz, show_utc=utc)


@commands_app.command("delete")
def delete_alarm(
    alarm_id: Annotated[
        Optional[int],
        typer.Argument(help="Alarm ID to delete"),
    ] = None,
    all_: Annotated[
        bool,
        typer.Option("--all", help="Delete all alarms (with confirmation)"),
    ] = False,
) -> None:
    """Delete one or more alarms."""
    manager = default_manager()

    if all_:
        if not manager.alarms:
            console.print("[dim]No alarms to delete.[/dim]")
            return
        if not typer.confirm(f"Delete all {len(manager.alarms)} alarm(s)?"):
            raise typer.Abort()
        count = manager.delete_all()
        console.print(f"[green]✓[/green]  Deleted {count} alarm(s)")
        return

    if alarm_id is None:
        console.print("[red]Error:[/red] Provide an alarm ID or use --all")
        raise typer.Exit(code=1)

    alarm = manager.get(alarm_id)
    if alarm is None:
        console.print(
            f"[red]Error:[/red] Unknown alarm ID {alarm_id}. Available IDs: {_available_ids()}"
        )
        raise typer.Exit(code=1)

    manager.delete(alarm_id)
    console.print(f"[green]✓[/green]  Alarm #{alarm_id} ({alarm.label}) deleted")


@commands_app.command("toggle", hidden=True)
def toggle_alarm(
    alarm_id: Annotated[int, typer.Argument(help="Alarm ID to pause or resume")],
) -> None:
    """Toggle an alarm between active and paused."""
    typer.echo(f"Toggle alarm #{alarm_id} — not yet implemented")


@commands_app.command("edit", hidden=True)
def edit_alarm(
    alarm_id: Annotated[int, typer.Argument(help="Alarm ID to edit")],
    label: Annotated[Optional[str], typer.Option("--label", "-l")] = None,
    time: Annotated[Optional[str], typer.Option("--time", "-t")] = None,
    repeat: Annotated[Optional[str], typer.Option("--repeat", "-r")] = None,
) -> None:
    """Edit an existing alarm."""
    typer.echo(f"Edit alarm #{alarm_id} — not yet implemented")


@commands_app.command("history", hidden=True)
def alarm_history(
    limit: Annotated[int, typer.Option("--limit", "-n", help="Number of entries")] = 10,
) -> None:
    """Show recently fired alarms."""
    typer.echo(f"Alarm history (limit={limit}) — not yet implemented")


@commands_app.command("snooze", hidden=True)
def snooze_alarm(
    alarm_id: Annotated[int, typer.Argument(help="Alarm ID to snooze")],
    minutes: Annotated[int, typer.Option("--minutes", "-m", help="Snooze duration")] = 5,
) -> None:
    """Snooze a currently active alarm."""
    typer.echo(f"Snooze alarm #{alarm_id} for {minutes}m — not yet implemented")
