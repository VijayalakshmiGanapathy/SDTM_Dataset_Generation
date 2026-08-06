"""Focused AG terminology, metadata, and pipeline tests."""

import csv
from datetime import datetime

from dataset_generation.config.terminology.repository import TerminologyRepository
from dataset_generation.generators.codelist_generator import CodelistGenerator
from dataset_generation.config.metadata.providers.yaml_provider import YamlMetadataProvider
from dataset_generation.pipeline import InvalidDatasetPipeline, ValidDatasetPipeline
from dataset_generation.tests.conftest import make_variable


def test_ag_agent_fields_resolve_from_one_configured_record(study_config):
    generator = CodelistGenerator()
    record = TerminologyRepository().load_records("PROCEDURE AGENT")[1]
    mapping = {
        "AGTRT": "reported_name",
        "AGDECOD": "standardized_name",
        "AGCLAS": "agent_class",
        "AGCLASCD": "agent_class_code",
    }
    for variable_name, field_name in mapping.items():
        value = generator.generate(
            make_variable(variable_name, codelist="PROCEDURE AGENT", domain="AG"),
            study_config,
            "AG",
            2,
        )
        assert value == record[field_name]


def test_ag_metadata_uses_standard_presponse_and_occurrence_variables():
    names = set(YamlMetadataProvider().get_domain_variables("AG"))
    assert {"AGPRESP", "AGOCCUR", "AGDOSE", "AGDOSU", "AGROUTE", "AGENDTC"} <= names
    assert "AGRESP" not in names


def test_ag_valid_and_invalid_datasets_generate(tmp_path, monkeypatch):
    monkeypatch.setattr("pipeline.settings.csv_valid_dir", lambda _rule: tmp_path / "valid")
    monkeypatch.setattr("pipeline.settings.csv_invalid_dir", lambda _rule: tmp_path / "invalid")
    valid_path = ValidDatasetPipeline().run("SD0002", "AG")
    invalid_path = InvalidDatasetPipeline().run("SD0002", "AG")

    with valid_path.open(newline="", encoding="utf-8") as handle:
        valid_rows = list(csv.DictReader(handle))
    with invalid_path.open(newline="", encoding="utf-8") as handle:
        invalid_rows = list(csv.DictReader(handle))

    agents = {
        record["reported_name"]: record
        for record in TerminologyRepository().load_records("PROCEDURE AGENT")
    }
    assert valid_rows and invalid_rows
    assert all(row["STUDYID"] and row["DOMAIN"] == "AG" and row["USUBJID"] for row in valid_rows)
    assert all(row["AGSEQ"] and row["AGTRT"] and row["AGDOSE"] for row in valid_rows)
    assert all(agents[row["AGTRT"]]["standardized_name"] == row["AGDECOD"] for row in valid_rows)
    assert all(row["AGPRESP"] in {"Y", "N"} and row["AGOCCUR"] in {"Y", "N"} for row in valid_rows)
    assert all(row["AGDOSU"] and row["AGROUTE"] and row["VISIT"] for row in valid_rows)
    assert all(datetime.fromisoformat(row["AGENDTC"]) for row in valid_rows)
    assert any(not row[name] for row in invalid_rows for name in ("STUDYID", "DOMAIN", "USUBJID", "AGSEQ", "AGTRT"))
