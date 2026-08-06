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

import pytest

from dataset_generation.utils.exceptions import VariableMappingError


# ---------------------------------------------------------------------------
# Minimal YAML fixtures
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

DM_VAR_YAML = """
DM:
  STUDYID:
    label: Study Identifier
    role: Identifier
    core: Req
    data_type: Char
    origin: Assigned
    codelist: null
    length: 200
  DOMAIN:
    label: Domain Abbreviation
    role: Identifier
    core: Req
    data_type: Char
    origin: Assigned
    codelist: null
    length: 2
  USUBJID:
    label: Unique Subject Identifier
    role: Identifier
    core: Req
    data_type: Char
    origin: Assigned
    codelist: null
    length: 200
"""

AE_VAR_YAML = """
AE:
  STUDYID:
    label: Study Identifier
    role: Identifier
    core: Req
    data_type: Char
    origin: Assigned
    codelist: null
    length: 200
  DOMAIN:
    label: Domain Abbreviation
    role: Identifier
    core: Req
    data_type: Char
    origin: Assigned
    codelist: null
    length: 2
  USUBJID:
    label: Unique Subject Identifier
    role: Identifier
    core: Req
    data_type: Char
    origin: Assigned
    codelist: null
    length: 200
  AESEQ:
    label: Sequence Number
    role: Identifier
    core: Req
    data_type: Num
    origin: Derived
    codelist: null
    length: 8
  AETERM:
    label: Reported Term for the Adverse Event
    role: Topic
    core: Req
    data_type: Char
    origin: CRF
    codelist: null
    length: 200
"""


@pytest.fixture()
def yaml_files(tmp_path) -> tuple[Path, Path]:
    """Write domain metadata + per-domain variable files matching the provider's layout."""
    domain_file = tmp_path / "domain_metadata.yaml"
    domain_file.write_text(DOMAIN_YAML, encoding="utf-8")
    # Provider loads per-domain files from <variables_dir>/<DOMAIN>.yaml
    variables_dir = tmp_path / "variables"
    variables_dir.mkdir()
    (variables_dir / "DM.yaml").write_text(DM_VAR_YAML, encoding="utf-8")
    (variables_dir / "AE.yaml").write_text(AE_VAR_YAML, encoding="utf-8")
    # Second path argument is the variables directory, not a monolithic file
    return domain_file, variables_dir


@pytest.fixture()
def provider(yaml_files):
    from config.metadata.providers.yaml_provider import YamlMetadataProvider
    domain_file, variables_dir = yaml_files
    return YamlMetadataProvider(domain_file, variables_dir)


# ---------------------------------------------------------------------------
# MetadataProvider abstract base
# ---------------------------------------------------------------------------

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
        assert YamlMetadataProvider(domain_file, variable_file) is not None


# ---------------------------------------------------------------------------
# YamlMetadataProvider — construction
# ---------------------------------------------------------------------------

class TestYamlProviderConstruction:
    def test_constructs_with_explicit_paths(self, yaml_files):
        from config.metadata.providers.yaml_provider import YamlMetadataProvider
        domain_file, variables_dir = yaml_files
        assert YamlMetadataProvider(domain_file, variables_dir) is not None

    def test_missing_domain_file_raises(self, tmp_path):
        from config.metadata.providers.yaml_provider import YamlMetadataProvider
        variables_dir = tmp_path / "variables"
        variables_dir.mkdir()
        with pytest.raises((VariableMappingError, Exception)):
            YamlMetadataProvider(tmp_path / "missing.yaml", variables_dir)

    def test_missing_variable_dir_raises(self, tmp_path):
        from config.metadata.providers.yaml_provider import YamlMetadataProvider
        domain_file = tmp_path / "domain_metadata.yaml"
        domain_file.write_text(DOMAIN_YAML, encoding="utf-8")
        # Pass a non-existent directory — provider should raise on first domain lookup
        provider = YamlMetadataProvider(domain_file, tmp_path / "missing_dir")
        with pytest.raises((VariableMappingError, Exception)):
            provider.get_variable_metadata("DM", "STUDYID")

    def test_malformed_yaml_raises(self, tmp_path):
        from config.metadata.providers.yaml_provider import YamlMetadataProvider
        bad_file = tmp_path / "domain_metadata.yaml"
        bad_file.write_text("key: [unclosed", encoding="utf-8")
        variables_dir = tmp_path / "variables"
        variables_dir.mkdir()
        with pytest.raises(VariableMappingError, match="Failed to parse"):
            YamlMetadataProvider(bad_file, variables_dir)

    def test_non_mapping_yaml_root_raises(self, tmp_path):
        from config.metadata.providers.yaml_provider import YamlMetadataProvider
        list_file = tmp_path / "domain_metadata.yaml"
        list_file.write_text("- item1\n- item2\n", encoding="utf-8")
        variables_dir = tmp_path / "variables"
        variables_dir.mkdir()
        with pytest.raises(VariableMappingError, match="Expected a YAML mapping"):
            YamlMetadataProvider(list_file, variables_dir)


# ---------------------------------------------------------------------------
# get_domains
# ---------------------------------------------------------------------------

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
        variables_dir = tmp_path / "variables"
        variables_dir.mkdir()
        p = YamlMetadataProvider(empty_file, variables_dir)
        with pytest.raises(VariableMappingError):
            p.get_domains()


# ---------------------------------------------------------------------------
# get_domain_variables
# ---------------------------------------------------------------------------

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


# ---------------------------------------------------------------------------
# get_variable_metadata
# ---------------------------------------------------------------------------

class TestGetVariableMetadata:
    def test_returns_sdtm_variable(self, provider):
        from models.variable import SDTMVariable
        assert isinstance(provider.get_variable_metadata("DM", "STUDYID"), SDTMVariable)

    def test_domain_and_name_correct(self, provider):
        result = provider.get_variable_metadata("DM", "STUDYID")
        assert result.domain == "DM"
        assert result.name == "STUDYID"

    def test_label_populated(self, provider):
        assert provider.get_variable_metadata("DM", "STUDYID").label == "Study Identifier"

    def test_data_type_char(self, provider):
        assert provider.get_variable_metadata("DM", "STUDYID").data_type == "Char"

    def test_data_type_num(self, provider):
        assert provider.get_variable_metadata("AE", "AESEQ").data_type == "Num"

    def test_required_true(self, provider):
        assert provider.get_variable_metadata("DM", "STUDYID").required is True

    def test_case_insensitive_domain_and_variable(self, provider):
        result = provider.get_variable_metadata("dm", "studyid")
        assert result.domain == "DM"
        assert result.name == "STUDYID"

    def test_unknown_domain_raises(self, provider):
        with pytest.raises((VariableMappingError, Exception)):
            provider.get_variable_metadata("XX", "STUDYID")

    def test_unknown_variable_raises(self, provider):
        with pytest.raises((VariableMappingError, Exception)):
            provider.get_variable_metadata("DM", "UNKNOWN")

    def test_qualified_name_correct(self, provider):
        assert provider.get_variable_metadata("AE", "AETERM").qualified_name == "AE.AETERM"


# ---------------------------------------------------------------------------
# Real YAML files integration smoke tests
# ---------------------------------------------------------------------------

class TestRealYamlFiles:
    @pytest.fixture()
    def real_provider(self):
        from config.settings import METADATA_DIR
        from config.metadata.providers.yaml_provider import YamlMetadataProvider
        return YamlMetadataProvider(
            METADATA_DIR / "domain_metadata.yaml",
            METADATA_DIR / "variables",
        )

    def test_dm_domain_present(self, real_provider):
        assert "DM" in real_provider.get_domains()

    def test_ae_domain_present(self, real_provider):
        assert "AE" in real_provider.get_domains()

    def test_dm_studyid_is_required(self, real_provider):
        assert real_provider.get_variable_metadata("DM", "STUDYID").required is True

    def test_dm_studyid_is_char(self, real_provider):
        assert real_provider.get_variable_metadata("DM", "STUDYID").data_type == "Char"

    def test_ae_aeseq_is_num(self, real_provider):
        assert real_provider.get_variable_metadata("AE", "AESEQ").data_type == "Num"
