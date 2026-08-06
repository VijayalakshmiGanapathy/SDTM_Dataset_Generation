"""Focused MS terminology, metadata, and pipeline tests."""

import csv
from datetime import datetime

from dataset_generation.config.terminology.repository import TerminologyRepository
from dataset_generation.generators.codelist_generator import CodelistGenerator
from dataset_generation.config.metadata.providers.yaml_provider import YamlMetadataProvider
from dataset_generation.pipeline import InvalidDatasetPipeline, ValidDatasetPipeline
from dataset_generation.tests.conftest import make_variable


def test_ms_fields_resolve_from_one_configured_susceptibility_record(study_config):
    generator = CodelistGenerator()
    records = TerminologyRepository().load_records("MICROBIOLOGY SUSCEPTIBILITY")
    mapping = {
        "NHOID": "organism_identifier",
        "MSGRPID": "group_identifier",
        "MSREFID": "reference_identifier",
        "MSLNKID": "link_identifier",
        "MSTESTCD": "code",
        "MSTEST": "name",
        "MSAGENT": "agent",
        "MSCONC": "agent_concentration",
        "MSCONCU": "agent_concentration_unit",
        "MSTSTDTL": "detail",
        "MSCAT": "category",
        "MSSCAT": "subcategory",
        "MSORRES": "original_result",
        "MSORRESU": "original_unit",
        "MSSTRESC": "standardized_result",
        "MSSTRESN": "standardized_numeric_result",
        "MSSTRESU": "standardized_unit",
        "MSRESCAT": "result_category",
        "MSLOINC": "loinc",
        "MSNAM": "vendor",
        "MSSPEC": "specimen",
        "MSSPCCND": "specimen_condition",
        "MSLOC": "location",
        "MSLAT": "laterality",
        "MSDIR": "directionality",
        "MSMETHOD": "method",
        "MSANMETH": "analysis_method",
    }
    for subject_num, record in enumerate(records, start=1):
        for variable_name, field_name in mapping.items():
            value = generator.generate(
                make_variable(variable_name, codelist="MICROBIOLOGY SUSCEPTIBILITY", domain="MS"),
                study_config,
                "MS",
                subject_num,
            )
            assert value == record[field_name]


def test_ms_metadata_contains_susceptibility_and_timing_fields():
    provider = YamlMetadataProvider()
    names = set(provider.get_domain_variables("MS"))
    assert {
        "NHOID", "MSSEQ", "MSGRPID", "MSREFID", "MSLNKID", "MSTESTCD",
        "MSTEST", "MSAGENT", "MSCONC", "MSCONCU", "MSORRES", "MSORRESU",
        "MSSTRESC", "MSSTRESN", "MSSTRESU", "MSNAM", "MSMETHOD",
        "VISITNUM", "VISIT", "VISITDY", "EPOCH", "MSDTC", "MSDY",
    } <= names
    assert "MSLNKGRP" not in names
    assert provider.get_variable_metadata("MS", "MSTESTCD").codelist == (
        "MICROBIOLOGY SUSCEPTIBILITY"
    )
    assert provider.get_variable_metadata("MS", "STUDYID").codelist is None


def test_ms_valid_and_invalid_datasets_generate(tmp_path, monkeypatch):
    monkeypatch.setattr("pipeline.settings.csv_valid_dir", lambda _rule: tmp_path / "valid")
    monkeypatch.setattr("pipeline.settings.csv_invalid_dir", lambda _rule: tmp_path / "invalid")
    valid_path = ValidDatasetPipeline().run("SD0002", "MS")
    invalid_path = InvalidDatasetPipeline().run("SD0002", "MS")

    with valid_path.open(newline="", encoding="utf-8") as handle:
        valid_rows = list(csv.DictReader(handle))
    with invalid_path.open(newline="", encoding="utf-8") as handle:
        invalid_rows = list(csv.DictReader(handle))

    records = {
        record["code"]: record
        for record in TerminologyRepository().load_records("MICROBIOLOGY SUSCEPTIBILITY")
    }
    assert valid_rows and invalid_rows
    assert all(row["STUDYID"] and row["DOMAIN"] == "MS" and row["USUBJID"] for row in valid_rows)
    assert all(row["MSSEQ"] and row["MSTESTCD"] in records for row in valid_rows)
    assert all(row["MSTEST"] == records[row["MSTESTCD"]]["name"] for row in valid_rows)
    assert all(row["NHOID"] == records[row["MSTESTCD"]]["organism_identifier"] for row in valid_rows)
    assert all(row["MSAGENT"] == records[row["MSTESTCD"]]["agent"] for row in valid_rows)
    assert all(row["MSSTRESC"] == records[row["MSTESTCD"]]["standardized_result"] for row in valid_rows)
    quantitative = [row for row in valid_rows if records[row["MSTESTCD"]]["standardized_numeric_result"] is not None]
    qualitative = [row for row in valid_rows if records[row["MSTESTCD"]]["standardized_numeric_result"] is None]
    assert quantitative and all(row["MSSTRESN"] and row["MSSTRESU"] for row in quantitative)
    assert qualitative and all(
        row["MSSTRESC"] in {"SUSCEPTIBLE", "RESISTANT"}
        and not row["MSSTRESN"] and not row["MSSTRESU"]
        for row in qualitative
    )
    assert all(row["VISITNUM"] and row["VISIT"] and row["EPOCH"] and row["MSDY"] for row in valid_rows)
    assert all(datetime.fromisoformat(row["MSDTC"]) for row in valid_rows)
    required = ("STUDYID", "DOMAIN", "USUBJID", "MSSEQ", "MSTESTCD", "MSTEST")
    assert any(not row[name] for row in invalid_rows for name in required)
