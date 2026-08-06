"""Focused SS terminology, metadata, and pipeline tests."""

import csv
from datetime import datetime

from dataset_generation.config.terminology.repository import TerminologyRepository
from dataset_generation.generators.codelist_generator import CodelistGenerator
from dataset_generation.config.metadata.providers.yaml_provider import YamlMetadataProvider
from dataset_generation.pipeline import InvalidDatasetPipeline, ValidDatasetPipeline
from dataset_generation.tests.conftest import make_variable


def test_ss_fields_resolve_from_one_configured_status_record(study_config):
    generator = CodelistGenerator()
    records = TerminologyRepository().load_records("SUBJECT STATUS")
    mapping = {
        "SSGRPID": "group_identifier", "SSTESTCD": "code", "SSTEST": "name",
        "SSCAT": "category", "SSSCAT": "subcategory",
        "SSORRES": "original_result", "SSSTRESC": "standardized_result",
        "SSSTAT": "status", "SSREASND": "reason_not_done", "SSEVAL": "evaluator",
    }
    for subject_num, record in enumerate(records, start=1):
        for variable_name, field_name in mapping.items():
            value = generator.generate(
                make_variable(variable_name, codelist="SUBJECT STATUS", domain="SS"),
                study_config, "SS", subject_num,
            )
            assert value == record[field_name]


def test_ss_metadata_contains_complete_subject_status_fields():
    provider = YamlMetadataProvider()
    names = set(provider.get_domain_variables("SS"))
    assert {
        "SSSEQ", "SSTESTCD", "SSTEST", "SSCAT", "SSORRES", "SSSTRESC",
        "SSSTAT", "SSREASND", "SSEVAL", "VISITNUM", "VISIT", "VISITDY",
        "EPOCH", "SSDTC", "SSDY",
    } <= names
    assert provider.get_variable_metadata("SS", "SSTESTCD").codelist == "SUBJECT STATUS"
    assert provider.get_variable_metadata("SS", "STUDYID").codelist is None


def test_ss_valid_and_invalid_datasets_generate(tmp_path, monkeypatch):
    monkeypatch.setattr("pipeline.settings.csv_valid_dir", lambda _rule: tmp_path / "valid")
    monkeypatch.setattr("pipeline.settings.csv_invalid_dir", lambda _rule: tmp_path / "invalid")
    valid_path = ValidDatasetPipeline().run("SD0002", "SS")
    invalid_path = InvalidDatasetPipeline().run("SD0002", "SS")

    with valid_path.open(newline="", encoding="utf-8") as handle:
        valid_rows = list(csv.DictReader(handle))
    with invalid_path.open(newline="", encoding="utf-8") as handle:
        invalid_rows = list(csv.DictReader(handle))

    outcomes = {record["standardized_result"] for record in TerminologyRepository().load_records("SUBJECT STATUS")}
    assert valid_rows and invalid_rows
    assert all(row["STUDYID"] and row["DOMAIN"] == "SS" and row["USUBJID"] for row in valid_rows)
    assert all(row["SSSEQ"] and row["SSTESTCD"] == "SURVSTAT" for row in valid_rows)
    assert all(row["SSTEST"] == "SURVIVAL STATUS" for row in valid_rows)
    assert all(row["SSORRES"] == row["SSSTRESC"] and row["SSSTRESC"] in outcomes for row in valid_rows)
    assert outcomes == {row["SSSTRESC"] for row in valid_rows}
    assert all(row["SSCAT"] == "SUBJECT STATUS" and row["SSEVAL"] == "INVESTIGATOR" for row in valid_rows)
    assert all(row["VISITNUM"] and row["VISIT"] and row["EPOCH"] and row["SSDY"] for row in valid_rows)
    assert all(datetime.fromisoformat(row["SSDTC"]) for row in valid_rows)
    required = ("STUDYID", "DOMAIN", "USUBJID", "SSSEQ", "SSTESTCD", "SSTEST")
    assert any(not row[name] for row in invalid_rows for name in required)
