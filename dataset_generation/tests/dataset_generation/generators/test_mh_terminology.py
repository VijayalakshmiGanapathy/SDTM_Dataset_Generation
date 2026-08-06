"""Focused MH terminology, metadata, and pipeline tests."""

import csv
import copy
from datetime import datetime

import pytest

from dataset_generation.config.terminology.repository import TerminologyRepository
from dataset_generation.generators.codelist_generator import CodelistGenerator
from dataset_generation.config.metadata.providers.yaml_provider import YamlMetadataProvider
from dataset_generation.pipeline import InvalidDatasetPipeline, ValidDatasetPipeline
from dataset_generation.tests.conftest import make_variable


def test_mh_meddra_fields_resolve_from_one_hierarchy_record(study_config):
    generator = CodelistGenerator()
    decoded = generator.generate(
        make_variable("MHDECOD", codelist="MedDRA", domain="MH"),
        study_config,
        "MH",
        2,
    )
    body_system = generator.generate(
        make_variable("MHBODSYS", codelist="MedDRA", domain="MH"),
        study_config,
        "MH",
        2,
    )
    record = TerminologyRepository().load_records("MedDRA")[1]

    assert decoded == record["pt"]
    assert body_system == record["soc"]


@pytest.mark.parametrize(
    ("variable_name", "codelist", "expected_values"),
    [
        (
            "MHEVDTYP",
            "MHEDTTYP",
            {
                "CURRENT DISEASE PRESENTATION",
                "DIAGNOSIS",
                "DISEASE RELAPSE",
                "EPISODE",
                "EXACERBATION",
                "INITIAL DIAGNOSIS",
                "PROGRESSION",
                "SYMPTOM ONSET",
            },
        ),
        ("MHENRF", "STENRF", {"BEFORE", "DURING", "AFTER"}),
        ("EPOCH", "EPOCH", {"Screening", "Treatment", "Follow-up"}),
    ],
)
def test_mh_codelists_resolve(study_config, variable_name, codelist, expected_values):
    study_config = copy.deepcopy(study_config)
    if codelist == "EPOCH":
        study_config["epochs"] = ["Screening", "Treatment", "Follow-up"]

    value = CodelistGenerator().generate(
        make_variable(variable_name, codelist=codelist, domain="MH"),
        study_config,
        "MH",
        1,
    )

    assert value in expected_values


def test_mh_metadata_includes_sample_study_day_variables():
    names = set(YamlMetadataProvider().get_domain_variables("MH"))

    assert {"MHSTDY", "MHENDY"} <= names


def test_mh_valid_and_invalid_datasets_generate(tmp_path, monkeypatch):
    monkeypatch.setattr("pipeline.settings.csv_valid_dir", lambda _rule: tmp_path / "valid")
    monkeypatch.setattr("pipeline.settings.csv_invalid_dir", lambda _rule: tmp_path / "invalid")

    valid_path = ValidDatasetPipeline().run("SD0002", "MH")
    invalid_path = InvalidDatasetPipeline().run("SD0002", "MH")

    with valid_path.open(newline="", encoding="utf-8") as handle:
        valid_rows = list(csv.DictReader(handle))
    with invalid_path.open(newline="", encoding="utf-8") as handle:
        invalid_rows = list(csv.DictReader(handle))

    assert valid_rows and invalid_rows
    assert all(row["STUDYID"] and row["DOMAIN"] == "MH" for row in valid_rows)
    assert all(row["USUBJID"] and row["MHSEQ"] and row["MHTERM"] for row in valid_rows)
    assert all(row["MHDECOD"] and row["MHBODSYS"] for row in valid_rows)
    assert all(datetime.fromisoformat(row["MHSTDTC"]) for row in valid_rows)
    assert all(datetime.fromisoformat(row["MHENDTC"]) for row in valid_rows)
    assert all(row["MHSTDY"] and row["MHENDY"] for row in valid_rows)
    assert all(row["MHENRF"] in {"BEFORE", "DURING", "AFTER"} for row in valid_rows)
    assert any(
        not row[required]
        for row in invalid_rows
        for required in ("STUDYID", "DOMAIN", "USUBJID", "MHSEQ", "MHTERM")
    )
