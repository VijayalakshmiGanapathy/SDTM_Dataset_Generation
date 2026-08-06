"""Focused TD terminology, metadata, and pipeline tests."""

import csv
import re

from dataset_generation.config import settings
from dataset_generation.config.terminology.repository import TerminologyRepository
from dataset_generation.generators.codelist_generator import CodelistGenerator
from dataset_generation.config.metadata.providers.yaml_provider import YamlMetadataProvider
from dataset_generation.pipeline import InvalidDatasetPipeline, ValidDatasetPipeline, _load_study_config
from dataset_generation.tests.conftest import make_variable


def _duration_days(value):
    match = re.fullmatch(r"P(\d+)([DW])", value)
    assert match
    amount, unit = match.groups()
    return int(amount) * (7 if unit == "W" else 1)


def test_td_fields_resolve_from_one_configured_schedule_record(study_config):
    generator = CodelistGenerator()
    records = TerminologyRepository().load_records("TRIAL DISEASE ASSESSMENT")
    mapping = {
        "TDORDER": "order", "TDANCVAR": "anchor_variable",
        "TDSTOFF": "start_offset", "TDTGTPAI": "target_interval",
        "TDMINPAI": "minimum_interval", "TDMAXPAI": "maximum_interval",
        "TDNUMRPT": "repeat_count",
    }
    for record_num, record in enumerate(records, start=1):
        for variable_name, field_name in mapping.items():
            value = generator.generate(
                make_variable(
                    variable_name, codelist="TRIAL DISEASE ASSESSMENT", domain="TD"
                ),
                study_config, "TD", record_num,
            )
            assert value == record[field_name]


def test_td_metadata_windows_and_trial_visits_are_consistent():
    provider = YamlMetadataProvider()
    names = set(provider.get_domain_variables("TD"))
    assert {
        "STUDYID", "DOMAIN", "TDORDER", "TDANCVAR", "TDSTOFF",
        "TDTGTPAI", "TDMINPAI", "TDMAXPAI", "TDNUMRPT",
    } == names
    assert provider.get_variable_metadata("TD", "TDORDER").codelist == "TRIAL DISEASE ASSESSMENT"

    records = TerminologyRepository().load_records("TRIAL DISEASE ASSESSMENT")
    dm_variables = set(provider.get_domain_variables("DM"))
    assert all(record["anchor_variable"] in dm_variables for record in records)
    assert all(
        _duration_days(record["minimum_interval"])
        <= _duration_days(record["target_interval"])
        <= _duration_days(record["maximum_interval"])
        for record in records
    )
    study = _load_study_config(settings.PROJECT_ROOT / "config" / "study" / "study.yaml")
    planned_offsets = {
        int(visit["visit_day"]) - 1
        for visit in study["visits"]["entries"]
        if visit["visit_day"] is not None and int(visit["visit_day"]) >= 1
    }
    configured_offsets = {
        _duration_days(record["start_offset"])
        for record in records if record["anchor_variable"] == "RFSTDTC"
    }
    assert planned_offsets <= configured_offsets


def test_td_valid_and_invalid_datasets_generate(tmp_path, monkeypatch):
    monkeypatch.setattr("pipeline.settings.csv_valid_dir", lambda _rule: tmp_path / "valid")
    monkeypatch.setattr("pipeline.settings.csv_invalid_dir", lambda _rule: tmp_path / "invalid")
    valid_path = ValidDatasetPipeline().run("SD0002", "TD")
    invalid_path = InvalidDatasetPipeline().run("SD0002", "TD")

    with valid_path.open(newline="", encoding="utf-8") as handle:
        valid_rows = list(csv.DictReader(handle))
    with invalid_path.open(newline="", encoding="utf-8") as handle:
        invalid_rows = list(csv.DictReader(handle))

    records = {
        str(record["order"]): record
        for record in TerminologyRepository().load_records("TRIAL DISEASE ASSESSMENT")
    }
    assert len(valid_rows) == len(records) == 10
    assert invalid_rows
    assert all(row["STUDYID"] and row["DOMAIN"] == "TD" for row in valid_rows)
    assert len({row["TDORDER"] for row in valid_rows}) == len(valid_rows)
    assert all(
        row["TDORDER"] in records
        and row["TDANCVAR"] == records[row["TDORDER"]]["anchor_variable"]
        and row["TDSTOFF"] == records[row["TDORDER"]]["start_offset"]
        for row in valid_rows
    )
    assert all(
        _duration_days(row["TDMINPAI"])
        <= _duration_days(row["TDTGTPAI"])
        <= _duration_days(row["TDMAXPAI"])
        and int(row["TDNUMRPT"]) > 0
        for row in valid_rows
    )
    required = tuple(provider_name for provider_name in (
        "STUDYID", "DOMAIN", "TDORDER", "TDANCVAR", "TDSTOFF",
        "TDTGTPAI", "TDMINPAI", "TDMAXPAI", "TDNUMRPT",
    ))
    assert any(not row[name] for row in invalid_rows for name in required)
