"""Focused PE terminology, metadata, and pipeline tests."""

import csv
from datetime import datetime

from dataset_generation.config.terminology.repository import TerminologyRepository
from dataset_generation.generators.codelist_generator import CodelistGenerator
from dataset_generation.config.metadata.providers.yaml_provider import YamlMetadataProvider
from dataset_generation.pipeline import InvalidDatasetPipeline, ValidDatasetPipeline
from dataset_generation.tests.conftest import make_variable


def test_pe_fields_resolve_from_one_configured_examination_record(study_config):
    generator = CodelistGenerator()
    records = TerminologyRepository().load_records("PHYSICAL EXAMINATION")
    mapping = {
        "PEGRPID": "group_identifier", "PETESTCD": "code", "PETEST": "name",
        "PEMODIFY": "modified_term", "PECAT": "category", "PESCAT": "subcategory",
        "PEBODSYS": "body_system", "PEORRES": "original_result",
        "PEORRESU": "original_unit", "PESTRESC": "standardized_result",
        "PESTAT": "status", "PEREASND": "reason_not_examined",
        "PELOC": "location", "PELAT": "laterality", "PEMETHOD": "method",
        "PEEVAL": "evaluator",
    }
    for subject_num, record in enumerate(records, start=1):
        for variable_name, field_name in mapping.items():
            value = generator.generate(
                make_variable(variable_name, codelist="PHYSICAL EXAMINATION", domain="PE"),
                study_config, "PE", subject_num,
            )
            assert value == record[field_name]


def test_pe_metadata_contains_complete_examination_and_timing_fields():
    provider = YamlMetadataProvider()
    names = set(provider.get_domain_variables("PE"))
    assert {
        "PESEQ", "PEGRPID", "PETESTCD", "PETEST", "PEMODIFY", "PECAT",
        "PESCAT", "PEBODSYS", "PEORRES", "PESTRESC", "PESTAT",
        "PEREASND", "PELOC", "PELAT", "PEMETHOD", "PEEVAL", "VISITNUM",
        "VISIT", "VISITDY", "EPOCH", "PEDTC", "PEDY",
    } <= names
    assert provider.get_variable_metadata("PE", "PETESTCD").codelist == "PHYSICAL EXAMINATION"
    assert provider.get_variable_metadata("PE", "STUDYID").codelist is None


def test_pe_valid_and_invalid_datasets_generate(tmp_path, monkeypatch):
    monkeypatch.setattr("pipeline.settings.csv_valid_dir", lambda _rule: tmp_path / "valid")
    monkeypatch.setattr("pipeline.settings.csv_invalid_dir", lambda _rule: tmp_path / "invalid")
    valid_path = ValidDatasetPipeline().run("SD0002", "PE")
    invalid_path = InvalidDatasetPipeline().run("SD0002", "PE")

    with valid_path.open(newline="", encoding="utf-8") as handle:
        valid_rows = list(csv.DictReader(handle))
    with invalid_path.open(newline="", encoding="utf-8") as handle:
        invalid_rows = list(csv.DictReader(handle))

    records = {record["code"]: record for record in TerminologyRepository().load_records("PHYSICAL EXAMINATION")}
    assert valid_rows and invalid_rows
    assert all(row["STUDYID"] and row["DOMAIN"] == "PE" and row["USUBJID"] for row in valid_rows)
    assert all(row["PESEQ"] and row["PETESTCD"] in records for row in valid_rows)
    assert all(row["PETEST"] == records[row["PETESTCD"]]["name"] for row in valid_rows)
    assert all(row["PEBODSYS"] == records[row["PETESTCD"]]["body_system"] for row in valid_rows)
    assert all(row["PEORRES"] == records[row["PETESTCD"]]["original_result"] for row in valid_rows)
    assert all(row["PESTRESC"] == records[row["PETESTCD"]]["standardized_result"] for row in valid_rows)
    assert all(not row["PEORRESU"] and not row["PESTAT"] and not row["PEREASND"] for row in valid_rows)
    assert {"NORMAL", "ABNORMAL"} <= {row["PESTRESC"] for row in valid_rows}
    assert all(row["PELOC"] == records[row["PETESTCD"]]["location"] for row in valid_rows)
    assert all(row["PEMETHOD"] == records[row["PETESTCD"]]["method"] for row in valid_rows)
    assert all(row["VISITNUM"] and row["VISIT"] and row["EPOCH"] and row["PEDY"] for row in valid_rows)
    assert all(datetime.fromisoformat(row["PEDTC"]) for row in valid_rows)
    required = ("STUDYID", "DOMAIN", "USUBJID", "PESEQ", "PETESTCD", "PETEST")
    assert any(not row[name] for row in invalid_rows for name in required)
