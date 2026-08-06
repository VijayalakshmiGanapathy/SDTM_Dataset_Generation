"""Focused BE terminology, metadata, and pipeline tests."""

import csv
from datetime import datetime

from dataset_generation.config.terminology.repository import TerminologyRepository
from dataset_generation.generators.codelist_generator import CodelistGenerator
from dataset_generation.config.metadata.providers.yaml_provider import YamlMetadataProvider
from dataset_generation.pipeline import InvalidDatasetPipeline, ValidDatasetPipeline
from dataset_generation.tests.conftest import make_variable


def test_be_fields_resolve_from_one_configured_event_record(study_config):
    generator = CodelistGenerator()
    records = TerminologyRepository().load_records("BIOSPECIMEN EVENT")
    mapping = {
        "BETERM": "reported_term",
        "BEDECOD": "standardized_term",
        "BECAT": "category",
        "BESCAT": "subcategory",
        "BELOC": "location",
        "BEPARTY": "accountable_party",
        "BEPRTYID": "party_identifier",
    }
    for subject_num, record in enumerate(records, start=1):
        for variable_name, field_name in mapping.items():
            value = generator.generate(
                make_variable(variable_name, codelist="BIOSPECIMEN EVENT", domain="BE"),
                study_config,
                "BE",
                subject_num,
            )
            assert value == record[field_name]


def test_be_metadata_uses_standard_identifiers_and_available_timing():
    provider = YamlMetadataProvider()
    names = set(provider.get_domain_variables("BE"))
    assert {
        "SPDEVID",
        "BESEQ",
        "BEREFID",
        "BETERM",
        "BEDECOD",
        "BEPARTY",
        "BEPRTYID",
        "BECAT",
        "BELOC",
        "VISITNUM",
        "VISIT",
        "BEDTC",
        "BESTDTC",
        "BEENDTC",
        "BESTDY",
        "BEENDY",
        "BEDUR",
    } <= names
    assert "BESPDEVID" not in names
    assert "EPOCH" not in names
    assert provider.get_variable_metadata("BE", "BETERM").codelist == "BIOSPECIMEN EVENT"


def test_be_valid_and_invalid_datasets_generate(tmp_path, monkeypatch):
    monkeypatch.setattr("pipeline.settings.csv_valid_dir", lambda _rule: tmp_path / "valid")
    monkeypatch.setattr("pipeline.settings.csv_invalid_dir", lambda _rule: tmp_path / "invalid")
    valid_path = ValidDatasetPipeline().run("SD0002", "BE")
    invalid_path = InvalidDatasetPipeline().run("SD0002", "BE")

    with valid_path.open(newline="", encoding="utf-8") as handle:
        valid_rows = list(csv.DictReader(handle))
    with invalid_path.open(newline="", encoding="utf-8") as handle:
        invalid_rows = list(csv.DictReader(handle))

    events = {
        record["reported_term"]: record
        for record in TerminologyRepository().load_records("BIOSPECIMEN EVENT")
    }
    assert valid_rows and invalid_rows
    assert all(row["STUDYID"] and row["DOMAIN"] == "BE" and row["USUBJID"] for row in valid_rows)
    assert all(row["BESEQ"] and row["SPDEVID"] and row["BEREFID"] for row in valid_rows)
    assert all(row["BETERM"] in events for row in valid_rows)
    assert all(row["BEDECOD"] == events[row["BETERM"]]["standardized_term"] for row in valid_rows)
    assert all(row["BECAT"] == events[row["BETERM"]]["category"] for row in valid_rows)
    assert all(row["BEPRTYID"] == events[row["BETERM"]]["party_identifier"] for row in valid_rows)
    assert all(row["VISITNUM"] and row["VISIT"] for row in valid_rows)
    assert all(datetime.fromisoformat(row[name]) for row in valid_rows for name in ("BEDTC", "BESTDTC", "BEENDTC"))
    assert all(row["BESTDY"] and row["BEENDY"] and row["BEDUR"].startswith("P") for row in valid_rows)
    required = ("STUDYID", "DOMAIN", "USUBJID", "BESEQ", "BETERM")
    assert any(not row[name] for row in invalid_rows for name in required)
