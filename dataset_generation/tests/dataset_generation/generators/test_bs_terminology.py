"""Focused BS terminology, metadata, and pipeline tests."""

import csv
from datetime import datetime

from dataset_generation.config.terminology.repository import TerminologyRepository
from dataset_generation.generators.codelist_generator import CodelistGenerator
from dataset_generation.config.metadata.providers.yaml_provider import YamlMetadataProvider
from dataset_generation.pipeline import InvalidDatasetPipeline, ValidDatasetPipeline
from dataset_generation.tests.conftest import make_variable


def test_bs_fields_resolve_from_one_configured_test_record(study_config):
    generator = CodelistGenerator()
    records = TerminologyRepository().load_records("BIOSPECIMEN TEST")
    mapping = {
        "BSTESTCD": "code",
        "BSTEST": "name",
        "BSCAT": "category",
        "BSORRES": "original_result",
        "BSORRESU": "unit",
        "BSSTRESC": "standardized_result",
        "BSSTRESN": "standardized_numeric_result",
        "BSSTRESU": "unit",
        "BSNAM": "vendor",
        "BSSPEC": "specimen",
        "BSMETHOD": "method",
    }
    for subject_num, record in enumerate(records, start=1):
        for variable_name, field_name in mapping.items():
            value = generator.generate(
                make_variable(variable_name, codelist="BIOSPECIMEN TEST", domain="BS"),
                study_config,
                "BS",
                subject_num,
            )
            assert value == record[field_name]


def test_bs_metadata_contains_current_findings_fields():
    provider = YamlMetadataProvider()
    names = set(provider.get_domain_variables("BS"))
    assert {
        "BSSEQ",
        "BSREFID",
        "BSTESTCD",
        "BSTEST",
        "BSCAT",
        "BSORRES",
        "BSSTRESC",
        "BSSTRESN",
        "BSNAM",
        "BSSPEC",
        "BSMETHOD",
        "VISITNUM",
        "VISIT",
        "VISITDY",
        "BSDTC",
        "BSDY",
    } <= names
    assert {"BSFXN", "BSRUNID", "EPOCH"}.isdisjoint(names)
    assert provider.get_variable_metadata("BS", "BSTESTCD").codelist == "BIOSPECIMEN TEST"


def test_bs_valid_and_invalid_datasets_generate(tmp_path, monkeypatch):
    monkeypatch.setattr("pipeline.settings.csv_valid_dir", lambda _rule: tmp_path / "valid")
    monkeypatch.setattr("pipeline.settings.csv_invalid_dir", lambda _rule: tmp_path / "invalid")
    valid_path = ValidDatasetPipeline().run("SD0002", "BS")
    invalid_path = InvalidDatasetPipeline().run("SD0002", "BS")

    with valid_path.open(newline="", encoding="utf-8") as handle:
        valid_rows = list(csv.DictReader(handle))
    with invalid_path.open(newline="", encoding="utf-8") as handle:
        invalid_rows = list(csv.DictReader(handle))

    tests = {record["code"]: record for record in TerminologyRepository().load_records("BIOSPECIMEN TEST")}
    assert valid_rows and invalid_rows
    assert all(row["STUDYID"] and row["DOMAIN"] == "BS" and row["USUBJID"] for row in valid_rows)
    assert all(row["BSSEQ"] and row["BSREFID"] and row["BSTESTCD"] in tests for row in valid_rows)
    assert all(row["BSTEST"] == tests[row["BSTESTCD"]]["name"] for row in valid_rows)
    assert all(row["BSORRES"] == tests[row["BSTESTCD"]]["original_result"] for row in valid_rows)
    assert all(row["BSSTRESC"] == tests[row["BSTESTCD"]]["standardized_result"] for row in valid_rows)
    assert all(float(row["BSSTRESN"]) == tests[row["BSTESTCD"]]["standardized_numeric_result"] for row in valid_rows)
    assert all(row["BSNAM"] == tests[row["BSTESTCD"]]["vendor"] for row in valid_rows)
    assert all(row["BSSPEC"] == tests[row["BSTESTCD"]]["specimen"] for row in valid_rows)
    assert all(row["BSMETHOD"] == tests[row["BSTESTCD"]]["method"] for row in valid_rows)
    assert all(row["VISITNUM"] and row["VISIT"] and row["VISITDY"] for row in valid_rows)
    assert all(datetime.fromisoformat(row["BSDTC"]) and row["BSDY"] for row in valid_rows)
    required = ("STUDYID", "DOMAIN", "USUBJID", "BSSEQ", "BSTESTCD", "BSTEST")
    assert any(not row[name] for row in invalid_rows for name in required)
