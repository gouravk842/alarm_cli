"""Shared CLI context helpers."""

from __future__ import annotations

from typing import Optional

import typer

from alarm_clock.storage.config_store import get_app_config
from alarm_clock.utils.timezone_config import effective_timezone


def get_cli_timezone(
    ctx: typer.Context,
    override: Optional[str] = None,
    *,
    alarm_timezone: Optional[str] = None,
) -> str | None:
    """Resolve the effective timezone for a command invocation."""
    global_tz = None
    if ctx.obj:
        global_tz = ctx.obj.get("timezone")
    config_tz = get_app_config().timezone
    return effective_timezone(
        override=override or global_tz,
        alarm_timezone=alarm_timezone,
        config_timezone=config_tz,
    )
