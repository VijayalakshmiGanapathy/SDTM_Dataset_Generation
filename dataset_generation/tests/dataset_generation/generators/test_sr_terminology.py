"""Focused SR terminology, metadata, and pipeline tests."""

import csv
from datetime import datetime

from dataset_generation.config.terminology.repository import TerminologyRepository
from dataset_generation.generators.codelist_generator import CodelistGenerator
from dataset_generation.config.metadata.providers.yaml_provider import YamlMetadataProvider
from dataset_generation.pipeline import InvalidDatasetPipeline, ValidDatasetPipeline
from dataset_generation.tests.conftest import make_variable


def test_sr_fields_resolve_from_one_configured_skin_response_record(study_config):
    generator = CodelistGenerator()
    records = TerminologyRepository().load_records("SKIN RESPONSE")
    mapping = {
        "SRGRPID": "group_identifier", "SRREFID": "reference_identifier",
        "SRTESTCD": "code", "SRTEST": "name", "SROBJ": "object",
        "SRCAT": "category", "SRSCAT": "subcategory",
        "SRORRES": "original_result", "SRORRESU": "original_unit",
        "SRSTRESC": "standardized_result", "SRSTRESN": "standardized_numeric_result",
        "SRSTRESU": "standardized_unit", "SRSTAT": "status",
        "SRREASND": "reason_not_done", "SRNAM": "vendor", "SRSPEC": "specimen",
        "SRLOC": "location", "SRLAT": "laterality", "SRMETHOD": "method",
        "SREVAL": "evaluator", "SRTPT": "time_point",
        "SRTPTNUM": "time_point_number", "SRELTM": "elapsed_time",
        "SRTPTREF": "time_point_reference",
    }
    for subject_num, record in enumerate(records, start=1):
        for variable_name, field_name in mapping.items():
            value = generator.generate(
                make_variable(variable_name, codelist="SKIN RESPONSE", domain="SR"),
                study_config, "SR", subject_num,
            )
            assert value == record[field_name]


def test_sr_metadata_contains_complete_skin_response_fields():
    provider = YamlMetadataProvider()
    names = set(provider.get_domain_variables("SR"))
    assert {
        "SRSEQ", "SRTESTCD", "SRTEST", "SROBJ", "SRORRES", "SRORRESU",
        "SRSTRESC", "SRSTRESN", "SRSTRESU", "SRLOC", "SRMETHOD",
        "VISITNUM", "VISIT", "VISITDY", "EPOCH", "SRDTC", "SRDY",
    } <= names
    assert "FOCID" not in names
    assert provider.get_variable_metadata("SR", "SRTESTCD").codelist == "SKIN RESPONSE"
    assert provider.get_variable_metadata("SR", "STUDYID").codelist is None


def test_sr_valid_and_invalid_datasets_generate(tmp_path, monkeypatch):
    monkeypatch.setattr("pipeline.settings.csv_valid_dir", lambda _rule: tmp_path / "valid")
    monkeypatch.setattr("pipeline.settings.csv_invalid_dir", lambda _rule: tmp_path / "invalid")
    valid_path = ValidDatasetPipeline().run("SD0002", "SR")
    invalid_path = InvalidDatasetPipeline().run("SD0002", "SR")

    with valid_path.open(newline="", encoding="utf-8") as handle:
        valid_rows = list(csv.DictReader(handle))
    with invalid_path.open(newline="", encoding="utf-8") as handle:
        invalid_rows = list(csv.DictReader(handle))

    records = {record["object"]: record for record in TerminologyRepository().load_records("SKIN RESPONSE")}
    assert valid_rows and invalid_rows
    assert all(row["STUDYID"] and row["DOMAIN"] == "SR" and row["USUBJID"] for row in valid_rows)
    assert all(row["SRSEQ"] and row["SROBJ"] in records for row in valid_rows)
    assert all(row["SRTESTCD"] == "FLRMDIAM" and row["SRTEST"] == "FLARE MEAN DIAMETER" for row in valid_rows)
    assert all(float(row["SRSTRESN"]) == records[row["SROBJ"]]["standardized_numeric_result"] for row in valid_rows)
    assert all(row["SRORRESU"] == row["SRSTRESU"] == "mm" for row in valid_rows)
    assert {"POSITIVE CONTROL", "NEGATIVE CONTROL", "ENVIRONMENTAL ALLERGEN"} == {row["SRSCAT"] for row in valid_rows}
    assert all(row["SRREFID"] and row["SRLOC"] == "BACK" and row["SRMETHOD"] == "SKIN PRICK TEST" for row in valid_rows)
    assert all(not row["SRSPEC"] and not row["SRLAT"] for row in valid_rows)
    assert all(row["SRELTM"] == "PT15M" and row["SRTPTREF"] == "ALLERGEN APPLICATION" for row in valid_rows)
    assert all(row["VISITNUM"] and row["VISIT"] and row["EPOCH"] and row["SRDY"] for row in valid_rows)
    assert all(datetime.fromisoformat(row["SRDTC"]) for row in valid_rows)
    required = ("STUDYID", "DOMAIN", "USUBJID", "SRSEQ", "SRTESTCD", "SRTEST", "SROBJ")
    assert any(not row[name] for row in invalid_rows for name in required)
