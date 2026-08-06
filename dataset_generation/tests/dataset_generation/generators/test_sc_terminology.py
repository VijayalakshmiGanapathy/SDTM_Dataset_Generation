"""Focused SC terminology, metadata, and pipeline tests."""

import csv
from datetime import datetime

from dataset_generation.config.terminology.repository import TerminologyRepository
from dataset_generation.generators.codelist_generator import CodelistGenerator
from dataset_generation.config.metadata.providers.yaml_provider import YamlMetadataProvider
from dataset_generation.pipeline import InvalidDatasetPipeline, ValidDatasetPipeline
from dataset_generation.tests.conftest import make_variable


def test_sc_fields_resolve_from_one_configured_characteristic_record(study_config):
    generator = CodelistGenerator()
    records = TerminologyRepository().load_records("SUBJECT CHARACTERISTIC")
    mapping = {
        "SCGRPID": "group_identifier", "SCTESTCD": "code", "SCTEST": "name",
        "SCCAT": "category", "SCSCAT": "subcategory",
        "SCORRES": "original_result", "SCORRESU": "original_unit",
        "SCSTRESC": "standardized_result", "SCSTRESN": "standardized_numeric_result",
        "SCSTRESU": "standardized_unit", "SCSTAT": "status",
        "SCREASND": "reason_not_done",
    }
    for subject_num, record in enumerate(records, start=1):
        for variable_name, field_name in mapping.items():
            value = generator.generate(
                make_variable(variable_name, codelist="SUBJECT CHARACTERISTIC", domain="SC"),
                study_config, "SC", subject_num,
            )
            assert value == record[field_name]


def test_sc_metadata_contains_complete_subject_characteristic_fields():
    provider = YamlMetadataProvider()
    names = set(provider.get_domain_variables("SC"))
    assert {
        "SCSEQ", "SCTESTCD", "SCTEST", "SCCAT", "SCORRES", "SCORRESU",
        "SCSTRESC", "SCSTRESN", "SCSTRESU", "SCSTAT", "SCREASND",
        "VISITNUM", "VISIT", "VISITDY", "EPOCH", "SCDTC", "SCDY",
    } <= names
    assert provider.get_variable_metadata("SC", "SCTESTCD").codelist == "SUBJECT CHARACTERISTIC"
    assert provider.get_variable_metadata("SC", "STUDYID").codelist is None


def test_sc_valid_and_invalid_datasets_generate(tmp_path, monkeypatch):
    monkeypatch.setattr("pipeline.settings.csv_valid_dir", lambda _rule: tmp_path / "valid")
    monkeypatch.setattr("pipeline.settings.csv_invalid_dir", lambda _rule: tmp_path / "invalid")
    valid_path = ValidDatasetPipeline().run("SD0002", "SC")
    invalid_path = InvalidDatasetPipeline().run("SD0002", "SC")

    with valid_path.open(newline="", encoding="utf-8") as handle:
        valid_rows = list(csv.DictReader(handle))
    with invalid_path.open(newline="", encoding="utf-8") as handle:
        invalid_rows = list(csv.DictReader(handle))

    records = {record["code"]: record for record in TerminologyRepository().load_records("SUBJECT CHARACTERISTIC")}
    assert valid_rows and invalid_rows
    assert all(row["STUDYID"] and row["DOMAIN"] == "SC" and row["USUBJID"] for row in valid_rows)
    assert all(row["SCSEQ"] and row["SCTESTCD"] in records for row in valid_rows)
    assert all(row["SCTEST"] == records[row["SCTESTCD"]]["name"] for row in valid_rows)
    assert all(row["SCSTRESC"] == records[row["SCTESTCD"]]["standardized_result"] for row in valid_rows)
    assert {"ALCUSE", "BMI", "DURDIS", "TOBPKYR", "TOBUSE"} == {row["SCTESTCD"] for row in valid_rows}
    numeric_codes = {"BMI", "DURDIS", "TOBPKYR"}
    assert all(float(row["SCSTRESN"]) == records[row["SCTESTCD"]]["standardized_numeric_result"] for row in valid_rows if row["SCTESTCD"] in numeric_codes)
    assert all(not row["SCSTRESN"] and not row["SCSTRESU"] for row in valid_rows if row["SCTESTCD"] not in numeric_codes)
    assert all(row["VISITNUM"] and row["VISIT"] and row["EPOCH"] and row["SCDY"] for row in valid_rows)
    assert all(datetime.fromisoformat(row["SCDTC"]) for row in valid_rows)
    required = ("STUDYID", "DOMAIN", "USUBJID", "SCSEQ", "SCTESTCD", "SCTEST")
    assert any(not row[name] for row in invalid_rows for name in required)
