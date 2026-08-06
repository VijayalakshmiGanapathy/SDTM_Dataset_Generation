"""Focused OE terminology, metadata, and pipeline tests."""

import csv
from datetime import datetime

from dataset_generation.config.terminology.repository import TerminologyRepository
from dataset_generation.generators.codelist_generator import CodelistGenerator
from dataset_generation.config.metadata.providers.yaml_provider import YamlMetadataProvider
from dataset_generation.pipeline import InvalidDatasetPipeline, ValidDatasetPipeline
from dataset_generation.tests.conftest import make_variable


def test_oe_fields_resolve_from_one_configured_ophthalmic_record(study_config):
    generator = CodelistGenerator()
    records = TerminologyRepository().load_records("OPHTHALMIC TEST")
    mapping = {
        "FOCID": "focus_identifier", "OEGRPID": "group_identifier",
        "OELNKID": "link_identifier", "OELNKGRP": "link_group",
        "OETESTCD": "code", "OETEST": "name", "OETSTDTL": "detail",
        "OECAT": "category", "OESCAT": "subcategory",
        "OEORRES": "original_result", "OEORRESU": "original_unit",
        "OEORNRLO": "original_lower_limit", "OEORNRHI": "original_upper_limit",
        "OESTRESC": "standardized_result", "OESTRESN": "standardized_numeric_result",
        "OESTRESU": "standardized_unit", "OESTNRLO": "standardized_lower_limit",
        "OESTNRHI": "standardized_upper_limit", "OESTNRC": "standard_character_range",
        "OENRIND": "reference_indicator", "OERESCAT": "result_category",
        "OESTAT": "status", "OEREASND": "reason_not_done",
        "OEXFN": "external_file_path", "OELOC": "location", "OELAT": "laterality",
        "OEDIR": "directionality", "OEPORTOT": "portion", "OEMETHOD": "method",
        "OEEVAL": "evaluator", "OEEVALID": "evaluator_identifier",
    }
    for subject_num, record in enumerate(records, start=1):
        for variable_name, field_name in mapping.items():
            value = generator.generate(
                make_variable(variable_name, codelist="OPHTHALMIC TEST", domain="OE"),
                study_config, "OE", subject_num,
            )
            assert value == record[field_name]


def test_oe_metadata_contains_current_ophthalmic_findings_fields():
    provider = YamlMetadataProvider()
    names = set(provider.get_domain_variables("OE"))
    assert {
        "FOCID", "OESEQ", "OETESTCD", "OETEST", "OEORRES", "OESTRESC",
        "OELOC", "OELAT", "OEDIR", "OEMETHOD", "OEEVAL", "OENRIND",
        "OERESCAT", "VISITNUM", "VISIT", "EPOCH", "OEDTC", "OEDY",
    } <= names
    assert {"OECLSIG", "OEECLSIG"}.isdisjoint(names)
    assert provider.get_variable_metadata("OE", "OETESTCD").codelist == "OPHTHALMIC TEST"
    assert provider.get_variable_metadata("OE", "STUDYID").codelist is None


def test_oe_valid_and_invalid_datasets_generate(tmp_path, monkeypatch):
    monkeypatch.setattr("pipeline.settings.csv_valid_dir", lambda _rule: tmp_path / "valid")
    monkeypatch.setattr("pipeline.settings.csv_invalid_dir", lambda _rule: tmp_path / "invalid")
    valid_path = ValidDatasetPipeline().run("SD0002", "OE")
    invalid_path = InvalidDatasetPipeline().run("SD0002", "OE")

    with valid_path.open(newline="", encoding="utf-8") as handle:
        valid_rows = list(csv.DictReader(handle))
    with invalid_path.open(newline="", encoding="utf-8") as handle:
        invalid_rows = list(csv.DictReader(handle))

    records = {record["code"]: record for record in TerminologyRepository().load_records("OPHTHALMIC TEST")}
    assert valid_rows and invalid_rows
    assert all(row["STUDYID"] and row["DOMAIN"] == "OE" and row["USUBJID"] for row in valid_rows)
    assert all(row["OESEQ"] and row["OETESTCD"] in records for row in valid_rows)
    assert all(row["OETEST"] == records[row["OETESTCD"]]["name"] for row in valid_rows)
    assert all(row["OESTRESC"] == records[row["OETESTCD"]]["standardized_result"] for row in valid_rows)
    assert all(not row["OESTRESN"] and not row["OESTRESU"] for row in valid_rows)
    assert all(row["OELOC"] == records[row["OETESTCD"]]["location"] for row in valid_rows)
    assert all(row["OELAT"] == records[row["OETESTCD"]]["laterality"] for row in valid_rows)
    assert all(row["OEDIR"] == records[row["OETESTCD"]]["directionality"] for row in valid_rows)
    assert all(row["OEMETHOD"] == records[row["OETESTCD"]]["method"] for row in valid_rows)
    assert all(row["OEEVAL"] == records[row["OETESTCD"]]["evaluator"] for row in valid_rows)
    assert all(row["OENRIND"] == "NORMAL" and row["OERESCAT"] == "NORMAL" for row in valid_rows)
    assert all(row["VISITNUM"] and row["VISIT"] and row["EPOCH"] and row["OEDY"] for row in valid_rows)
    assert all(datetime.fromisoformat(row["OEDTC"]) for row in valid_rows)
    required = ("STUDYID", "DOMAIN", "USUBJID", "OESEQ", "OETESTCD", "OETEST")
    assert any(not row[name] for row in invalid_rows for name in required)
