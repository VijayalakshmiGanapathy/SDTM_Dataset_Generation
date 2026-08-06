"""Focused tests for generic ISO 8601 duration generation."""

import re

import pytest

from dataset_generation.generators.duration_generator import DurationGenerator
from dataset_generation.tests.conftest import make_variable
from dataset_generation.utils.exceptions import ConfigurationError

_DURATION = re.compile(r"^P(?:(?:[1-9]\d*)D)?(?:T(?:[1-9]\d*)H)?$")


@pytest.fixture()
def generator() -> DurationGenerator:
    return DurationGenerator()


def _config(**duration_settings) -> dict:
    return {
        "generation": {"random_seed": 42},
        "duration_generation": duration_settings,
    }


def test_generates_day_duration(generator):
    result = generator.generate(
        make_variable("DURATION", codelist="ISO 8601 duration"),
        _config(min_days=7, max_days=7, min_hours=0, max_hours=0),
        "XX",
        1,
    )

    assert result == "P7D"


def test_generates_hour_duration(generator):
    result = generator.generate(
        make_variable("DURATION", codelist="ISO 8601 duration"),
        _config(min_days=0, max_days=0, min_hours=12, max_hours=12),
        "XX",
        1,
    )

    assert result == "PT12H"


def test_generates_combined_day_and_hour_duration(generator):
    result = generator.generate(
        make_variable("DURATION", codelist="ISO 8601 duration"),
        _config(min_days=2, max_days=2, min_hours=6, max_hours=6),
        "XX",
        1,
    )

    assert result == "P2DT6H"
    assert _DURATION.fullmatch(result)


def test_rejects_invalid_duration_bounds(generator):
    with pytest.raises(ConfigurationError, match="non-negative"):
        generator.generate(
            make_variable("DURATION", codelist="ISO 8601 duration"),
            _config(min_days=4, max_days=1, min_hours=0, max_hours=0),
            "XX",
            1,
        )


def test_rejects_zero_only_duration_bounds(generator):
    with pytest.raises(ConfigurationError, match="non-zero"):
        generator.generate(
            make_variable("DURATION", codelist="ISO 8601 duration"),
            _config(min_days=0, max_days=0, min_hours=0, max_hours=0),
            "XX",
            1,
        )
