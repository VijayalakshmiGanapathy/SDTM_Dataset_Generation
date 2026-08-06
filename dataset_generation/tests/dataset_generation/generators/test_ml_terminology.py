"""Focused ML terminology, metadata, and pipeline tests."""

import csv
from datetime import datetime

from dataset_generation.config.terminology.repository import TerminologyRepository
from dataset_generation.generators.codelist_generator import CodelistGenerator
from dataset_generation.config.metadata.providers.yaml_provider import YamlMetadataProvider
from dataset_generation.pipeline import InvalidDatasetPipeline, ValidDatasetPipeline
from dataset_generation.tests.conftest import make_variable


def test_ml_fields_resolve_from_one_configured_meal_record(study_config):
    generator = CodelistGenerator()
    records = TerminologyRepository().load_records("MEAL")
    mapping = {
        "MLTRT": "treatment_name",
        "MLCAT": "category",
        "MLSCAT": "subcategory",
        "MLDOSU": "dose_unit",
        "MLDOSFRM": "dose_form",
    }
    for subject_num, record in enumerate(records, start=1):
        for variable_name, field_name in mapping.items():
            value = generator.generate(
                make_variable(variable_name, codelist="MEAL", domain="ML"),
                study_config,
                "ML",
                subject_num,
            )
            assert value == record[field_name]


def test_ml_reuses_configured_study_milestones(study_config):
    generator = CodelistGenerator()
    records = TerminologyRepository().load_records("STUDY MILESTONE")
    for subject_num, record in enumerate(records, start=1):
        value = generator.generate(
            make_variable("MIDS", codelist="STUDY MILESTONE", domain="ML"),
            study_config,
            "ML",
            subject_num,
        )
        assert value == record["identifier"]


def test_ml_metadata_uses_current_timing_and_milestone_names():
    names = set(YamlMetadataProvider().get_domain_variables("ML"))
    assert {
        "MLSEQ",
        "MLTRT",
        "MLCAT",
        "MLPRESP",
        "MLOCCUR",
        "MLDOSE",
        "MLDOSU",
        "MLDTC",
        "MLSTDTC",
        "MLENDTC",
        "MLDUR",
        "MLELTM",
        "MIDS",
        "RELMIDS",
        "MIDSDTC",
    } <= names
    assert {"MLEVINT", "MLREFID", "MS", "MLMIDS", "MLMIDSTC"}.isdisjoint(names)


def test_ml_valid_and_invalid_datasets_generate(tmp_path, monkeypatch):
    monkeypatch.setattr("pipeline.settings.csv_valid_dir", lambda _rule: tmp_path / "valid")
    monkeypatch.setattr("pipeline.settings.csv_invalid_dir", lambda _rule: tmp_path / "invalid")
    valid_path = ValidDatasetPipeline().run("SD0002", "ML")
    invalid_path = InvalidDatasetPipeline().run("SD0002", "ML")

    with valid_path.open(newline="", encoding="utf-8") as handle:
        valid_rows = list(csv.DictReader(handle))
    with invalid_path.open(newline="", encoding="utf-8") as handle:
        invalid_rows = list(csv.DictReader(handle))

    meals = {
        record["treatment_name"]: record
        for record in TerminologyRepository().load_records("MEAL")
    }
    milestones = {
        record["identifier"]
        for record in TerminologyRepository().load_records("STUDY MILESTONE")
    }
    assert valid_rows and invalid_rows
    assert all(row["STUDYID"] and row["DOMAIN"] == "ML" and row["USUBJID"] for row in valid_rows)
    assert all(row["MLSEQ"] and row["MLTRT"] in meals for row in valid_rows)
    assert all(row["MLCAT"] == meals[row["MLTRT"]]["category"] for row in valid_rows)
    assert all(row["MLDOSU"] == meals[row["MLTRT"]]["dose_unit"] for row in valid_rows)
    assert all(row["MLDOSFRM"] == meals[row["MLTRT"]]["dose_form"] for row in valid_rows)
    assert all(row["MLPRESP"] in {"Y", "N"} and row["MLOCCUR"] in {"Y", "N"} for row in valid_rows)
    assert all(row["MLDOSE"] and row["VISITNUM"] and row["VISIT"] and row["EPOCH"] for row in valid_rows)
    assert all(datetime.fromisoformat(row[name]) for row in valid_rows for name in ("MLDTC", "MLSTDTC", "MLENDTC", "MIDSDTC"))
    assert all(row["MLDUR"].startswith("P") and row["MLELTM"].startswith("P") for row in valid_rows)
    assert all(row["MIDS"] in milestones and row["RELMIDS"] for row in valid_rows)
    required = ("STUDYID", "DOMAIN", "USUBJID", "MLSEQ", "MLTRT")
    assert any(not row[name] for row in invalid_rows for name in required)
