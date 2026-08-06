"""Focused MK terminology, metadata, and pipeline tests."""

import csv
from datetime import datetime

from dataset_generation.config.terminology.repository import TerminologyRepository
from dataset_generation.generators.codelist_generator import CodelistGenerator
from dataset_generation.config.metadata.providers.yaml_provider import YamlMetadataProvider
from dataset_generation.pipeline import InvalidDatasetPipeline, ValidDatasetPipeline
from dataset_generation.tests.conftest import make_variable


def test_mk_fields_resolve_from_one_configured_assessment_record(study_config):
    generator = CodelistGenerator()
    records = TerminologyRepository().load_records("MUSCULOSKELETAL TEST")
    mapping = {
        "MKGRPID": "group_identifier",
        "MKREFID": "reference_identifier",
        "MKTESTCD": "code",
        "MKTEST": "name",
        "MKCAT": "category",
        "MKSCAT": "subcategory",
        "MKPOS": "position",
        "MKORRES": "original_result",
        "MKORRESU": "unit",
        "MKSTRESC": "standardized_result",
        "MKSTRESN": "standardized_numeric_result",
        "MKSTRESU": "unit",
        "MKSTAT": "status",
        "MKREASND": "reason_not_done",
        "MKLOC": "location",
        "MKLAT": "laterality",
        "MKDIR": "directionality",
        "MKMETHOD": "method",
    }
    for subject_num, record in enumerate(records, start=1):
        for variable_name, field_name in mapping.items():
            value = generator.generate(
                make_variable(variable_name, codelist="MUSCULOSKELETAL TEST", domain="MK"),
                study_config,
                "MK",
                subject_num,
            )
            assert value == record[field_name]


def test_mk_metadata_contains_complete_assessment_and_timing_fields():
    provider = YamlMetadataProvider()
    names = set(provider.get_domain_variables("MK"))
    assert {
        "MKSEQ", "MKGRPID", "MKREFID", "MKTESTCD", "MKTEST", "MKORRES",
        "MKSTRESC", "MKSTRESN", "MKSTAT", "MKREASND", "MKLOC", "MKLAT",
        "MKMETHOD", "MKLOBXFL", "MKBLFL", "MKDRVFL", "VISITNUM", "VISIT",
        "VISITDY", "EPOCH", "MKDTC", "MKDY", "MKTPT", "MKTPTNUM",
        "MKELTM", "MKTPTREF", "MKRFTDTC",
    } <= names
    assert provider.get_variable_metadata("MK", "MKTESTCD").codelist == "MUSCULOSKELETAL TEST"
    assert provider.get_variable_metadata("MK", "STUDYID").codelist is None


def test_mk_valid_and_invalid_datasets_generate(tmp_path, monkeypatch):
    monkeypatch.setattr("pipeline.settings.csv_valid_dir", lambda _rule: tmp_path / "valid")
    monkeypatch.setattr("pipeline.settings.csv_invalid_dir", lambda _rule: tmp_path / "invalid")
    valid_path = ValidDatasetPipeline().run("SD0002", "MK")
    invalid_path = InvalidDatasetPipeline().run("SD0002", "MK")

    with valid_path.open(newline="", encoding="utf-8") as handle:
        valid_rows = list(csv.DictReader(handle))
    with invalid_path.open(newline="", encoding="utf-8") as handle:
        invalid_rows = list(csv.DictReader(handle))

    records = {record["code"]: record for record in TerminologyRepository().load_records("MUSCULOSKELETAL TEST")}
    assert valid_rows and invalid_rows
    assert all(row["STUDYID"] and row["DOMAIN"] == "MK" and row["USUBJID"] for row in valid_rows)
    assert all(row["MKSEQ"] and row["MKTESTCD"] in records for row in valid_rows)
    assert all(row["MKTEST"] == records[row["MKTESTCD"]]["name"] for row in valid_rows)
    assert all(row["MKLOC"] == records[row["MKTESTCD"]]["location"] for row in valid_rows)
    assert all(row["MKMETHOD"] == records[row["MKTESTCD"]]["method"] for row in valid_rows)
    completed = [row for row in valid_rows if records[row["MKTESTCD"]]["status"] is None]
    not_done = [row for row in valid_rows if records[row["MKTESTCD"]]["status"] == "NOT DONE"]
    assert completed and all(
        row["MKORRES"] and row["MKSTRESC"] and row["MKSTRESN"] and not row["MKSTAT"] and not row["MKREASND"]
        for row in completed
    )
    assert not_done and all(
        not row["MKORRES"] and not row["MKSTRESC"] and not row["MKSTRESN"]
        and row["MKSTAT"] == "NOT DONE" and row["MKREASND"]
        for row in not_done
    )
    assert all(row["VISITNUM"] and row["VISIT"] and row["EPOCH"] and row["MKDY"] for row in valid_rows)
    assert all(datetime.fromisoformat(row["MKDTC"]) for row in valid_rows)
    required = ("STUDYID", "DOMAIN", "USUBJID", "MKSEQ", "MKTESTCD", "MKTEST")
    assert any(not row[name] for row in invalid_rows for name in required)
