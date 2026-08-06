"""Tests for path-based validator settings."""

from pathlib import Path

import pytest

from shacl_validator.exceptions import ConfigurationError
from shacl_validator.settings import ValidatorSettings


def test_defaults_use_data_directories():
    settings = ValidatorSettings.default()

    assert settings.input_dir == settings.project_root / "data" / "input"
    assert settings.output_dir == settings.project_root / "data" / "output"
    assert settings.log_dir == settings.output_dir / "logs"


def test_rule_paths_are_derived_from_settings(settings):
    assert settings.shapes_path("sd0002") == (
        settings.input_dir / "SD0002.ttl"
    )
    assert settings.data_path("sd0002", "VALID") == (
        settings.output_dir / "SD0002" / "ttl" / "SD0002_valid.ttl"
    )
    assert settings.report_path("sd0002", "INVALID") == (
        settings.output_dir
        / "SD0002"
        / "reports"
        / "SD0002_invalid_shacl_report.ttl"
    )


def test_output_directories_are_created(settings):
    settings.ensure_output_directories("SD0002")

    assert settings.log_dir.is_dir()
    assert (settings.output_dir / "SD0002" / "reports").is_dir()


@pytest.mark.parametrize("dataset_type", ["", "unknown"])
def test_invalid_dataset_type_is_rejected(settings, dataset_type):
    with pytest.raises(ConfigurationError):
        settings.data_path("SD0002", dataset_type)


def test_all_configured_paths_are_path_instances(settings):
    assert all(
        isinstance(path, Path)
        for path in (
            settings.project_root,
            settings.input_dir,
            settings.output_dir,
            settings.log_dir,
            settings.log_path,
        )
    )
