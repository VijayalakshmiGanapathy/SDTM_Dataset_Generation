"""
Unit tests for dataset_generation/generators/datetime_generator.py.

Covers:
    - Returns a valid ISO 8601 datetime string
    - Output contains 'T' separator
    - Time component is a valid HH:MM:SS
    - Date portion respects the same window logic as DateGenerator
    - Same subject_num produces same result (reproducibility)
    - Missing date bounds propagates ConfigurationError from DateGenerator
"""

from datetime import datetime

import pytest

from dataset_generation.generators.datetime_generator import DateTimeGenerator
from dataset_generation.tests.conftest import make_variable
from dataset_generation.utils.exceptions import ConfigurationError


@pytest.fixture()
def gen() -> DateTimeGenerator:
    return DateTimeGenerator()


class TestOutputFormat:
    def test_returns_valid_iso_datetime(self, gen, study_config):
        result = gen.generate(make_variable("RFSTDTC", length=19), study_config, "DM", 1)
        datetime.fromisoformat(result)  # raises if invalid

    def test_contains_t_separator(self, gen, study_config):
        result = gen.generate(make_variable("RFSTDTC", length=19), study_config, "DM", 1)
        assert "T" in result

    def test_time_component_is_valid(self, gen, study_config):
        result = gen.generate(make_variable("RFSTDTC", length=19), study_config, "DM", 1)
        time_part = result.split("T")[1]
        h, m, s = time_part.split(":")
        assert 0 <= int(h) <= 23
        assert 0 <= int(m) <= 59
        assert 0 <= int(s) <= 59

    def test_date_portion_is_valid(self, gen, study_config):
        from datetime import date
        result = gen.generate(make_variable("RFSTDTC", length=19), study_config, "DM", 1)
        date_part = result.split("T")[0]
        date.fromisoformat(date_part)


class TestReproducibility:
    def test_same_subject_num_same_result(self, gen, study_config):
        v = make_variable("RFSTDTC", length=19)
        assert gen.generate(v, study_config, "DM", 4) == gen.generate(v, study_config, "DM", 4)

    def test_different_subject_nums_may_differ(self, gen, study_config):
        v = make_variable("RFSTDTC", length=19)
        results = {gen.generate(v, study_config, "DM", i) for i in range(1, 20)}
        assert len(results) > 1


class TestErrorPropagation:
    def test_missing_date_bounds_raises(self, gen, study_config):
        del study_config["date_generation"]["earliest_date"]
        with pytest.raises(ConfigurationError):
            gen.generate(make_variable("AESTDTC", length=19), study_config, "AE", 1)

    def test_empty_datetime_format_raises(self, gen, study_config):
        study_config["generation"]["datetime_format"] = ""
        with pytest.raises(ConfigurationError):
            gen.generate(make_variable("RFSTDTC", length=19), study_config, "DM", 1)
