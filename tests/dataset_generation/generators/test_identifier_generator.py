"""
Unit tests for dataset_generation/generators/identifier_generator.py.

Covers:
    - STUDYID returns study_id from config
    - DOMAIN returns uppercased domain argument
    - USUBJID formatted as <study_id>-<zero-padded subject_num>
    - SUBJID zero-padded to configured width
    - SITEID cycles deterministically over sites list
    - INVID cycles deterministically over investigators list
    - Missing study.study_id raises ConfigurationError
    - Missing sites.entries raises ConfigurationError
    - Missing investigators raises ConfigurationError
    - Unknown variable name raises ConfigurationError
"""

import pytest

from dataset_generation.generators.identifier_generator import IdentifierGenerator
from tests.conftest import make_variable
from utils.exceptions import ConfigurationError


@pytest.fixture()
def gen() -> IdentifierGenerator:
    return IdentifierGenerator()


class TestStudyId:
    def test_returns_study_id(self, gen, study_config):
        assert gen.generate(make_variable("STUDYID"), study_config, "DM", 1) == "CDISC001"

    def test_missing_study_id_raises(self, gen, study_config):
        del study_config["study"]["study_id"]
        with pytest.raises(ConfigurationError):
            gen.generate(make_variable("STUDYID"), study_config, "DM", 1)


class TestDomain:
    def test_returns_uppercased_domain(self, gen, study_config):
        assert gen.generate(make_variable("DOMAIN"), study_config, "AE", 1) == "AE"

    def test_uppercases_lowercase_domain(self, gen, study_config):
        assert gen.generate(make_variable("DOMAIN"), study_config, "dm", 1) == "DM"


class TestUsubjid:
    def test_format(self, gen, study_config):
        assert gen.generate(make_variable("USUBJID"), study_config, "DM", 3) == "CDISC001-0003"

    def test_zero_padding_width(self, gen, study_config):
        result = gen.generate(make_variable("USUBJID"), study_config, "DM", 1)
        # width=4 → 4-digit padding
        assert result == "CDISC001-0001"


class TestSubjid:
    def test_zero_padded(self, gen, study_config):
        assert gen.generate(make_variable("SUBJID"), study_config, "DM", 7) == "0007"

    def test_first_subject(self, gen, study_config):
        assert gen.generate(make_variable("SUBJID"), study_config, "DM", 1) == "0001"


class TestSiteid:
    def test_first_subject_gets_first_site(self, gen, study_config):
        assert gen.generate(make_variable("SITEID"), study_config, "DM", 1) == "001"

    def test_second_subject_gets_second_site(self, gen, study_config):
        assert gen.generate(make_variable("SITEID"), study_config, "DM", 2) == "002"

    def test_wraps_around(self, gen, study_config):
        assert gen.generate(make_variable("SITEID"), study_config, "DM", 3) == "001"

    def test_missing_entries_raises(self, gen, study_config):
        del study_config["sites"]["entries"]
        with pytest.raises(ConfigurationError):
            gen.generate(make_variable("SITEID"), study_config, "DM", 1)


class TestInvid:
    def test_first_subject_gets_first_investigator(self, gen, study_config):
        assert gen.generate(make_variable("INVID"), study_config, "DM", 1) == "INV001"

    def test_second_subject_gets_second_investigator(self, gen, study_config):
        assert gen.generate(make_variable("INVID"), study_config, "DM", 2) == "INV002"

    def test_wraps_around(self, gen, study_config):
        assert gen.generate(make_variable("INVID"), study_config, "DM", 3) == "INV001"

    def test_missing_investigators_raises(self, gen, study_config):
        del study_config["investigators"]
        with pytest.raises(ConfigurationError):
            gen.generate(make_variable("INVID"), study_config, "DM", 1)


class TestUnknownVariable:
    def test_unknown_name_raises(self, gen, study_config):
        with pytest.raises(ConfigurationError):
            gen.generate(make_variable("UNKNOWN"), study_config, "DM", 1)
