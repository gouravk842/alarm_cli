"""Rich table renderers for alarm output."""

from __future__ import annotations

from datetime import UTC, datetime

from rich.console import Console
from rich.table import Table

from alarm_clock.core.models import Alarm
from alarm_clock.ui.formatting import format_status_badge
from alarm_clock.utils.recurrence import format_repeat
from alarm_clock.utils.time_parser import format_local_time, format_relative_delta
from alarm_clock.utils.timezone_config import effective_timezone, format_timezone_label

console = Console()


def _table_caption(alarms: list[Alarm], display_tz: str | None) -> str:
    """Describe which timezone(s) appear in the alarm table."""
    if display_tz:
        return f"Times shown in {format_timezone_label(display_tz)}"

    zones = {alarm.timezone for alarm in alarms if alarm.timezone}
    if len(zones) == 1:
        return f"Times shown in {format_timezone_label(next(iter(zones)))}"
    if len(zones) > 1:
        return "Times shown in each alarm's configured timezone"
    return f"Times shown in {format_timezone_label(None)}"


def render_alarm_table(
    alarms: list[Alarm],
    *,
    tz_name: str | None = None,
    show_utc: bool = False,
) -> None:
    """Print a Rich table of alarms to the terminal."""
    if not alarms:
        console.print("[dim]No alarms scheduled.[/dim]")
        return

    caption = _table_caption(alarms, tz_name)
    table = Table(
        title="[bold cyan]Alarms[/bold cyan]",
        caption=f"[dim]{caption}[/dim]",
        caption_justify="left",
        show_header=True,
        header_style="bold white on dark_blue",
        border_style="cyan",
        row_styles=["", "dim"],
        title_justify="left",
        expand=False,
    )
    table.add_column("ID", justify="right", style="bold bright_white", no_wrap=True)
    table.add_column("Label", style="white")
    table.add_column("Time", justify="center", style="bright_yellow")
    table.add_column("Repeat", style="magenta")
    table.add_column("Status", justify="center")
    table.add_column("Next in", justify="right", style="green")
    if show_utc:
        table.add_column("UTC", justify="center", style="dim")

    now = datetime.now(UTC)
    for alarm in sorted(alarms, key=lambda item: item.id):
        next_in = "-"
        if alarm.status in {"active", "snoozed"}:
            next_in = format_relative_delta(alarm.fire_at_utc, now_utc=now)

        row_tz = effective_timezone(override=tz_name, alarm_timezone=alarm.timezone)
        row = [
            str(alarm.id),
            alarm.label,
            format_local_time(alarm.fire_at_utc, row_tz, with_zone=True),
            format_repeat(alarm.repeat),
            format_status_badge(alarm.status),
            next_in,
        ]
        if show_utc:
            row.append(alarm.fire_at_utc.astimezone(UTC).strftime("%H:%M"))
        table.add_row(*row)

    console.print(table)
