"""Focused SV terminology, metadata, and pipeline tests."""

import copy
import csv
from datetime import datetime

import pytest

from dataset_generation.generators.codelist_generator import CodelistGenerator
from dataset_generation.config.metadata.providers.yaml_provider import YamlMetadataProvider
from dataset_generation.pipeline import InvalidDatasetPipeline, ValidDatasetPipeline
from dataset_generation.tests.conftest import make_variable


@pytest.mark.parametrize(
    ("variable_name", "codelist", "expected_values"),
    [
        ("SVPRESP", "NY", {"Y", "N"}),
        ("SVOCCUR", "NY", {"Y", "N"}),
        ("SVCNTMOD", "CNTMODE", {"E-MAIL", "IN PERSON", "IVRS", "LETTER", "REMOTE AUDIO VIDEO", "REMOTE AUDIO", "SHIPMENT CONFIRMED BY SIGNATURE", "TELEPHONE CALL", "TEXT MESSAGE"}),
        ("EPOCH", "EPOCH", {"Screening", "Treatment", "Follow-up"}),
    ],
)
def test_sv_codelists_resolve(study_config, variable_name, codelist, expected_values):
    study_config = copy.deepcopy(study_config)
    if codelist == "EPOCH":
        study_config["epochs"] = ["Screening", "Treatment", "Follow-up"]
    value = CodelistGenerator().generate(
        make_variable(variable_name, codelist=codelist, domain="SV"), study_config, "SV", 1
    )
    assert value in expected_values


def test_sv_metadata_includes_sample_sequence_and_epoch_variables():
    assert {"SVSEQ", "EPOCH"} <= set(YamlMetadataProvider().get_domain_variables("SV"))


def test_sv_valid_and_invalid_datasets_generate(tmp_path, monkeypatch):
    monkeypatch.setattr("pipeline.settings.csv_valid_dir", lambda _rule: tmp_path / "valid")
    monkeypatch.setattr("pipeline.settings.csv_invalid_dir", lambda _rule: tmp_path / "invalid")
    valid_path = ValidDatasetPipeline().run("SD0002", "SV")
    invalid_path = InvalidDatasetPipeline().run("SD0002", "SV")

    with valid_path.open(newline="", encoding="utf-8") as handle:
        valid_rows = list(csv.DictReader(handle))
    with invalid_path.open(newline="", encoding="utf-8") as handle:
        invalid_rows = list(csv.DictReader(handle))

    assert valid_rows and invalid_rows
    assert all(row["STUDYID"] and row["DOMAIN"] == "SV" for row in valid_rows)
    assert all(row["USUBJID"] and row["SVSEQ"] and row["VISITNUM"] for row in valid_rows)
    assert all(row["VISIT"] and row["VISITDY"] for row in valid_rows)
    assert all(row["SVPRESP"] in {"Y", "N"} and row["SVOCCUR"] in {"Y", "N"} for row in valid_rows)
    assert all(row["EPOCH"] in {"Screening", "Treatment", "Follow-up"} for row in valid_rows)
    assert all(datetime.fromisoformat(row["SVSTDTC"]) for row in valid_rows)
    assert all(datetime.fromisoformat(row["SVENDTC"]) for row in valid_rows)
    assert all(row["SVSTDY"] and row["SVENDY"] for row in valid_rows)
    assert any(not row[name] for row in invalid_rows for name in ("STUDYID", "DOMAIN", "USUBJID", "SVSEQ", "VISITNUM"))
