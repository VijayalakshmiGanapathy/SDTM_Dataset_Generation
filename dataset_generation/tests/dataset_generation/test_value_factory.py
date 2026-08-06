"""
Unit tests for dataset_generation/value_factory.py.

Covers:
    - Routes STUDYID / DOMAIN / USUBJID to IdentifierGenerator
    - Routes codelist variable to CodelistGenerator
    - Routes Num variable to NumberGenerator
    - Routes DTC variable (length 19) to DateTimeGenerator
    - Routes DTC variable (length 10) to DateGenerator
    - Routes generic Char variable to CharGenerator
    - Empty registry raises DatasetGenerationError
    - domain argument is forwarded correctly
    - Results are reproducible across calls
"""

import pytest
from unittest.mock import patch

from dataset_generation.core.value_factory import ValueFactory, _ISO8601_CODELIST
from dataset_generation.tests.conftest import make_variable
from dataset_generation.utils.exceptions import DatasetGenerationError


@pytest.fixture()
def factory() -> ValueFactory:
    return ValueFactory()


class TestIdentifierRouting:
    def test_studyid(self, factory, study_config):
        assert factory.generate_value(make_variable("STUDYID"), study_config, "DM", 1) == "CDISC001"

    def test_domain_forwarded(self, factory, study_config):
        assert factory.generate_value(make_variable("DOMAIN"), study_config, "AE", 1) == "AE"

    def test_usubjid(self, factory, study_config):
        result = factory.generate_value(make_variable("USUBJID"), study_config, "DM", 1)
        assert result.startswith("CDISC001-")


class TestCodelistRouting:
    def test_sex_routes_to_codelist(self, factory, study_config):
        result = factory.generate_value(make_variable("SEX", codelist="SEX"), study_config, "DM", 1)
        assert result in ["M", "F", "U"]

    def test_country_routes_to_codelist(self, factory, study_config):
        result = factory.generate_value(make_variable("COUNTRY", codelist="COUNTRY"), study_config, "DM", 1)
        assert result in ["USA", "GBR", "DEU"]


class TestNumberRouting:
    def test_age_routes_to_number(self, factory, study_config):
        result = factory.generate_value(make_variable("AGE", data_type="Num"), study_config, "DM", 1)
        assert 18 <= result <= 75

    def test_generic_num_routes_to_number(self, factory, study_config):
        result = factory.generate_value(make_variable("VISITNUM", data_type="Num"), study_config, "DM", 1)
        assert isinstance(result, int)


class TestDateRouting:
    def test_dtc_length_19_routes_to_datetime(self, factory, study_config):
        result = factory.generate_value(
            make_variable("RFSTDTC", length=19, codelist=_ISO8601_CODELIST),
            study_config,
            "DM",
            1,
        )
        assert "T" in result

    def test_dtc_length_10_routes_to_date(self, factory, study_config):
        from datetime import date

        result = factory.generate_value(
            make_variable("RFSTDTC", length=10, codelist=_ISO8601_CODELIST),
            study_config,
            "DM",
            1,
        )
        assert "T" not in result
        date.fromisoformat(result)


class TestCharRouting:
    def test_generic_char_routes_to_char(self, factory, study_config):
        result = factory.generate_value(make_variable("VISIT", length=20), study_config, "DM", 1)
        assert isinstance(result, str)


class TestErrorHandling:
    def test_empty_registry_raises_dataset_generation_error(self, factory, study_config):
        with patch.object(factory, "_registry", []):
            with pytest.raises(DatasetGenerationError):
                factory.generate_value(make_variable("STUDYID"), study_config, "DM", 1)


class TestReproducibility:
    def test_same_inputs_same_output(self, factory, study_config):
        v = make_variable("AGE", data_type="Num")
        assert (
            factory.generate_value(v, study_config, "DM", 5)
            == factory.generate_value(v, study_config, "DM", 5)
        )
