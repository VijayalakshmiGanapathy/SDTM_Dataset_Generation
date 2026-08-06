"""Focused architectural tests for settings, exceptions, logging, and timing."""

import logging

import pytest

from ttl_converter.core.logger import configure_logging
from ttl_converter.core.timer import ExecutionTimer
from ttl_converter.exceptions import (
    CSVLoaderError,
    ConfigurationError,
    GraphError,
    MetadataError,
    SerializationError,
    TTLConverterError,
)
from ttl_converter.settings import ConverterSettings


def test_default_settings_resolve_all_converter_paths():
    settings = ConverterSettings.default()

    assert settings.variables_dir == settings.metadata_dir / "variables"
    assert settings.study_path == (
        settings.project_root / "dataset_generation" / "config" / "study" / "study.yaml"
    )
    assert settings.terminology_path.name == "default.yaml"
    assert settings.output_dir == settings.project_root / "data" / "output"
    assert settings.csv_extension == ".csv"


def test_output_path_is_centralized(tmp_path):
    settings = ConverterSettings.default()
    folder = tmp_path / "SD0002" / "SD0002_Valid"

    assert settings.ttl_output_path(folder) == (
        settings.output_dir / settings.ttl_directory_name / "SD0002_valid.ttl"
    )


def test_invalid_output_folder_raises_configuration_error(tmp_path):
    with pytest.raises(ConfigurationError):
        ConverterSettings.default().ttl_output_path(tmp_path / "datasets")


@pytest.mark.parametrize(
    "error_type",
    [CSVLoaderError, MetadataError, GraphError, SerializationError],
)
def test_specific_exceptions_share_package_base(error_type):
    assert issubclass(error_type, TTLConverterError)


def test_timer_uses_injected_high_resolution_clock(caplog):
    clock = iter((10.0, 10.375)).__next__
    logger = logging.getLogger("ttl_converter.test.timer")

    with caplog.at_level(logging.INFO, logger=logger.name):
        with ExecutionTimer("DM", logger=logger, clock=clock) as timer:
            pass

    assert timer.elapsed == pytest.approx(0.375)
    assert any("0.38 sec" in record.message for record in caplog.records)


def test_logging_is_idempotent_and_writes_file(tmp_path):
    log_file = tmp_path / "converter.log"
    logger = configure_logging(log_file)
    handler_count = len(logger.handlers)

    assert configure_logging(log_file) is logger
    assert len(logger.handlers) == handler_count
    logger.info("processed rows=%d", 3)
    for handler in logger.handlers:
        handler.flush()
    assert "processed rows=3" in log_file.read_text(encoding="utf-8")
