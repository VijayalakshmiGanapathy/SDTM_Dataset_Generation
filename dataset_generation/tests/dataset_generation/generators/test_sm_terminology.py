"""Focused SM terminology, metadata, and pipeline tests."""

import csv
from datetime import datetime

from dataset_generation.config.terminology.repository import TerminologyRepository
from dataset_generation.generators.codelist_generator import CodelistGenerator
from dataset_generation.config.metadata.providers.yaml_provider import YamlMetadataProvider
from dataset_generation.pipeline import InvalidDatasetPipeline, ValidDatasetPipeline
from dataset_generation.tests.conftest import make_variable


def test_sm_milestone_identifier_and_type_resolve_from_one_record(study_config):
    generator = CodelistGenerator()
    identifier = generator.generate(
        make_variable("MIDS", codelist="STUDY MILESTONE", domain="SM"), study_config, "SM", 2
    )
    milestone_type = generator.generate(
        make_variable("MIDSTYPE", codelist="STUDY MILESTONE", domain="SM"), study_config, "SM", 2
    )
    record = TerminologyRepository().load_records("STUDY MILESTONE")[1]
    assert (identifier, milestone_type) == (record["identifier"], record["type"])


def test_sm_metadata_contains_sequence_milestone_and_timing_fields():
    names = set(YamlMetadataProvider().get_domain_variables("SM"))
    assert {"SMSEQ", "MIDS", "MIDSTYPE", "SMSTDTC", "SMENDTC", "SMSTDY", "SMENDY"} <= names


def test_sm_valid_and_invalid_datasets_generate(tmp_path, monkeypatch):
    monkeypatch.setattr("pipeline.settings.csv_valid_dir", lambda _rule: tmp_path / "valid")
    monkeypatch.setattr("pipeline.settings.csv_invalid_dir", lambda _rule: tmp_path / "invalid")
    valid_path = ValidDatasetPipeline().run("SD0002", "SM")
    invalid_path = InvalidDatasetPipeline().run("SD0002", "SM")

    with valid_path.open(newline="", encoding="utf-8") as handle:
        valid_rows = list(csv.DictReader(handle))
    with invalid_path.open(newline="", encoding="utf-8") as handle:
        invalid_rows = list(csv.DictReader(handle))

    configured = {
        record["identifier"]: record["type"]
        for record in TerminologyRepository().load_records("STUDY MILESTONE")
    }
    assert valid_rows and invalid_rows
    assert all(row["STUDYID"] and row["DOMAIN"] == "SM" for row in valid_rows)
    assert all(row["USUBJID"] and row["SMSEQ"] for row in valid_rows)
    assert all(configured[row["MIDS"]] == row["MIDSTYPE"] for row in valid_rows)
    assert all(datetime.fromisoformat(row["SMSTDTC"]) for row in valid_rows)
    assert all(datetime.fromisoformat(row["SMENDTC"]) for row in valid_rows)
    assert all(row["SMSTDY"] and row["SMENDY"] for row in valid_rows)
    assert any(not row[name] for row in invalid_rows for name in ("STUDYID", "DOMAIN", "USUBJID", "SMSEQ", "MIDS", "MIDSTYPE"))
