"""Focused UR terminology, metadata, and pipeline tests."""

import csv
from datetime import datetime

from dataset_generation.config.terminology.repository import TerminologyRepository
from dataset_generation.generators.codelist_generator import CodelistGenerator
from dataset_generation.config.metadata.providers.yaml_provider import YamlMetadataProvider
from dataset_generation.pipeline import InvalidDatasetPipeline, ValidDatasetPipeline
from dataset_generation.tests.conftest import make_variable


def test_ur_fields_resolve_from_one_configured_urinary_record(study_config):
    generator = CodelistGenerator()
    records = TerminologyRepository().load_records("URINARY TEST")
    mapping = {
        "URGRPID": "group_identifier", "URREFID": "reference_identifier",
        "URLNKID": "link_identifier", "URLNKGRP": "link_group",
        "URTESTCD": "code", "URTEST": "name", "URTSTDTL": "detail",
        "URCAT": "category", "URSCAT": "subcategory", "URORRES": "original_result",
        "URORRESU": "original_unit", "URSTRESC": "standardized_result",
        "URSTRESN": "standardized_numeric_result", "URSTRESU": "standardized_unit",
        "URRESCAT": "result_category", "URSTAT": "status",
        "URREASND": "reason_not_done", "URLOC": "location", "URLAT": "laterality",
        "URDIR": "directionality", "URMETHOD": "method", "UREVAL": "evaluator",
        "UREVALID": "evaluator_identifier", "URTPT": "time_point",
        "URTPTNUM": "time_point_number", "URELTM": "elapsed_time",
        "URTPTREF": "time_point_reference",
    }
    for subject_num, record in enumerate(records, start=1):
        for variable_name, field_name in mapping.items():
            value = generator.generate(
                make_variable(variable_name, codelist="URINARY TEST", domain="UR"),
                study_config, "UR", subject_num,
            )
            assert value == record[field_name]


def test_ur_metadata_contains_complete_urinary_findings_fields():
    provider = YamlMetadataProvider()
    names = set(provider.get_domain_variables("UR"))
    assert {
        "URSEQ", "URTESTCD", "URTEST", "URORRES", "URORRESU", "URSTRESC",
        "URSTRESN", "URSTRESU", "URLOC", "URLAT", "URDIR", "URMETHOD",
        "VISITNUM", "VISIT", "VISITDY", "EPOCH", "URDTC", "URDY",
    } <= names
    assert provider.get_variable_metadata("UR", "URTESTCD").codelist == "URINARY TEST"
    assert provider.get_variable_metadata("UR", "STUDYID").codelist is None


def test_ur_valid_and_invalid_datasets_generate(tmp_path, monkeypatch):
    monkeypatch.setattr("pipeline.settings.csv_valid_dir", lambda _rule: tmp_path / "valid")
    monkeypatch.setattr("pipeline.settings.csv_invalid_dir", lambda _rule: tmp_path / "invalid")
    valid_path = ValidDatasetPipeline().run("SD0002", "UR")
    invalid_path = InvalidDatasetPipeline().run("SD0002", "UR")

    with valid_path.open(newline="", encoding="utf-8") as handle:
        valid_rows = list(csv.DictReader(handle))
    with invalid_path.open(newline="", encoding="utf-8") as handle:
        invalid_rows = list(csv.DictReader(handle))

    records = {record["code"]: record for record in TerminologyRepository().load_records("URINARY TEST")}
    assert valid_rows and invalid_rows
    assert all(row["STUDYID"] and row["DOMAIN"] == "UR" and row["USUBJID"] for row in valid_rows)
    assert all(row["URSEQ"] and row["URTESTCD"] in records for row in valid_rows)
    assert all(row["URTEST"] == records[row["URTESTCD"]]["name"] for row in valid_rows)
    assert {"LENGTH", "RNLANUM", "RNLVNUM", "HEMAIN", "SGDMGIND"} == {row["URTESTCD"] for row in valid_rows}
    length_rows = [row for row in valid_rows if row["URTESTCD"] == "LENGTH"]
    assert all(float(row["URSTRESN"]) == 114 and row["URORRESU"] == "cm" and row["URSTRESU"] == "mm" for row in length_rows)
    count_rows = [row for row in valid_rows if row["URTESTCD"] in {"RNLANUM", "RNLVNUM"}]
    assert all(row["URSTRESN"] and not row["URSTRESU"] for row in count_rows)
    indicator_rows = [row for row in valid_rows if row["URTESTCD"] in {"HEMAIN", "SGDMGIND"}]
    assert all(row["URSTRESC"] in {"Y", "N"} and not row["URSTRESN"] and not row["URSTRESU"] for row in indicator_rows)
    assert all(row["URLOC"] and row["URLAT"] == "LEFT" and row["URMETHOD"] for row in valid_rows)
    assert all(row["VISITNUM"] and row["VISIT"] and row["EPOCH"] and row["URDY"] for row in valid_rows)
    assert all(datetime.fromisoformat(row["URDTC"]) for row in valid_rows)
    required = ("STUDYID", "DOMAIN", "USUBJID", "URSEQ", "URTESTCD", "URTEST")
    assert any(not row[name] for row in invalid_rows for name in required)
