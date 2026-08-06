"""Focused tests for the standalone application entry point."""

from dataclasses import replace
from pathlib import Path
from unittest.mock import MagicMock, patch

from ttl_converter.core.converter import ConversionResult
from ttl_converter.exceptions import TTLConverterError
from ttl_converter.main import main, run
from ttl_converter.settings import ConverterSettings


def test_main_forwards_input_folder():
    with patch("ttl_converter.main.run", return_value=0) as execute:
        assert main(["some/folder"]) == 0
    execute.assert_called_once_with(Path("some/folder"))


def test_run_returns_success_status(tmp_path):
    settings = replace(ConverterSettings.default(), output_dir=tmp_path)
    result = ConversionResult(
        output_path=tmp_path / "result.ttl",
        converted_domains=("DM",),
        skipped_files=(),
        failed_files=(),
        row_count=1,
        triple_count=2,
        elapsed_seconds=0.1,
    )
    with patch("ttl_converter.main.TTLConverter") as converter_type:
        converter_type.return_value.convert.return_value = result
        assert run(tmp_path, settings) == 0


def test_run_returns_failure_status(tmp_path):
    settings = MagicMock(spec=ConverterSettings)
    settings.log_path = tmp_path / "failure.log"
    settings.validate.side_effect = TTLConverterError("bad configuration")

    assert run(tmp_path, settings) == 1
