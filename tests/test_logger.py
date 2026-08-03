"""
Unit tests for utils/logger.py.

Covers:
    - RUN_ID format
    - SUCCESS level registration
    - Singleton logger initialisation (no duplicate handlers)
    - All helper functions: info, success, warning, error, separator, blank
    - start_run / end_run output structure
    - Log format correctness
    - Log directory resolution (env override via config mock)
    - Rotating file handler and stream handler presence
"""

import logging
import re
from logging.handlers import RotatingFileHandler
from unittest.mock import MagicMock, patch

import pytest


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _capture_handler() -> tuple[logging.Handler, list[str]]:
    """Return a mock handler and the list it writes records into."""
    records: list[str] = []

    handler = MagicMock(spec=logging.Handler)
    handler.level = logging.DEBUG
    handler.filters = []

    def _handle(record: logging.LogRecord) -> None:
        from utils.logger import _FORMATTER
        records.append(_FORMATTER.format(record))

    handler.handle.side_effect = _handle
    return handler, records


# ---------------------------------------------------------------------------
# RUN_ID
# ---------------------------------------------------------------------------

class TestRunId:
    def test_format(self):
        """RUN_ID must match RUN-YYYYMMDD-HHMMSS-XXXX."""
        from utils.logger import RUN_ID
        assert re.fullmatch(r"RUN-\d{8}-\d{6}-[0-9A-F]{4}", RUN_ID)

    def test_stable_within_process(self):
        """RUN_ID must be the same object across imports."""
        from utils.logger import RUN_ID as a
        from utils.logger import RUN_ID as b
        assert a is b


# ---------------------------------------------------------------------------
# SUCCESS level
# ---------------------------------------------------------------------------

class TestSuccessLevel:
    def test_level_value(self):
        from utils.logger import SUCCESS_LEVEL
        assert SUCCESS_LEVEL == 25

    def test_level_name_registered(self):
        import utils.logger  # noqa: F401 — ensure import side-effects run
        assert logging.getLevelName(25) == "SUCCESS"


# ---------------------------------------------------------------------------
# Singleton logger
# ---------------------------------------------------------------------------

class TestSingletonLogger:
    def test_logger_name(self):
        from utils.logger import _logger
        assert _logger.name == "sdtm_framework"

    def test_exactly_two_handlers(self):
        """Must have exactly one file handler and one stream handler."""
        from utils.logger import _logger
        assert len(_logger.handlers) == 2

    def test_has_rotating_file_handler(self):
        from utils.logger import _logger
        assert any(isinstance(h, RotatingFileHandler) for h in _logger.handlers)

    def test_has_stream_handler(self):
        from utils.logger import _logger
        stream_only = [
            h for h in _logger.handlers
            if isinstance(h, logging.StreamHandler)
            and not isinstance(h, RotatingFileHandler)
        ]
        assert len(stream_only) == 1

    def test_propagate_disabled(self):
        from utils.logger import _logger
        assert _logger.propagate is False

    def test_no_duplicate_handlers_on_reimport(self):
        """Re-importing must not add extra handlers."""
        import importlib
        import utils.logger as lm
        importlib.reload(lm)
        assert len(lm._logger.handlers) == 2


# ---------------------------------------------------------------------------
# Log format
# ---------------------------------------------------------------------------

class TestLogFormat:
    def test_run_id_in_output(self):
        from utils.logger import RUN_ID, _FORMATTER
        record = logging.LogRecord(
            "test", logging.INFO, "", 0, "hello", (), None
        )
        output = _FORMATTER.format(record)
        assert RUN_ID in output

    def test_level_in_output(self):
        from utils.logger import _FORMATTER
        record = logging.LogRecord(
            "test", logging.WARNING, "", 0, "warn", (), None
        )
        output = _FORMATTER.format(record)
        assert "WARNING" in output

    def test_message_in_output(self):
        from utils.logger import _FORMATTER
        record = logging.LogRecord(
            "test", logging.INFO, "", 0, "my message", (), None
        )
        output = _FORMATTER.format(record)
        assert "my message" in output


# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

class TestHelperFunctions:
    @pytest.fixture(autouse=True)
    def attach_capture(self):
        """Attach a capture handler to the singleton logger for each test."""
        from utils.logger import _logger
        handler, self.records = _capture_handler()
        _logger.addHandler(handler)
        yield
        _logger.handlers = [
            h for h in _logger.handlers if h is not handler
        ]

    def test_info_logs_at_info_level(self):
        from utils.logger import info
        info("test info")
        assert any("INFO" in r and "test info" in r for r in self.records)

    def test_success_logs_at_success_level(self):
        from utils.logger import success
        success("test success")
        assert any("SUCCESS" in r and "test success" in r for r in self.records)

    def test_warning_logs_at_warning_level(self):
        from utils.logger import warning
        warning("test warning")
        assert any("WARNING" in r and "test warning" in r for r in self.records)

    def test_error_logs_at_error_level(self):
        from utils.logger import error
        error("test error")
        assert any("ERROR" in r and "test error" in r for r in self.records)

    def test_separator_logs_dashes(self):
        from utils.logger import separator
        separator()
        assert any("---" in r for r in self.records)

    def test_blank_logs_empty_message(self):
        from utils.logger import blank
        blank()
        assert any(r.endswith("| ") or r.endswith("|  ") or r.strip().endswith("|") for r in self.records)


# ---------------------------------------------------------------------------
# start_run / end_run
# ---------------------------------------------------------------------------

class TestRunBoundaries:
    @pytest.fixture(autouse=True)
    def attach_capture(self):
        from utils.logger import _logger
        handler, self.records = _capture_handler()
        _logger.addHandler(handler)
        yield
        _logger.handlers = [h for h in _logger.handlers if h is not handler]

    def test_start_run_contains_rule_id(self):
        from utils.logger import start_run
        start_run("SD0002")
        combined = " ".join(self.records)
        assert "SD0002" in combined

    def test_start_run_contains_started(self):
        from utils.logger import start_run
        start_run("SD0002")
        combined = " ".join(self.records)
        assert "STARTED" in combined

    def test_end_run_completed_when_passed(self):
        from utils.logger import end_run
        end_run("SD0002", passed=True)
        combined = " ".join(self.records)
        assert "COMPLETED" in combined

    def test_end_run_failed_when_not_passed(self):
        from utils.logger import end_run
        end_run("SD0002", passed=False)
        combined = " ".join(self.records)
        assert "FAILED" in combined

    def test_start_run_contains_run_id(self):
        from utils.logger import RUN_ID, start_run
        start_run("SD0002")
        combined = " ".join(self.records)
        assert RUN_ID in combined


# ---------------------------------------------------------------------------
# Log directory resolution
# ---------------------------------------------------------------------------

class TestLogDirectoryResolution:
    def test_falls_back_to_default_when_config_missing(self, tmp_path):
        """Must not raise when config.settings is unavailable."""
        with patch.dict("sys.modules", {"config.settings": None}):
            from utils import logger as lm
            # _resolve_log_dir should not raise
            result = lm._resolve_log_dir()
            assert result.exists()

    def test_uses_config_log_dir(self, tmp_path):
        """Must use LOG_DIR from config.settings when available."""
        mock_settings = MagicMock()
        mock_settings.LOG_DIR = str(tmp_path / "custom_logs")
        with patch.dict("sys.modules", {"config": MagicMock(), "config.settings": mock_settings}):
            from utils import logger as lm
            result = lm._resolve_log_dir()
            assert result == tmp_path / "custom_logs"
            assert result.exists()
