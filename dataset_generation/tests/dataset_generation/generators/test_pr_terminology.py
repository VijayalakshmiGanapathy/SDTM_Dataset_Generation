"""Focused PR terminology, metadata, and pipeline tests."""

import csv
from datetime import datetime

from dataset_generation.config.terminology.repository import TerminologyRepository
from dataset_generation.generators.codelist_generator import CodelistGenerator
from dataset_generation.config.metadata.providers.yaml_provider import YamlMetadataProvider
from dataset_generation.pipeline import InvalidDatasetPipeline, ValidDatasetPipeline
from dataset_generation.tests.conftest import make_variable


def test_pr_terms_resolve_from_one_configured_procedure_record(study_config):
    generator = CodelistGenerator()
    records = TerminologyRepository().load_records("PROCEDUR")
    mapping = {"PRTRT": "reported_name", "PRDECOD": "standardized_name"}
    for subject_num, record in enumerate(records, start=1):
        for variable_name, field_name in mapping.items():
            value = generator.generate(
                make_variable(variable_name, codelist="PROCEDUR", domain="PR"),
                study_config,
                "PR",
                subject_num,
            )
            assert value == record[field_name]


def test_pr_metadata_contains_procedure_identifiers_flags_and_timing():
    provider = YamlMetadataProvider()
    names = set(provider.get_domain_variables("PR"))
    assert {
        "PRSEQ",
        "PRLNKID",
        "PRTRT",
        "PRDECOD",
        "PRPRESP",
        "PROCCUR",
        "VISITNUM",
        "VISIT",
        "EPOCH",
        "PRSTDTC",
        "PRENDTC",
        "PRSTDY",
        "PRENDY",
        "PRDUR",
    } <= names
    assert provider.get_variable_metadata("PR", "PRTRT").codelist == "PROCEDUR"
    assert provider.get_variable_metadata("PR", "PRDECOD").codelist == "PROCEDUR"


def test_pr_valid_and_invalid_datasets_generate(tmp_path, monkeypatch):
    monkeypatch.setattr("pipeline.settings.csv_valid_dir", lambda _rule: tmp_path / "valid")
    monkeypatch.setattr("pipeline.settings.csv_invalid_dir", lambda _rule: tmp_path / "invalid")
    valid_path = ValidDatasetPipeline().run("SD0002", "PR")
    invalid_path = InvalidDatasetPipeline().run("SD0002", "PR")

    with valid_path.open(newline="", encoding="utf-8") as handle:
        valid_rows = list(csv.DictReader(handle))
    with invalid_path.open(newline="", encoding="utf-8") as handle:
        invalid_rows = list(csv.DictReader(handle))

    procedures = {
        record["reported_name"]: record["standardized_name"]
        for record in TerminologyRepository().load_records("PROCEDUR")
    }
    assert valid_rows and invalid_rows
    assert all(row["STUDYID"] and row["DOMAIN"] == "PR" and row["USUBJID"] for row in valid_rows)
    assert all(row["PRSEQ"] and row["PRLNKID"] and row["PRTRT"] in procedures for row in valid_rows)
    assert all(row["PRDECOD"] == procedures[row["PRTRT"]] for row in valid_rows)
    assert all(row["PRPRESP"] in {"Y", "N"} and row["PROCCUR"] in {"Y", "N"} for row in valid_rows)
    assert all(row["VISITNUM"] and row["VISIT"] and row["EPOCH"] for row in valid_rows)
    assert all(datetime.fromisoformat(row[name]) for row in valid_rows for name in ("PRSTDTC", "PRENDTC"))
    assert all(row["PRSTDY"] and row["PRENDY"] and row["PRDUR"].startswith("P") for row in valid_rows)
    required = ("STUDYID", "DOMAIN", "USUBJID", "PRSEQ", "PRTRT")
    assert any(not row[name] for row in invalid_rows for name in required)
