"""Debug log output (English only, deliberately not localized).

`gameConfig.debugMode` is the single switch:

* with debugMode on, `debug.log()` writes Rich-formatted lines to the screen
  and `ui.clear()` stops wiping the scrollback;
* with debugMode off, logging is disabled at the handler level, so the calls
  cost almost nothing.

Messages stay in plain English on purpose: debug output is for whoever is
reading a bug report, not for players, so it does not belong in
`language_*.py`.
"""

from __future__ import annotations

import logging

from rich.logging import RichHandler

import gameConfig


def _build_logger() -> logging.Logger:
    log = logging.getLogger("buckshot")
    # 防止重复导入时叠 handler
    for handler in list(log.handlers):
        log.removeHandler(handler)
    log.propagate = False

    if not gameConfig.debugMode:
        log.addHandler(logging.NullHandler())
        log.setLevel(logging.CRITICAL + 1)
        return log

    handler = RichHandler(show_path=False, show_time=True, rich_tracebacks=False, markup=False)
    handler.setFormatter(logging.Formatter("%(message)s", datefmt="[%X]"))
    log.addHandler(handler)
    log.setLevel(logging.DEBUG)
    return log


logger = _build_logger()


def log(message: str, *args) -> None:
    """Write one debug line; a no-op unless debugMode is enabled."""
    if logger.isEnabledFor(logging.DEBUG):
        logger.debug(message, *args)
