"""
Unit tests for dataset_generation/generators/codelist_generator.py.

Covers:
    - Returns a value from the correct codelist
    - Weighted distribution (SEX, RACE, ETHNIC) stays within codelist
    - Uniform distribution (COUNTRY) stays within codelist
    - Missing codelist raises ConfigurationError
    - Null codelist raises ConfigurationError
    - Same subject_num produces same result (reproducibility)
    - Different subject_nums may produce different results
"""

import pytest

from dataset_generation.generators.codelist_generator import CodelistGenerator
from tests.conftest import make_variable
from utils.exceptions import ConfigurationError


@pytest.fixture()
def gen() -> CodelistGenerator:
    return CodelistGenerator()


class TestCodelistResolution:
    def test_returns_value_from_sex_codelist(self, gen, study_config):
        result = gen.generate(make_variable("SEX", codelist="SEX"), study_config, "DM", 1)
        assert result in ["M", "F", "U"]

    def test_returns_value_from_country_codelist(self, gen, study_config):
        result = gen.generate(make_variable("COUNTRY", codelist="COUNTRY"), study_config, "DM", 1)
        assert result in ["USA", "GBR", "DEU"]

    def test_returns_value_from_ageu_codelist(self, gen, study_config):
        result = gen.generate(make_variable("AGEU", codelist="AGEU"), study_config, "DM", 1)
        assert result == "YEARS"

    def test_missing_codelist_raises(self, gen, study_config):
        with pytest.raises(ConfigurationError, match="NONEXISTENT"):
            gen.generate(make_variable("X", codelist="NONEXISTENT"), study_config, "DM", 1)

    def test_null_codelist_raises(self, gen, study_config):
        with pytest.raises(ConfigurationError):
            gen.generate(make_variable("STUDYID", codelist=None), study_config, "DM", 1)


class TestWeightedDistribution:
    def test_weighted_sex_stays_in_codelist(self, gen, study_config):
        v = make_variable("SEX", codelist="SEX")
        results = {gen.generate(v, study_config, "DM", i) for i in range(1, 20)}
        assert results.issubset({"M", "F", "U"})

    def test_weighted_race_stays_in_codelist(self, gen, study_config):
        v = make_variable("RACE", codelist="RACE")
        results = {gen.generate(v, study_config, "DM", i) for i in range(1, 20)}
        assert results.issubset({"WHITE", "ASIAN"})

    def test_weighted_ethnic_stays_in_codelist(self, gen, study_config):
        v = make_variable("ETHNIC", codelist="ETHNIC")
        results = {gen.generate(v, study_config, "DM", i) for i in range(1, 20)}
        assert results.issubset({"NOT HISPANIC OR LATINO", "HISPANIC OR LATINO"})


class TestReproducibility:
    def test_same_subject_num_same_result(self, gen, study_config):
        v = make_variable("SEX", codelist="SEX")
        assert gen.generate(v, study_config, "DM", 5) == gen.generate(v, study_config, "DM", 5)

    def test_same_subject_num_same_result_country(self, gen, study_config):
        v = make_variable("COUNTRY", codelist="COUNTRY")
        assert gen.generate(v, study_config, "DM", 3) == gen.generate(v, study_config, "DM", 3)


class TestTerminologyProvider:
    def test_provider_resolves_codelist_values(self, study_config):
        from dataset_generation.generators.codelist_generator import TerminologyProvider

        provider = TerminologyProvider(study_config)
        assert provider.resolve("SEX") == ["M", "F", "U", "UNDIFFERENTIATED"]

    def test_provider_resolves_repo_terminology(self, study_config):
        from dataset_generation.generators.codelist_generator import TerminologyProvider

        provider = TerminologyProvider(study_config)
        assert provider.resolve("MEDDRA") == ["MEDDRA-TERM-1", "MEDDRA-TERM-2", "MEDDRA-TERM-3"]
