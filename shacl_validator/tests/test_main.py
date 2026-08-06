"""Tests for the standalone validator command line."""

from unittest.mock import MagicMock, patch

from shacl_validator.core.validator import ValidationResult
from shacl_validator.exceptions import ValidationError
from shacl_validator.main import main, run


def test_main_forwards_rule_and_dataset_type():
    with patch("shacl_validator.main.run", return_value=0) as execute:
        assert main(["SD0002", "VALID"]) == 0
    execute.assert_called_once_with("SD0002", "VALID")


def test_run_returns_zero_for_conforming_graph(settings):
    result = ValidationResult(
        conforms=True,
        report_text="conforms",
        report_path=settings.report_path("SD0002", "VALID"),
    )
    with patch("shacl_validator.main.ShaclValidator") as validator_type:
        validator_type.return_value.validate_rule.return_value = result
        assert run("SD0002", "VALID", settings) == 0


def test_run_returns_two_for_nonconforming_graph(settings):
    result = ValidationResult(
        conforms=False,
        report_text="does not conform",
        report_path=settings.report_path("SD0002", "INVALID"),
    )
    with patch("shacl_validator.main.ShaclValidator") as validator_type:
        validator_type.return_value.validate_rule.return_value = result
        assert run("SD0002", "INVALID", settings) == 2


def test_run_returns_one_for_framework_failure(tmp_path):
    settings = MagicMock()
    settings.log_path = tmp_path / "validator.log"
    settings.ensure_output_directories.side_effect = ValidationError("failed")

    assert run("SD0002", "VALID", settings) == 1
