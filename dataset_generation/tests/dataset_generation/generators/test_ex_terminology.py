"""Focused EX tests for reusable anatomical qualifier terminology."""

import pytest

from dataset_generation.generators.codelist_generator import CodelistGenerator
from dataset_generation.tests.conftest import make_variable


@pytest.mark.parametrize(
    ("codelist", "expected_values"),
    [
        (
            "LAT",
            {
                "BILATERAL",
                "CONTRALATERAL",
                "IPSILATERAL",
                "LATERAL",
                "LEFT",
                "RIGHT",
                "UNILATERAL",
            },
        ),
        ("DIR", {"ANTERIOR", "LOWER", "PROXIMAL", "UPPER"}),
    ],
)
def test_ex_anatomical_qualifier_codelists_resolve(
    study_config, codelist, expected_values
):
    value = CodelistGenerator().generate(
        make_variable("EXTEST", codelist=codelist, domain="EX"),
        study_config,
        "EX",
        1,
    )

    assert value in expected_values
