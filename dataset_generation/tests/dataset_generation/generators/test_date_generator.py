"""
Unit tests for dataset_generation/generators/date_generator.py.

Covers:
    - RFSTDTC / RFENDTC / RFXSTDTC / RFXENDTC within reference window
    - RFICDTC within consent window
    - RFPENDTC within participation_end window
    - Generic DTC variable within date_generation bounds
    - Output is valid ISO 8601 date string
    - Missing earliest_date raises ConfigurationError
    - Invalid date string raises ConfigurationError
    - Same subject_num produces same result (reproducibility)
"""

from datetime import date

import pytest

from dataset_generation.generators.date_generator import DateGenerator
from dataset_generation.tests.conftest import make_variable
from dataset_generation.utils.exceptions import ConfigurationError


@pytest.fixture()
def gen() -> DateGenerator:
    return DateGenerator()


def _parse(value: str) -> date:
    return date.fromisoformat(value)


class TestReferenceWindowVariables:
    @pytest.mark.parametrize("var_name", ["RFSTDTC", "RFENDTC", "RFXSTDTC", "RFXENDTC"])
    def test_within_reference_window(self, gen, study_config, var_name):
        result = gen.generate(make_variable(var_name, length=10), study_config, "DM", 1)
        assert date(2023, 1, 15) <= _parse(result) <= date(2024, 3, 31)

    def test_result_is_valid_iso_date(self, gen, study_config):
        result = gen.generate(make_variable("RFSTDTC", length=10), study_config, "DM", 1)
        _parse(result)  # raises ValueError if invalid


class TestConsentWindow:
    def test_rficdtc_within_consent_window(self, gen, study_config):
        result = gen.generate(make_variable("RFICDTC", length=10), study_config, "DM", 1)
        assert date(2022, 12, 1) <= _parse(result) <= date(2023, 1, 14)


class TestParticipationEndWindow:
    def test_rfpendtc_within_participation_window(self, gen, study_config):
        result = gen.generate(make_variable("RFPENDTC", length=10), study_config, "DM", 1)
        assert date(2024, 4, 1) <= _parse(result) <= date(2024, 6, 30)


class TestDefaultWindow:
    def test_generic_dtc_within_full_window(self, gen, study_config):
        result = gen.generate(make_variable("AESTDTC", length=10), study_config, "AE", 1)
        assert date(2022, 12, 1) <= _parse(result) <= date(2024, 6, 30)

    def test_missing_earliest_date_raises(self, gen, study_config):
        del study_config["date_generation"]["earliest_date"]
        with pytest.raises(ConfigurationError):
            gen.generate(make_variable("AESTDTC", length=10), study_config, "AE", 1)

    def test_invalid_date_string_raises(self, gen, study_config):
        study_config["date_generation"]["earliest_date"] = "not-a-date"
        with pytest.raises(ConfigurationError):
            gen.generate(make_variable("AESTDTC", length=10), study_config, "AE", 1)


class TestReproducibility:
    def test_same_subject_num_same_result(self, gen, study_config):
        v = make_variable("RFSTDTC", length=10)
        assert gen.generate(v, study_config, "DM", 4) == gen.generate(v, study_config, "DM", 4)

    def test_different_subject_nums_may_differ(self, gen, study_config):
        v = make_variable("AESTDTC", length=10)
        results = {gen.generate(v, study_config, "AE", i) for i in range(1, 20)}
        assert len(results) > 1
