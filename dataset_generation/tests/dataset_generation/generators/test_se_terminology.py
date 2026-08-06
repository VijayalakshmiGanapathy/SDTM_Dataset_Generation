"""Focused SE terminology, metadata, and pipeline tests."""

import csv
from datetime import datetime

from dataset_generation.config.terminology.repository import TerminologyRepository
from dataset_generation.generators.codelist_generator import CodelistGenerator
from dataset_generation.config.metadata.providers.yaml_provider import YamlMetadataProvider
from dataset_generation.pipeline import InvalidDatasetPipeline, ValidDatasetPipeline
from dataset_generation.tests.conftest import make_variable


def test_se_element_code_name_and_epoch_resolve_from_one_configured_record(study_config):
    generator = CodelistGenerator()
    code = generator.generate(
        make_variable("ETCD", codelist="STUDY ELEMENT", domain="SE"), study_config, "SE", 2
    )
    name = generator.generate(
        make_variable("ELEMENT", codelist="STUDY ELEMENT", domain="SE"), study_config, "SE", 2
    )
    epoch = generator.generate(
        make_variable("EPOCH", codelist="STUDY ELEMENT", domain="SE"), study_config, "SE", 2
    )
    record = TerminologyRepository().load_records("STUDY ELEMENT")[1]
    assert (code, name, epoch) == (record["code"], record["name"], record["epoch"])


def test_se_metadata_contains_element_sequence_and_timing_fields():
    names = set(YamlMetadataProvider().get_domain_variables("SE"))
    assert {"SESEQ", "ETCD", "ELEMENT", "EPOCH", "SESTDTC", "SEENDTC", "SESTDY", "SEENDY"} <= names


def test_se_valid_and_invalid_datasets_generate(tmp_path, monkeypatch):
    monkeypatch.setattr("pipeline.settings.csv_valid_dir", lambda _rule: tmp_path / "valid")
    monkeypatch.setattr("pipeline.settings.csv_invalid_dir", lambda _rule: tmp_path / "invalid")
    valid_path = ValidDatasetPipeline().run("SD0002", "SE")
    invalid_path = InvalidDatasetPipeline().run("SD0002", "SE")

    with valid_path.open(newline="", encoding="utf-8") as handle:
        valid_rows = list(csv.DictReader(handle))
    with invalid_path.open(newline="", encoding="utf-8") as handle:
        invalid_rows = list(csv.DictReader(handle))

    assert valid_rows and invalid_rows
    assert all(row["STUDYID"] and row["DOMAIN"] == "SE" for row in valid_rows)
    assert all(row["USUBJID"] and row["SESEQ"] and row["ETCD"] for row in valid_rows)
    assert all(row["ELEMENT"] and row["TAETORD"] for row in valid_rows)
    expected_elements = {"SCRN": ("Screening", "Screening"), "TRT": ("Treatment", "Treatment"), "FU": ("Follow-up", "Follow-up")}
    assert all((row["ELEMENT"], row["EPOCH"]) == expected_elements[row["ETCD"]] for row in valid_rows)
    assert all(datetime.fromisoformat(row["SESTDTC"]) for row in valid_rows)
    assert all(datetime.fromisoformat(row["SEENDTC"]) for row in valid_rows)
    assert all(row["SESTDY"] and row["SEENDY"] for row in valid_rows)
    assert any(not row[name] for row in invalid_rows for name in ("STUDYID", "DOMAIN", "USUBJID", "SESEQ", "ETCD", "SESTDTC"))
