"""
Centralized logging utility for the SDTM Test Dataset Generation Framework.

Purpose:
    Provides a single module-level logger and simple helper functions so that
    every module can log by importing functions directly — no get_logger()
    boilerplate required.

Usage:
    from utils.logger import info, success, warning, error, separator, blank

Workflow:
    1. On import, RUN_ID is generated and the singleton logger is initialised.
    2. Handlers (console + rotating file) are attached once.
    3. All modules call the helper functions directly.

Expected Input:  Plain string messages.
Expected Output: Formatted log lines to console and rotating log file.

Format:
    RUN-YYYYMMDD-HHMMSS-XXXX | LEVEL   | Message
"""

import logging
import random
import string
from datetime import datetime
from logging.handlers import RotatingFileHandler
from pathlib import Path

# ---------------------------------------------------------------------------
# Custom SUCCESS level
# ---------------------------------------------------------------------------

SUCCESS_LEVEL: int = 25  # Between INFO (20) and WARNING (30)
logging.addLevelName(SUCCESS_LEVEL, "SUCCESS")

# ---------------------------------------------------------------------------
# RUN_ID — one per process, generated at import time
# ---------------------------------------------------------------------------

_RAND_CHARS = string.digits + "ABCDEF"

RUN_ID: str = "RUN-{dt}-{rand}".format(
    dt=datetime.now().strftime("%Y%m%d-%H%M%S"),
    rand="".join(random.choices(_RAND_CHARS, k=4)),
)

# ---------------------------------------------------------------------------
# Log format
# ---------------------------------------------------------------------------

_LOG_FORMAT = f"{RUN_ID} | %(levelname)-7s | %(message)s"
_FORMATTER = logging.Formatter(_LOG_FORMAT)

# ---------------------------------------------------------------------------
# Internal singleton initialisation
# ---------------------------------------------------------------------------

_MAX_BYTES = 10 * 1024 * 1024  # 10 MB
_BACKUP_COUNT = 5
_SEPARATOR_LINE = "-" * 80


def _resolve_log_dir() -> Path:
    """Resolve log directory from config.settings, with a safe fallback.

    Returns:
        Path to the log directory (created if it does not exist).
    """
    try:
        from config.settings import LOG_DIR
        log_dir = Path(LOG_DIR)
    except (ImportError, AttributeError):
        log_dir = Path(__file__).resolve().parents[1] / "output" / "logs"

    log_dir.mkdir(parents=True, exist_ok=True)
    return log_dir


def _build_file_handler(log_dir: Path) -> RotatingFileHandler:
    """Create a rotating file handler.

    Args:
        log_dir: Directory where the log file will be written.

    Returns:
        Configured RotatingFileHandler.
    """
    handler = RotatingFileHandler(
        log_dir / "run.log",
        maxBytes=_MAX_BYTES,
        backupCount=_BACKUP_COUNT,
        encoding="utf-8",
    )
    handler.setFormatter(_FORMATTER)
    return handler


def _build_stream_handler() -> logging.StreamHandler:
    """Create a console stream handler.

    Returns:
        Configured StreamHandler.
    """
    handler = logging.StreamHandler()
    handler.setFormatter(_FORMATTER)
    return handler


def _init_logger() -> logging.Logger:
    """Initialise and return the singleton logger.

    Returns:
        Fully configured logging.Logger instance.
    """
    logger = logging.getLogger("sdtm_framework")
    logger.setLevel(logging.DEBUG)
    logger.propagate = False

    if not logger.handlers:
        logger.addHandler(_build_file_handler(_resolve_log_dir()))
        logger.addHandler(_build_stream_handler())

    return logger


_logger: logging.Logger = _init_logger()

# ---------------------------------------------------------------------------
# Public helper functions
# ---------------------------------------------------------------------------

def info(message: str) -> None:
    """Log an INFO message.

    Args:
        message: The message to log.
    """
    _logger.info(message)


def success(message: str) -> None:
    """Log a SUCCESS message.

    Args:
        message: The message to log.
    """
    _logger.log(SUCCESS_LEVEL, message)


def warning(message: str) -> None:
    """Log a WARNING message.

    Args:
        message: The message to log.
    """
    _logger.warning(message)


def error(message: str) -> None:
    """Log an ERROR message.

    Args:
        message: The message to log.
    """
    _logger.error(message)


def separator() -> None:
    """Log a visual separator line to mark section boundaries."""
    _logger.info(_SEPARATOR_LINE)


def blank() -> None:
    """Log a blank line for readability."""
    _logger.info("")


def start_run(rule_id: str) -> None:
    """Log the run start header block.

    Args:
        rule_id: The FDA Validator rule ID being processed (e.g. SD0002).
    """
    separator()
    info(f"Execution ID : {RUN_ID}")
    info(f"Rule         : {rule_id}")
    info("Status       : STARTED")
    separator()


def end_run(rule_id: str, passed: bool) -> None:
    """Log the run end footer block.

    Args:
        rule_id: The FDA Validator rule ID that was processed.
        passed:  True if the run completed successfully, False otherwise.
    """
    separator()
    info(f"Execution ID : {RUN_ID}")
    info(f"Rule         : {rule_id}")
    status = "COMPLETED" if passed else "FAILED"
    info(f"Status       : {status}")
    separator()
    blank()
