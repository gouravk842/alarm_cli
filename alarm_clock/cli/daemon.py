"""Scheduler and daemon commands."""

from __future__ import annotations

from typing import Annotated, Optional

import typer
from rich.console import Console

from alarm_clock.cli.context import get_cli_timezone
from alarm_clock.core.manager import default_manager
from alarm_clock.core.models import active_alarms
from alarm_clock.core.scheduler import AlarmScheduler
from alarm_clock.daemon.control import (
    DaemonLaunchResult,
    ensure_daemon_running,
    get_daemon_state,
    log_path,
    stop_daemon_if_running,
)
from alarm_clock.ui.formatting import format_countdown
from alarm_clock.ui.live import LiveRunDisplay
from alarm_clock.utils.time_parser import describe_next_fire, format_local_time

daemon_app = typer.Typer(help="Run the alarm scheduler (foreground or background)")
console = Console()


def _print_stale_pid_notice(stale_pid_removed: bool) -> None:
    """Print a dim notice when a stale PID file was cleaned up."""
    if stale_pid_removed:
        console.print("[dim]Removed stale daemon PID file.[/dim]")


def _print_daemon_launch_result(result: DaemonLaunchResult) -> None:
    """Print daemon start feedback or exit on failure."""
    _print_stale_pid_notice(result.stale_pid_removed)
    if result.failed:
        console.print(
            "[red]Failed to start daemon.[/red] "
            f"Check {log_path()} for details."
        )
        raise typer.Exit(code=1)
    if result.already_running and result.pid is not None:
        console.print(f"[dim]Daemon already running (PID {result.pid})[/dim]")
        return
    if result.started and result.pid is not None:
        console.print(f"[green]✓[/green]  Daemon started (PID {result.pid})")


def _prepare_foreground_run(ctx: typer.Context, tz: str | None) -> tuple[str | None, AlarmScheduler]:
    """Validate alarms exist and build a foreground scheduler."""
    display_tz = get_cli_timezone(ctx, tz)
    manager = default_manager()
    for message in manager.reconcile_missed(tz_name=display_tz):
        console.print(f"[yellow]![/yellow] {message}")

    active = active_alarms(manager.alarms)
    if not active:
        console.print("[yellow]No active alarms.[/yellow] Use [bold]alarm set[/bold] first.")
        raise typer.Exit(code=1)

    return display_tz, AlarmScheduler(manager=manager)


@daemon_app.command("run")
def run_foreground(
    ctx: typer.Context,
    tz: Annotated[
        Optional[str],
        typer.Option("--tz", help="Timezone for displayed times"),
    ] = None,
) -> None:
    """Run the scheduler in the foreground with a live countdown."""
    _switch_to_foreground(ctx, tz)


@daemon_app.command("foreground")
def run_foreground_alias(
    ctx: typer.Context,
    tz: Annotated[
        Optional[str],
        typer.Option("--tz", help="Timezone for displayed times"),
    ] = None,
) -> None:
    """Switch to foreground mode (stops background daemon if running)."""
    _switch_to_foreground(ctx, tz)


def _switch_to_foreground(ctx: typer.Context, tz: str | None) -> None:
    """Stop background mode and run the live foreground scheduler."""
    stop_result = stop_daemon_if_running()
    _print_stale_pid_notice(stop_result.stale_pid_removed)
    if stop_result.still_running and stop_result.pid is not None:
        console.print(
            f"[yellow]Background daemon still shutting down (PID {stop_result.pid}).[/yellow] "
            "Try again in a moment."
        )
        raise typer.Exit(code=1)
    if stop_result.stopped and stop_result.pid is not None:
        console.print(f"[dim]Stopped background daemon (PID {stop_result.pid})[/dim]")

    display_tz, scheduler = _prepare_foreground_run(ctx, tz)
    console.print(
        "[dim]Foreground mode — press Ctrl+C to quit. Use[/dim] "
        "[bold]alarm background[/bold] [dim]to return to background.[/dim]"
    )
    LiveRunDisplay(scheduler, tz_name=display_tz).run()


@daemon_app.command("start")
def start_daemon() -> None:
    """Start the background alarm daemon."""
    result = ensure_daemon_running()
    if result.already_running and result.pid is not None:
        _print_stale_pid_notice(result.stale_pid_removed)
        console.print(
            f"[yellow]Daemon already running[/yellow] (PID {result.pid}). "
            "Use [bold]alarm stop[/bold] first."
        )
        raise typer.Exit(code=1)
    _print_daemon_launch_result(result)


@daemon_app.command("background")
def start_background() -> None:
    """Switch to background mode (daemon keeps alarms running after you exit)."""
    state = get_daemon_state()
    if state.running and state.pid is not None:
        console.print(f"[dim]Daemon already running in background (PID {state.pid})[/dim]")
        return

    result = ensure_daemon_running()
    _print_daemon_launch_result(result)


@daemon_app.command("stop")
def stop_daemon() -> None:
    """Stop the background alarm daemon."""
    state = get_daemon_state()
    _print_stale_pid_notice(state.stale_pid_removed)

    if not state.running or state.pid is None:
        console.print("[yellow]Daemon is not running.[/yellow] Use [bold]alarm background[/bold] to launch it.")
        raise typer.Exit(code=0)

    pid = state.pid
    result = stop_daemon_if_running()
    if result.still_running:
        console.print(
            f"[yellow]Sent stop signal to PID {pid}, but the daemon is still shutting down.[/yellow]"
        )
        return

    console.print(f"[green]✓[/green]  Daemon stopped (PID {pid})")


@daemon_app.command("status")
def daemon_status(
    ctx: typer.Context,
    tz: Annotated[
        Optional[str],
        typer.Option("--tz", help="Timezone for displayed times"),
    ] = None,
) -> None:
    """Show daemon state and next alarm summary."""
    display_tz = get_cli_timezone(ctx, tz)
    state = get_daemon_state()
    if state.stale_pid_removed:
        console.print("[dim]Removed stale daemon PID file.[/dim]")

    manager = default_manager()
    active = active_alarms(manager.alarms)
    scheduler = AlarmScheduler(manager=manager)
    next_alarm = scheduler.next_alarm()

    if state.running:
        console.print(f"Mode:        [green]background[/green] (PID {state.pid})")
    else:
        console.print("Mode:        [yellow]stopped[/yellow] (alarms won't fire until started)")

    console.print(f"Active alarms: {len(active)}")

    if next_alarm is None:
        console.print("Next alarm:  [dim]none[/dim]")
        if not state.running:
            console.print("[dim]Set an alarm with[/dim] [bold]alarm set[/bold] [dim]or run[/dim] [bold]alarm background[/bold]")
        return

    local_time = format_local_time(next_alarm.fire_at_utc, display_tz, with_zone=True)
    countdown = format_countdown(next_alarm.fire_at_utc)
    when = describe_next_fire(next_alarm.fire_at_utc, display_tz)
    console.print(
        f"Next alarm:  {next_alarm.label} @ {local_time} ({when}, in {countdown})"
    )

    if not state.running:
        console.print("[dim]Use[/dim] [bold]alarm background[/bold] [dim]or set a new alarm to auto-start the daemon.[/dim]")
    else:
        console.print("[dim]Use[/dim] [bold]alarm foreground[/bold] [dim]for a live countdown in this terminal.[/dim]")
