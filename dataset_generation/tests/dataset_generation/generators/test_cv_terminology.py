"""Focused CV terminology, metadata, and pipeline tests."""

import csv
from datetime import datetime

from dataset_generation.config.terminology.repository import TerminologyRepository
from dataset_generation.generators.codelist_generator import CodelistGenerator
from dataset_generation.config.metadata.providers.yaml_provider import YamlMetadataProvider
from dataset_generation.pipeline import InvalidDatasetPipeline, ValidDatasetPipeline
from dataset_generation.tests.conftest import make_variable


def test_cv_fields_resolve_from_one_configured_test_record(study_config):
    generator = CodelistGenerator()
    records = TerminologyRepository().load_records("CARDIOVASCULAR TEST")
    mapping = {
        "CVTESTCD": "code",
        "CVTEST": "name",
        "CVCAT": "category",
        "CVSCAT": "subcategory",
        "CVORRES": "original_result",
        "CVORRESU": "unit",
        "CVSTRESC": "standardized_result",
        "CVSTRESN": "standardized_numeric_result",
        "CVSTRESU": "unit",
        "CVLOC": "location",
        "CVMETHOD": "method",
    }
    for subject_num, record in enumerate(records, start=1):
        for variable_name, field_name in mapping.items():
            value = generator.generate(
                make_variable(variable_name, codelist="CARDIOVASCULAR TEST", domain="CV"),
                study_config,
                "CV",
                subject_num,
            )
            assert value == record[field_name]


def test_cv_metadata_contains_cardiovascular_findings_fields():
    provider = YamlMetadataProvider()
    names = set(provider.get_domain_variables("CV"))
    assert {
        "CVSEQ",
        "CVTESTCD",
        "CVTEST",
        "CVCAT",
        "CVORRES",
        "CVORRESU",
        "CVSTRESC",
        "CVSTRESN",
        "CVSTRESU",
        "CVLOC",
        "CVMETHOD",
        "VISITNUM",
        "VISIT",
        "VISITDY",
        "EPOCH",
        "CVDTC",
        "CVDY",
    } <= names
    assert provider.get_variable_metadata("CV", "CVTESTCD").codelist == "CARDIOVASCULAR TEST"


def test_cv_valid_and_invalid_datasets_generate(tmp_path, monkeypatch):
    monkeypatch.setattr("pipeline.settings.csv_valid_dir", lambda _rule: tmp_path / "valid")
    monkeypatch.setattr("pipeline.settings.csv_invalid_dir", lambda _rule: tmp_path / "invalid")
    valid_path = ValidDatasetPipeline().run("SD0002", "CV")
    invalid_path = InvalidDatasetPipeline().run("SD0002", "CV")

    with valid_path.open(newline="", encoding="utf-8") as handle:
        valid_rows = list(csv.DictReader(handle))
    with invalid_path.open(newline="", encoding="utf-8") as handle:
        invalid_rows = list(csv.DictReader(handle))

    tests = {record["code"]: record for record in TerminologyRepository().load_records("CARDIOVASCULAR TEST")}
    assert valid_rows and invalid_rows
    assert all(row["STUDYID"] and row["DOMAIN"] == "CV" and row["USUBJID"] for row in valid_rows)
    assert all(row["CVSEQ"] and row["CVTESTCD"] in tests for row in valid_rows)
    assert all(row["CVTEST"] == tests[row["CVTESTCD"]]["name"] for row in valid_rows)
    assert all(row["CVSTRESC"] == tests[row["CVTESTCD"]]["standardized_result"] for row in valid_rows)
    assert all(float(row["CVSTRESN"]) == tests[row["CVTESTCD"]]["standardized_numeric_result"] for row in valid_rows)
    assert all(row["CVSTRESU"] == tests[row["CVTESTCD"]]["unit"] for row in valid_rows)
    assert all(row["CVLOC"] == tests[row["CVTESTCD"]]["location"] for row in valid_rows)
    assert all(row["CVMETHOD"] == tests[row["CVTESTCD"]]["method"] for row in valid_rows)
    assert all(row["VISITNUM"] and row["VISIT"] and row["VISITDY"] and row["EPOCH"] for row in valid_rows)
    assert all(datetime.fromisoformat(row["CVDTC"]) and row["CVDY"] for row in valid_rows)
    required = ("STUDYID", "DOMAIN", "USUBJID", "CVSEQ", "CVTESTCD", "CVTEST")
    assert any(not row[name] for row in invalid_rows for name in required)
