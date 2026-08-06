"""Tests for standalone validator logging."""

from shacl_validator.core.logger import configure_logging, get_logger


def test_logging_is_idempotent_and_writes_file(tmp_path):
    log_file = tmp_path / "logs" / "validator.log"
    logger = configure_logging(log_file)
    handler_count = len(logger.handlers)

    assert configure_logging(log_file) is logger
    assert len(logger.handlers) == handler_count
    logger.info("validation test message")
    for handler in logger.handlers:
        handler.flush()
    assert "validation test message" in log_file.read_text(encoding="utf-8")


def test_get_logger_returns_named_child():
    assert get_logger("loader").name == "shacl_validator.loader"
