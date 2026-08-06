"""
Unit tests for config/settings.py and config/constants.py.

Covers settings.py:
    - PROJECT_ROOT resolves to a real directory
    - All top-level directory paths are Path instances
    - LOG_DIR respects LOG_DIR and SDTM_LOG_DIR env vars
    - LOG_MAX_BYTES and LOG_BACKUP_COUNT respect env var overrides
    - rule_output_dir, csv_valid_dir, csv_invalid_dir, ttl_dir,
      reports_dir, rule_config_path return correct paths
    - ttl_file_name, ttl_file_path produce one file per dataset type
    - shacl_report_path takes rule_id + dataset_type only (no domain)

Covers constants.py:
    - All extension constants start with a dot
    - DATASET_TYPES contains exactly VALID and INVALID
    - VALIDATION_OUTCOMES contains exactly PASS and FAIL
    - EXPECTED_OUTCOME maps VALID→PASS and INVALID→FAIL
    - TTL template encodes rule_id + dataset_type (not domain)
    - Report column lists are non-empty and contain strings
    - No constant is None or empty string
"""

import importlib
from pathlib import Path
from unittest.mock import patch

import pytest


# ===========================================================================
# settings.py
# ===========================================================================

class TestProjectRoot:
    def test_project_root_is_path(self):
        from config.settings import PROJECT_ROOT
        assert isinstance(PROJECT_ROOT, Path)

    def test_project_root_exists(self):
        from config.settings import PROJECT_ROOT
        assert PROJECT_ROOT.exists()

    def test_project_root_env_override(self, tmp_path):
        with patch.dict("os.environ", {"SDTM_PROJECT_ROOT": str(tmp_path)}):
            import config.settings as s
            importlib.reload(s)
            assert s.PROJECT_ROOT == tmp_path
        importlib.reload(s)


class TestTopLevelPaths:
    @pytest.mark.parametrize("attr", [
        "DATA_DIR", "INPUT_DIR", "OUTPUT_DIR", "METADATA_DIR", "RULES_DIR",
        "LOG_DIR"
    ])
    def test_path_is_path_instance(self, attr):
        import config.settings as s
        assert isinstance(getattr(s, attr), Path)

    def test_output_dir_under_project_root(self):
        from config.settings import OUTPUT_DIR, PROJECT_ROOT
        assert OUTPUT_DIR == PROJECT_ROOT / "data" / "output"

    def test_input_dir_under_project_root(self):
        from config.settings import INPUT_DIR, PROJECT_ROOT
        assert INPUT_DIR == PROJECT_ROOT / "data" / "input"

    def test_metadata_dir_under_project_root(self):
        from config.settings import METADATA_DIR, PROJECT_ROOT
        assert str(METADATA_DIR).startswith(str(PROJECT_ROOT))
        assert METADATA_DIR == PROJECT_ROOT / "config" / "metadata"

    def test_rules_dir_under_config(self):
        from config.settings import RULES_DIR
        assert RULES_DIR.name == "rules"

    def test_log_dir_respects_log_dir_env(self, tmp_path):
        with patch.dict("os.environ", {"LOG_DIR": str(tmp_path / "logs")}):
            import config.settings as s
            importlib.reload(s)
            assert s.LOG_DIR == tmp_path / "logs"
        importlib.reload(s)

    def test_log_dir_respects_sdtm_log_dir_env(self, tmp_path):
        env = {"SDTM_LOG_DIR": str(tmp_path / "sdtm_logs")}
        with patch.dict("os.environ", env, clear=False):
            import os
            os.environ.pop("LOG_DIR", None)
            import config.settings as s
            importlib.reload(s)
            assert s.LOG_DIR == tmp_path / "sdtm_logs"
        importlib.reload(s)


class TestLoggingConfig:
    def test_log_file_name_is_string(self):
        from config.settings import LOG_FILE_NAME
        assert isinstance(LOG_FILE_NAME, str)
        assert LOG_FILE_NAME.endswith(".log")

    def test_log_max_bytes_is_positive_int(self):
        from config.settings import LOG_MAX_BYTES
        assert isinstance(LOG_MAX_BYTES, int)
        assert LOG_MAX_BYTES > 0

    def test_log_backup_count_is_positive_int(self):
        from config.settings import LOG_BACKUP_COUNT
        assert isinstance(LOG_BACKUP_COUNT, int)
        assert LOG_BACKUP_COUNT > 0

    def test_log_max_bytes_env_override(self):
        with patch.dict("os.environ", {"SDTM_LOG_MAX_BYTES": "5242880"}):
            import config.settings as s
            importlib.reload(s)
            assert s.LOG_MAX_BYTES == 5242880
        importlib.reload(s)

    def test_log_backup_count_env_override(self):
        with patch.dict("os.environ", {"SDTM_LOG_BACKUP_COUNT": "3"}):
            import config.settings as s
            importlib.reload(s)
            assert s.LOG_BACKUP_COUNT == 3
        importlib.reload(s)


class TestRulePathHelpers:
    RULE_ID = "SD0002"

    def test_rule_output_dir(self):
        from config.settings import OUTPUT_DIR, rule_output_dir
        assert rule_output_dir(self.RULE_ID) == OUTPUT_DIR / self.RULE_ID

    def test_csv_valid_dir(self):
        from config.settings import OUTPUT_DIR, csv_valid_dir
        assert csv_valid_dir(self.RULE_ID) == OUTPUT_DIR / self.RULE_ID / "SD0002_VALID"

    def test_csv_invalid_dir(self):
        from config.settings import OUTPUT_DIR, csv_invalid_dir
        assert csv_invalid_dir(self.RULE_ID) == OUTPUT_DIR / self.RULE_ID / "SD0002_INVALID"

    def test_ttl_dir(self):
        from config.settings import OUTPUT_DIR, ttl_dir
        assert ttl_dir(self.RULE_ID) == OUTPUT_DIR / self.RULE_ID / "ttl"

    def test_reports_dir(self):
        from config.settings import OUTPUT_DIR, reports_dir
        assert reports_dir(self.RULE_ID) == OUTPUT_DIR / self.RULE_ID / "reports"

    def test_rule_config_path(self):
        from config.settings import RULES_DIR, rule_config_path
        assert rule_config_path(self.RULE_ID) == RULES_DIR / "sd0002.yaml"

    def test_rule_config_path_lowercases_rule_id(self):
        from config.settings import rule_config_path
        assert rule_config_path("SD0002").name == "sd0002.yaml"

    def test_shacl_input_path(self):
        from config.settings import INPUT_DIR, shacl_input_path
        assert shacl_input_path(self.RULE_ID) == INPUT_DIR / "SD0002.ttl"

    def test_helpers_return_path_instances(self):
        from config import settings as s
        for fn in [s.rule_output_dir, s.csv_valid_dir, s.csv_invalid_dir,
                   s.ttl_dir, s.reports_dir, s.rule_config_path,
                   s.shacl_input_path]:
            assert isinstance(fn(self.RULE_ID), Path)


class TestOutputFileNameHelpers:
    RULE_ID = "SD0002"
    DOMAIN = "DM"

    def test_dataset_file_name_dm(self):
        from config.settings import dataset_file_name
        assert dataset_file_name(self.DOMAIN) == "DM.csv"

    def test_dataset_file_name_ae(self):
        from config.settings import dataset_file_name
        assert dataset_file_name("AE") == "AE.csv"

    def test_dataset_file_name_uppercases_domain(self):
        from config.settings import dataset_file_name
        assert dataset_file_name("dm") == "DM.csv"

    def test_ttl_file_name_valid(self):
        from config.settings import ttl_file_name
        assert ttl_file_name(self.RULE_ID, "VALID") == "SD0002_VALID.ttl"

    def test_ttl_file_name_invalid(self):
        from config.settings import ttl_file_name
        assert ttl_file_name(self.RULE_ID, "INVALID") == "SD0002_INVALID.ttl"

    def test_ttl_file_name_uppercases_inputs(self):
        from config.settings import ttl_file_name
        assert ttl_file_name("sd0002", "valid") == "SD0002_VALID.ttl"

    def test_ttl_file_path_valid(self):
        from config.settings import OUTPUT_DIR, ttl_file_path
        expected = OUTPUT_DIR / self.RULE_ID / "ttl" / "SD0002_VALID.ttl"
        assert ttl_file_path(self.RULE_ID, "VALID") == expected

    def test_ttl_file_path_invalid(self):
        from config.settings import OUTPUT_DIR, ttl_file_path
        expected = OUTPUT_DIR / self.RULE_ID / "ttl" / "SD0002_INVALID.ttl"
        assert ttl_file_path(self.RULE_ID, "INVALID") == expected

    def test_ttl_file_path_returns_path_instance(self):
        from config.settings import ttl_file_path
        assert isinstance(ttl_file_path(self.RULE_ID, "VALID"), Path)

    def test_coverage_report_path_contains_rule_id(self):
        from config.settings import coverage_report_path
        assert "SD0002" in coverage_report_path(self.RULE_ID).name

    def test_coverage_report_path_is_under_reports_dir(self):
        from config.settings import coverage_report_path, reports_dir
        assert coverage_report_path(self.RULE_ID).parent == reports_dir(self.RULE_ID)

    def test_result_report_path_contains_rule_id(self):
        from config.settings import result_report_path
        assert "SD0002" in result_report_path(self.RULE_ID).name

    def test_summary_report_path_contains_rule_id(self):
        from config.settings import summary_report_path
        assert "SD0002" in summary_report_path(self.RULE_ID).name

    def test_shacl_report_path_valid(self):
        from config.settings import shacl_report_path
        assert shacl_report_path(self.RULE_ID, "VALID").name == "SD0002_VALID_shacl_report.ttl"

    def test_shacl_report_path_invalid(self):
        from config.settings import shacl_report_path
        assert shacl_report_path(self.RULE_ID, "INVALID").name == "SD0002_INVALID_shacl_report.ttl"

    def test_shacl_report_path_ends_with_ttl(self):
        from config.settings import shacl_report_path
        assert shacl_report_path(self.RULE_ID, "VALID").suffix == ".ttl"

    def test_shacl_report_is_under_reports_dir(self):
        from config.settings import reports_dir, shacl_report_path
        assert shacl_report_path(self.RULE_ID, "VALID").parent == reports_dir(self.RULE_ID)

    def test_all_report_paths_return_path_instances(self):
        from config import settings as s
        assert isinstance(s.coverage_report_path(self.RULE_ID), Path)
        assert isinstance(s.result_report_path(self.RULE_ID), Path)
        assert isinstance(s.summary_report_path(self.RULE_ID), Path)
        assert isinstance(s.shacl_report_path(self.RULE_ID, "VALID"), Path)


# ===========================================================================
# constants.py
# ===========================================================================

class TestFileExtensions:
    def test_all_extensions_start_with_dot(self):
        from config.constants import EXT_CSV, EXT_JSON, EXT_LOG, EXT_TTL, EXT_YAML
        for ext in [EXT_CSV, EXT_TTL, EXT_YAML, EXT_JSON, EXT_LOG]:
            assert ext.startswith("."), f"Extension '{ext}' must start with '.'"

    def test_allowed_input_extensions_contains_csv(self):
        from config.constants import ALLOWED_INPUT_EXTENSIONS, EXT_CSV
        assert EXT_CSV in ALLOWED_INPUT_EXTENSIONS

    def test_allowed_shape_extensions_contains_ttl(self):
        from config.constants import ALLOWED_SHAPE_EXTENSIONS, EXT_TTL
        assert EXT_TTL in ALLOWED_SHAPE_EXTENSIONS

    def test_allowed_config_extensions_contains_yaml(self):
        from config.constants import ALLOWED_CONFIG_EXTENSIONS, EXT_YAML
        assert EXT_YAML in ALLOWED_CONFIG_EXTENSIONS


class TestDatasetTypes:
    def test_valid_constant(self):
        from config.constants import DATASET_TYPE_VALID
        assert DATASET_TYPE_VALID == "VALID"

    def test_invalid_constant(self):
        from config.constants import DATASET_TYPE_INVALID
        assert DATASET_TYPE_INVALID == "INVALID"

    def test_dataset_types_list(self):
        from config.constants import DATASET_TYPE_INVALID, DATASET_TYPE_VALID, DATASET_TYPES
        assert set(DATASET_TYPES) == {DATASET_TYPE_VALID, DATASET_TYPE_INVALID}


class TestValidationOutcomes:
    def test_pass_constant(self):
        from config.constants import VALIDATION_PASS
        assert VALIDATION_PASS == "PASS"

    def test_fail_constant(self):
        from config.constants import VALIDATION_FAIL
        assert VALIDATION_FAIL == "FAIL"

    def test_outcomes_list(self):
        from config.constants import VALIDATION_FAIL, VALIDATION_OUTCOMES, VALIDATION_PASS
        assert set(VALIDATION_OUTCOMES) == {VALIDATION_PASS, VALIDATION_FAIL}

    def test_expected_outcome_valid_maps_to_pass(self):
        from config.constants import DATASET_TYPE_VALID, EXPECTED_OUTCOME, VALIDATION_PASS
        assert EXPECTED_OUTCOME[DATASET_TYPE_VALID] == VALIDATION_PASS

    def test_expected_outcome_invalid_maps_to_fail(self):
        from config.constants import DATASET_TYPE_INVALID, EXPECTED_OUTCOME, VALIDATION_FAIL
        assert EXPECTED_OUTCOME[DATASET_TYPE_INVALID] == VALIDATION_FAIL


class TestFileNameTemplates:
    @pytest.mark.parametrize("attr", [
        "DEFAULT_LOG_FILE",
        "TEMPLATE_COVERAGE_REPORT",
        "TEMPLATE_SUMMARY_FILE",
        "TEMPLATE_RESULT_FILE",
        "TEMPLATE_SHACL_REPORT",
        "TEMPLATE_DATASET_FILE",
        "TEMPLATE_TTL_FILE",
    ])
    def test_template_is_non_empty_string(self, attr):
        import config.constants as c
        value = getattr(c, attr)
        assert isinstance(value, str) and value.strip()

    def test_report_templates_contain_rule_id_placeholder(self):
        from config.constants import (
            TEMPLATE_COVERAGE_REPORT, TEMPLATE_RESULT_FILE,
            TEMPLATE_SHACL_REPORT, TEMPLATE_SUMMARY_FILE,
        )
        for template in [TEMPLATE_COVERAGE_REPORT, TEMPLATE_RESULT_FILE,
                         TEMPLATE_SUMMARY_FILE, TEMPLATE_SHACL_REPORT]:
            assert "{rule_id}" in template

    def test_dataset_template_contains_domain_placeholder(self):
        from config.constants import TEMPLATE_DATASET_FILE
        assert "{domain}" in TEMPLATE_DATASET_FILE

    def test_ttl_template_contains_rule_id_and_dataset_type(self):
        from config.constants import TEMPLATE_TTL_FILE
        assert "{rule_id}" in TEMPLATE_TTL_FILE
        assert "{dataset_type}" in TEMPLATE_TTL_FILE

    def test_shacl_template_contains_rule_id_and_dataset_type(self):
        from config.constants import TEMPLATE_SHACL_REPORT
        assert "{rule_id}" in TEMPLATE_SHACL_REPORT
        assert "{dataset_type}" in TEMPLATE_SHACL_REPORT

    def test_dataset_template_resolves_correctly(self):
        from config.constants import TEMPLATE_DATASET_FILE
        assert TEMPLATE_DATASET_FILE.format(domain="DM") == "DM.csv"

    def test_ttl_template_resolves_valid(self):
        from config.constants import TEMPLATE_TTL_FILE
        assert TEMPLATE_TTL_FILE.format(rule_id="SD0002", dataset_type="VALID") == "SD0002_VALID.ttl"

    def test_ttl_template_resolves_invalid(self):
        from config.constants import TEMPLATE_TTL_FILE
        assert TEMPLATE_TTL_FILE.format(rule_id="SD0002", dataset_type="INVALID") == "SD0002_INVALID.ttl"

    def test_shacl_report_template_resolves_correctly(self):
        from config.constants import TEMPLATE_SHACL_REPORT
        result = TEMPLATE_SHACL_REPORT.format(rule_id="SD0002", dataset_type="VALID")
        assert result == "SD0002_VALID_shacl_report.ttl"


class TestReportColumns:
    def test_result_report_columns_non_empty(self):
        from config.constants import RESULT_REPORT_COLUMNS
        assert len(RESULT_REPORT_COLUMNS) > 0

    def test_coverage_report_columns_non_empty(self):
        from config.constants import COVERAGE_REPORT_COLUMNS
        assert len(COVERAGE_REPORT_COLUMNS) > 0

    def test_all_result_columns_are_strings(self):
        from config.constants import RESULT_REPORT_COLUMNS
        assert all(isinstance(c, str) for c in RESULT_REPORT_COLUMNS)

    def test_status_column_in_result_report(self):
        from config.constants import REPORT_COL_STATUS, RESULT_REPORT_COLUMNS
        assert REPORT_COL_STATUS in RESULT_REPORT_COLUMNS

    def test_status_column_in_coverage_report(self):
        from config.constants import COVERAGE_REPORT_COLUMNS, REPORT_COL_STATUS
        assert REPORT_COL_STATUS in COVERAGE_REPORT_COLUMNS


class TestNoNullConstants:
    @pytest.mark.parametrize("attr", [
        "SDTMIG_VERSION", "SDTM_REQUIRED", "SDTM_EXPECTED", "SDTM_PERMISSIBLE",
        "MSG_RULE_LOADED", "MSG_VARIABLES_IDENTIFIED", "MSG_DATASET_GENERATED",
        "MSG_CONVERSION_COMPLETE", "MSG_VALIDATION_COMPLETE",
        "MSG_REPORT_WRITTEN", "MSG_COVERAGE_COMPLETE",
    ])
    def test_constant_is_non_empty_string(self, attr):
        import config.constants as c
        value = getattr(c, attr)
        assert isinstance(value, str) and value.strip()
