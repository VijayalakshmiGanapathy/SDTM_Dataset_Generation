"""Focused VS terminology tests for configured vital-sign test records."""

from dataset_generation.generators.codelist_generator import CodelistGenerator
from dataset_generation.tests.conftest import make_variable


def test_vital_sign_fields_are_resolved_from_one_configured_record(study_config):
    generator = CodelistGenerator()

    code = generator.generate(
        make_variable("VSTESTCD", codelist="VSTESTCD", domain="VS"),
        study_config,
        "VS",
        2,
    )
    name = generator.generate(
        make_variable("VSTEST", codelist="VSTEST", domain="VS"),
        study_config,
        "VS",
        2,
    )
    result = generator.generate(
        make_variable("VSSTRESC", codelist="VSSTRESC", domain="VS"),
        study_config,
        "VS",
        2,
    )
    unit = generator.generate(
        make_variable("VSSTRESU", codelist="VSRESU", domain="VS"),
        study_config,
        "VS",
        2,
    )

    assert (code, name, result, unit) == (
        "DIABP",
        "Diastolic Blood Pressure",
        "81.3",
        "mmHg",
    )


def test_vital_sign_position_codelist_resolves(study_config):
    value = CodelistGenerator().generate(
        make_variable("VSPOS", codelist="POSITION", domain="VS"),
        study_config,
        "VS",
        1,
    )

    assert value in {"SITTING", "STANDING", "SUPINE"}
