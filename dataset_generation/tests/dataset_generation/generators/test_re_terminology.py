"""Focused RE terminology, metadata, and pipeline tests."""

import csv
from datetime import datetime

from dataset_generation.config.terminology.repository import TerminologyRepository
from dataset_generation.generators.codelist_generator import CodelistGenerator
from dataset_generation.config.metadata.providers.yaml_provider import YamlMetadataProvider
from dataset_generation.pipeline import InvalidDatasetPipeline, ValidDatasetPipeline
from dataset_generation.tests.conftest import make_variable


def test_re_fields_resolve_from_one_configured_respiratory_record(study_config):
    generator = CodelistGenerator()
    records = TerminologyRepository().load_records("RESPIRATORY TEST")
    mapping = {
        "SPDEVID": "device_identifier", "REGRPID": "group_identifier",
        "REREFID": "reference_identifier", "RELNKID": "link_identifier",
        "RELNKGRP": "link_group", "RETESTCD": "code", "RETEST": "name",
        "RECAT": "category", "RESCAT": "subcategory", "REPOS": "position",
        "REORRES": "original_result", "REORRESU": "unit",
        "REORREF": "original_reference", "RESTRESC": "standardized_result",
        "RESTRESN": "standardized_numeric_result", "RESTRESU": "standardized_unit",
        "RESTREFC": "standardized_reference", "RESTREFN": "standardized_numeric_reference",
        "RESTAT": "status", "REREASND": "reason_not_done", "RELOC": "location",
        "RELAT": "laterality", "REDIR": "directionality", "REMETHOD": "method",
        "REEVAL": "evaluator", "REEVALID": "evaluator_identifier",
        "RETPT": "time_point", "RETPTNUM": "time_point_number",
        "REELTM": "elapsed_time", "RETPTREF": "time_point_reference",
    }
    for subject_num, record in enumerate(records, start=1):
        for variable_name, field_name in mapping.items():
            value = generator.generate(
                make_variable(variable_name, codelist="RESPIRATORY TEST", domain="RE"),
                study_config, "RE", subject_num,
            )
            assert value == record[field_name]


def test_re_metadata_contains_complete_respiratory_findings_fields():
    provider = YamlMetadataProvider()
    names = set(provider.get_domain_variables("RE"))
    assert {
        "SPDEVID", "RESEQ", "REGRPID", "REREFID", "RELNKID", "RETESTCD",
        "RETEST", "REORRES", "REORRESU", "REORREF", "RESTRESC",
        "RESTRESN", "RESTRESU", "RESTREFC", "RESTREFN", "RELOC", "REDIR",
        "REMETHOD", "VISITNUM", "VISIT", "VISITDY", "EPOCH", "REDTC", "REDY",
    } <= names
    assert provider.get_variable_metadata("RE", "RETESTCD").codelist == "RESPIRATORY TEST"
    assert provider.get_variable_metadata("RE", "STUDYID").codelist is None


def test_re_valid_and_invalid_datasets_generate(tmp_path, monkeypatch):
    monkeypatch.setattr("pipeline.settings.csv_valid_dir", lambda _rule: tmp_path / "valid")
    monkeypatch.setattr("pipeline.settings.csv_invalid_dir", lambda _rule: tmp_path / "invalid")
    valid_path = ValidDatasetPipeline().run("SD0002", "RE")
    invalid_path = InvalidDatasetPipeline().run("SD0002", "RE")

    with valid_path.open(newline="", encoding="utf-8") as handle:
        valid_rows = list(csv.DictReader(handle))
    with invalid_path.open(newline="", encoding="utf-8") as handle:
        invalid_rows = list(csv.DictReader(handle))

    records = {record["code"]: record for record in TerminologyRepository().load_records("RESPIRATORY TEST")}
    assert valid_rows and invalid_rows
    assert all(row["STUDYID"] and row["DOMAIN"] == "RE" and row["USUBJID"] for row in valid_rows)
    assert all(row["RESEQ"] and row["RETESTCD"] in records for row in valid_rows)
    assert all(row["RETEST"] == records[row["RETESTCD"]]["name"] for row in valid_rows)
    assert all(row["RESTRESC"] == records[row["RETESTCD"]]["standardized_result"] for row in valid_rows)
    assert all(float(row["RESTRESN"]) == records[row["RETESTCD"]]["standardized_numeric_result"] for row in valid_rows)
    assert all(row["RESTRESU"] == records[row["RETESTCD"]]["standardized_unit"] for row in valid_rows)
    assert all(float(row["RESTREFN"]) == records[row["RETESTCD"]]["standardized_numeric_reference"] for row in valid_rows)
    assert {"FEV1", "FVC", "FEV1FVC", "FVCPP", "PEF"} == {row["RETESTCD"] for row in valid_rows}
    assert all(row["SPDEVID"] and row["REMETHOD"] == "SPIROMETRY" for row in valid_rows)
    assert all(row["VISITNUM"] and row["VISIT"] and row["EPOCH"] and row["REDY"] for row in valid_rows)
    assert all(datetime.fromisoformat(row["REDTC"]) for row in valid_rows)
    required = ("STUDYID", "DOMAIN", "USUBJID", "RESEQ", "RETESTCD", "RETEST")
    assert any(not row[name] for row in invalid_rows for name in required)
