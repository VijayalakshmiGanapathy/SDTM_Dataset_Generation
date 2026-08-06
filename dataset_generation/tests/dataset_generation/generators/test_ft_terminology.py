"""Focused FT terminology, metadata, and pipeline tests."""

import csv
from datetime import datetime

from dataset_generation.config.terminology.repository import TerminologyRepository
from dataset_generation.generators.codelist_generator import CodelistGenerator
from dataset_generation.config.metadata.providers.yaml_provider import YamlMetadataProvider
from dataset_generation.pipeline import InvalidDatasetPipeline, ValidDatasetPipeline
from dataset_generation.tests.conftest import make_variable


def test_ft_fields_resolve_from_one_configured_functional_test_record(study_config):
    generator = CodelistGenerator()
    records = TerminologyRepository().load_records("FUNCTIONAL TEST")
    mapping = {
        "FTTESTCD": "code",
        "FTTEST": "name",
        "FTCAT": "category",
        "FTSCAT": "subcategory",
        "FTORRES": "original_result",
        "FTORRESU": "unit",
        "FTSTRESC": "standardized_result",
        "FTSTRESN": "standardized_numeric_result",
        "FTSTRESU": "unit",
        "FTNAM": "vendor",
        "FTMETHOD": "method",
    }
    for subject_num, record in enumerate(records, start=1):
        for variable_name, field_name in mapping.items():
            value = generator.generate(
                make_variable(variable_name, codelist="FUNCTIONAL TEST", domain="FT"),
                study_config,
                "FT",
                subject_num,
            )
            assert value == record[field_name]


def test_ft_metadata_contains_grouped_findings_fields():
    provider = YamlMetadataProvider()
    names = set(provider.get_domain_variables("FT"))
    assert {
        "FTSEQ",
        "FTGRPID",
        "FTTESTCD",
        "FTTEST",
        "FTCAT",
        "FTORRES",
        "FTORRESU",
        "FTSTRESC",
        "FTSTRESN",
        "FTSTRESU",
        "FTBLFL",
        "FTREPNUM",
        "VISITNUM",
        "VISIT",
        "VISITDY",
        "EPOCH",
        "FTDTC",
        "FTDY",
    } <= names
    assert provider.get_variable_metadata("FT", "FTTESTCD").codelist == "FUNCTIONAL TEST"


def test_ft_valid_and_invalid_datasets_generate(tmp_path, monkeypatch):
    monkeypatch.setattr("pipeline.settings.csv_valid_dir", lambda _rule: tmp_path / "valid")
    monkeypatch.setattr("pipeline.settings.csv_invalid_dir", lambda _rule: tmp_path / "invalid")
    valid_path = ValidDatasetPipeline().run("SD0002", "FT")
    invalid_path = InvalidDatasetPipeline().run("SD0002", "FT")

    with valid_path.open(newline="", encoding="utf-8") as handle:
        valid_rows = list(csv.DictReader(handle))
    with invalid_path.open(newline="", encoding="utf-8") as handle:
        invalid_rows = list(csv.DictReader(handle))

    tests = {record["code"]: record for record in TerminologyRepository().load_records("FUNCTIONAL TEST")}
    assert valid_rows and invalid_rows
    assert all(row["STUDYID"] and row["DOMAIN"] == "FT" and row["USUBJID"] for row in valid_rows)
    assert all(row["FTSEQ"] and row["FTGRPID"] and row["FTTESTCD"] in tests for row in valid_rows)
    assert all(row["FTTEST"] == tests[row["FTTESTCD"]]["name"] for row in valid_rows)
    assert all(row["FTSTRESC"] == tests[row["FTTESTCD"]]["standardized_result"] for row in valid_rows)
    assert all(float(row["FTSTRESN"]) == tests[row["FTTESTCD"]]["standardized_numeric_result"] for row in valid_rows)
    assert all(row["FTSTRESU"] == tests[row["FTTESTCD"]]["unit"] for row in valid_rows)
    assert all(row["FTNAM"] == tests[row["FTTESTCD"]]["vendor"] for row in valid_rows)
    assert all(row[name] in {"Y", "N"} for row in valid_rows for name in ("FTLOBXFL", "FTBLFL", "FTDRVFL"))
    assert all(row["FTREPNUM"] and row["VISITNUM"] and row["VISIT"] and row["EPOCH"] for row in valid_rows)
    assert all(datetime.fromisoformat(row["FTDTC"]) and row["FTDY"] for row in valid_rows)
    required = ("STUDYID", "DOMAIN", "USUBJID", "FTSEQ", "FTTESTCD", "FTTEST", "FTCAT")
    assert any(not row[name] for row in invalid_rows for name in required)
