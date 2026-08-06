"""Focused IE terminology, metadata, and pipeline tests."""

import csv
from datetime import datetime

from dataset_generation.config.terminology.repository import TerminologyRepository
from dataset_generation.generators.codelist_generator import CodelistGenerator
from dataset_generation.config.metadata.providers.yaml_provider import YamlMetadataProvider
from dataset_generation.pipeline import InvalidDatasetPipeline, ValidDatasetPipeline
from dataset_generation.tests.conftest import make_variable


def test_ie_fields_resolve_from_one_configured_criterion_record(study_config):
    generator = CodelistGenerator()
    records = TerminologyRepository().load_records("INCLUSION EXCLUSION CRITERION")
    mapping = {
        "IETESTCD": "code",
        "IETEST": "name",
        "IECAT": "category",
        "IESCAT": "subcategory",
        "IEORRES": "original_result",
        "IESTRESC": "standardized_result",
    }
    for subject_num, record in enumerate(records, start=1):
        for variable_name, field_name in mapping.items():
            value = generator.generate(
                make_variable(
                    variable_name,
                    codelist="INCLUSION EXCLUSION CRITERION",
                    domain="IE",
                ),
                study_config,
                "IE",
                subject_num,
            )
            assert value == record[field_name]


def test_ie_metadata_contains_eligibility_and_timing_fields():
    provider = YamlMetadataProvider()
    names = set(provider.get_domain_variables("IE"))
    assert {
        "IESEQ", "IESPID", "IETESTCD", "IETEST", "IECAT", "IESCAT",
        "IEORRES", "IESTRESC", "VISITNUM", "VISIT", "VISITDY",
        "TAETORD", "EPOCH", "IEDTC", "IEDY",
    } <= names
    assert provider.get_variable_metadata("IE", "IETESTCD").codelist == (
        "INCLUSION EXCLUSION CRITERION"
    )
    assert provider.get_variable_metadata("IE", "STUDYID").codelist is None


def test_ie_valid_and_invalid_datasets_generate(tmp_path, monkeypatch):
    monkeypatch.setattr("pipeline.settings.csv_valid_dir", lambda _rule: tmp_path / "valid")
    monkeypatch.setattr("pipeline.settings.csv_invalid_dir", lambda _rule: tmp_path / "invalid")
    valid_path = ValidDatasetPipeline().run("SD0002", "IE")
    invalid_path = InvalidDatasetPipeline().run("SD0002", "IE")

    with valid_path.open(newline="", encoding="utf-8") as handle:
        valid_rows = list(csv.DictReader(handle))
    with invalid_path.open(newline="", encoding="utf-8") as handle:
        invalid_rows = list(csv.DictReader(handle))

    records = {
        record["code"]: record
        for record in TerminologyRepository().load_records("INCLUSION EXCLUSION CRITERION")
    }
    assert valid_rows and invalid_rows
    assert all(row["STUDYID"] and row["DOMAIN"] == "IE" and row["USUBJID"] for row in valid_rows)
    assert all(row["IESEQ"] and row["IETESTCD"] in records for row in valid_rows)
    assert all(row["IETEST"] == records[row["IETESTCD"]]["name"] for row in valid_rows)
    assert all(row["IECAT"] == records[row["IETESTCD"]]["category"] for row in valid_rows)
    assert all(row["IEORRES"] == records[row["IETESTCD"]]["original_result"] for row in valid_rows)
    assert all(row["IESTRESC"] == records[row["IETESTCD"]]["standardized_result"] for row in valid_rows)
    assert all(row["VISITNUM"] and row["VISIT"] and row["EPOCH"] and row["IEDY"] for row in valid_rows)
    assert all(datetime.fromisoformat(row["IEDTC"]) for row in valid_rows)
    required = (
        "STUDYID", "DOMAIN", "USUBJID", "IESEQ", "IETESTCD", "IETEST",
        "IECAT", "IEORRES", "IESTRESC",
    )
    assert any(not row[name] for row in invalid_rows for name in required)
