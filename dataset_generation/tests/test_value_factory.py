"""
Unit tests for the Value Generation Layer.

Coverage:
    - IdentifierGenerator: STUDYID, DOMAIN, USUBJID, SUBJID, SITEID, INVID
    - CodelistGenerator:   uniform pick, weighted pick, missing codelist
    - NumberGenerator:     AGE bounds, default bounds
    - DateGenerator:       per-variable windows, format, invalid config
    - DateTimeGenerator:   datetime format, delegates to DateGenerator
    - CharGenerator:       placeholder, length truncation
    - ValueFactory:        routing for each generator, no-match error

Pattern: Arrange → Act → Assert
"""

import pytest

from dataset_generation.models.variable import SDTMVariable
from dataset_generation.value_factory import ValueFactory
from dataset_generation.generators import (
    CharGenerator,
    CodelistGenerator,
    DateGenerator,
    DateTimeGenerator,
    IdentifierGenerator,
    NumberGenerator,
)
from dataset_generation.utils.exceptions import ConfigurationError, DatasetGenerationError


# ---------------------------------------------------------------------------
# Shared fixtures
# ---------------------------------------------------------------------------

@pytest.fixture()
def study_config() -> dict:
    """Minimal study.yaml dict sufficient for all generator tests."""
    return {
        "study": {"study_id": "CDISC001"},
        "subjects": {"subject_id": {"prefix": "", "start": 1, "width": 4}},
        "sites": {
            "entries": [
                {"site_id": "001"},
                {"site_id": "002"},
            ]
        },
        "investigators": [
            {"inv_id": "INV001"},
            {"inv_id": "INV002"},
        ],
        "demographics": {
            "age": {"min": 18, "max": 75},
            "sex": {"distribution": {"M": 0.5, "F": 0.5}},
            "race": {"distribution": {"WHITE": 0.6, "ASIAN": 0.4}},
            "ethnicity": {"distribution": {"NOT HISPANIC OR LATINO": 0.8, "HISPANIC OR LATINO": 0.2}},
        },
        "study_dates": {
            "study_start": "2023-01-15",
            "study_end": "2024-06-30",
            "reference_start": "2023-01-15",
            "reference_end": "2024-03-31",
            "consent_start": "2022-12-01",
            "consent_end": "2023-01-14",
            "participation_end_start": "2024-04-01",
            "participation_end_end": "2024-06-30",
        },
        "date_generation": {
            "earliest_date": "2022-12-01",
            "latest_date": "2024-06-30",
        },
        "controlled_terminology": {
            "SEX": ["M", "F", "U"],
            "RACE": ["WHITE", "ASIAN"],
            "ETHNIC": ["NOT HISPANIC OR LATINO", "HISPANIC OR LATINO"],
            "COUNTRY": ["USA", "GBR", "DEU"],
            "AGEU": ["YEARS"],
            "NY": ["Y", "N"],
        },
        "generation": {
            "random_seed": 42,
            "date_format": "%Y-%m-%d",
            "datetime_format": "%Y-%m-%dT%H:%M:%S",
        },
    }


def _var(name: str, data_type: str = "Char", role: str = "Record Qualifier",
         core: str = "Req", codelist: str | None = None,
         length: int | None = None, domain: str = "DM") -> SDTMVariable:
    return SDTMVariable(
        domain=domain, name=name, label=name, role=role,
        core=core, data_type=data_type, origin="Assigned",
        length=length, codelist=codelist,
    )


# ---------------------------------------------------------------------------
# IdentifierGenerator
# ---------------------------------------------------------------------------

class TestIdentifierGenerator:
    gen = IdentifierGenerator()

    def test_studyid(self, study_config):
        assert self.gen.generate(_var("STUDYID"), study_config, "DM", 1) == "CDISC001"

    def test_domain(self, study_config):
        assert self.gen.generate(_var("DOMAIN"), study_config, "AE", 1) == "AE"

    def test_usubjid_format(self, study_config):
        result = self.gen.generate(_var("USUBJID"), study_config, "DM", 3)
        assert result == "CDISC001-0003"

    def test_subjid_zero_padded(self, study_config):
        result = self.gen.generate(_var("SUBJID"), study_config, "DM", 7)
        assert result == "0007"

    def test_siteid_cycles(self, study_config):
        assert self.gen.generate(_var("SITEID"), study_config, "DM", 1) == "001"
        assert self.gen.generate(_var("SITEID"), study_config, "DM", 2) == "002"
        assert self.gen.generate(_var("SITEID"), study_config, "DM", 3) == "001"  # wraps

    def test_invid_cycles(self, study_config):
        assert self.gen.generate(_var("INVID"), study_config, "DM", 1) == "INV001"
        assert self.gen.generate(_var("INVID"), study_config, "DM", 2) == "INV002"
        assert self.gen.generate(_var("INVID"), study_config, "DM", 3) == "INV001"

    def test_missing_study_id_raises(self, study_config):
        del study_config["study"]["study_id"]
        with pytest.raises(ConfigurationError):
            self.gen.generate(_var("STUDYID"), study_config, "DM", 1)

    def test_missing_sites_raises(self, study_config):
        del study_config["sites"]["entries"]
        with pytest.raises(ConfigurationError):
            self.gen.generate(_var("SITEID"), study_config, "DM", 1)

    def test_unknown_name_raises(self, study_config):
        with pytest.raises(ConfigurationError):
            self.gen.generate(_var("UNKNOWN"), study_config, "DM", 1)


# ---------------------------------------------------------------------------
# CodelistGenerator
# ---------------------------------------------------------------------------

class TestCodelistGenerator:
    gen = CodelistGenerator()

    def test_returns_value_from_codelist(self, study_config):
        v = _var("SEX", codelist="SEX")
        result = self.gen.generate(v, study_config, "DM", 1)
        assert result in ["M", "F", "U"]

    def test_weighted_sex_distribution(self, study_config):
        """With seed 42 + subject_num, result must be in codelist."""
        v = _var("SEX", codelist="SEX")
        results = {self.gen.generate(v, study_config, "DM", i) for i in range(1, 20)}
        assert results.issubset({"M", "F", "U"})

    def test_uniform_country(self, study_config):
        v = _var("COUNTRY", codelist="COUNTRY")
        result = self.gen.generate(v, study_config, "DM", 1)
        assert result in ["USA", "GBR", "DEU"]

    def test_missing_codelist_raises(self, study_config):
        v = _var("CUSTOM", codelist="NONEXISTENT")
        with pytest.raises(ConfigurationError, match="NONEXISTENT"):
            self.gen.generate(v, study_config, "DM", 1)

    def test_null_codelist_raises(self, study_config):
        v = _var("STUDYID", codelist=None)
        with pytest.raises(ConfigurationError):
            self.gen.generate(v, study_config, "DM", 1)

    def test_reproducible_with_same_seed(self, study_config):
        v = _var("SEX", codelist="SEX")
        r1 = self.gen.generate(v, study_config, "DM", 5)
        r2 = self.gen.generate(v, study_config, "DM", 5)
        assert r1 == r2


# ---------------------------------------------------------------------------
# NumberGenerator
# ---------------------------------------------------------------------------

class TestNumberGenerator:
    gen = NumberGenerator()

    def test_age_within_bounds(self, study_config):
        v = _var("AGE", data_type="Num")
        for i in range(1, 20):
            result = self.gen.generate(v, study_config, "DM", i)
            assert 18 <= result <= 75

    def test_generic_num_within_default_bounds(self, study_config):
        v = _var("VISITNUM", data_type="Num")
        result = self.gen.generate(v, study_config, "DM", 1)
        assert 1 <= result <= 999

    def test_missing_age_bounds_raises(self, study_config):
        del study_config["demographics"]["age"]
        v = _var("AGE", data_type="Num")
        with pytest.raises(ConfigurationError):
            self.gen.generate(v, study_config, "DM", 1)

    def test_reproducible(self, study_config):
        v = _var("AGE", data_type="Num")
        assert self.gen.generate(v, study_config, "DM", 3) == self.gen.generate(v, study_config, "DM", 3)


# ---------------------------------------------------------------------------
# DateGenerator
# ---------------------------------------------------------------------------

class TestDateGenerator:
    gen = DateGenerator()

    def _assert_iso_date(self, value: str) -> None:
        from datetime import date
        date.fromisoformat(value)  # raises if invalid

    def test_rfstdtc_in_reference_window(self, study_config):
        v = _var("RFSTDTC", length=10)
        result = self.gen.generate(v, study_config, "DM", 1)
        self._assert_iso_date(result)
        from datetime import date
        assert date(2023, 1, 15) <= date.fromisoformat(result) <= date(2024, 3, 31)

    def test_rficdtc_in_consent_window(self, study_config):
        v = _var("RFICDTC", length=10)
        result = self.gen.generate(v, study_config, "DM", 1)
        from datetime import date
        assert date(2022, 12, 1) <= date.fromisoformat(result) <= date(2023, 1, 14)

    def test_rfpendtc_in_participation_window(self, study_config):
        v = _var("RFPENDTC", length=10)
        result = self.gen.generate(v, study_config, "DM", 1)
        from datetime import date
        assert date(2024, 4, 1) <= date.fromisoformat(result) <= date(2024, 6, 30)

    def test_generic_date_in_full_window(self, study_config):
        v = _var("AESTDTC", length=10)
        result = self.gen.generate(v, study_config, "AE", 1)
        from datetime import date
        assert date(2022, 12, 1) <= date.fromisoformat(result) <= date(2024, 6, 30)

    def test_missing_earliest_date_raises(self, study_config):
        del study_config["date_generation"]["earliest_date"]
        v = _var("AESTDTC", length=10)
        with pytest.raises(ConfigurationError):
            self.gen.generate(v, study_config, "AE", 1)

    def test_invalid_date_format_raises(self, study_config):
        study_config["date_generation"]["earliest_date"] = "not-a-date"
        v = _var("AESTDTC", length=10)
        with pytest.raises(ConfigurationError):
            self.gen.generate(v, study_config, "AE", 1)


# ---------------------------------------------------------------------------
# DateTimeGenerator
# ---------------------------------------------------------------------------

class TestDateTimeGenerator:
    gen = DateTimeGenerator()

    def test_returns_iso_datetime(self, study_config):
        v = _var("RFSTDTC", length=19)
        result = self.gen.generate(v, study_config, "DM", 1)
        from datetime import datetime
        datetime.fromisoformat(result)  # raises if invalid

    def test_datetime_contains_time_component(self, study_config):
        v = _var("RFSTDTC", length=19)
        result = self.gen.generate(v, study_config, "DM", 1)
        assert "T" in result

    def test_reproducible(self, study_config):
        v = _var("RFSTDTC", length=19)
        assert self.gen.generate(v, study_config, "DM", 4) == self.gen.generate(v, study_config, "DM", 4)


# ---------------------------------------------------------------------------
# CharGenerator
# ---------------------------------------------------------------------------

class TestCharGenerator:
    gen = CharGenerator()

    def test_returns_string(self, study_config):
        v = _var("VISIT")
        result = self.gen.generate(v, study_config, "DM", 1)
        assert isinstance(result, str)

    def test_respects_length(self, study_config):
        v = _var("VISIT", length=5)
        result = self.gen.generate(v, study_config, "DM", 1)
        assert len(result) <= 5

    def test_no_length_constraint(self, study_config):
        v = _var("VISIT", length=None)
        result = self.gen.generate(v, study_config, "DM", 1)
        assert isinstance(result, str) and len(result) > 0

    def test_includes_subject_num(self, study_config):
        v = _var("VISIT")
        result = self.gen.generate(v, study_config, "DM", 7)
        assert "7" in result


# ---------------------------------------------------------------------------
# ValueFactory — routing
# ---------------------------------------------------------------------------

class TestValueFactory:
    factory = ValueFactory()

    def test_routes_studyid_to_identifier(self, study_config):
        v = _var("STUDYID")
        assert self.factory.generate_value(v, study_config, "DM", 1) == "CDISC001"

    def test_routes_sex_to_codelist(self, study_config):
        v = _var("SEX", codelist="SEX")
        result = self.factory.generate_value(v, study_config, "DM", 1)
        assert result in ["M", "F", "U"]

    def test_routes_age_to_number(self, study_config):
        v = _var("AGE", data_type="Num")
        result = self.factory.generate_value(v, study_config, "DM", 1)
        assert 18 <= result <= 75

    def test_routes_rfstdtc_to_datetime(self, study_config):
        v = _var("RFSTDTC", length=19)
        result = self.factory.generate_value(v, study_config, "DM", 1)
        assert "T" in result

    def test_routes_date_only_to_date(self, study_config):
        v = _var("RFSTDTC", length=10)
        result = self.factory.generate_value(v, study_config, "DM", 1)
        assert "T" not in result
        from datetime import date
        date.fromisoformat(result)

    def test_routes_char_fallback(self, study_config):
        v = _var("VISIT", length=20)
        result = self.factory.generate_value(v, study_config, "DM", 1)
        assert isinstance(result, str)

    def test_no_match_raises_dataset_generation_error(self, study_config):
        """A variable with data_type 'Num' but no matching name still routes to NumberGenerator.
        Force a truly unmatched case by patching the registry."""
        from unittest.mock import patch
        factory = ValueFactory()
        with patch.object(factory, "_registry", []):
            with pytest.raises(DatasetGenerationError):
                factory.generate_value(_var("STUDYID"), study_config, "DM", 1)

    def test_domain_passed_correctly(self, study_config):
        v = _var("DOMAIN")
        assert self.factory.generate_value(v, study_config, "AE", 1) == "AE"

    def test_reproducible_across_calls(self, study_config):
        v = _var("AGE", data_type="Num")
        r1 = self.factory.generate_value(v, study_config, "DM", 5)
        r2 = self.factory.generate_value(v, study_config, "DM", 5)
        assert r1 == r2
