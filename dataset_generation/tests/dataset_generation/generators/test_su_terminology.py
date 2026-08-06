"""Focused SU terminology, metadata, and pipeline tests."""

import csv
from datetime import datetime

from dataset_generation.config.terminology.repository import TerminologyRepository
from dataset_generation.generators.codelist_generator import CodelistGenerator
from dataset_generation.config.metadata.providers.yaml_provider import YamlMetadataProvider
from dataset_generation.pipeline import InvalidDatasetPipeline, ValidDatasetPipeline
from dataset_generation.tests.conftest import make_variable


def test_su_fields_resolve_from_one_configured_substance_record(study_config):
    generator = CodelistGenerator()
    records = TerminologyRepository().load_records("SUBSTANCE USE")
    mapping = {
        "SUTRT": "reported_name",
        "SUDECOD": "standardized_name",
        "SUCAT": "category",
        "SUSCAT": "subcategory",
        "SUCLAS": "substance_class",
        "SUCLASCD": "class_code",
        "SUDOSU": "consumption_unit",
        "SUDOSFRM": "dose_form",
        "SUDOSFRQ": "frequency",
        "SUROUTE": "route",
    }
    for subject_num, record in enumerate(records, start=1):
        for variable_name, field_name in mapping.items():
            value = generator.generate(
                make_variable(variable_name, codelist="SUBSTANCE USE", domain="SU"),
                study_config,
                "SU",
                subject_num,
            )
            assert value == record[field_name]


def test_su_end_reference_supports_ongoing_without_changing_shared_stenrf(study_config):
    repository = TerminologyRepository()
    assert "ONGOING" not in repository.load("STENRF")
    assert "ONGOING" in repository.load("SU END REFERENCE")
    generated = CodelistGenerator().generate(
        make_variable("SUENRF", codelist="SU END REFERENCE", domain="SU"),
        study_config,
        "SU",
        1,
    )
    assert generated in repository.load("SU END REFERENCE")


def test_su_metadata_contains_current_substance_use_fields():
    provider = YamlMetadataProvider()
    names = set(provider.get_domain_variables("SU"))
    assert {
        "SUSEQ",
        "SUTRT",
        "SUDECOD",
        "SUCAT",
        "SUSCAT",
        "SUPRESP",
        "SUOCCUR",
        "SUSTAT",
        "SUDOSE",
        "SUDOSU",
        "SUDOSFRQ",
        "EPOCH",
        "SUSTDTC",
        "SUENDTC",
        "SUSTDY",
        "SUENDY",
        "SUENRF",
    } <= names
    assert {"VISITNUM", "VISIT"}.isdisjoint(names)
    assert provider.get_variable_metadata("SU", "SUTRT").codelist == "SUBSTANCE USE"
    assert provider.get_variable_metadata("SU", "SUENRF").codelist == "SU END REFERENCE"


def test_su_valid_and_invalid_datasets_generate(tmp_path, monkeypatch):
    monkeypatch.setattr("pipeline.settings.csv_valid_dir", lambda _rule: tmp_path / "valid")
    monkeypatch.setattr("pipeline.settings.csv_invalid_dir", lambda _rule: tmp_path / "invalid")
    valid_path = ValidDatasetPipeline().run("SD0002", "SU")
    invalid_path = InvalidDatasetPipeline().run("SD0002", "SU")

    with valid_path.open(newline="", encoding="utf-8") as handle:
        valid_rows = list(csv.DictReader(handle))
    with invalid_path.open(newline="", encoding="utf-8") as handle:
        invalid_rows = list(csv.DictReader(handle))

    substances = {
        record["reported_name"]: record
        for record in TerminologyRepository().load_records("SUBSTANCE USE")
    }
    end_references = set(TerminologyRepository().load("SU END REFERENCE"))
    assert valid_rows and invalid_rows
    assert all(row["STUDYID"] and row["DOMAIN"] == "SU" and row["USUBJID"] for row in valid_rows)
    assert all(row["SUSEQ"] and row["SUTRT"] in substances for row in valid_rows)
    assert all(row["SUDECOD"] == substances[row["SUTRT"]]["standardized_name"] for row in valid_rows)
    assert all(row["SUCAT"] == substances[row["SUTRT"]]["category"] for row in valid_rows)
    assert all(row["SUDOSU"] == substances[row["SUTRT"]]["consumption_unit"] for row in valid_rows)
    assert all(row["SUDOSFRQ"] == substances[row["SUTRT"]]["frequency"] for row in valid_rows)
    assert all(row["SUPRESP"] in {"Y", "N"} and row["SUOCCUR"] in {"Y", "N"} for row in valid_rows)
    assert all(row["SUSTAT"] == "NOT DONE" and row["EPOCH"] for row in valid_rows)
    assert all(datetime.fromisoformat(row[name]) for row in valid_rows for name in ("SUSTDTC", "SUENDTC"))
    assert all(row["SUSTDY"] and row["SUENDY"] and row["SUDUR"].startswith("P") for row in valid_rows)
    assert all(row["SUENRF"] in end_references for row in valid_rows)
    required = ("STUDYID", "DOMAIN", "USUBJID", "SUSEQ", "SUTRT")
    assert any(not row[name] for row in invalid_rows for name in required)
