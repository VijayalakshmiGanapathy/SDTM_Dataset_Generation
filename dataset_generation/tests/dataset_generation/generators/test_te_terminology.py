"""Focused TE terminology, metadata, and pipeline tests."""

import csv
import re

from dataset_generation.config.terminology.repository import TerminologyRepository
from dataset_generation.generators.codelist_generator import CodelistGenerator
from dataset_generation.config.metadata.providers.yaml_provider import YamlMetadataProvider
from dataset_generation.pipeline import InvalidDatasetPipeline, ValidDatasetPipeline
from dataset_generation.tests.conftest import make_variable


def test_te_fields_resolve_from_one_configured_trial_element_record(study_config):
    generator = CodelistGenerator()
    records = TerminologyRepository().load_records("TRIAL ELEMENT")
    mapping = {
        "ETCD": "element_code", "ELEMENT": "element", "TESTRL": "start_rule",
        "TEENRL": "end_rule", "TEDUR": "duration",
    }
    for record_num, record in enumerate(records, start=1):
        for variable_name, field_name in mapping.items():
            value = generator.generate(
                make_variable(variable_name, codelist="TRIAL ELEMENT", domain="TE"),
                study_config, "TE", record_num,
            )
            assert value == record[field_name]


def test_te_metadata_and_trial_arm_elements_are_consistent():
    provider = YamlMetadataProvider()
    names = set(provider.get_domain_variables("TE"))
    assert {"STUDYID", "DOMAIN", "ETCD", "ELEMENT", "TESTRL", "TEENRL", "TEDUR"} == names
    assert provider.get_variable_metadata("TE", "ETCD").codelist == "TRIAL ELEMENT"
    te_records = {record["element_code"]: record for record in TerminologyRepository().load_records("TRIAL ELEMENT")}
    ta_records = TerminologyRepository().load_records("TRIAL ARM")
    assert {record["element_code"] for record in ta_records} <= set(te_records)
    assert all(te_records[record["element_code"]]["element"] == record["element"] for record in ta_records)
    assert all(len(code) <= 8 for code in te_records)


def test_te_valid_and_invalid_datasets_generate(tmp_path, monkeypatch):
    monkeypatch.setattr("pipeline.settings.csv_valid_dir", lambda _rule: tmp_path / "valid")
    monkeypatch.setattr("pipeline.settings.csv_invalid_dir", lambda _rule: tmp_path / "invalid")
    valid_path = ValidDatasetPipeline().run("SD0002", "TE")
    invalid_path = InvalidDatasetPipeline().run("SD0002", "TE")

    with valid_path.open(newline="", encoding="utf-8") as handle:
        valid_rows = list(csv.DictReader(handle))
    with invalid_path.open(newline="", encoding="utf-8") as handle:
        invalid_rows = list(csv.DictReader(handle))

    records = {record["element_code"]: record for record in TerminologyRepository().load_records("TRIAL ELEMENT")}
    assert len(valid_rows) == len(records) == 10
    assert invalid_rows
    assert all(row["STUDYID"] and row["DOMAIN"] == "TE" for row in valid_rows)
    assert len({row["ETCD"] for row in valid_rows}) == len(valid_rows)
    assert all(row["ETCD"] in records and row["ELEMENT"] == records[row["ETCD"]]["element"] for row in valid_rows)
    assert all(row["TESTRL"] and row["TEENRL"] for row in valid_rows)
    assert all(re.fullmatch(r"P(?:\d+D|\d+W|\d+M|\d+Y)", row["TEDUR"]) for row in valid_rows)
    assert {"SCRN", "TRT100", "TRT200", "PBO", "FU"} <= {row["ETCD"] for row in valid_rows}
    required = ("STUDYID", "DOMAIN", "ETCD", "ELEMENT", "TESTRL")
    assert any(not row[name] for row in invalid_rows for name in required)
