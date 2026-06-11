"""Display and inspect user configuration."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated, Optional

import typer
from rich.console import Console
from rich.table import Table

from alarm_clock.storage.config_store import (
    ConfigError,
    config_path,
    get_app_config,
    load_config,
)
from alarm_clock.utils.timezone_config import format_timezone_label

config_app = typer.Typer(help="View configuration defaults")
console = Console()


@config_app.command("show")
def show_config(
    path: Annotated[
        Optional[Path],
        typer.Option(
            "--path",
            help="Optional path to a config.toml file",
            dir_okay=False,
            file_okay=True,
            resolve_path=True,
        ),
    ] = None,
) -> None:
    """Show effective configuration values."""
    try:
        config = load_config(Path(path)) if path else get_app_config()
    except ConfigError as exc:
        console.print(f"[red]Error:[/red] {exc}")
        raise typer.Exit(code=1) from exc

    table = Table(title="Alarm Clock configuration", show_header=True, header_style="bold")
    table.add_column("Setting", style="cyan")
    table.add_column("Value")

    table.add_row("default_snooze_minutes", str(config.default_snooze_minutes))
    table.add_row("sound_enabled", str(config.sound_enabled))
    table.add_row("notifications_enabled", str(config.notifications_enabled))
    table.add_row("timezone", format_timezone_label(config.timezone))

    console.print(table)
    console.print(f"[dim]Config file:[/dim] {path or config_path()}")


@config_app.callback()
def config_root() -> None:
    """Inspect configuration loaded from config.toml."""
