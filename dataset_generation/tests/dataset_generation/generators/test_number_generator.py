"""
Unit tests for dataset_generation/generators/number_generator.py.

Covers:
    - AGE is within demographics.age.min / .max bounds
    - Generic Num variable is within default bounds [1, 999]
    - Missing demographics.age raises ConfigurationError
    - Same subject_num produces same result (reproducibility)
    - Returns int
"""

import pytest

from dataset_generation.generators.number_generator import NumberGenerator
from dataset_generation.tests.conftest import make_variable
from dataset_generation.utils.exceptions import ConfigurationError


@pytest.fixture()
def gen() -> NumberGenerator:
    return NumberGenerator()


class TestAgeBounds:
    def test_age_within_configured_bounds(self, gen, study_config):
        v = make_variable("AGE", data_type="Num")
        for i in range(1, 20):
            result = gen.generate(v, study_config, "DM", i)
            assert 18 <= result <= 75

    def test_age_returns_int(self, gen, study_config):
        result = gen.generate(make_variable("AGE", data_type="Num"), study_config, "DM", 1)
        assert isinstance(result, int)

    def test_missing_age_config_raises(self, gen, study_config):
        del study_config["demographics"]["age"]
        with pytest.raises(ConfigurationError):
            gen.generate(make_variable("AGE", data_type="Num"), study_config, "DM", 1)

    def test_missing_age_min_raises(self, gen, study_config):
        del study_config["demographics"]["age"]["min"]
        with pytest.raises(ConfigurationError):
            gen.generate(make_variable("AGE", data_type="Num"), study_config, "DM", 1)


class TestDefaultNumBounds:
    def test_generic_num_within_default_bounds(self, gen, study_config):
        result = gen.generate(make_variable("VISITNUM", data_type="Num"), study_config, "DM", 1)
        assert 1 <= result <= 999

    def test_generic_num_returns_int(self, gen, study_config):
        result = gen.generate(make_variable("VISITNUM", data_type="Num"), study_config, "DM", 1)
        assert isinstance(result, int)


class TestReproducibility:
    def test_same_subject_num_same_result(self, gen, study_config):
        v = make_variable("AGE", data_type="Num")
        assert gen.generate(v, study_config, "DM", 3) == gen.generate(v, study_config, "DM", 3)

    def test_different_subject_nums_may_differ(self, gen, study_config):
        v = make_variable("AGE", data_type="Num")
        results = {gen.generate(v, study_config, "DM", i) for i in range(1, 30)}
        # With 30 subjects across [18,75] range, expect more than 1 unique value
        assert len(results) > 1
