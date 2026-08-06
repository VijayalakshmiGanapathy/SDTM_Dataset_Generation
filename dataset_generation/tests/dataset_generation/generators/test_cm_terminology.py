"""Focused CM terminology tests derived from the representative CM sample."""

import pytest

from dataset_generation.generators.codelist_generator import CodelistGenerator
from dataset_generation.tests.conftest import make_variable


@pytest.mark.parametrize(
    ("codelist", "expected_values"),
    [
        ("ND", {"NOT DONE"}),
        ("UNIT", {"mg", "ug"}),
        ("FRM", {"TABLET", "CAPSULE", "SOLUTION", "INHALATION"}),
        ("FREQ", {"QD", "BID", "TID", "PRN"}),
        ("ROUTE", {"ORAL", "RESPIRATORY (INHALATION)"}),
    ],
)
def test_cm_codelists_resolve_to_configured_terminology(
    study_config, codelist, expected_values
):
    value = CodelistGenerator().generate(
        make_variable("CMTEST", codelist=codelist, domain="CM"),
        study_config,
        "CM",
        1,
    )

    assert value in expected_values
