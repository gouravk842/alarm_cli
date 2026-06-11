"""Typer application root."""

from __future__ import annotations

from typing import Annotated, Optional

import typer

from alarm_clock import __version__
from alarm_clock.cli.commands import commands_app
from alarm_clock.cli.config_commands import config_app
from alarm_clock.cli.daemon import daemon_app

app = typer.Typer(
    name="alarm",
    help="⏰  Alarm Clock CLI — set, manage, and run terminal alarms.",
    no_args_is_help=True,
    rich_markup_mode="rich",
)

app.add_typer(commands_app, name="")
app.add_typer(daemon_app, name="")
app.add_typer(config_app, name="config")


def _version_callback(value: bool) -> None:
    """Typer callback that prints the package version."""
    if value:
        typer.echo(f"alarm-clock-cli {__version__}")
        raise typer.Exit()


@app.callback()
def main(
    ctx: typer.Context,
    version: bool = typer.Option(
        False,
        "--version",
        "-V",
        help="Show version and exit.",
        callback=_version_callback,
        is_eager=True,
    ),
    tz: Annotated[
        Optional[str],
        typer.Option(
            "--tz",
            help="Default timezone for interpreting and displaying times (e.g. US/Eastern).",
        ),
    ] = None,
) -> None:
    """Alarm Clock CLI."""
    ctx.ensure_object(dict)
    ctx.obj["timezone"] = tz
