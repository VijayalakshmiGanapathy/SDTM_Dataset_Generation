"""Focused LB terminology tests for configured laboratory data sources."""

import pytest

from dataset_generation.generators.codelist_generator import CodelistGenerator
from dataset_generation.tests.conftest import make_variable


def test_lab_test_fields_are_resolved_from_one_configured_record(study_config):
    generator = CodelistGenerator()

    code = generator.generate(
        make_variable("LBTESTCD", codelist="LBTESTCD", domain="LB"),
        study_config,
        "LB",
        2,
    )
    name = generator.generate(
        make_variable("LBTEST", codelist="LBTEST", domain="LB"),
        study_config,
        "LB",
        2,
    )
    result = generator.generate(
        make_variable("LBSTRESC", codelist="LBSTRESC", domain="LB"),
        study_config,
        "LB",
        2,
    )
    loinc = generator.generate(
        make_variable("LBLOINC", codelist="LBLOINC", domain="LB"),
        study_config,
        "LB",
        2,
    )

    assert (code, name, result, loinc) == (
        "AST",
        "Aspartate Aminotransferase",
        "22.69",
        "1920-8",
    )


@pytest.mark.parametrize(
    ("codelist", "expected_values"),
    [
        ("LBUNIT", {"U/L", "umol/L", "mmol/L", "g/L", "10^9/L"}),
        ("NRIND", {"LOW", "NORMAL", "HIGH", "ABNORMAL"}),
        ("SPECTYPE", {"SERUM", "PLASMA", "WHOLE BLOOD"}),
        ("SPECCOND", {"NORMAL", "HEMOLYZED"}),
    ],
)
def test_lb_finite_codelists_resolve(study_config, codelist, expected_values):
    value = CodelistGenerator().generate(
        make_variable("LBTEST", codelist=codelist, domain="LB"),
        study_config,
        "LB",
        1,
    )

    assert value in expected_values
