"""Focused NV terminology, metadata, and pipeline tests."""

import csv
from datetime import datetime

from dataset_generation.config.terminology.repository import TerminologyRepository
from dataset_generation.generators.codelist_generator import CodelistGenerator
from dataset_generation.config.metadata.providers.yaml_provider import YamlMetadataProvider
from dataset_generation.pipeline import InvalidDatasetPipeline, ValidDatasetPipeline
from dataset_generation.tests.conftest import make_variable


def test_nv_fields_resolve_from_one_configured_imaging_record(study_config):
    generator = CodelistGenerator()
    records = TerminologyRepository().load_records("NERVOUS SYSTEM TEST")
    mapping = {
        "FOCID": "focus_identifier",
        "NVGRPID": "group_identifier",
        "NVREFID": "reference_identifier",
        "NVLNKID": "link_identifier",
        "NVLNKGRP": "link_group",
        "NVTESTCD": "code",
        "NVTEST": "name",
        "NVCAT": "category",
        "NVSCAT": "subcategory",
        "NVORRES": "original_result",
        "NVORRESU": "unit",
        "NVSTRESC": "standardized_result",
        "NVSTRESN": "standardized_numeric_result",
        "NVSTRESU": "unit",
        "NVLOC": "location",
        "NVLAT": "laterality",
        "NVDIR": "directionality",
        "NVMETHOD": "method",
    }
    for subject_num, record in enumerate(records, start=1):
        for variable_name, field_name in mapping.items():
            value = generator.generate(
                make_variable(variable_name, codelist="NERVOUS SYSTEM TEST", domain="NV"),
                study_config,
                "NV",
                subject_num,
            )
            assert value == record[field_name]


def test_nv_metadata_contains_current_imaging_findings_fields():
    provider = YamlMetadataProvider()
    names = set(provider.get_domain_variables("NV"))
    assert {
        "FOCID", "NVSEQ", "NVGRPID", "NVREFID", "NVLNKID", "NVLNKGRP",
        "NVTESTCD", "NVTEST", "NVORRES", "NVORRESU", "NVSTRESC",
        "NVSTRESN", "NVSTRESU", "NVLOC", "NVDIR", "NVMETHOD",
        "VISITNUM", "VISIT", "VISITDY", "EPOCH", "NVDTC", "NVDY",
    } <= names
    assert "SPDEVID" not in names
    assert provider.get_variable_metadata("NV", "NVTESTCD").codelist == "NERVOUS SYSTEM TEST"
    assert provider.get_variable_metadata("NV", "STUDYID").codelist is None


def test_nv_valid_and_invalid_datasets_generate(tmp_path, monkeypatch):
    monkeypatch.setattr("pipeline.settings.csv_valid_dir", lambda _rule: tmp_path / "valid")
    monkeypatch.setattr("pipeline.settings.csv_invalid_dir", lambda _rule: tmp_path / "invalid")
    valid_path = ValidDatasetPipeline().run("SD0002", "NV")
    invalid_path = InvalidDatasetPipeline().run("SD0002", "NV")

    with valid_path.open(newline="", encoding="utf-8") as handle:
        valid_rows = list(csv.DictReader(handle))
    with invalid_path.open(newline="", encoding="utf-8") as handle:
        invalid_rows = list(csv.DictReader(handle))

    records = {record["code"]: record for record in TerminologyRepository().load_records("NERVOUS SYSTEM TEST")}
    assert valid_rows and invalid_rows
    assert all(row["STUDYID"] and row["DOMAIN"] == "NV" and row["USUBJID"] for row in valid_rows)
    assert all(row["NVSEQ"] and row["NVTESTCD"] in records for row in valid_rows)
    assert all(row["NVTEST"] == records[row["NVTESTCD"]]["name"] for row in valid_rows)
    assert all(row["NVREFID"] == records[row["NVTESTCD"]]["reference_identifier"] for row in valid_rows)
    assert all(row["NVLNKID"] == records[row["NVTESTCD"]]["link_identifier"] for row in valid_rows)
    assert all(row["NVSTRESC"] == records[row["NVTESTCD"]]["standardized_result"] for row in valid_rows)
    assert all(float(row["NVSTRESN"]) == records[row["NVTESTCD"]]["standardized_numeric_result"] for row in valid_rows)
    assert all(row["NVLOC"] == records[row["NVTESTCD"]]["location"] for row in valid_rows)
    assert all(row["NVDIR"] == records[row["NVTESTCD"]]["directionality"] for row in valid_rows)
    assert all(row["NVMETHOD"] == records[row["NVTESTCD"]]["method"] for row in valid_rows)
    assert all(row["VISITNUM"] and row["VISIT"] and row["EPOCH"] and row["NVDY"] for row in valid_rows)
    assert all(datetime.fromisoformat(row["NVDTC"]) for row in valid_rows)
    required = ("STUDYID", "DOMAIN", "USUBJID", "NVSEQ", "NVTESTCD", "NVTEST")
    assert any(not row[name] for row in invalid_rows for name in required)
