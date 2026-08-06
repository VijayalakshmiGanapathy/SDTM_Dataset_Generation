"""Focused metadata-routing tests for ISO 8601 duration variables."""

from dataset_generation.value_factory import ValueFactory
from dataset_generation.tests.conftest import make_variable


def test_factory_routes_iso_duration_metadata_to_duration_generator(study_config):
    study_config["duration_generation"] = {
        "min_days": 1,
        "max_days": 1,
        "min_hours": 0,
        "max_hours": 0,
    }

    result = ValueFactory().generate_value(
        make_variable("ANYDUR", codelist="ISO 8601 duration"),
        study_config,
        "XX",
        1,
    )

    assert result == "P1D"
