"""Run subprocess commands without surfacing output."""

from __future__ import annotations

import logging
import subprocess

logger = logging.getLogger(__name__)


def run_quiet_command(command: list[str], *, timeout: float = 5) -> bool:
    """Run a command and return whether it exited without subprocess errors."""
    try:
        subprocess.run(
            command,
            check=False,
            timeout=timeout,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        return True
    except (OSError, subprocess.SubprocessError) as exc:
        logger.debug("Command failed (%s): %s", command[0], exc)
        return False
