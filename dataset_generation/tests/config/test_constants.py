"""
Unit tests for config/constants.py.

Covers:
    - All extension constants start with a dot
    - DATASET_TYPES contains exactly VALID and INVALID
    - VALIDATION_OUTCOMES contains exactly PASS and FAIL
    - EXPECTED_OUTCOME maps VALID→PASS and INVALID→FAIL
    - TTL template encodes rule_id + dataset_type (not domain)
    - Report column lists are non-empty and contain strings
    - No constant is None or empty string
"""

import pytest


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
