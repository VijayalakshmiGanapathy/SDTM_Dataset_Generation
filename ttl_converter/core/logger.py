"""Logging utilities for standalone TTL conversion."""

from __future__ import annotations

import logging
from pathlib import Path

_LOGGER_NAME = "ttl_converter"


def configure_logging(log_file: Path | None = None) -> logging.Logger:
    """Configure converter console logging and an optional UTF-8 file log."""
    logger = logging.getLogger(_LOGGER_NAME)
    logger.setLevel(logging.INFO)
    logger.propagate = False
    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)-7s | %(name)s | %(message)s"
    )
    if not any(getattr(handler, "_ttl_console", False)
               for handler in logger.handlers):
        console = logging.StreamHandler()
        console.setFormatter(formatter)
        console._ttl_console = True  # type: ignore[attr-defined]
        logger.addHandler(console)

    resolved_file = log_file.resolve() if log_file is not None else None
    existing_files = {
        Path(handler.baseFilename).resolve()
        for handler in logger.handlers
        if isinstance(handler, logging.FileHandler)
    }
    if resolved_file is not None and resolved_file not in existing_files:
        log_file.parent.mkdir(parents=True, exist_ok=True)
        file_handler = logging.FileHandler(log_file, encoding="utf-8")
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    return logger


def get_logger(name: str | None = None) -> logging.Logger:
    """Return the configured converter logger or one of its children."""
    root = configure_logging()
    return root if not name else root.getChild(name)
