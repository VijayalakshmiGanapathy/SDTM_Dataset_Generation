"""Focused DS terminology and pipeline-generation tests."""

import csv
import copy
from datetime import datetime

import pytest

from dataset_generation.generators.codelist_generator import CodelistGenerator
from dataset_generation.pipeline import InvalidDatasetPipeline, ValidDatasetPipeline
from dataset_generation.tests.conftest import make_variable


@pytest.mark.parametrize(
    ("variable_name", "codelist", "expected_values"),
    [
        (
            "DSDECOD",
            "NCOMPLT | PROTMLST | OTHEVENT",
            {
                "ADVERSE EVENT",
                "COMPLETED",
                "DEATH",
                "INFORMED CONSENT OBTAINED",
                "LACK OF EFFICACY",
                "LOST TO FOLLOW-UP",
                "PHYSICIAN DECISION",
                "PREGNANCY",
                "PROTOCOL DEVIATION",
                "RANDOMIZED",
                "SCREEN FAILURE",
                "WITHDRAWAL BY SUBJECT",
            },
        ),
        ("DSCAT", "DSCAT", {"DISPOSITION EVENT", "PROTOCOL MILESTONE"}),
        ("DSSCAT", "DSSCAT", {"STUDY PARTICIPATION"}),
        ("EPOCH", "EPOCH", {"Screening", "Treatment", "Follow-up"}),
    ],
)
def test_ds_codelists_resolve(study_config, variable_name, codelist, expected_values):
    study_config = copy.deepcopy(study_config)
    if codelist == "EPOCH":
        study_config["epochs"] = ["Screening", "Treatment", "Follow-up"]
    value = CodelistGenerator().generate(
        make_variable(variable_name, codelist=codelist, domain="DS"),
        study_config,
        "DS",
        1,
    )

    assert value in expected_values


def test_ds_valid_and_invalid_datasets_generate(tmp_path, monkeypatch):
    monkeypatch.setattr("pipeline.settings.csv_valid_dir", lambda _rule: tmp_path / "valid")
    monkeypatch.setattr("pipeline.settings.csv_invalid_dir", lambda _rule: tmp_path / "invalid")

    valid_path = ValidDatasetPipeline().run("SD0002", "DS")
    invalid_path = InvalidDatasetPipeline().run("SD0002", "DS")

    with valid_path.open(newline="", encoding="utf-8") as handle:
        valid_rows = list(csv.DictReader(handle))
    with invalid_path.open(newline="", encoding="utf-8") as handle:
        invalid_rows = list(csv.DictReader(handle))

    assert valid_rows
    assert invalid_rows
    assert all(row["STUDYID"] and row["DOMAIN"] == "DS" for row in valid_rows)
    assert all(row["USUBJID"] and row["DSSEQ"] and row["DSTERM"] and row["DSDECOD"] for row in valid_rows)
    assert all(row["DSCAT"] in {"DISPOSITION EVENT", "PROTOCOL MILESTONE"} for row in valid_rows)
    assert all(row["EPOCH"] in {"Screening", "Treatment", "Follow-up"} for row in valid_rows)
    assert all(datetime.fromisoformat(row["DSSTDTC"]) for row in valid_rows)
    assert all(int(row["DSSTDY"]) >= 1 for row in valid_rows)
    assert any(
        not row[required]
        for row in invalid_rows
        for required in ("STUDYID", "DOMAIN", "USUBJID", "DSSEQ", "DSTERM", "DSDECOD")
    )
