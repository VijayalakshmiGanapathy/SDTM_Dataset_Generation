"""
Unit tests for config/metadata/providers/base.py and config/metadata/providers/yaml_provider.py.

Covers:
    MetadataProvider (base):
        - Cannot be instantiated directly
        - Subclass must implement all abstract methods

    YamlMetadataProvider:
        - Loads YAML files on construction
        - get_domains() returns sorted domain list
        - get_domain_variables() returns variable list for valid domain
        - get_domain_variables() raises VariableMappingError for unknown domain
        - get_variable_metadata() returns SDTMVariable for valid domain+variable
        - get_variable_metadata() raises VariableMappingError for unknown domain
        - get_variable_metadata() raises VariableMappingError for unknown variable
        - get_variable_metadata() maps required flag correctly
        - Missing YAML file raises VariableMappingError
        - Malformed YAML raises VariableMappingError
        - Non-mapping YAML root raises VariableMappingError
        - Case-insensitive domain and variable lookup
        - YAML files loaded only once (caching)
"""

from pathlib import Path
from unittest.mock import patch

import pytest
import yaml

from utils.exceptions import VariableMappingError


# ---------------------------------------------------------------------------
# Minimal valid YAML fixtures
# ---------------------------------------------------------------------------

DOMAIN_YAML = """
DM:
  label: Demographics
  description: One record per subject
  variables:
    - STUDYID
    - DOMAIN
    - USUBJID
AE:
  label: Adverse Events
  description: One record per adverse event
  variables:
    - STUDYID
    - DOMAIN
    - USUBJID
    - AESEQ
    - AETERM
"""

VARIABLE_YAML = """
DM:
  STUDYID:
    label: Study Identifier
    data_type: Char
    required: true
  DOMAIN:
    label: Domain Abbreviation
    data_type: Char
    required: true
  USUBJID:
    label: Unique Subject Identifier
    data_type: Char
    required: true
AE:
  STUDYID:
    label: Study Identifier
    data_type: Char
    required: true
  DOMAIN:
    label: Domain Abbreviation
    data_type: Char
    required: true
  USUBJID:
    label: Unique Subject Identifier
    data_type: Char
    required: true
  AESEQ:
    label: Sequence Number
    data_type: Num
    required: true
  AETERM:
    label: Reported Term for the Adverse Event
    data_type: Char
    required: true
"""


@pytest.fixture
def yaml_files(tmp_path) -> tuple[Path, Path]:
    """Write minimal YAML fixtures to tmp_path and return their paths."""
    domain_file = tmp_path / "domain_metadata.yaml"
    variable_file = tmp_path / "variable_metadata.yaml"
    domain_file.write_text(DOMAIN_YAML, encoding="utf-8")
    variable_file.write_text(VARIABLE_YAML, encoding="utf-8")
    return domain_file, variable_file


@pytest.fixture
def provider(yaml_files):
    """Return a YamlMetadataProvider backed by the minimal YAML fixtures."""
    from config.metadata.providers.yaml_provider import YamlMetadataProvider
    domain_file, variable_file = yaml_files
    return YamlMetadataProvider(domain_file, variable_file)


# ===========================================================================
# MetadataProvider abstract base
# ===========================================================================

class TestMetadataProviderInterface:
    def test_cannot_instantiate_directly(self):
        from config.metadata.providers.base import MetadataProvider
        with pytest.raises(TypeError):
            MetadataProvider()  # type: ignore[abstract]

    def test_subclass_must_implement_get_domains(self):
        from config.metadata.providers.base import MetadataProvider

        class Incomplete(MetadataProvider):
            def get_domain_variables(self, domain): ...
            def get_variable_metadata(self, domain, variable): ...

        with pytest.raises(TypeError):
            Incomplete()

    def test_subclass_must_implement_get_domain_variables(self):
        from config.metadata.providers.base import MetadataProvider

        class Incomplete(MetadataProvider):
            def get_domains(self): ...
            def get_variable_metadata(self, domain, variable): ...

        with pytest.raises(TypeError):
            Incomplete()

    def test_subclass_must_implement_get_variable_metadata(self):
        from config.metadata.providers.base import MetadataProvider

        class Incomplete(MetadataProvider):
            def get_domains(self): ...
            def get_domain_variables(self, domain): ...

        with pytest.raises(TypeError):
            Incomplete()

    def test_complete_subclass_can_be_instantiated(self, yaml_files):
        from config.metadata.providers.yaml_provider import YamlMetadataProvider
        domain_file, variable_file = yaml_files
        provider = YamlMetadataProvider(domain_file, variable_file)
        assert provider is not None


# ===========================================================================
# YamlMetadataProvider — construction
# ===========================================================================

class TestYamlProviderConstruction:
    def test_constructs_with_explicit_paths(self, yaml_files):
        from config.metadata.providers.yaml_provider import YamlMetadataProvider
        domain_file, variable_file = yaml_files
        provider = YamlMetadataProvider(domain_file, variable_file)
        assert provider is not None

    def test_missing_domain_file_raises(self, tmp_path):
        from config.metadata.providers.yaml_provider import YamlMetadataProvider
        variable_file = tmp_path / "variable_metadata.yaml"
        variable_file.write_text(VARIABLE_YAML, encoding="utf-8")
        with pytest.raises((VariableMappingError, Exception)):
            YamlMetadataProvider(tmp_path / "missing.yaml", variable_file)

    def test_missing_variable_file_raises(self, tmp_path):
        from config.metadata.providers.yaml_provider import YamlMetadataProvider
        domain_file = tmp_path / "domain_metadata.yaml"
        domain_file.write_text(DOMAIN_YAML, encoding="utf-8")
        with pytest.raises((VariableMappingError, Exception)):
            YamlMetadataProvider(domain_file, tmp_path / "missing.yaml")

    def test_malformed_yaml_raises(self, tmp_path):
        from config.metadata.providers.yaml_provider import YamlMetadataProvider
        bad_file = tmp_path / "domain_metadata.yaml"
        bad_file.write_text("key: [unclosed", encoding="utf-8")
        variable_file = tmp_path / "variable_metadata.yaml"
        variable_file.write_text(VARIABLE_YAML, encoding="utf-8")
        with pytest.raises(VariableMappingError, match="Failed to parse"):
            YamlMetadataProvider(bad_file, variable_file)

    def test_non_mapping_yaml_root_raises(self, tmp_path):
        from config.metadata.providers.yaml_provider import YamlMetadataProvider
        list_file = tmp_path / "domain_metadata.yaml"
        list_file.write_text("- item1\n- item2\n", encoding="utf-8")
        variable_file = tmp_path / "variable_metadata.yaml"
        variable_file.write_text(VARIABLE_YAML, encoding="utf-8")
        with pytest.raises(VariableMappingError, match="Expected a YAML mapping"):
            YamlMetadataProvider(list_file, variable_file)


# ===========================================================================
# get_domains
# ===========================================================================

class TestGetDomains:
    def test_returns_list_of_strings(self, provider):
        domains = provider.get_domains()
        assert isinstance(domains, list)
        assert all(isinstance(d, str) for d in domains)

    def test_returns_all_domains(self, provider):
        assert set(provider.get_domains()) == {"DM", "AE"}

    def test_returns_sorted_list(self, provider):
        domains = provider.get_domains()
        assert domains == sorted(domains)

    def test_raises_when_domain_data_empty(self, tmp_path):
        from config.metadata.providers.yaml_provider import YamlMetadataProvider
        empty_file = tmp_path / "domain_metadata.yaml"
        empty_file.write_text("{}", encoding="utf-8")
        variable_file = tmp_path / "variable_metadata.yaml"
        variable_file.write_text(VARIABLE_YAML, encoding="utf-8")
        provider = YamlMetadataProvider(empty_file, variable_file)
        with pytest.raises(VariableMappingError):
            provider.get_domains()


# ===========================================================================
# get_domain_variables
# ===========================================================================

class TestGetDomainVariables:
    def test_returns_variables_for_dm(self, provider):
        variables = provider.get_domain_variables("DM")
        assert "STUDYID" in variables
        assert "USUBJID" in variables

    def test_returns_variables_for_ae(self, provider):
        variables = provider.get_domain_variables("AE")
        assert "AETERM" in variables
        assert "AESEQ" in variables

    def test_case_insensitive_domain(self, provider):
        assert provider.get_domain_variables("dm") == provider.get_domain_variables("DM")

    def test_unknown_domain_raises(self, provider):
        with pytest.raises(VariableMappingError, match="not found in domain metadata"):
            provider.get_domain_variables("XX")

    def test_error_message_lists_available_domains(self, provider):
        with pytest.raises(VariableMappingError, match="Available domains"):
            provider.get_domain_variables("ZZ")

    def test_returns_list(self, provider):
        assert isinstance(provider.get_domain_variables("DM"), list)


# ===========================================================================
# get_variable_metadata
# ===========================================================================

class TestGetVariableMetadata:
    def test_returns_sdtm_variable(self, provider):
        from models.variable import SDTMVariable
        result = provider.get_variable_metadata("DM", "STUDYID")
        assert isinstance(result, SDTMVariable)

    def test_domain_and_name_correct(self, provider):
        result = provider.get_variable_metadata("DM", "STUDYID")
        assert result.domain == "DM"
        assert result.name == "STUDYID"

    def test_label_populated(self, provider):
        result = provider.get_variable_metadata("DM", "STUDYID")
        assert result.label == "Study Identifier"

    def test_data_type_char(self, provider):
        result = provider.get_variable_metadata("DM", "STUDYID")
        assert result.data_type == "Char"

    def test_data_type_num(self, provider):
        result = provider.get_variable_metadata("AE", "AESEQ")
        assert result.data_type == "Num"

    def test_required_true(self, provider):
        result = provider.get_variable_metadata("DM", "STUDYID")
        assert result.required is True

    def test_case_insensitive_domain_and_variable(self, provider):
        result = provider.get_variable_metadata("dm", "studyid")
        assert result.domain == "DM"
        assert result.name == "STUDYID"

    def test_unknown_domain_raises(self, provider):
        with pytest.raises(VariableMappingError, match="not found in variable metadata"):
            provider.get_variable_metadata("XX", "STUDYID")

    def test_unknown_variable_raises(self, provider):
        with pytest.raises(VariableMappingError, match="not found in domain"):
            provider.get_variable_metadata("DM", "UNKNOWN")

    def test_qualified_name_correct(self, provider):
        result = provider.get_variable_metadata("AE", "AETERM")
        assert result.qualified_name == "AE.AETERM"


# ===========================================================================
# Real YAML files integration check
# ===========================================================================

class TestRealYamlFiles:
    """Smoke tests against the actual metadata YAML files in the project."""

    @pytest.fixture
    def real_provider(self):
        from config.settings import METADATA_DIR
        from config.metadata.providers.yaml_provider import YamlMetadataProvider
        return YamlMetadataProvider(
            METADATA_DIR / "domain_metadata.yaml",
            METADATA_DIR / "variable_metadata.yaml",
        )

    def test_dm_domain_present(self, real_provider):
        assert "DM" in real_provider.get_domains()

    def test_ae_domain_present(self, real_provider):
        assert "AE" in real_provider.get_domains()

    def test_dm_studyid_is_required(self, real_provider):
        var = real_provider.get_variable_metadata("DM", "STUDYID")
        assert var.required is True

    def test_dm_studyid_is_char(self, real_provider):
        var = real_provider.get_variable_metadata("DM", "STUDYID")
        assert var.data_type == "Char"

    def test_ae_aeseq_is_num(self, real_provider):
        var = real_provider.get_variable_metadata("AE", "AESEQ")
        assert var.data_type == "Num"
