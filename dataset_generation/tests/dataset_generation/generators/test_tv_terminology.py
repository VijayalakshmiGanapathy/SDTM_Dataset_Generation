"""Focused TV terminology, metadata, and pipeline tests."""

import csv

from dataset_generation.config import settings
from dataset_generation.config.terminology.repository import TerminologyRepository
from dataset_generation.generators.codelist_generator import CodelistGenerator
from dataset_generation.config.metadata.providers.yaml_provider import YamlMetadataProvider
from dataset_generation.pipeline import InvalidDatasetPipeline, ValidDatasetPipeline, _load_study_config
from dataset_generation.tests.conftest import make_variable


def test_tv_fields_resolve_from_one_configured_trial_visit_record(study_config):
    generator = CodelistGenerator()
    records = TerminologyRepository().load_records("TRIAL VISIT")
    mapping = {
        "VISITNUM": "visit_number", "VISIT": "visit", "VISITDY": "visit_day",
        "ARMCD": "arm_code", "ARM": "arm", "TVSTRL": "start_rule",
        "TVENRL": "end_rule",
    }
    for record_num, record in enumerate(records, start=1):
        for variable_name, field_name in mapping.items():
            value = generator.generate(
                make_variable(variable_name, codelist="TRIAL VISIT", domain="TV"),
                study_config, "TV", record_num,
            )
            assert value == record[field_name]


def test_tv_metadata_and_study_schedule_are_consistent():
    provider = YamlMetadataProvider()
    names = set(provider.get_domain_variables("TV"))
    assert {
        "STUDYID", "DOMAIN", "VISITNUM", "VISIT", "VISITDY", "ARMCD",
        "ARM", "TVSTRL", "TVENRL",
    } == names
    assert provider.get_variable_metadata("TV", "VISITNUM").codelist == "TRIAL VISIT"

    study = _load_study_config(settings.PROJECT_ROOT / "config" / "study" / "study.yaml")
    records = TerminologyRepository().load_records("TRIAL VISIT")
    visits = {
        str(visit["visit_num"]): (visit["visit"], str(visit["visit_day"]))
        for visit in study["visits"]["entries"] if visit["visit_day"] is not None
    }
    arms = {arm["arm_code"]: arm["arm"] for arm in study["arms"]["planned"]}
    assert all(
        (record["visit"], str(record["visit_day"])) == visits[str(record["visit_number"])]
        for record in records
    )
    assert all(arms[record["arm_code"]] == record["arm"] for record in records)


def test_tv_valid_and_invalid_datasets_generate(tmp_path, monkeypatch):
    monkeypatch.setattr("pipeline.settings.csv_valid_dir", lambda _rule: tmp_path / "valid")
    monkeypatch.setattr("pipeline.settings.csv_invalid_dir", lambda _rule: tmp_path / "invalid")
    valid_path = ValidDatasetPipeline().run("SD0002", "TV")
    invalid_path = InvalidDatasetPipeline().run("SD0002", "TV")

    with valid_path.open(newline="", encoding="utf-8") as handle:
        valid_rows = list(csv.DictReader(handle))
    with invalid_path.open(newline="", encoding="utf-8") as handle:
        invalid_rows = list(csv.DictReader(handle))

    records = {
        (record["arm_code"], str(record["visit_number"])): record
        for record in TerminologyRepository().load_records("TRIAL VISIT")
    }
    assert len(valid_rows) == len(records) == 10
    assert invalid_rows
    assert all(row["STUDYID"] and row["DOMAIN"] == "TV" for row in valid_rows)
    assert len({(row["ARMCD"], row["VISITNUM"]) for row in valid_rows}) == len(valid_rows)
    assert all(
        (row["ARMCD"], row["VISITNUM"]) in records
        and row["VISIT"] == records[(row["ARMCD"], row["VISITNUM"])]["visit"]
        and row["VISITDY"] == str(records[(row["ARMCD"], row["VISITNUM"])]["visit_day"])
        and row["ARM"] == records[(row["ARMCD"], row["VISITNUM"])]["arm"]
        for row in valid_rows
    )
    assert all(row["TVSTRL"] and row["TVENRL"] for row in valid_rows)
    assert {row["ARMCD"] for row in valid_rows} == {"A", "B", "P"}
    assert {row["VISIT"] for row in valid_rows} == {"Screening", "Baseline", "Week 4", "Follow-up"}
    required = ("STUDYID", "DOMAIN", "VISITNUM", "VISIT", "TVSTRL")
    assert any(not row[name] for row in invalid_rows for name in required)
