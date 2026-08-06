"""Focused TR terminology, metadata, and pipeline tests."""

import csv
from datetime import datetime

from dataset_generation.config.terminology.repository import TerminologyRepository
from dataset_generation.generators.codelist_generator import CodelistGenerator
from dataset_generation.config.metadata.providers.yaml_provider import YamlMetadataProvider
from dataset_generation.pipeline import InvalidDatasetPipeline, ValidDatasetPipeline
from dataset_generation.tests.conftest import make_variable


def test_tr_fields_resolve_from_one_configured_tumor_record(study_config):
    generator = CodelistGenerator()
    records = TerminologyRepository().load_records("TUMOR ASSESSMENT")
    mapping = {
        "TRGRPID": "group_identifier", "TRREFID": "reference_identifier",
        "TRLNKID": "link_identifier", "TRLNKGRP": "link_group",
        "TRTESTCD": "code", "TRTEST": "name", "TRORRES": "original_result",
        "TRORRESU": "original_unit", "TRSTRESC": "standardized_result",
        "TRSTRESN": "standardized_numeric_result", "TRSTRESU": "standardized_unit",
        "TRSTAT": "status", "TRREASND": "reason_not_done", "TRNAM": "vendor",
        "TRMETHOD": "method", "TREVAL": "evaluator",
        "TREVALID": "evaluator_identifier", "TRACPTFL": "accepted_flag",
    }
    for subject_num, record in enumerate(records, start=1):
        for variable_name, field_name in mapping.items():
            value = generator.generate(
                make_variable(variable_name, codelist="TUMOR ASSESSMENT", domain="TR"),
                study_config, "TR", subject_num,
            )
            assert value == record[field_name]


def test_tr_metadata_contains_complete_tumor_findings_fields():
    provider = YamlMetadataProvider()
    names = set(provider.get_domain_variables("TR"))
    assert {
        "TRSEQ", "TRGRPID", "TRLNKGRP", "TRLNKID", "TRTESTCD", "TRTEST",
        "TRORRES", "TRORRESU", "TRSTRESC", "TRSTRESN", "TRSTRESU",
        "TRSTAT", "TRREASND", "TRMETHOD", "TREVAL", "VISITNUM", "VISIT",
        "VISITDY", "EPOCH", "TRDTC", "TRDY",
    } <= names
    assert provider.get_variable_metadata("TR", "TRTESTCD").codelist == "TUMOR ASSESSMENT"
    assert provider.get_variable_metadata("TR", "STUDYID").codelist is None


def test_tr_valid_and_invalid_datasets_generate(tmp_path, monkeypatch):
    monkeypatch.setattr("pipeline.settings.csv_valid_dir", lambda _rule: tmp_path / "valid")
    monkeypatch.setattr("pipeline.settings.csv_invalid_dir", lambda _rule: tmp_path / "invalid")
    valid_path = ValidDatasetPipeline().run("SD0002", "TR")
    invalid_path = InvalidDatasetPipeline().run("SD0002", "TR")

    with valid_path.open(newline="", encoding="utf-8") as handle:
        valid_rows = list(csv.DictReader(handle))
    with invalid_path.open(newline="", encoding="utf-8") as handle:
        invalid_rows = list(csv.DictReader(handle))

    records = TerminologyRepository().load_records("TUMOR ASSESSMENT")
    configured = {(record["code"], record["link_identifier"]): record for record in records}
    assert valid_rows and invalid_rows
    assert all(row["STUDYID"] and row["DOMAIN"] == "TR" and row["USUBJID"] for row in valid_rows)
    assert all(row["TRSEQ"] and (row["TRTESTCD"], row["TRLNKID"]) in configured for row in valid_rows)
    assert all(row["TRTEST"] == configured[(row["TRTESTCD"], row["TRLNKID"])]["name"] for row in valid_rows)
    assert {"DIAMETER", "SUMDIAM", "TUMSTATE", "SUMNLD"} == {row["TRTESTCD"] for row in valid_rows}
    quantitative = [row for row in valid_rows if row["TRTESTCD"] != "TUMSTATE"]
    qualitative = [row for row in valid_rows if row["TRTESTCD"] == "TUMSTATE"]
    assert all(float(row["TRSTRESN"]) == configured[(row["TRTESTCD"], row["TRLNKID"])]["standardized_numeric_result"] for row in quantitative)
    assert all(row["TRORRESU"] == row["TRSTRESU"] == "mm" for row in quantitative)
    assert all(row["TRSTRESC"] == "PRESENT" and not row["TRSTRESN"] and not row["TRSTRESU"] for row in qualitative)
    assert all(row["TRLNKGRP"] == "RESPONSE-GROUP-01" and row["TREVAL"] == "INDEPENDENT ASSESSOR" for row in valid_rows)
    assert all(row["VISITNUM"] and row["VISIT"] and row["EPOCH"] and row["TRDY"] for row in valid_rows)
    assert all(datetime.fromisoformat(row["TRDTC"]) for row in valid_rows)
    required = ("STUDYID", "DOMAIN", "USUBJID", "TRSEQ", "TRTESTCD", "TRTEST")
    assert any(not row[name] for row in invalid_rows for name in required)
