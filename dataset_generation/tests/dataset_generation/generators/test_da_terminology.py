"""Focused DA terminology, metadata, and pipeline tests."""

import csv
from datetime import datetime

from dataset_generation.config.terminology.repository import TerminologyRepository
from dataset_generation.generators.codelist_generator import CodelistGenerator
from dataset_generation.config.metadata.providers.yaml_provider import YamlMetadataProvider
from dataset_generation.pipeline import InvalidDatasetPipeline, ValidDatasetPipeline
from dataset_generation.tests.conftest import make_variable


def test_da_fields_resolve_from_one_configured_accountability_record(study_config):
    generator = CodelistGenerator()
    records = TerminologyRepository().load_records("DRUG ACCOUNTABILITY TEST")
    mapping = {
        "DATESTCD": "code",
        "DATEST": "name",
        "DACAT": "category",
        "DASCAT": "subcategory",
        "DAORRES": "original_result",
        "DAORRESU": "unit",
        "DASTRESC": "standardized_result",
        "DASTRESN": "standardized_numeric_result",
        "DASTRESU": "unit",
    }
    for subject_num, record in enumerate(records, start=1):
        for variable_name, field_name in mapping.items():
            value = generator.generate(
                make_variable(variable_name, codelist="DRUG ACCOUNTABILITY TEST", domain="DA"),
                study_config,
                "DA",
                subject_num,
            )
            assert value == record[field_name]


def test_da_metadata_contains_accountability_findings_fields():
    provider = YamlMetadataProvider()
    names = set(provider.get_domain_variables("DA"))
    assert {
        "DASEQ",
        "DAREFID",
        "DALNKID",
        "DATESTCD",
        "DATEST",
        "DAORRES",
        "DAORRESU",
        "DASTRESC",
        "DASTRESN",
        "DASTRESU",
        "VISITNUM",
        "VISIT",
        "VISITDY",
        "EPOCH",
        "DADTC",
        "DADY",
    } <= names
    assert provider.get_variable_metadata("DA", "DATESTCD").codelist == "DRUG ACCOUNTABILITY TEST"


def test_da_valid_and_invalid_datasets_generate(tmp_path, monkeypatch):
    monkeypatch.setattr("pipeline.settings.csv_valid_dir", lambda _rule: tmp_path / "valid")
    monkeypatch.setattr("pipeline.settings.csv_invalid_dir", lambda _rule: tmp_path / "invalid")
    valid_path = ValidDatasetPipeline().run("SD0002", "DA")
    invalid_path = InvalidDatasetPipeline().run("SD0002", "DA")

    with valid_path.open(newline="", encoding="utf-8") as handle:
        valid_rows = list(csv.DictReader(handle))
    with invalid_path.open(newline="", encoding="utf-8") as handle:
        invalid_rows = list(csv.DictReader(handle))

    tests = {record["code"]: record for record in TerminologyRepository().load_records("DRUG ACCOUNTABILITY TEST")}
    assert valid_rows and invalid_rows
    assert all(row["STUDYID"] and row["DOMAIN"] == "DA" and row["USUBJID"] for row in valid_rows)
    assert all(row["DASEQ"] and row["DAREFID"] and row["DALNKID"] and row["DATESTCD"] in tests for row in valid_rows)
    assert all(row["DATEST"] == tests[row["DATESTCD"]]["name"] for row in valid_rows)
    assert all(row["DAORRES"] == tests[row["DATESTCD"]]["original_result"] for row in valid_rows)
    assert all(row["DASTRESC"] == tests[row["DATESTCD"]]["standardized_result"] for row in valid_rows)
    assert all(float(row["DASTRESN"]) == tests[row["DATESTCD"]]["standardized_numeric_result"] for row in valid_rows)
    assert all(row["DASTRESU"] == tests[row["DATESTCD"]]["unit"] for row in valid_rows)
    assert all(row["VISITNUM"] and row["VISIT"] and row["VISITDY"] and row["EPOCH"] for row in valid_rows)
    assert all(datetime.fromisoformat(row["DADTC"]) and row["DADY"] for row in valid_rows)
    required = ("STUDYID", "DOMAIN", "USUBJID", "DASEQ", "DATESTCD", "DATEST")
    assert any(not row[name] for row in invalid_rows for name in required)
