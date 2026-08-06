"""Focused RS terminology, metadata, and pipeline tests."""

import csv
from datetime import datetime

from dataset_generation.config.terminology.repository import TerminologyRepository
from dataset_generation.generators.codelist_generator import CodelistGenerator
from dataset_generation.config.metadata.providers.yaml_provider import YamlMetadataProvider
from dataset_generation.pipeline import InvalidDatasetPipeline, ValidDatasetPipeline
from dataset_generation.tests.conftest import make_variable


def test_rs_fields_resolve_from_one_configured_response_record(study_config):
    generator = CodelistGenerator()
    records = TerminologyRepository().load_records("RESPONSE ASSESSMENT")
    mapping = {
        "RSGRPID": "group_identifier", "RSREFID": "reference_identifier",
        "RSLNKID": "link_identifier", "RSLNKGRP": "link_group",
        "RSTESTCD": "code", "RSTEST": "name", "RSCAT": "category",
        "RSSCAT": "subcategory", "RSORRES": "original_result",
        "RSORRESU": "unit", "RSSTRESC": "standardized_result",
        "RSSTRESN": "standardized_numeric_result", "RSSTRESU": "standardized_unit",
        "RSSTAT": "status", "RSREASND": "reason_not_done", "RSNAM": "vendor",
        "RSMETHOD": "method", "RSEVAL": "evaluator",
        "RSEVALID": "evaluator_identifier", "RSACPTFL": "accepted_flag",
        "RSTPT": "time_point", "RSTPTNUM": "time_point_number",
        "RSELTM": "elapsed_time", "RSTPTREF": "time_point_reference",
        "RSEVLINT": "evaluation_interval", "RSEVINTX": "evaluation_interval_text",
        "RSSTRTPT": "start_relative", "RSSTTPT": "start_reference",
        "RSENRTPT": "end_relative", "RSENTPT": "end_reference",
    }
    for subject_num, record in enumerate(records, start=1):
        for variable_name, field_name in mapping.items():
            value = generator.generate(
                make_variable(variable_name, codelist="RESPONSE ASSESSMENT", domain="RS"),
                study_config, "RS", subject_num,
            )
            assert value == record[field_name]


def test_rs_metadata_contains_complete_response_findings_fields():
    provider = YamlMetadataProvider()
    names = set(provider.get_domain_variables("RS"))
    assert {
        "RSSEQ", "RSLNKGRP", "RSTESTCD", "RSTEST", "RSCAT", "RSORRES",
        "RSSTRESC", "RSNAM", "RSEVAL", "RSEVALID", "RSACPTFL",
        "VISITNUM", "VISIT", "VISITDY", "EPOCH", "RSDTC", "RSDY",
    } <= names
    assert provider.get_variable_metadata("RS", "RSTESTCD").codelist == "RESPONSE ASSESSMENT"
    assert provider.get_variable_metadata("RS", "STUDYID").codelist is None


def test_rs_valid_and_invalid_datasets_generate(tmp_path, monkeypatch):
    monkeypatch.setattr("pipeline.settings.csv_valid_dir", lambda _rule: tmp_path / "valid")
    monkeypatch.setattr("pipeline.settings.csv_invalid_dir", lambda _rule: tmp_path / "invalid")
    valid_path = ValidDatasetPipeline().run("SD0002", "RS")
    invalid_path = InvalidDatasetPipeline().run("SD0002", "RS")

    with valid_path.open(newline="", encoding="utf-8") as handle:
        valid_rows = list(csv.DictReader(handle))
    with invalid_path.open(newline="", encoding="utf-8") as handle:
        invalid_rows = list(csv.DictReader(handle))

    records = {record["code"]: record for record in TerminologyRepository().load_records("RESPONSE ASSESSMENT")}
    assert valid_rows and invalid_rows
    assert all(row["STUDYID"] and row["DOMAIN"] == "RS" and row["USUBJID"] for row in valid_rows)
    assert all(row["RSSEQ"] and row["RSTESTCD"] in records for row in valid_rows)
    assert all(row["RSTEST"] == records[row["RSTESTCD"]]["name"] for row in valid_rows)
    assert all(row["RSSTRESC"] == records[row["RSTESTCD"]]["standardized_result"] for row in valid_rows)
    assert {"TRGRESP", "NTRGRESP", "NEWLPROG", "OVRLRESP"} == {row["RSTESTCD"] for row in valid_rows}
    assert all(row["RSCAT"] == "RECIST 1.1" and row["RSLNKGRP"] for row in valid_rows)
    assert all(row["RSNAM"] == "CENTRAL IMAGING REVIEW" for row in valid_rows)
    assert all(row["RSEVAL"] == "INDEPENDENT ASSESSOR" and row["RSEVALID"] for row in valid_rows)
    assert all(row["RSACPTFL"] == "Y" for row in valid_rows)
    assert all(row["VISITNUM"] and row["VISIT"] and row["EPOCH"] and row["RSDY"] for row in valid_rows)
    assert all(datetime.fromisoformat(row["RSDTC"]) for row in valid_rows)
    required = ("STUDYID", "DOMAIN", "USUBJID", "RSSEQ", "RSTESTCD", "RSTEST")
    assert any(not row[name] for row in invalid_rows for name in required)
