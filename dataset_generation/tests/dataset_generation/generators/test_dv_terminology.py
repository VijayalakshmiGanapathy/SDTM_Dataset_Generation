"""Focused DV terminology, metadata, and pipeline tests."""

import csv
from datetime import datetime

from dataset_generation.config.terminology.repository import TerminologyRepository
from dataset_generation.generators.codelist_generator import CodelistGenerator
from dataset_generation.config.metadata.providers.yaml_provider import YamlMetadataProvider
from dataset_generation.pipeline import InvalidDatasetPipeline, ValidDatasetPipeline
from dataset_generation.tests.conftest import make_variable


def test_dv_fields_resolve_from_one_configured_deviation_record(study_config):
    generator = CodelistGenerator()
    records = TerminologyRepository().load_records("PROTOCOL DEVIATION")
    mapping = {
        "DVTERM": "reported_term",
        "DVDECOD": "standardized_term",
        "DVCAT": "category",
        "DVSCAT": "subcategory",
    }
    for subject_num, record in enumerate(records, start=1):
        for variable_name, field_name in mapping.items():
            value = generator.generate(
                make_variable(variable_name, codelist="PROTOCOL DEVIATION", domain="DV"),
                study_config,
                "DV",
                subject_num,
            )
            assert value == record[field_name]


def test_dv_metadata_contains_current_deviation_fields():
    provider = YamlMetadataProvider()
    names = set(provider.get_domain_variables("DV"))
    assert {
        "DVSEQ",
        "DVREFID",
        "DVTERM",
        "DVDECOD",
        "DVCAT",
        "DVSCAT",
        "TAETORD",
        "EPOCH",
        "DVSTDTC",
        "DVENDTC",
        "DVSTDY",
        "DVENDY",
    } <= names
    assert {"VISITNUM", "VISIT"}.isdisjoint(names)
    assert provider.get_variable_metadata("DV", "DVTERM").codelist == "PROTOCOL DEVIATION"


def test_dv_valid_and_invalid_datasets_generate(tmp_path, monkeypatch):
    monkeypatch.setattr("pipeline.settings.csv_valid_dir", lambda _rule: tmp_path / "valid")
    monkeypatch.setattr("pipeline.settings.csv_invalid_dir", lambda _rule: tmp_path / "invalid")
    valid_path = ValidDatasetPipeline().run("SD0002", "DV")
    invalid_path = InvalidDatasetPipeline().run("SD0002", "DV")

    with valid_path.open(newline="", encoding="utf-8") as handle:
        valid_rows = list(csv.DictReader(handle))
    with invalid_path.open(newline="", encoding="utf-8") as handle:
        invalid_rows = list(csv.DictReader(handle))

    deviations = {
        record["reported_term"]: record
        for record in TerminologyRepository().load_records("PROTOCOL DEVIATION")
    }
    assert valid_rows and invalid_rows
    assert all(row["STUDYID"] and row["DOMAIN"] == "DV" and row["USUBJID"] for row in valid_rows)
    assert all(row["DVSEQ"] and row["DVREFID"] and row["DVTERM"] in deviations for row in valid_rows)
    assert all(row["DVDECOD"] == deviations[row["DVTERM"]]["standardized_term"] for row in valid_rows)
    assert all(row["DVCAT"] == deviations[row["DVTERM"]]["category"] for row in valid_rows)
    assert all(row["DVSCAT"] == deviations[row["DVTERM"]]["subcategory"] for row in valid_rows)
    assert all(row["EPOCH"] for row in valid_rows)
    assert all(datetime.fromisoformat(row[name]) for row in valid_rows for name in ("DVSTDTC", "DVENDTC"))
    assert all(row["DVSTDY"] and row["DVENDY"] for row in valid_rows)
    required = ("STUDYID", "DOMAIN", "USUBJID", "DVSEQ", "DVTERM")
    assert any(not row[name] for row in invalid_rows for name in required)
