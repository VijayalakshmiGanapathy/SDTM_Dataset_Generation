"""
Unit tests for dataset_generation/dataset_generator.py.

Covers:
    Happy path:
        - Returns a Path pointing to a .csv file.
        - CSV file is created in the specified output directory.
        - CSV header matches DomainModel.variable_names in order.
        - CSV row count equals record_count from study_config.
        - RecordBuilder.build() is called once per subject.
        - Subject numbers passed to build() are 1-based and sequential.
        - Custom delimiter, encoding, and null_representation are respected.
        - Default record_count (10) is used when key is absent.
        - File is named <DOMAIN>.csv.

    Negative / exception cases:
        - record_count = 0 raises DatasetGenerationError.
        - record_count = -1 raises DatasetGenerationError.
        - record_count as a string raises DatasetGenerationError.
        - DatasetGenerationError from RecordBuilder propagates unchanged.
        - Unexpected exception from RecordBuilder is wrapped.
        - OSError on file write is wrapped in DatasetGenerationError.

    Logging:
        - INFO log emitted at start of generate().
        - INFO log emitted after successful completion.
        - No completion INFO log when generation fails.
"""

import csv
import logging
from pathlib import Path
from unittest.mock import MagicMock, call, patch

import pytest

from dataset_generation.core.dataset_generator import DatasetGenerator
from dataset_generation.core.record_builder import RecordBuilder
from dataset_generation.models.domain_model import DomainModel
from dataset_generation.utils.exceptions import DatasetGenerationError
from dataset_generation.tests.conftest import make_variable


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_model(domain: str = "DM", var_names: list[str] | None = None) -> DomainModel:
    names = var_names or ["STUDYID", "DOMAIN", "USUBJID"]
    return DomainModel(domain=domain, variables=tuple(make_variable(n, domain=domain) for n in names))


def _make_record(var_names: list[str]) -> dict:
    return {n: f"val_{n}" for n in var_names}


def _make_builder(model: DomainModel, record_count: int) -> MagicMock:
    """Return a mock RecordBuilder that returns a fresh record dict each call."""
    builder = MagicMock(spec=RecordBuilder)
    builder.build.side_effect = [
        _make_record(model.variable_names) for _ in range(record_count)
    ]
    return builder


def _study_config(record_count: int = 3, **overrides) -> dict:
    gen = {"record_count": record_count, "csv_delimiter": ",", "encoding": "utf-8", "null_representation": ""}
    gen.update(overrides)
    return {"generation": gen}


# ---------------------------------------------------------------------------
# Happy path
# ---------------------------------------------------------------------------

class TestGenerateHappyPath:
    def test_returns_path(self, tmp_path):
        model = _make_model()
        builder = _make_builder(model, 3)
        result = DatasetGenerator(builder).generate(model, _study_config(3), tmp_path)
        assert isinstance(result, Path)

    def test_file_has_csv_extension(self, tmp_path):
        model = _make_model()
        builder = _make_builder(model, 3)
        result = DatasetGenerator(builder).generate(model, _study_config(3), tmp_path)
        assert result.suffix == ".csv"

    def test_file_named_after_domain(self, tmp_path):
        model = _make_model(domain="AE")
        builder = _make_builder(model, 2)
        result = DatasetGenerator(builder).generate(model, _study_config(2), tmp_path)
        assert result.name == "AE.csv"

    def test_file_created_in_output_dir(self, tmp_path):
        model = _make_model()
        builder = _make_builder(model, 2)
        result = DatasetGenerator(builder).generate(model, _study_config(2), tmp_path)
        assert result.parent == tmp_path

    def test_csv_header_matches_variable_names(self, tmp_path):
        model = _make_model(var_names=["STUDYID", "DOMAIN", "USUBJID"])
        builder = _make_builder(model, 1)
        path = DatasetGenerator(builder).generate(model, _study_config(1), tmp_path)
        with path.open(encoding="utf-8") as fh:
            reader = csv.DictReader(fh)
            assert reader.fieldnames == ["STUDYID", "DOMAIN", "USUBJID"]

    def test_csv_row_count_equals_record_count(self, tmp_path):
        model = _make_model()
        record_count = 5
        builder = _make_builder(model, record_count)
        path = DatasetGenerator(builder).generate(model, _study_config(record_count), tmp_path)
        with path.open(encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        assert len(rows) == record_count

    def test_builder_called_once_per_subject(self, tmp_path):
        model = _make_model()
        record_count = 4
        builder = _make_builder(model, record_count)
        DatasetGenerator(builder).generate(model, _study_config(record_count), tmp_path)
        assert builder.build.call_count == record_count

    def test_subject_numbers_are_1_based_sequential(self, tmp_path):
        model = _make_model()
        record_count = 3
        builder = _make_builder(model, record_count)
        DatasetGenerator(builder).generate(model, _study_config(record_count), tmp_path)
        subject_nums = [c.args[2] for c in builder.build.call_args_list]
        assert subject_nums == [1, 2, 3]

    def test_domain_model_forwarded_to_builder(self, tmp_path):
        model = _make_model(domain="VS")
        builder = _make_builder(model, 1)
        DatasetGenerator(builder).generate(model, _study_config(1), tmp_path)
        forwarded_model = builder.build.call_args.args[0]
        assert forwarded_model is model

    def test_study_config_forwarded_to_builder(self, tmp_path):
        model = _make_model()
        cfg = _study_config(1)
        builder = _make_builder(model, 1)
        DatasetGenerator(builder).generate(model, cfg, tmp_path)
        forwarded_cfg = builder.build.call_args.args[1]
        assert forwarded_cfg is cfg

    def test_custom_delimiter_written_to_file(self, tmp_path):
        model = _make_model(var_names=["STUDYID", "DOMAIN"])
        builder = _make_builder(model, 1)
        cfg = _study_config(1, csv_delimiter=";")
        path = DatasetGenerator(builder).generate(model, cfg, tmp_path)
        raw = path.read_text(encoding="utf-8")
        assert "STUDYID;DOMAIN" in raw

    def test_default_record_count_used_when_key_absent(self, tmp_path):
        model = _make_model()
        # Provide 10 records for the mock (default)
        builder = MagicMock(spec=RecordBuilder)
        builder.build.side_effect = [_make_record(model.variable_names) for _ in range(10)]
        cfg = {}  # no 'generation' key at all
        path = DatasetGenerator(builder).generate(model, cfg, tmp_path)
        with path.open(encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        assert len(rows) == 10

    def test_output_dir_created_if_not_exists(self, tmp_path):
        new_dir = tmp_path / "subdir" / "nested"
        model = _make_model()
        builder = _make_builder(model, 1)
        DatasetGenerator(builder).generate(model, _study_config(1), new_dir)
        assert new_dir.is_dir()

    def test_default_builder_created_when_none_supplied(self):
        gen = DatasetGenerator()
        assert isinstance(gen._builder, RecordBuilder)


# ---------------------------------------------------------------------------
# Negative / exception cases
# ---------------------------------------------------------------------------

class TestGenerateErrors:
    def test_record_count_zero_raises(self, tmp_path):
        model = _make_model()
        with pytest.raises(DatasetGenerationError, match="record_count"):
            DatasetGenerator().generate(model, _study_config(0), tmp_path)

    def test_record_count_negative_raises(self, tmp_path):
        model = _make_model()
        with pytest.raises(DatasetGenerationError, match="record_count"):
            DatasetGenerator().generate(model, _study_config(-1), tmp_path)

    def test_record_count_string_raises(self, tmp_path):
        model = _make_model()
        cfg = {"generation": {"record_count": "five"}}
        with pytest.raises(DatasetGenerationError, match="record_count"):
            DatasetGenerator().generate(model, cfg, tmp_path)

    def test_dataset_generation_error_from_builder_propagates(self, tmp_path):
        model = _make_model()
        builder = MagicMock(spec=RecordBuilder)
        builder.build.side_effect = DatasetGenerationError("no generator matched")
        with pytest.raises(DatasetGenerationError, match="no generator matched"):
            DatasetGenerator(builder).generate(model, _study_config(3), tmp_path)

    def test_unexpected_exception_from_builder_is_wrapped(self, tmp_path):
        model = _make_model()
        builder = MagicMock(spec=RecordBuilder)
        builder.build.side_effect = RuntimeError("boom")
        with pytest.raises(DatasetGenerationError, match="Unexpected error"):
            DatasetGenerator(builder).generate(model, _study_config(3), tmp_path)

    def test_wrapped_exception_preserves_cause(self, tmp_path):
        model = _make_model()
        builder = MagicMock(spec=RecordBuilder)
        original = RuntimeError("root cause")
        builder.build.side_effect = original
        with pytest.raises(DatasetGenerationError) as exc_info:
            DatasetGenerator(builder).generate(model, _study_config(3), tmp_path)
        assert exc_info.value.__cause__ is original

    def test_os_error_on_write_raises_dataset_generation_error(self, tmp_path):
        model = _make_model()
        builder = _make_builder(model, 1)
        with patch("dataset_generation.core.dataset_generator.Path.open", side_effect=OSError("disk full")):
            with pytest.raises(DatasetGenerationError, match="Failed to write CSV"):
                DatasetGenerator(builder).generate(model, _study_config(1), tmp_path)


# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------

class TestGenerateLogging:
    def test_info_log_emitted_at_start(self, tmp_path, caplog):
        model = _make_model()
        builder = _make_builder(model, 1)
        with caplog.at_level(logging.INFO, logger="dataset_generation.core.dataset_generator"):
            DatasetGenerator(builder).generate(model, _study_config(1), tmp_path)
        assert any("starting" in r.message for r in caplog.records)

    def test_info_log_emitted_on_completion(self, tmp_path, caplog):
        model = _make_model()
        builder = _make_builder(model, 1)
        with caplog.at_level(logging.INFO, logger="dataset_generation.core.dataset_generator"):
            DatasetGenerator(builder).generate(model, _study_config(1), tmp_path)
        assert any("completed" in r.message for r in caplog.records)

    def test_completion_log_contains_domain_and_record_count(self, tmp_path, caplog):
        model = _make_model(domain="LB")
        builder = _make_builder(model, 2)
        with caplog.at_level(logging.INFO, logger="dataset_generation.core.dataset_generator"):
            DatasetGenerator(builder).generate(model, _study_config(2), tmp_path)
        completion = next(r for r in caplog.records if "completed" in r.message)
        assert "LB" in completion.message
        assert "2" in completion.message

    def test_no_completion_log_when_record_count_invalid(self, tmp_path, caplog):
        model = _make_model()
        with caplog.at_level(logging.INFO, logger="dataset_generation.core.dataset_generator"):
            with pytest.raises(DatasetGenerationError):
                DatasetGenerator().generate(model, _study_config(0), tmp_path)
        assert not any("completed" in r.message for r in caplog.records)
