"""Focused TA terminology, metadata, and pipeline tests."""

import csv
from collections import defaultdict

from dataset_generation.config import settings
from dataset_generation.config.terminology.repository import TerminologyRepository
from dataset_generation.generators.codelist_generator import CodelistGenerator
from dataset_generation.config.metadata.providers.yaml_provider import YamlMetadataProvider
from dataset_generation.pipeline import InvalidDatasetPipeline, ValidDatasetPipeline, _load_study_config
from dataset_generation.tests.conftest import make_variable


def test_ta_fields_resolve_from_one_configured_trial_arm_record(study_config):
    generator = CodelistGenerator()
    records = TerminologyRepository().load_records("TRIAL ARM")
    mapping = {
        "ARMCD": "arm_code", "ARM": "arm", "TAETORD": "element_order",
        "ETCD": "element_code", "ELEMENT": "element", "TABRANCH": "branch",
        "TATRANS": "transition", "EPOCH": "epoch",
    }
    for record_num, record in enumerate(records, start=1):
        for variable_name, field_name in mapping.items():
            value = generator.generate(
                make_variable(variable_name, codelist="TRIAL ARM", domain="TA"),
                study_config, "TA", record_num,
            )
            assert value == record[field_name]


def test_ta_metadata_and_trial_design_consistency():
    provider = YamlMetadataProvider()
    names = set(provider.get_domain_variables("TA"))
    assert {"STUDYID", "DOMAIN", "ARMCD", "ARM", "TAETORD", "ETCD", "ELEMENT", "TABRANCH", "TATRANS", "EPOCH"} == names
    assert provider.get_variable_metadata("TA", "ARMCD").codelist == "TRIAL ARM"
    records = TerminologyRepository().load_records("TRIAL ARM")
    study_config = _load_study_config(settings.PROJECT_ROOT / "config" / "study" / "study.yaml")
    configured_arms = {
        item["arm_code"]: item["arm"]
        for collection in (study_config["arms"]["planned"], study_config["arms"]["actual"])
        for item in collection
    }
    assert all(configured_arms[record["arm_code"]] == record["arm"] for record in records)
    assert {record["epoch"].casefold() for record in records} <= {
        epoch.casefold() for epoch in study_config["epochs"]
    }
    assert all(len(record["element_code"]) <= 8 for record in records)


def test_ta_valid_and_invalid_datasets_generate(tmp_path, monkeypatch):
    monkeypatch.setattr("pipeline.settings.csv_valid_dir", lambda _rule: tmp_path / "valid")
    monkeypatch.setattr("pipeline.settings.csv_invalid_dir", lambda _rule: tmp_path / "invalid")
    valid_path = ValidDatasetPipeline().run("SD0002", "TA")
    invalid_path = InvalidDatasetPipeline().run("SD0002", "TA")

    with valid_path.open(newline="", encoding="utf-8") as handle:
        valid_rows = list(csv.DictReader(handle))
    with invalid_path.open(newline="", encoding="utf-8") as handle:
        invalid_rows = list(csv.DictReader(handle))

    records = {(record["arm_code"], str(record["element_order"])): record for record in TerminologyRepository().load_records("TRIAL ARM")}
    assert len(valid_rows) == len(records) == 10
    assert invalid_rows
    assert all(row["STUDYID"] and row["DOMAIN"] == "TA" for row in valid_rows)
    assert all((row["ARMCD"], row["TAETORD"]) in records for row in valid_rows)
    assert all(row["ARM"] == records[(row["ARMCD"], row["TAETORD"])]["arm"] for row in valid_rows)
    assert all(row["ETCD"] == records[(row["ARMCD"], row["TAETORD"])]["element_code"] for row in valid_rows)
    by_arm = defaultdict(list)
    for row in valid_rows:
        by_arm[row["ARMCD"]].append(int(row["TAETORD"]))
    assert all(sorted(orders) == list(range(1, len(orders) + 1)) for orders in by_arm.values())
    terminal = {arm_code: max(orders) for arm_code, orders in by_arm.items()}
    assert all((not row["TATRANS"]) == (int(row["TAETORD"]) == terminal[row["ARMCD"]]) for row in valid_rows if row["ARMCD"] != "SCRNFAIL")
    assert all(row["TABRANCH"] for row in valid_rows if row["ARMCD"] == "SCRNFAIL")
    assert {"SCRN", "TRT100", "TRT200", "PBO", "FU"} == {row["ETCD"] for row in valid_rows}
    assert {"SCREENING", "TREATMENT", "FOLLOW-UP"} == {row["EPOCH"] for row in valid_rows}
    required = ("STUDYID", "DOMAIN", "ARMCD", "ARM", "TAETORD", "ETCD", "EPOCH")
    assert any(not row[name] for row in invalid_rows for name in required)
