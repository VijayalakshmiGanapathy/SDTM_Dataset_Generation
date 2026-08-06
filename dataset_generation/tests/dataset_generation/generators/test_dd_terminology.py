"""Focused DD terminology, metadata, and pipeline tests."""

import csv
from datetime import datetime

from dataset_generation.config.terminology.repository import TerminologyRepository
from dataset_generation.generators.codelist_generator import CodelistGenerator
from dataset_generation.config.metadata.providers.yaml_provider import YamlMetadataProvider
from dataset_generation.pipeline import InvalidDatasetPipeline, ValidDatasetPipeline
from dataset_generation.tests.conftest import make_variable


def test_dd_fields_resolve_from_one_configured_death_detail_record(study_config):
    generator = CodelistGenerator()
    records = TerminologyRepository().load_records("DEATH DETAIL TEST")
    mapping = {
        "DDTESTCD": "code",
        "DDTEST": "name",
        "DDORRES": "original_result",
        "DDSTRESC": "standardized_result",
        "DDRESCAT": "result_category",
    }
    for subject_num, record in enumerate(records, start=1):
        for variable_name, field_name in mapping.items():
            value = generator.generate(
                make_variable(variable_name, codelist="DEATH DETAIL TEST", domain="DD"),
                study_config,
                "DD",
                subject_num,
            )
            assert value == record[field_name]


def test_dd_metadata_contains_only_current_death_detail_fields():
    provider = YamlMetadataProvider()
    names = set(provider.get_domain_variables("DD"))
    assert {
        "DDSEQ",
        "DDTESTCD",
        "DDTEST",
        "DDORRES",
        "DDSTRESC",
        "DDRESCAT",
        "DDEVAL",
        "DDDTC",
        "DDDY",
    } <= names
    assert {"VISITNUM", "VISIT", "EPOCH"}.isdisjoint(names)
    assert provider.get_variable_metadata("DD", "DDTESTCD").codelist == "DEATH DETAIL TEST"


def test_dd_valid_and_invalid_datasets_generate(tmp_path, monkeypatch):
    monkeypatch.setattr("pipeline.settings.csv_valid_dir", lambda _rule: tmp_path / "valid")
    monkeypatch.setattr("pipeline.settings.csv_invalid_dir", lambda _rule: tmp_path / "invalid")
    valid_path = ValidDatasetPipeline().run("SD0002", "DD")
    invalid_path = InvalidDatasetPipeline().run("SD0002", "DD")

    with valid_path.open(newline="", encoding="utf-8") as handle:
        valid_rows = list(csv.DictReader(handle))
    with invalid_path.open(newline="", encoding="utf-8") as handle:
        invalid_rows = list(csv.DictReader(handle))

    tests = {record["code"]: record for record in TerminologyRepository().load_records("DEATH DETAIL TEST")}
    assert valid_rows and invalid_rows
    assert all(row["STUDYID"] and row["DOMAIN"] == "DD" and row["USUBJID"] for row in valid_rows)
    assert all(row["DDSEQ"] and row["DDTESTCD"] in tests for row in valid_rows)
    assert all(row["DDTEST"] == tests[row["DDTESTCD"]]["name"] for row in valid_rows)
    assert all(row["DDORRES"] == tests[row["DDTESTCD"]]["original_result"] for row in valid_rows)
    assert all(row["DDSTRESC"] == tests[row["DDTESTCD"]]["standardized_result"] for row in valid_rows)
    assert all(row["DDRESCAT"] == tests[row["DDTESTCD"]]["result_category"] for row in valid_rows)
    assert all(row["DDEVAL"] and datetime.fromisoformat(row["DDDTC"]) and row["DDDY"] for row in valid_rows)
    required = ("STUDYID", "DOMAIN", "USUBJID", "DDSEQ", "DDTESTCD", "DDTEST")
    assert any(not row[name] for row in invalid_rows for name in required)
