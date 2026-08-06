"""Focused EG terminology, metadata, and pipeline tests."""

import csv
from datetime import datetime

from dataset_generation.config.terminology.repository import TerminologyRepository
from dataset_generation.generators.codelist_generator import CodelistGenerator
from dataset_generation.config.metadata.providers.yaml_provider import YamlMetadataProvider
from dataset_generation.pipeline import InvalidDatasetPipeline, ValidDatasetPipeline
from dataset_generation.tests.conftest import make_variable


def test_eg_fields_resolve_from_configured_numeric_and_qualitative_records(study_config):
    generator = CodelistGenerator()
    records = TerminologyRepository().load_records("ECG TEST")
    mapping = {
        "EGTESTCD": "code",
        "EGTEST": "name",
        "EGCAT": "category",
        "EGSCAT": "subcategory",
        "EGORRES": "original_result",
        "EGORRESU": "original_unit",
        "EGSTRESC": "standardized_result",
        "EGSTRESN": "standardized_numeric_result",
        "EGSTRESU": "standardized_unit",
        "EGNAM": "vendor",
        "EGMETHOD": "method",
        "EGLEAD": "lead",
    }
    for subject_num, record in enumerate(records, start=1):
        for variable_name, field_name in mapping.items():
            value = generator.generate(
                make_variable(variable_name, codelist="ECG TEST", domain="EG"),
                study_config,
                "EG",
                subject_num,
            )
            assert value == record[field_name]


def test_eg_metadata_uses_standard_external_file_field_and_findings_timing():
    provider = YamlMetadataProvider()
    names = set(provider.get_domain_variables("EG"))
    assert {
        "EGSEQ",
        "EGREFID",
        "EGTESTCD",
        "EGTEST",
        "EGPOS",
        "EGORRES",
        "EGSTRESC",
        "EGSTRESN",
        "EGXFN",
        "EGNAM",
        "EGBLFL",
        "EGDRVFL",
        "EGCLSIG",
        "VISITNUM",
        "VISIT",
        "EPOCH",
        "EGDTC",
        "EGDY",
    } <= names
    assert "EGFXN" not in names
    assert provider.get_variable_metadata("EG", "EGTESTCD").codelist == "ECG TEST"


def test_eg_valid_and_invalid_datasets_generate(tmp_path, monkeypatch):
    monkeypatch.setattr("pipeline.settings.csv_valid_dir", lambda _rule: tmp_path / "valid")
    monkeypatch.setattr("pipeline.settings.csv_invalid_dir", lambda _rule: tmp_path / "invalid")
    valid_path = ValidDatasetPipeline().run("SD0002", "EG")
    invalid_path = InvalidDatasetPipeline().run("SD0002", "EG")

    with valid_path.open(newline="", encoding="utf-8") as handle:
        valid_rows = list(csv.DictReader(handle))
    with invalid_path.open(newline="", encoding="utf-8") as handle:
        invalid_rows = list(csv.DictReader(handle))

    tests = {record["code"]: record for record in TerminologyRepository().load_records("ECG TEST")}
    assert valid_rows and invalid_rows
    assert all(row["STUDYID"] and row["DOMAIN"] == "EG" and row["USUBJID"] for row in valid_rows)
    assert all(row["EGSEQ"] and row["EGREFID"] and row["EGTESTCD"] in tests for row in valid_rows)
    assert all(row["EGTEST"] == tests[row["EGTESTCD"]]["name"] for row in valid_rows)
    assert all(row["EGSTRESC"] == tests[row["EGTESTCD"]]["standardized_result"] for row in valid_rows)
    assert all(
        (row["EGSTRESN"] == "" if tests[row["EGTESTCD"]]["standardized_numeric_result"] is None else float(row["EGSTRESN"]) == tests[row["EGTESTCD"]]["standardized_numeric_result"])
        for row in valid_rows
    )
    assert all(row["EGPOS"] and row["EGNAM"] and row["EGMETHOD"] for row in valid_rows)
    assert all(row[name] in {"Y", "N"} for row in valid_rows for name in ("EGLOBXFL", "EGBLFL", "EGDRVFL", "EGCLSIG"))
    assert all(row["VISITNUM"] and row["VISIT"] and row["EPOCH"] for row in valid_rows)
    assert all(datetime.fromisoformat(row["EGDTC"]) and row["EGDY"] for row in valid_rows)
    required = ("STUDYID", "DOMAIN", "USUBJID", "EGSEQ", "EGTESTCD", "EGTEST")
    assert any(not row[name] for row in invalid_rows for name in required)
