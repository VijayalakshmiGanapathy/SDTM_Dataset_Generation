"""Focused CE terminology, metadata, and pipeline tests."""

import csv
from datetime import datetime

from dataset_generation.config.terminology.repository import TerminologyRepository
from dataset_generation.generators.codelist_generator import CodelistGenerator
from dataset_generation.config.metadata.providers.yaml_provider import YamlMetadataProvider
from dataset_generation.pipeline import InvalidDatasetPipeline, ValidDatasetPipeline
from dataset_generation.tests.conftest import make_variable


def test_ce_terms_resolve_from_existing_meddra_records(study_config):
    generator = CodelistGenerator()
    records = TerminologyRepository().load_records("MedDRA")
    mapping = {"CETERM": "llt", "CEDECOD": "pt", "CEBODSYS": "soc"}
    for subject_num, record in enumerate(records, start=1):
        for variable_name, field_name in mapping.items():
            value = generator.generate(
                make_variable(variable_name, codelist="MedDRA", domain="CE"),
                study_config,
                "CE",
                subject_num,
            )
            assert value == record[field_name]


def test_ce_severity_uses_configured_metadata_terminology(study_config):
    repository = TerminologyRepository()
    assert set(repository.load("SEVRS")) == {"MILD", "MODERATE", "SEVERE"}
    generated = CodelistGenerator().generate(
        make_variable("CESEV", codelist="SEVRS", domain="CE"),
        study_config,
        "CE",
        1,
    )
    assert generated in repository.load("SEVRS")


def test_ce_metadata_contains_current_event_fields():
    provider = YamlMetadataProvider()
    names = set(provider.get_domain_variables("CE"))
    assert {
        "CESEQ",
        "CETERM",
        "CEDECOD",
        "CEPRESP",
        "CEOCCUR",
        "CESTAT",
        "CEBODSYS",
        "CESEV",
        "EPOCH",
        "CEDTC",
        "CESTDTC",
        "CEENDTC",
        "CEDY",
        "CESTDY",
        "CEENDY",
    } <= names
    assert {"VISITNUM", "VISIT"}.isdisjoint(names)
    assert provider.get_variable_metadata("CE", "CETERM").codelist == "MedDRA"
    assert provider.get_variable_metadata("CE", "CESEV").codelist == "SEVRS"


def test_ce_valid_and_invalid_datasets_generate(tmp_path, monkeypatch):
    monkeypatch.setattr("pipeline.settings.csv_valid_dir", lambda _rule: tmp_path / "valid")
    monkeypatch.setattr("pipeline.settings.csv_invalid_dir", lambda _rule: tmp_path / "invalid")
    valid_path = ValidDatasetPipeline().run("SD0002", "CE")
    invalid_path = InvalidDatasetPipeline().run("SD0002", "CE")

    with valid_path.open(newline="", encoding="utf-8") as handle:
        valid_rows = list(csv.DictReader(handle))
    with invalid_path.open(newline="", encoding="utf-8") as handle:
        invalid_rows = list(csv.DictReader(handle))

    meddra = {record["llt"]: record for record in TerminologyRepository().load_records("MedDRA")}
    assert valid_rows and invalid_rows
    assert all(row["STUDYID"] and row["DOMAIN"] == "CE" and row["USUBJID"] for row in valid_rows)
    assert all(row["CESEQ"] and row["CETERM"] in meddra for row in valid_rows)
    assert all(row["CEDECOD"] == meddra[row["CETERM"]]["pt"] for row in valid_rows)
    assert all(row["CEBODSYS"] == meddra[row["CETERM"]]["soc"] for row in valid_rows)
    assert all(row["CEPRESP"] in {"Y", "N"} and row["CEOCCUR"] in {"Y", "N"} for row in valid_rows)
    assert all(row["CESTAT"] == "NOT DONE" and row["CESEV"] in {"MILD", "MODERATE", "SEVERE"} for row in valid_rows)
    assert all(row["EPOCH"] for row in valid_rows)
    assert all(datetime.fromisoformat(row[name]) for row in valid_rows for name in ("CEDTC", "CESTDTC", "CEENDTC"))
    assert all(row["CEDY"] and row["CESTDY"] and row["CEENDY"] for row in valid_rows)
    required = ("STUDYID", "DOMAIN", "USUBJID", "CESEQ", "CETERM")
    assert any(not row[name] for row in invalid_rows for name in required)
