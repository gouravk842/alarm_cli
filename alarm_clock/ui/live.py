"""Live terminal display for foreground scheduler mode."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from rich.console import Console, Group
from rich.live import Live
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from alarm_clock.core.models import Alarm, active_alarms
from alarm_clock.core.scheduler import AlarmScheduler
from alarm_clock.ui.formatting import format_countdown, format_status_badge
from alarm_clock.utils.recurrence import format_repeat
from alarm_clock.utils.time_parser import format_local_time
from alarm_clock.utils.timezone_config import effective_timezone, format_timezone_label

console = Console()


@dataclass
class LiveRunDisplay:
    """Render a Rich live panel while the foreground scheduler runs."""

    scheduler: AlarmScheduler
    tz_name: str | None = None

    def run(self) -> None:
        """Run until interrupted, restarting the live panel after each alarm."""
        self.scheduler._running = True
        try:
            while self.scheduler._running:
                self._run_live_session()
        except KeyboardInterrupt:
            self.scheduler.stop()
            console.print("\n[dim]Alarm scheduler stopped.[/dim]")

    def _run_live_session(self) -> None:
        """Run one live panel; exit when an alarm fires so Rich state can reset."""
        with Live(
            self.render(),
            console=console,
            refresh_per_second=4,
            transient=False,
        ) as live:
            while self.scheduler._running:
                fired = self.scheduler.tick()
                if fired:
                    return
                live.update(self.render())
                self.scheduler.sleep_fn(self.scheduler.poll_interval)

    def render(self) -> Panel:
        """Build the current live countdown panel."""
        self.scheduler.manager.reload()
        active = self._active_alarms()
        next_alarm = self._next_alarm(active)
        now = self.scheduler.now_fn()

        header = Text.assemble(
            ("⏰  ", "cyan"),
            ("Alarm Clock running", "bold cyan"),
            (f"  ·  {len(active)} alarm(s) active", "white"),
            (f"  ·  {format_timezone_label(self.tz_name)}", "dim"),
        )

        if next_alarm is None:
            body = Group(
                header,
                Text("No upcoming alarms in the queue.", style="yellow"),
                Text("Press Ctrl+C to quit.", style="dim"),
            )
            return Panel(body, border_style="cyan", padding=(1, 2))

        countdown = format_countdown(next_alarm.fire_at_utc, now_utc=now)
        summary = Text.assemble(
            ("Next: ", "bold white"),
            (next_alarm.label, "bold green"),
            (" in ", "white"),
            (countdown, "bold yellow"),
            ("  ·  Press Ctrl+C to quit", "dim"),
        )

        body = Group(header, summary, Text(""), self._upcoming_table(active, now))
        return Panel(body, border_style="cyan", padding=(1, 2))

    def _active_alarms(self) -> list[Alarm]:
        return active_alarms(self.scheduler.manager.alarms)

    def _next_alarm(self, active: list[Alarm]) -> Alarm | None:
        if not active:
            return None
        return min(active, key=lambda item: item.fire_at_utc)

    def _upcoming_table(self, active: list[Alarm], now: datetime) -> Table:
        """Render up to five upcoming alarms beneath the main countdown."""
        table = Table(show_header=True, header_style="bold", box=None, padding=(0, 1))
        table.add_column("ID", justify="right", style="bold")
        table.add_column("Label")
        table.add_column("Time", justify="center")
        table.add_column("Repeat")
        table.add_column("Status")
        table.add_column("Next in", justify="right", style="yellow")

        for alarm in sorted(active, key=lambda item: item.fire_at_utc)[:5]:
            row_tz = effective_timezone(override=self.tz_name, alarm_timezone=alarm.timezone)
            table.add_row(
                str(alarm.id),
                alarm.label,
                format_local_time(alarm.fire_at_utc, row_tz, with_zone=True),
                format_repeat(alarm.repeat),
                format_status_badge(alarm.status),
                format_countdown(alarm.fire_at_utc, now_utc=now),
            )

        return table
