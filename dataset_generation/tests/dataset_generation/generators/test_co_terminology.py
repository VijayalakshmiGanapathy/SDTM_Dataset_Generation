"""Focused CO terminology, metadata, and pipeline tests."""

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
        ("COEVAL", "EVAL", {"ADJUDICATION COMMITTEE", "CLINICAL RESEARCH ASSOCIATE", "CLINICAL STUDY SPONSOR", "HEALTH CARE PROFESSIONAL", "INDEPENDENT ASSESSOR", "INVESTIGATOR", "PRINCIPAL INVESTIGATOR", "RADIOLOGIST"}),
        ("COEVALID", "MEDEVAL", {"ADJUDICATOR 1", "ADJUDICATOR 2", "CARDIOLOGIST 1", "CERTIFIED ASSESSOR 1", "CLINICAL PATHOLOGIST 1", "DERMATOLOGIST 1"}),
    ],
)
def test_co_codelists_resolve(study_config, variable_name, codelist, expected_values):
    value = CodelistGenerator().generate(
        make_variable(variable_name, codelist=codelist, domain="CO"), study_config, "CO", 1
    )
    assert value in expected_values


def test_co_related_domain_resolves_to_a_domain_abbreviation(study_config):
    value = CodelistGenerator().generate(
        make_variable("RDOMAIN", codelist="DOMAIN", domain="CO"), study_config, "CO", 1
    )
    assert len(value) == 2
    assert value.isupper()


def test_co_metadata_contains_reference_comment_and_timing_fields():
    names = set(YamlMetadataProvider().get_domain_variables("CO"))
    assert {"RDOMAIN", "IDVAR", "IDVARVAL", "COREF", "COVAL", "COEVAL", "COEVALID", "CODTC", "CODY"} <= names


def test_co_valid_and_invalid_datasets_generate(tmp_path, monkeypatch):
    monkeypatch.setattr("pipeline.settings.csv_valid_dir", lambda _rule: tmp_path / "valid")
    monkeypatch.setattr("pipeline.settings.csv_invalid_dir", lambda _rule: tmp_path / "invalid")
    valid_path = ValidDatasetPipeline().run("SD0002", "CO")
    invalid_path = InvalidDatasetPipeline().run("SD0002", "CO")

    with valid_path.open(newline="", encoding="utf-8") as handle:
        valid_rows = list(csv.DictReader(handle))
    with invalid_path.open(newline="", encoding="utf-8") as handle:
        invalid_rows = list(csv.DictReader(handle))

    assert valid_rows and invalid_rows
    assert all(row["STUDYID"] and row["DOMAIN"] == "CO" for row in valid_rows)
    assert all(row["USUBJID"] and row["COSEQ"] and row["COVAL"] for row in valid_rows)
    assert all(len(row["RDOMAIN"]) == 2 for row in valid_rows)
    assert all(row["IDVAR"] and row["IDVARVAL"] and row["COREF"] for row in valid_rows)
    assert all(row["COEVAL"] and row["COEVALID"] for row in valid_rows)
    assert all(datetime.fromisoformat(row["CODTC"]) for row in valid_rows)
    assert all(row["CODY"] for row in valid_rows)
    assert any(not row[name] for row in invalid_rows for name in ("STUDYID", "DOMAIN", "USUBJID", "COSEQ", "COVAL"))
