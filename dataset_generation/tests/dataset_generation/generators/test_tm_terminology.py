"""Focused TM terminology, metadata, and pipeline tests."""

import csv

from dataset_generation.config.terminology.repository import TerminologyRepository
from dataset_generation.generators.codelist_generator import CodelistGenerator
from dataset_generation.config.metadata.providers.yaml_provider import YamlMetadataProvider
from dataset_generation.pipeline import InvalidDatasetPipeline, ValidDatasetPipeline
from dataset_generation.tests.conftest import make_variable


def test_tm_fields_resolve_from_one_configured_milestone_definition(study_config):
    generator = CodelistGenerator()
    records = TerminologyRepository().load_records("TRIAL MILESTONE DEFINITION")
    mapping = {"MIDSTYPE": "type", "TMDEF": "definition", "TMRPT": "repeating"}
    for record_num, record in enumerate(records, start=1):
        for variable_name, field_name in mapping.items():
            value = generator.generate(
                make_variable(
                    variable_name, codelist="TRIAL MILESTONE DEFINITION", domain="TM"
                ),
                study_config, "TM", record_num,
            )
            assert value == record[field_name]


def test_tm_metadata_and_study_milestones_are_consistent():
    provider = YamlMetadataProvider()
    names = set(provider.get_domain_variables("TM"))
    assert {"STUDYID", "DOMAIN", "MIDSTYPE", "TMDEF", "TMRPT"} == names
    assert provider.get_variable_metadata("TM", "MIDSTYPE").codelist == "TRIAL MILESTONE DEFINITION"

    definitions = TerminologyRepository().load_records("TRIAL MILESTONE DEFINITION")
    definition_types = {record["type"] for record in definitions}
    sm_types = {
        record["type"] for record in TerminologyRepository().load_records("STUDY MILESTONE")
    }
    assert sm_types <= definition_types
    assert len(definition_types) == len(definitions)
    assert all(record["definition"] and record["repeating"] in {"Y", "N"} for record in definitions)
    assert {record["repeating"] for record in definitions} == {"Y", "N"}


def test_tm_valid_and_invalid_datasets_generate(tmp_path, monkeypatch):
    monkeypatch.setattr("pipeline.settings.csv_valid_dir", lambda _rule: tmp_path / "valid")
    monkeypatch.setattr("pipeline.settings.csv_invalid_dir", lambda _rule: tmp_path / "invalid")
    valid_path = ValidDatasetPipeline().run("SD0002", "TM")
    invalid_path = InvalidDatasetPipeline().run("SD0002", "TM")

    with valid_path.open(newline="", encoding="utf-8") as handle:
        valid_rows = list(csv.DictReader(handle))
    with invalid_path.open(newline="", encoding="utf-8") as handle:
        invalid_rows = list(csv.DictReader(handle))

    definitions = {
        record["type"]: record
        for record in TerminologyRepository().load_records("TRIAL MILESTONE DEFINITION")
    }
    assert len(valid_rows) == len(definitions) == 10
    assert invalid_rows
    assert all(row["STUDYID"] and row["DOMAIN"] == "TM" for row in valid_rows)
    assert len({row["MIDSTYPE"] for row in valid_rows}) == len(valid_rows)
    assert all(
        row["MIDSTYPE"] in definitions
        and row["TMDEF"] == definitions[row["MIDSTYPE"]]["definition"]
        and row["TMRPT"] == definitions[row["MIDSTYPE"]]["repeating"]
        for row in valid_rows
    )
    required = ("STUDYID", "DOMAIN", "MIDSTYPE", "TMDEF", "TMRPT")
    assert any(not row[name] for row in invalid_rows for name in required)
