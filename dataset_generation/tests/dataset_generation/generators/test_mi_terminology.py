"""Focused MI terminology, metadata, and pipeline tests."""

import csv
from datetime import datetime

from dataset_generation.config.terminology.repository import TerminologyRepository
from dataset_generation.generators.codelist_generator import CodelistGenerator
from dataset_generation.config.metadata.providers.yaml_provider import YamlMetadataProvider
from dataset_generation.pipeline import InvalidDatasetPipeline, ValidDatasetPipeline
from dataset_generation.tests.conftest import make_variable


def test_mi_fields_resolve_from_one_configured_microscopic_record(study_config):
    generator = CodelistGenerator()
    records = TerminologyRepository().load_records("MICROSCOPIC FINDING")
    mapping = {
        "MIGRPID": "group_identifier",
        "MIREFID": "reference_identifier",
        "MITESTCD": "code",
        "MITEST": "name",
        "MITSTDTL": "detail",
        "MICAT": "category",
        "MISCAT": "subcategory",
        "MIORRES": "original_result",
        "MIORRESU": "unit",
        "MISTRESC": "standardized_result",
        "MISTRESN": "standardized_numeric_result",
        "MISTRESU": "unit",
        "MIRESCAT": "result_category",
        "MINAM": "vendor",
        "MISPEC": "specimen",
        "MISPCCND": "specimen_condition",
        "MILOC": "location",
        "MILAT": "laterality",
        "MIDIR": "directionality",
        "MIMETHOD": "method",
    }
    for subject_num, record in enumerate(records, start=1):
        for variable_name, field_name in mapping.items():
            value = generator.generate(
                make_variable(variable_name, codelist="MICROSCOPIC FINDING", domain="MI"),
                study_config,
                "MI",
                subject_num,
            )
            assert value == record[field_name]


def test_mi_metadata_contains_current_microscopic_findings_fields():
    provider = YamlMetadataProvider()
    names = set(provider.get_domain_variables("MI"))
    assert {
        "MISEQ", "MIGRPID", "MIREFID", "MITESTCD", "MITEST", "MITSTDTL",
        "MICAT", "MIORRES", "MISTRESC", "MISTRESN", "MISPEC", "MILOC",
        "MIMETHOD", "MILOBXFL", "MIBLFL", "MIEVAL", "VISITNUM", "VISIT",
        "VISITDY", "EPOCH", "MIDTC", "MIDY",
    } <= names
    assert "MIDRVFL" not in names
    assert provider.get_variable_metadata("MI", "MITESTCD").codelist == "MICROSCOPIC FINDING"
    assert provider.get_variable_metadata("MI", "STUDYID").codelist is None


def test_mi_valid_and_invalid_datasets_generate(tmp_path, monkeypatch):
    monkeypatch.setattr("pipeline.settings.csv_valid_dir", lambda _rule: tmp_path / "valid")
    monkeypatch.setattr("pipeline.settings.csv_invalid_dir", lambda _rule: tmp_path / "invalid")
    valid_path = ValidDatasetPipeline().run("SD0002", "MI")
    invalid_path = InvalidDatasetPipeline().run("SD0002", "MI")

    with valid_path.open(newline="", encoding="utf-8") as handle:
        valid_rows = list(csv.DictReader(handle))
    with invalid_path.open(newline="", encoding="utf-8") as handle:
        invalid_rows = list(csv.DictReader(handle))

    records = {record["code"]: record for record in TerminologyRepository().load_records("MICROSCOPIC FINDING")}
    assert valid_rows and invalid_rows
    assert all(row["STUDYID"] and row["DOMAIN"] == "MI" and row["USUBJID"] for row in valid_rows)
    assert all(row["MISEQ"] and row["MITESTCD"] in records for row in valid_rows)
    assert all(row["MITEST"] == records[row["MITESTCD"]]["name"] for row in valid_rows)
    assert all(row["MITSTDTL"] == records[row["MITESTCD"]]["detail"] for row in valid_rows)
    assert all(row["MIORRES"] == records[row["MITESTCD"]]["original_result"] for row in valid_rows)
    assert all(row["MISTRESC"] == records[row["MITESTCD"]]["standardized_result"] for row in valid_rows)
    assert all(float(row["MISTRESN"]) == records[row["MITESTCD"]]["standardized_numeric_result"] for row in valid_rows)
    assert all(row["MISPEC"] == records[row["MITESTCD"]]["specimen"] for row in valid_rows)
    assert all(row["MILOC"] == records[row["MITESTCD"]]["location"] for row in valid_rows)
    assert all(row["MIMETHOD"] == records[row["MITESTCD"]]["method"] for row in valid_rows)
    assert all(row["VISITNUM"] and row["VISIT"] and row["EPOCH"] and row["MIDY"] for row in valid_rows)
    assert all(datetime.fromisoformat(row["MIDTC"]) for row in valid_rows)
    required = ("STUDYID", "DOMAIN", "USUBJID", "MISEQ", "MITESTCD", "MITEST", "MISPEC")
    assert any(not row[name] for row in invalid_rows for name in required)
