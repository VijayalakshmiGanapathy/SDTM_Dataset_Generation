"""Focused TU terminology, metadata, and pipeline tests."""

import csv
from datetime import datetime

from dataset_generation.config.terminology.repository import TerminologyRepository
from dataset_generation.generators.codelist_generator import CodelistGenerator
from dataset_generation.config.metadata.providers.yaml_provider import YamlMetadataProvider
from dataset_generation.pipeline import InvalidDatasetPipeline, ValidDatasetPipeline
from dataset_generation.tests.conftest import make_variable


def test_tu_fields_resolve_from_one_configured_identification_record(study_config):
    generator = CodelistGenerator()
    records = TerminologyRepository().load_records("TUMOR IDENTIFICATION")
    mapping = {
        "TUGRPID": "group_identifier", "TUREFID": "reference_identifier",
        "TULNKID": "link_identifier", "TULNKGRP": "link_group",
        "TUTESTCD": "code", "TUTEST": "name", "TUORRES": "original_result",
        "TUSTRESC": "standardized_result", "TUNAM": "vendor",
        "TULOC": "location", "TULAT": "laterality", "TUDIR": "directionality",
        "TUPORTOT": "portion_totality", "TUMETHOD": "method",
        "TUEVAL": "evaluator", "TUEVALID": "evaluator_identifier",
        "TUACPTFL": "accepted_flag",
    }
    for subject_num, record in enumerate(records, start=1):
        for variable_name, field_name in mapping.items():
            value = generator.generate(
                make_variable(variable_name, codelist="TUMOR IDENTIFICATION", domain="TU"),
                study_config, "TU", subject_num,
            )
            assert value == record[field_name]


def test_tu_metadata_and_oncology_links_are_complete():
    provider = YamlMetadataProvider()
    names = set(provider.get_domain_variables("TU"))
    assert {
        "TUSEQ", "TUREFID", "TULNKID", "TULNKGRP", "TUTESTCD", "TUTEST",
        "TUORRES", "TUSTRESC", "TULOC", "TULAT", "TUDIR", "TUPORTOT",
        "TUMETHOD", "TUEVAL", "VISITNUM", "VISIT", "VISITDY", "EPOCH",
        "TUDTC", "TUDY",
    } <= names
    assert provider.get_variable_metadata("TU", "TUTESTCD").codelist == "TUMOR IDENTIFICATION"
    assert provider.get_variable_metadata("TU", "STUDYID").codelist is None
    tu_records = TerminologyRepository().load_records("TUMOR IDENTIFICATION")
    tr_records = TerminologyRepository().load_records("TUMOR ASSESSMENT")
    tr_links = {record["link_identifier"] for record in tr_records}
    assert {record["link_identifier"] for record in tu_records if record["group_identifier"] != "RECURRENCE"} <= tr_links


def test_tu_valid_and_invalid_datasets_generate(tmp_path, monkeypatch):
    monkeypatch.setattr("pipeline.settings.csv_valid_dir", lambda _rule: tmp_path / "valid")
    monkeypatch.setattr("pipeline.settings.csv_invalid_dir", lambda _rule: tmp_path / "invalid")
    valid_path = ValidDatasetPipeline().run("SD0002", "TU")
    invalid_path = InvalidDatasetPipeline().run("SD0002", "TU")

    with valid_path.open(newline="", encoding="utf-8") as handle:
        valid_rows = list(csv.DictReader(handle))
    with invalid_path.open(newline="", encoding="utf-8") as handle:
        invalid_rows = list(csv.DictReader(handle))

    records = TerminologyRepository().load_records("TUMOR IDENTIFICATION")
    configured = {(record["code"], record["link_identifier"]): record for record in records}
    assert valid_rows and invalid_rows
    assert all(row["STUDYID"] and row["DOMAIN"] == "TU" and row["USUBJID"] for row in valid_rows)
    assert all(row["TUSEQ"] and (row["TUTESTCD"], row["TULNKID"]) in configured for row in valid_rows)
    assert all(row["TUTEST"] == configured[(row["TUTESTCD"], row["TULNKID"])]["name"] for row in valid_rows)
    assert all(row["TUORRES"] == row["TUSTRESC"] for row in valid_rows)
    assert {"TUMIDENT", "DRCRLTLC"} == {row["TUTESTCD"] for row in valid_rows}
    assert {"TARGET", "NON-TARGET", "RECURRENCE"} == {row["TUGRPID"] for row in valid_rows}
    assert {"LOCAL", "DISTANT"} <= {row["TUORRES"] for row in valid_rows}
    assert all(row["TULOC"] and row["TUMETHOD"] and row["TUEVAL"] for row in valid_rows)
    assert all(row["VISITNUM"] and row["VISIT"] and row["EPOCH"] and row["TUDY"] for row in valid_rows)
    assert all(datetime.fromisoformat(row["TUDTC"]) for row in valid_rows)
    required = ("STUDYID", "DOMAIN", "USUBJID", "TUSEQ", "TUTESTCD", "TUTEST")
    assert any(not row[name] for row in invalid_rows for name in required)
