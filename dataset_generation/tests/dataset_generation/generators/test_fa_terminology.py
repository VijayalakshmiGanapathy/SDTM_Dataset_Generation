"""Focused FA terminology, metadata, and pipeline tests."""

import csv
from datetime import datetime

from dataset_generation.config.terminology.repository import TerminologyRepository
from dataset_generation.generators.codelist_generator import CodelistGenerator
from dataset_generation.config.metadata.providers.yaml_provider import YamlMetadataProvider
from dataset_generation.pipeline import InvalidDatasetPipeline, ValidDatasetPipeline
from dataset_generation.tests.conftest import make_variable


def test_fa_fields_resolve_from_one_configured_findings_about_record(study_config):
    generator = CodelistGenerator()
    records = TerminologyRepository().load_records("FINDINGS ABOUT")
    mapping = {
        "FAGRPID": "group_identifier", "FATESTCD": "code", "FATEST": "name",
        "FAOBJ": "object", "FACAT": "category", "FASCAT": "subcategory",
        "FAORRES": "original_result", "FAORRESU": "original_unit",
        "FASTRESC": "standardized_result", "FASTRESN": "standardized_numeric_result",
        "FASTRESU": "standardized_unit", "FASTAT": "status",
        "FAREASND": "reason_not_done", "FALOC": "location",
        "FALAT": "laterality", "FAEVAL": "evaluator",
    }
    for subject_num, record in enumerate(records, start=1):
        for variable_name, field_name in mapping.items():
            value = generator.generate(
                make_variable(variable_name, codelist="FINDINGS ABOUT", domain="FA"),
                study_config, "FA", subject_num,
            )
            assert value == record[field_name]


def test_fa_metadata_and_oncology_objects_are_complete():
    provider = YamlMetadataProvider()
    names = set(provider.get_domain_variables("FA"))
    assert {
        "FASEQ", "FATESTCD", "FATEST", "FAOBJ", "FACAT", "FASCAT",
        "FAORRES", "FAORRESU", "FASTRESC", "FASTRESN", "FASTRESU",
        "FASTAT", "FABLFL", "VISITNUM", "VISIT", "VISITDY", "EPOCH",
        "FADTC", "FADY",
    } <= names
    assert provider.get_variable_metadata("FA", "FATESTCD").codelist == "FINDINGS ABOUT"
    assert provider.get_variable_metadata("FA", "STUDYID").codelist is None
    fa_objects = {record["object"] for record in TerminologyRepository().load_records("FINDINGS ABOUT")}
    tu_links = {record["link_identifier"] for record in TerminologyRepository().load_records("TUMOR IDENTIFICATION")}
    assert fa_objects <= tu_links


def test_fa_valid_and_invalid_datasets_generate(tmp_path, monkeypatch):
    monkeypatch.setattr("pipeline.settings.csv_valid_dir", lambda _rule: tmp_path / "valid")
    monkeypatch.setattr("pipeline.settings.csv_invalid_dir", lambda _rule: tmp_path / "invalid")
    valid_path = ValidDatasetPipeline().run("SD0002", "FA")
    invalid_path = InvalidDatasetPipeline().run("SD0002", "FA")

    with valid_path.open(newline="", encoding="utf-8") as handle:
        valid_rows = list(csv.DictReader(handle))
    with invalid_path.open(newline="", encoding="utf-8") as handle:
        invalid_rows = list(csv.DictReader(handle))

    records = TerminologyRepository().load_records("FINDINGS ABOUT")
    configured = {(record["code"], record["object"]): record for record in records}
    assert valid_rows and invalid_rows
    assert all(row["STUDYID"] and row["DOMAIN"] == "FA" and row["USUBJID"] for row in valid_rows)
    assert all(row["FASEQ"] and (row["FATESTCD"], row["FAOBJ"]) in configured for row in valid_rows)
    assert all(row["FATEST"] == configured[(row["FATESTCD"], row["FAOBJ"])]["name"] for row in valid_rows)
    assert {"LDIAM", "SAXIS"} == {row["FATESTCD"] for row in valid_rows}
    assert {"TARGET-LESION-01", "TARGET-LESION-02"} == {row["FAOBJ"] for row in valid_rows}
    assert all(float(row["FASTRESN"]) == configured[(row["FATESTCD"], row["FAOBJ"])]["standardized_numeric_result"] for row in valid_rows)
    assert all(row["FAORRESU"] == row["FASTRESU"] == "mm" for row in valid_rows)
    assert all(row["FACAT"] == "TUMOR ASSESSMENT" and row["FALOC"] and row["FAEVAL"] for row in valid_rows)
    assert {row["FABLFL"] for row in valid_rows} <= {"Y", "N"}
    assert all(row["VISITNUM"] and row["VISIT"] and row["EPOCH"] and row["FADY"] for row in valid_rows)
    assert all(datetime.fromisoformat(row["FADTC"]) for row in valid_rows)
    required = ("STUDYID", "DOMAIN", "USUBJID", "FASEQ", "FATESTCD", "FATEST", "FAOBJ")
    assert any(not row[name] for row in invalid_rows for name in required)
