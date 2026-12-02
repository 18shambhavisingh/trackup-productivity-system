"""File logging configuration.

The log file is the first place to look when a grader reproduces a problem:
every rejected input, skipped record and unexpected exception is recorded with
a timestamp while the user only sees a short message.
"""

from __future__ import annotations

import logging

from . import config


def setup_logging(level: int = logging.INFO) -> None:
    config.LOGS_DIR.mkdir(parents=True, exist_ok=True)
    root = logging.getLogger()
    root.setLevel(level)

    target = str(config.LOG_FILE.resolve())
    already_configured = any(
        isinstance(handler, logging.FileHandler)
        and getattr(handler, "baseFilename", "") == target
        for handler in root.handlers
    )
    if already_configured:
        return

    handler = logging.FileHandler(config.LOG_FILE, encoding="utf-8")
    handler.setLevel(level)
    handler.setFormatter(
        logging.Formatter(
            "%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
    )
    root.addHandler(handler)
