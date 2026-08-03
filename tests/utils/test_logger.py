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
# Helper
# ---------------------------------------------------------------------------

def _capture_handler() -> tuple[logging.Handler, list[str]]:
    """Return a mock handler and the list it writes formatted records into."""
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
        from utils.logger import RUN_ID
        assert re.fullmatch(r"RUN-\d{8}-\d{6}-[0-9A-F]{4}", RUN_ID)

    def test_stable_within_process(self):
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
        import importlib
        import utils.logger as lm
        importlib.reload(lm)
        assert len(lm._logger.handlers) == 2


# ---------------------------------------------------------------------------
# Log format
# ---------------------------------------------------------------------------

class TestLogFormat:
    """Validate the format: <timestamp> | <level> | <run_id> | <module> | <message>"""

    def _format(self, level: int, message: str, name: str = "test.module") -> str:
        from utils.logger import _FORMATTER
        record = logging.LogRecord(name, level, "", 0, message, (), None)
        return _FORMATTER.format(record)

    def test_timestamp_present(self):
        output = self._format(logging.INFO, "hello")
        # Matches: 2026-07-29 16:05:21.145
        assert re.search(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}\.\d{3}", output)

    def test_run_id_present(self):
        from utils.logger import RUN_ID
        assert RUN_ID in self._format(logging.INFO, "hello")

    def test_level_present(self):
        assert "WARNING" in self._format(logging.WARNING, "warn")

    def test_module_name_present(self):
        assert "test.module" in self._format(logging.INFO, "hello", name="test.module")

    def test_message_present(self):
        assert "my message" in self._format(logging.INFO, "my message")

    def test_field_order(self):
        """Fields must appear in order: timestamp | level | run_id | module | message."""
        from utils.logger import RUN_ID
        output = self._format(logging.INFO, "msg", name="some.module")
        ts_pos = re.search(r"\d{4}-\d{2}-\d{2}", output).start()
        level_pos = output.index("INFO")
        run_id_pos = output.index(RUN_ID)
        module_pos = output.index("some.module")
        msg_pos = output.index("msg")
        assert ts_pos < level_pos < run_id_pos < module_pos < msg_pos

    def test_pipe_delimiters(self):
        output = self._format(logging.INFO, "hello")
        assert output.count("|") >= 4

    def test_success_level_in_output(self):
        from utils.logger import SUCCESS_LEVEL
        assert "SUCCESS" in self._format(SUCCESS_LEVEL, "ok")


# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

class TestHelperFunctions:
    @pytest.fixture(autouse=True)
    def attach_capture(self):
        from utils.logger import _logger
        handler, self.records = _capture_handler()
        _logger.addHandler(handler)
        yield
        _logger.handlers = [h for h in _logger.handlers if h is not handler]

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
        # New format ends with "| <module> | " — message is empty string
        assert any(r.endswith("| ") or r.endswith("|") for r in self.records)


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
        assert "SD0002" in " ".join(self.records)

    def test_start_run_contains_started(self):
        from utils.logger import start_run
        start_run("SD0002")
        assert "STARTED" in " ".join(self.records)

    def test_end_run_completed_when_passed(self):
        from utils.logger import end_run
        end_run("SD0002", passed=True)
        assert "COMPLETED" in " ".join(self.records)

    def test_end_run_failed_when_not_passed(self):
        from utils.logger import end_run
        end_run("SD0002", passed=False)
        assert "FAILED" in " ".join(self.records)

    def test_start_run_contains_run_id(self):
        from utils.logger import RUN_ID, start_run
        start_run("SD0002")
        assert RUN_ID in " ".join(self.records)


# ---------------------------------------------------------------------------
# Log directory resolution
# ---------------------------------------------------------------------------

class TestLogDirectoryResolution:
    def test_falls_back_to_default_when_config_missing(self, tmp_path):
        with patch.dict("sys.modules", {"config.settings": None}):
            from utils import logger as lm
            result = lm._resolve_log_dir()
            assert result.exists()

    def test_uses_config_log_dir(self, tmp_path):
        mock_settings = MagicMock()
        mock_settings.LOG_DIR = str(tmp_path / "custom_logs")
        with patch.dict("sys.modules", {"config": MagicMock(), "config.settings": mock_settings}):
            from utils import logger as lm
            result = lm._resolve_log_dir()
            assert result == tmp_path / "custom_logs"
            assert result.exists()
