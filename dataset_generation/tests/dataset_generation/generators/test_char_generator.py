"""
Unit tests for dataset_generation/generators/char_generator.py.

Covers:
    - Returns a non-empty string
    - Truncates to variable.length when set
    - No truncation when length is None
    - Subject number is embedded in the output
    - Different subject_nums produce different values
"""

import pytest

from dataset_generation.generators.char_generator import CharGenerator
from dataset_generation.tests.conftest import make_variable


@pytest.fixture()
def gen() -> CharGenerator:
    return CharGenerator()


class TestReturnType:
    def test_returns_string(self, gen, study_config):
        result = gen.generate(make_variable("VISIT"), study_config, "DM", 1)
        assert isinstance(result, str)

    def test_returns_non_empty_string(self, gen, study_config):
        result = gen.generate(make_variable("VISIT"), study_config, "DM", 1)
        assert len(result) > 0


class TestLengthConstraint:
    def test_respects_length(self, gen, study_config):
        result = gen.generate(make_variable("VISIT", length=5), study_config, "DM", 1)
        assert len(result) <= 5

    def test_no_truncation_when_length_is_none(self, gen, study_config):
        result = gen.generate(make_variable("VISIT", length=None), study_config, "DM", 1)
        assert isinstance(result, str) and len(result) > 0

    def test_length_one_returns_single_char(self, gen, study_config):
        result = gen.generate(make_variable("X", length=1), study_config, "DM", 1)
        assert len(result) == 1


class TestSubjectNumEmbedded:
    def test_subject_num_in_output(self, gen, study_config):
        result = gen.generate(make_variable("VISIT"), study_config, "DM", 7)
        assert "7" in result

    def test_different_subject_nums_produce_different_values(self, gen, study_config):
        v = make_variable("VISIT")
        r1 = gen.generate(v, study_config, "DM", 1)
        r2 = gen.generate(v, study_config, "DM", 2)
        assert r1 != r2
