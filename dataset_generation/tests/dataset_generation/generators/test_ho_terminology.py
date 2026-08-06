"""Focused HO terminology, metadata, and pipeline tests."""

import csv
from datetime import datetime

from dataset_generation.config.terminology.repository import TerminologyRepository
from dataset_generation.generators.codelist_generator import CodelistGenerator
from dataset_generation.config.metadata.providers.yaml_provider import YamlMetadataProvider
from dataset_generation.pipeline import InvalidDatasetPipeline, ValidDatasetPipeline
from dataset_generation.tests.conftest import make_variable


def test_ho_terms_resolve_from_existing_meddra_records(study_config):
    generator = CodelistGenerator()
    records = TerminologyRepository().load_records("MedDRA")
    mapping = {"HOTERM": "llt", "HODECOD": "pt"}
    for subject_num, record in enumerate(records, start=1):
        for variable_name, field_name in mapping.items():
            value = generator.generate(
                make_variable(variable_name, codelist="MedDRA", domain="HO"),
                study_config,
                "HO",
                subject_num,
            )
            assert value == record[field_name]


def test_ho_categories_are_configured_separately_from_event_terms(study_config):
    categories = TerminologyRepository().load("HOCAT")
    assert set(categories) == {"HOSPITALIZATION", "EMERGENCY ROOM VISIT", "OUTPATIENT VISIT"}
    generated = CodelistGenerator().generate(
        make_variable("HOCAT", codelist="HOCAT", domain="HO"),
        study_config,
        "HO",
        1,
    )
    assert generated in categories


def test_ho_metadata_contains_current_encounter_fields():
    provider = YamlMetadataProvider()
    names = set(provider.get_domain_variables("HO"))
    assert {
        "HOSEQ",
        "HOTERM",
        "HODECOD",
        "HOCAT",
        "HOPRESP",
        "HOOCCUR",
        "HOSTAT",
        "EPOCH",
        "HODTC",
        "HOSTDTC",
        "HOENDTC",
        "HODY",
        "HOSTDY",
        "HOENDY",
        "HODUR",
    } <= names
    assert {"VISITNUM", "VISIT"}.isdisjoint(names)
    assert provider.get_variable_metadata("HO", "HOTERM").codelist == "MedDRA"
    assert provider.get_variable_metadata("HO", "HOCAT").codelist == "HOCAT"


def test_ho_valid_and_invalid_datasets_generate(tmp_path, monkeypatch):
    monkeypatch.setattr("pipeline.settings.csv_valid_dir", lambda _rule: tmp_path / "valid")
    monkeypatch.setattr("pipeline.settings.csv_invalid_dir", lambda _rule: tmp_path / "invalid")
    valid_path = ValidDatasetPipeline().run("SD0002", "HO")
    invalid_path = InvalidDatasetPipeline().run("SD0002", "HO")

    with valid_path.open(newline="", encoding="utf-8") as handle:
        valid_rows = list(csv.DictReader(handle))
    with invalid_path.open(newline="", encoding="utf-8") as handle:
        invalid_rows = list(csv.DictReader(handle))

    meddra = {record["llt"]: record for record in TerminologyRepository().load_records("MedDRA")}
    categories = set(TerminologyRepository().load("HOCAT"))
    assert valid_rows and invalid_rows
    assert all(row["STUDYID"] and row["DOMAIN"] == "HO" and row["USUBJID"] for row in valid_rows)
    assert all(row["HOSEQ"] and row["HOTERM"] in meddra for row in valid_rows)
    assert all(row["HODECOD"] == meddra[row["HOTERM"]]["pt"] for row in valid_rows)
    assert all(row["HOCAT"] in categories and row["EPOCH"] for row in valid_rows)
    assert all(row["HOPRESP"] in {"Y", "N"} and row["HOOCCUR"] in {"Y", "N"} for row in valid_rows)
    assert all(row["HOSTAT"] == "NOT DONE" for row in valid_rows)
    assert all(datetime.fromisoformat(row[name]) for row in valid_rows for name in ("HODTC", "HOSTDTC", "HOENDTC"))
    assert all(row["HODY"] and row["HOSTDY"] and row["HOENDY"] and row["HODUR"].startswith("P") for row in valid_rows)
    required = ("STUDYID", "DOMAIN", "USUBJID", "HOSEQ", "HOTERM")
    assert any(not row[name] for row in invalid_rows for name in required)
