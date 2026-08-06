"""Focused RP terminology, metadata, and pipeline tests."""

import csv
from datetime import datetime

from dataset_generation.config.terminology.repository import TerminologyRepository
from dataset_generation.generators.codelist_generator import CodelistGenerator
from dataset_generation.config.metadata.providers.yaml_provider import YamlMetadataProvider
from dataset_generation.pipeline import InvalidDatasetPipeline, ValidDatasetPipeline
from dataset_generation.tests.conftest import make_variable


def test_rp_fields_resolve_from_one_configured_reproductive_record(study_config):
    generator = CodelistGenerator()
    records = TerminologyRepository().load_records("REPRODUCTIVE TEST")
    mapping = {
        "RPGRPID": "group_identifier", "RPREFID": "reference_identifier",
        "RPLNKID": "link_identifier", "RPLNKGRP": "link_group",
        "RPTESTCD": "code", "RPTEST": "name", "RPCAT": "category",
        "RPSCAT": "subcategory", "RPORRES": "original_result",
        "RPORRESU": "unit", "RPSTRESC": "standardized_result",
        "RPSTRESN": "standardized_numeric_result", "RPSTRESU": "standardized_unit",
        "RPSTAT": "status", "RPREASND": "reason_not_done", "RPDUR": "duration",
        "RPTPT": "time_point", "RPTPTNUM": "time_point_number",
        "RPELTM": "elapsed_time", "RPTPTREF": "time_point_reference",
    }
    for subject_num, record in enumerate(records, start=1):
        for variable_name, field_name in mapping.items():
            value = generator.generate(
                make_variable(variable_name, codelist="REPRODUCTIVE TEST", domain="RP"),
                study_config, "RP", subject_num,
            )
            assert value == record[field_name]


def test_rp_metadata_contains_complete_reproductive_findings_fields():
    provider = YamlMetadataProvider()
    names = set(provider.get_domain_variables("RP"))
    assert {
        "RPSEQ", "RPTESTCD", "RPTEST", "RPORRES", "RPORRESU", "RPSTRESC",
        "RPSTRESN", "RPSTRESU", "RPSTAT", "RPREASND", "RPDUR", "RPBLFL",
        "VISITNUM", "VISIT", "VISITDY", "EPOCH", "RPDTC", "RPDY",
    } <= names
    assert provider.get_variable_metadata("RP", "RPTESTCD").codelist == "REPRODUCTIVE TEST"
    assert provider.get_variable_metadata("RP", "STUDYID").codelist is None


def test_rp_valid_and_invalid_datasets_generate(tmp_path, monkeypatch):
    monkeypatch.setattr("pipeline.settings.csv_valid_dir", lambda _rule: tmp_path / "valid")
    monkeypatch.setattr("pipeline.settings.csv_invalid_dir", lambda _rule: tmp_path / "invalid")
    valid_path = ValidDatasetPipeline().run("SD0002", "RP")
    invalid_path = InvalidDatasetPipeline().run("SD0002", "RP")

    with valid_path.open(newline="", encoding="utf-8") as handle:
        valid_rows = list(csv.DictReader(handle))
    with invalid_path.open(newline="", encoding="utf-8") as handle:
        invalid_rows = list(csv.DictReader(handle))

    records = {record["code"]: record for record in TerminologyRepository().load_records("REPRODUCTIVE TEST")}
    assert valid_rows and invalid_rows
    assert all(row["STUDYID"] and row["DOMAIN"] == "RP" and row["USUBJID"] for row in valid_rows)
    assert all(row["RPSEQ"] and row["RPTESTCD"] in records for row in valid_rows)
    assert all(row["RPTEST"] == records[row["RPTESTCD"]]["name"] for row in valid_rows)
    assert all(row["RPSTRESC"] == records[row["RPTESTCD"]]["standardized_result"] for row in valid_rows)
    assert {"PREGN", "BRTHLVN", "INABORTN", "SPABORTN", "MENOSTAT", "MENARAGE", "BCMETHOD", "CHILDPOT", "PREGST", "MENOAGE"} == {row["RPTESTCD"] for row in valid_rows}
    numeric_codes = {"PREGN", "BRTHLVN", "INABORTN", "SPABORTN", "MENARAGE", "MENOAGE"}
    assert all(float(row["RPSTRESN"]) == records[row["RPTESTCD"]]["standardized_numeric_result"] for row in valid_rows if row["RPTESTCD"] in numeric_codes)
    assert all(not row["RPSTRESN"] for row in valid_rows if row["RPTESTCD"] not in numeric_codes)
    assert all(row["VISITNUM"] and row["VISIT"] and row["EPOCH"] and row["RPDY"] for row in valid_rows)
    assert all(datetime.fromisoformat(row["RPDTC"]) for row in valid_rows)
    required = ("STUDYID", "DOMAIN", "USUBJID", "RPSEQ", "RPTESTCD", "RPTEST")
    assert any(not row[name] for row in invalid_rows for name in required)
