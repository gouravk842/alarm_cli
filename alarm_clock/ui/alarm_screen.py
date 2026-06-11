"""Full-screen alarm fire UI with snooze and dismiss controls."""

from __future__ import annotations

import threading
from collections.abc import Callable
from typing import Optional

from rich.align import Align
from rich.console import Console, Group
from rich.panel import Panel
from rich.text import Text

from alarm_clock.core.models import Alarm
from alarm_clock.notification.base import AlarmFireResult
from alarm_clock.notification.sound import play_alarm_sound_async, ring_terminal_bell
from alarm_clock.storage.config_store import get_app_config
from alarm_clock.utils.time_parser import format_local_time
from alarm_clock.utils.timezone_config import effective_timezone

console = Console()

ReadKeyFn = Callable[[], str]

try:
    import readchar as _readchar

    def _default_read_key() -> str:
        return _readchar.readkey()

    HAS_READCHAR = True
except ImportError:  # pragma: no cover - exercised via injected read key in tests
    HAS_READCHAR = False

    def _default_read_key() -> str:
        value = input("\nPress Enter to stop the ringing, or type s + Enter to snooze: ").strip().lower()
        if value in {"s", "snooze"}:
            return "s"
        return "\r"


def _default_ring() -> None:
    """Play configured sound plus a terminal bell."""
    settings = get_app_config()
    if settings.sound_enabled:
        play_alarm_sound_async()
    ring_terminal_bell()


def _ascii_banner() -> Text:
    """Build the large ALARM FIRED banner."""
    lines = [
        "╔══════════════════════════════════════════╗",
        "║                                          ║",
        "║            🔔  ALARM FIRED               ║",
        "║                                          ║",
        "╚══════════════════════════════════════════╝",
    ]
    return Text("\n".join(lines), style="bold red", justify="center")


def _controls_text(snooze_minutes: int, *, interactive: bool) -> Group | Text:
    """Render dismiss/snooze instructions below the alarm details."""
    if interactive:
        return Group(
            Align.center(Text("Press any key to stop the ringing", style="bold white")),
            Text(""),
            Align.center(
                Text.assemble(
                    ("[S]", "bold cyan"),
                    (f" Snooze {snooze_minutes} min   ", "white"),
                    ("[+/-]", "bold yellow"),
                    (" Adjust snooze", "white"),
                )
            ),
        )
    return Text("Press Enter to stop the ringing", style="dim")


def render_alarm_screen(alarm: Alarm, snooze_minutes: int, *, interactive: bool = True) -> Panel:
    """Build the Rich panel shown while an alarm is firing."""
    display_tz = effective_timezone(alarm_timezone=alarm.timezone)
    local_time = format_local_time(alarm.fire_at_utc, display_tz, with_zone=True)
    body = Group(
        Align.center(_ascii_banner()),
        Text(""),
        Align.center(Text(alarm.label, style="bold white")),
        Align.center(Text(local_time, style="bold yellow")),
        Text(""),
        Align.center(_controls_text(snooze_minutes, interactive=interactive)),
    )
    return Panel(
        body,
        border_style="bold red",
        padding=(1, 2),
        title="[bold red]Alarm Clock[/bold red]",
        subtitle="[dim]Press any key to stop the ringing[/dim]" if interactive else None,
    )


def show_alarm_screen(
    alarm: Alarm,
    *,
    read_key: Optional[ReadKeyFn] = None,
    ring_bell: Callable[[], None] | None = None,
    use_alternate_screen: bool = True,
) -> AlarmFireResult:
    """Block until the user dismisses or snoozes the alarm."""
    read_key = read_key or _default_read_key
    ring = ring_bell or _default_ring
    snooze_minutes = alarm.snooze_minutes
    interactive = HAS_READCHAR or read_key is not _default_read_key

    stop = threading.Event()

    def bell_loop() -> None:
        """Repeat sound every second until the user responds."""
        ring()
        while not stop.wait(1.0):
            ring()

    def redraw() -> None:
        if use_alternate_screen:
            console.clear()
        console.print(render_alarm_screen(alarm, snooze_minutes, interactive=interactive))

    with console.screen() if use_alternate_screen else _null_context():
        redraw()
        worker = threading.Thread(target=bell_loop, daemon=True)
        worker.start()
        try:
            while True:
                key = read_key()
                if key in {"s", "S"}:
                    return AlarmFireResult.snooze(snooze_minutes)
                if interactive and key in {"+", "="}:
                    snooze_minutes = min(snooze_minutes + 1, 60)
                    redraw()
                elif interactive and key == "-":
                    snooze_minutes = max(snooze_minutes - 1, 1)
                    redraw()
                else:
                    return AlarmFireResult.dismiss()
        finally:
            stop.set()
            worker.join(timeout=0.2)
            console.file.flush()


class _null_context:
    """No-op context manager used when alternate screen mode is disabled."""

    def __enter__(self):
        return self

    def __exit__(self, *_args: object) -> None:
        return None
