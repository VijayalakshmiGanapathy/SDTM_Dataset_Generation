"""Focused EC terminology, metadata, and pipeline tests."""

import csv
from datetime import datetime

from dataset_generation.config.terminology.repository import TerminologyRepository
from dataset_generation.generators.codelist_generator import CodelistGenerator
from dataset_generation.config.metadata.providers.yaml_provider import YamlMetadataProvider
from dataset_generation.pipeline import InvalidDatasetPipeline, ValidDatasetPipeline
from dataset_generation.tests.conftest import make_variable


def test_ec_treatment_resolves_from_configured_records(study_config):
    generator = CodelistGenerator()
    records = TerminologyRepository().load_records("COLLECTED EXPOSURE")
    for subject_num, record in enumerate(records, start=1):
        value = generator.generate(
            make_variable("ECTRT", codelist="COLLECTED EXPOSURE", domain="EC"),
            study_config,
            "EC",
            subject_num,
        )
        assert value == record["treatment_name"]


def test_ec_controlled_terminology_is_metadata_driven(study_config):
    generator = CodelistGenerator()
    expected = {
        "BRDGMOOD": {"PERFORMED", "SCHEDULED"},
        "PORTOT": {"ENTIRE", "SINGLE", "SEGMENT", "MANY"},
    }
    for codelist, values in expected.items():
        assert set(TerminologyRepository().load(codelist)) == values
        generated = {
            generator.generate(
                make_variable("ECMOOD", codelist=codelist, domain="EC"),
                study_config,
                "EC",
                row_index,
            )
            for row_index in range(1, 20)
        }
        assert generated <= values
        assert generated


def test_ec_metadata_uses_current_occurrence_model():
    names = set(YamlMetadataProvider().get_domain_variables("EC"))
    assert {
        "ECMOOD",
        "ECPRESP",
        "ECOCCUR",
        "ECREASOC",
        "ECDOSE",
        "ECDOSTXT",
        "ECDOSU",
        "ECDOSFRM",
        "ECDOSFRQ",
        "ECROUTE",
        "EPOCH",
        "ECSTDTC",
        "ECENDTC",
        "ECSTDY",
        "ECENDY",
    } <= names
    assert {"ECSTAT", "ECREASND", "VISITNUM", "VISIT"}.isdisjoint(names)


def test_ec_valid_and_invalid_datasets_generate(tmp_path, monkeypatch):
    monkeypatch.setattr("pipeline.settings.csv_valid_dir", lambda _rule: tmp_path / "valid")
    monkeypatch.setattr("pipeline.settings.csv_invalid_dir", lambda _rule: tmp_path / "invalid")
    valid_path = ValidDatasetPipeline().run("SD0002", "EC")
    invalid_path = InvalidDatasetPipeline().run("SD0002", "EC")

    with valid_path.open(newline="", encoding="utf-8") as handle:
        valid_rows = list(csv.DictReader(handle))
    with invalid_path.open(newline="", encoding="utf-8") as handle:
        invalid_rows = list(csv.DictReader(handle))

    treatments = {
        record["treatment_name"]
        for record in TerminologyRepository().load_records("COLLECTED EXPOSURE")
    }
    assert valid_rows and invalid_rows
    assert all(row["STUDYID"] and row["DOMAIN"] == "EC" and row["USUBJID"] for row in valid_rows)
    assert all(row["ECSEQ"] and row["ECTRT"] in treatments for row in valid_rows)
    assert all(row["ECMOOD"] in {"PERFORMED", "SCHEDULED"} for row in valid_rows)
    assert all(row["ECPRESP"] in {"Y", "N"} and row["ECOCCUR"] in {"Y", "N"} for row in valid_rows)
    assert all(row["ECDOSE"] and row["ECDOSU"] and row["ECDOSFRM"] for row in valid_rows)
    assert all(row["ECDOSFRQ"] and row["ECROUTE"] and row["EPOCH"] for row in valid_rows)
    assert all(datetime.fromisoformat(row["ECSTDTC"]) for row in valid_rows)
    assert all(datetime.fromisoformat(row["ECENDTC"]) for row in valid_rows)
    assert all(row["ECSTDY"] and row["ECENDY"] for row in valid_rows)
    required = ("STUDYID", "DOMAIN", "USUBJID", "ECSEQ", "ECTRT")
    assert any(not row[name] for row in invalid_rows for name in required)
