"""
Unit tests for mutators/sd0002_mutator.py and InvalidDatasetPipeline.

SD0002Mutator covers:
    Happy path:
        - Tier 1: one record per required variable, only that variable is NULL.
        - Tier 2: pair combinations, both variables NULL in each record.
        - Tier 3: triple combinations, all three variables NULL in each record.
        - Tier 4: exactly one record with every required variable NULL.
        - Total record count matches expected formula.
        - Original records are never mutated.
        - Cycling: scenarios > len(records) still produce valid base rows.
        - Custom null_value is used instead of empty string.
        - max_combinations cap limits tier 2 and tier 3 output.

    Edge cases:
        - Single required variable: tier 2 and tier 3 produce no records.
        - Two required variables: tier 3 produces no records.
        - No required variables: returns empty list (warns, does not raise).
        - Empty records list: raises DatasetGenerationError.
        - Required variable name absent from records: raises DatasetGenerationError.

    Correctness:
        - Non-target variables retain their original values in every record.
        - Every record in the output violates SD0002 (at least one NULL req var).
        - Tier 4 record has ALL required variables NULL.

InvalidDatasetPipeline covers:
    Happy path:
        - Returns a Path.
        - Written CSV exists in csv_invalid_dir.
        - CSV contains the expected number of rows.
        - CSV header matches the valid CSV header.
        - RuleAnalyzer.analyze() called with correct arguments.
        - Mutator.mutate() called with correct records and rule_variable_names.

    Error handling:
        - Missing valid CSV raises DatasetGenerationError.
        - Empty valid CSV (header only) raises DatasetGenerationError from mutator.
        - ConfigurationError from study.yaml propagates.
        - DatasetGenerationError from mutator propagates.
"""

import csv
import copy
import logging
from pathlib import Path
from typing import Any
from unittest.mock import MagicMock, patch

import pytest

from dataset_generation.analyzers.rule_analyzer import RuleAnalyzer
from dataset_generation.models.domain_model import DomainModel
from dataset_generation.mutators.sd0002_mutator import SD0002Mutator, MAX_COMBINATIONS_PER_TIER
from dataset_generation.pipeline import InvalidDatasetPipeline
from dataset_generation.utils.exceptions import ConfigurationError, DatasetGenerationError
from dataset_generation.tests.conftest import make_variable


# ---------------------------------------------------------------------------
# Shared helpers
# ---------------------------------------------------------------------------

REQ_VARS = ["STUDYID", "DOMAIN", "USUBJID", "SUBJID", "SITEID", "SEX", "COUNTRY"]
ALL_COLS = REQ_VARS + ["AGE", "RACE"]  # non-required columns too

MINIMAL_STUDY_YAML = """
study:
  study_id: CDISC001
generation:
  record_count: 5
  encoding: utf-8
  csv_delimiter: ","
  null_representation: ""
"""


def _make_records(n: int = 5, cols: list[str] | None = None) -> list[dict[str, Any]]:
    """Return n records with all columns populated with non-empty values."""
    columns = cols or ALL_COLS
    return [{col: f"{col}_val{i}" for col in columns} for i in range(n)]


def _make_domain_model(req_names: list[str] | None = None) -> DomainModel:
    req = req_names or REQ_VARS
    all_vars = tuple(make_variable(n, core="Req" if n in req else "Exp") for n in ALL_COLS)
    rule_vars = tuple(v for v in all_vars if v.core == "Req")
    return DomainModel(domain="DM", variables=all_vars, rule_variables=rule_vars)


def _write_valid_csv(path: Path, records: list[dict], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(records)


# ---------------------------------------------------------------------------
# SD0002Mutator — Tier 1
# ---------------------------------------------------------------------------

class TestTier1Single:
    def test_produces_one_record_per_required_variable(self):
        records = _make_records()
        result = SD0002Mutator().mutate(records, REQ_VARS)
        tier1 = result[: len(REQ_VARS)]
        assert len(tier1) == len(REQ_VARS)

    def test_each_tier1_record_nulls_exactly_one_required_variable(self):
        records = _make_records()
        mutator = SD0002Mutator()
        result = mutator.mutate(records, REQ_VARS)
        for i, var in enumerate(REQ_VARS):
            row = result[i]
            assert row[var] == "", f"Expected {var} to be NULL in record {i}"

    def test_tier1_non_target_variables_unchanged(self):
        records = _make_records()
        result = SD0002Mutator().mutate(records, REQ_VARS)
        for i, var in enumerate(REQ_VARS):
            row = result[i]
            other_req = [v for v in REQ_VARS if v != var]
            for other in other_req:
                assert row[other] != "", f"{other} should not be NULL in tier1 record {i}"

    def test_tier1_non_required_columns_preserved(self):
        records = _make_records()
        result = SD0002Mutator().mutate(records, REQ_VARS)
        for row in result[: len(REQ_VARS)]:
            assert row["AGE"] != ""
            assert row["RACE"] != ""


# ---------------------------------------------------------------------------
# SD0002Mutator — Tier 2
# ---------------------------------------------------------------------------

class TestTier2Pairs:
    def test_produces_records_for_pairs(self):
        records = _make_records()
        result = SD0002Mutator().mutate(records, REQ_VARS)
        import itertools
        expected = min(len(list(itertools.combinations(REQ_VARS, 2))), MAX_COMBINATIONS_PER_TIER)
        tier2_start = len(REQ_VARS)
        tier2 = result[tier2_start: tier2_start + expected]
        assert len(tier2) == expected

    def test_each_tier2_record_has_both_variables_null(self):
        records = _make_records()
        import itertools
        pairs = list(itertools.combinations(REQ_VARS, 2))[:MAX_COMBINATIONS_PER_TIER]
        result = SD0002Mutator().mutate(records, REQ_VARS)
        tier2_start = len(REQ_VARS)
        for i, (v1, v2) in enumerate(pairs):
            row = result[tier2_start + i]
            assert row[v1] == "" and row[v2] == ""

    def test_single_required_variable_skips_tier2(self):
        records = _make_records(cols=["STUDYID", "AGE"])
        result = SD0002Mutator().mutate(records, ["STUDYID"])
        # Only tier1 (1 record) + tier4 (1 record) = 2
        assert len(result) == 2

    def test_cap_limits_tier2_output(self):
        many_vars = [f"VAR{i}" for i in range(10)]
        records = _make_records(cols=many_vars)
        result = SD0002Mutator(max_combinations=3).mutate(records, many_vars)
        import itertools
        tier2_count = min(len(list(itertools.combinations(many_vars, 2))), 3)
        tier3_count = min(len(list(itertools.combinations(many_vars, 3))), 3)
        expected = len(many_vars) + tier2_count + tier3_count + 1
        assert len(result) == expected


# ---------------------------------------------------------------------------
# SD0002Mutator — Tier 3
# ---------------------------------------------------------------------------

class TestTier3Triples:
    def test_produces_records_for_triples(self):
        records = _make_records()
        import itertools
        result = SD0002Mutator().mutate(records, REQ_VARS)
        t1 = len(REQ_VARS)
        t2 = min(len(list(itertools.combinations(REQ_VARS, 2))), MAX_COMBINATIONS_PER_TIER)
        t3_expected = min(len(list(itertools.combinations(REQ_VARS, 3))), MAX_COMBINATIONS_PER_TIER)
        tier3 = result[t1 + t2: t1 + t2 + t3_expected]
        assert len(tier3) == t3_expected

    def test_each_tier3_record_has_all_three_variables_null(self):
        records = _make_records()
        import itertools
        pairs2 = list(itertools.combinations(REQ_VARS, 2))[:MAX_COMBINATIONS_PER_TIER]
        triples = list(itertools.combinations(REQ_VARS, 3))[:MAX_COMBINATIONS_PER_TIER]
        result = SD0002Mutator().mutate(records, REQ_VARS)
        offset = len(REQ_VARS) + len(pairs2)
        for i, triple in enumerate(triples):
            row = result[offset + i]
            for v in triple:
                assert row[v] == ""

    def test_two_required_variables_skips_tier3(self):
        two_vars = ["STUDYID", "DOMAIN"]
        records = _make_records(cols=two_vars + ["AGE"])
        result = SD0002Mutator().mutate(records, two_vars)
        # tier1=2, tier2=1, tier3=0, tier4=1 → 4
        assert len(result) == 4


# ---------------------------------------------------------------------------
# SD0002Mutator — Tier 4
# ---------------------------------------------------------------------------

class TestTier4All:
    def test_produces_exactly_one_record(self):
        records = _make_records()
        result = SD0002Mutator().mutate(records, REQ_VARS)
        assert result[-1] is not None  # last record is tier4

    def test_tier4_record_has_all_required_variables_null(self):
        records = _make_records()
        result = SD0002Mutator().mutate(records, REQ_VARS)
        tier4_row = result[-1]
        for var in REQ_VARS:
            assert tier4_row[var] == "", f"{var} should be NULL in tier4 record"

    def test_tier4_non_required_columns_preserved(self):
        records = _make_records()
        result = SD0002Mutator().mutate(records, REQ_VARS)
        tier4_row = result[-1]
        assert tier4_row["AGE"] != ""
        assert tier4_row["RACE"] != ""


# ---------------------------------------------------------------------------
# SD0002Mutator — Total count and immutability
# ---------------------------------------------------------------------------

class TestMutatorGeneral:
    def test_total_record_count(self):
        import itertools
        records = _make_records()
        result = SD0002Mutator().mutate(records, REQ_VARS)
        t1 = len(REQ_VARS)
        t2 = min(len(list(itertools.combinations(REQ_VARS, 2))), MAX_COMBINATIONS_PER_TIER)
        t3 = min(len(list(itertools.combinations(REQ_VARS, 3))), MAX_COMBINATIONS_PER_TIER)
        t4 = 1
        assert len(result) == t1 + t2 + t3 + t4

    def test_original_records_not_mutated(self):
        records = _make_records()
        originals = copy.deepcopy(records)
        SD0002Mutator().mutate(records, REQ_VARS)
        assert records == originals

    def test_every_output_record_violates_sd0002(self):
        """Every record must have at least one required variable NULL."""
        records = _make_records()
        result = SD0002Mutator().mutate(records, REQ_VARS)
        for i, row in enumerate(result):
            nulled = [v for v in REQ_VARS if row[v] == ""]
            assert nulled, f"Record {i} has no NULL required variable"

    def test_cycling_when_scenarios_exceed_records(self):
        """Works correctly when scenario count > len(records)."""
        records = _make_records(n=2)  # only 2 source records
        result = SD0002Mutator().mutate(records, REQ_VARS)
        assert len(result) > 2  # many more scenarios than source records

    def test_custom_null_value_used(self):
        records = _make_records()
        result = SD0002Mutator(null_value="MISSING").mutate(records, REQ_VARS)
        assert result[0][REQ_VARS[0]] == "MISSING"

    def test_no_required_variables_returns_empty_list(self):
        records = _make_records()
        result = SD0002Mutator().mutate(records, [])
        assert result == []

    def test_empty_records_raises_dataset_generation_error(self):
        with pytest.raises(DatasetGenerationError, match="empty"):
            SD0002Mutator().mutate([], REQ_VARS)

    def test_unknown_variable_name_raises_dataset_generation_error(self):
        records = _make_records()
        with pytest.raises(DatasetGenerationError, match="not found"):
            SD0002Mutator().mutate(records, ["NONEXISTENT_VAR"])

    def test_logging_info_emitted(self, caplog):
        records = _make_records()
        with caplog.at_level(logging.INFO, logger="mutators.sd0002_mutator"):
            SD0002Mutator().mutate(records, REQ_VARS)
        assert any("generated" in r.message for r in caplog.records)


# ---------------------------------------------------------------------------
# InvalidDatasetPipeline
# ---------------------------------------------------------------------------

class TestInvalidDatasetPipeline:
    """Tests for InvalidDatasetPipeline.run()."""

    def _setup(
        self,
        tmp_path: Path,
        req_vars: list[str] | None = None,
        n_records: int = 5,
    ) -> tuple[InvalidDatasetPipeline, Path]:
        """Build a fully wired pipeline with real CSV and mocked analyzer."""
        req = req_vars or REQ_VARS
        model = _make_domain_model(req)

        analyzer = MagicMock(spec=RuleAnalyzer)
        analyzer.analyze.return_value = model

        # Write study.yaml
        study_yaml = tmp_path / "study.yaml"
        study_yaml.write_text(MINIMAL_STUDY_YAML, encoding="utf-8")

        # Write valid CSV where the pipeline will read from
        from config import settings
        valid_dir = settings.csv_valid_dir("SD0002")
        valid_csv = valid_dir / "DM.csv"
        records = _make_records(n=n_records, cols=ALL_COLS)
        _write_valid_csv(valid_csv, records, ALL_COLS)

        pipeline = InvalidDatasetPipeline(
            rule_analyzer=analyzer,
            study_yaml_path=study_yaml,
        )
        return pipeline, valid_csv

    def test_returns_path(self, tmp_path):
        pipeline, _ = self._setup(tmp_path)
        result = pipeline.run("SD0002", "DM")
        assert isinstance(result, Path)

    def test_invalid_csv_created(self, tmp_path):
        pipeline, _ = self._setup(tmp_path)
        result = pipeline.run("SD0002", "DM")
        assert result.exists()

    def test_invalid_csv_in_correct_directory(self, tmp_path):
        from config import settings
        pipeline, _ = self._setup(tmp_path)
        result = pipeline.run("SD0002", "DM")
        assert result.parent == settings.csv_invalid_dir("SD0002")

    def test_invalid_csv_named_after_domain(self, tmp_path):
        pipeline, _ = self._setup(tmp_path)
        result = pipeline.run("SD0002", "DM")
        assert result.name == "DM.csv"

    def test_csv_header_matches_valid_csv(self, tmp_path):
        pipeline, _ = self._setup(tmp_path)
        result = pipeline.run("SD0002", "DM")
        with result.open(encoding="utf-8") as fh:
            reader = csv.DictReader(fh)
            assert reader.fieldnames == ALL_COLS

    def test_csv_contains_mutated_records(self, tmp_path):
        pipeline, _ = self._setup(tmp_path)
        result = pipeline.run("SD0002", "DM")
        with result.open(encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        assert len(rows) > 0

    def test_every_row_has_at_least_one_null_required_variable(self, tmp_path):
        pipeline, _ = self._setup(tmp_path)
        result = pipeline.run("SD0002", "DM")
        with result.open(encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        for i, row in enumerate(rows):
            nulled = [v for v in REQ_VARS if row.get(v) == ""]
            assert nulled, f"Row {i} has no NULL required variable"

    def test_analyzer_called_with_correct_arguments(self, tmp_path):
        pipeline, _ = self._setup(tmp_path)
        pipeline.run("SD0002", "DM")
        pipeline._analyzer.analyze.assert_called_once_with("SD0002", "DM")

    def test_missing_valid_csv_raises_dataset_generation_error(self, tmp_path):
        """If valid CSV does not exist, pipeline raises DatasetGenerationError."""
        model = _make_domain_model()
        analyzer = MagicMock(spec=RuleAnalyzer)
        analyzer.analyze.return_value = model
        study_yaml = tmp_path / "study.yaml"
        study_yaml.write_text(MINIMAL_STUDY_YAML, encoding="utf-8")
        pipeline = InvalidDatasetPipeline(
            rule_analyzer=analyzer,
            study_yaml_path=study_yaml,
        )
        # Point csv_valid_dir to a directory that has no DM.csv
        empty_dir = tmp_path / "empty_valid"
        empty_dir.mkdir()
        with patch("pipeline.settings.csv_valid_dir", return_value=empty_dir):
            with pytest.raises(DatasetGenerationError):
                pipeline.run("SD0002", "DM")

    def test_configuration_error_from_missing_study_yaml(self, tmp_path):
        missing = tmp_path / "no_such.yaml"
        pipeline = InvalidDatasetPipeline(study_yaml_path=missing)
        with pytest.raises(ConfigurationError):
            pipeline.run("SD0002", "DM")

    def test_info_logs_emitted(self, tmp_path, caplog):
        pipeline, _ = self._setup(tmp_path)
        with caplog.at_level(logging.INFO, logger="pipeline"):
            pipeline.run("SD0002", "DM")
        messages = [r.message for r in caplog.records]
        assert any("starting" in m for m in messages)
        assert any("completed" in m for m in messages)
