"""
Domain constants for the SDTM Test Dataset Generation Framework.

Purpose:
    Stores all values that are fixed by the SDTM/FDA domain and will not
    change regardless of environment, configuration, or rule being tested.

Separation from settings.py:
    - settings.py  → configurable, environment-specific, path-based values.
    - constants.py → immutable domain vocabulary used in business logic.

Assumptions:
    - These values reflect SDTMIG v3.4 and FDA Validator conventions.
    - No value in this module should ever be overridden at runtime.

Expected Input:  None (import only).
Expected Output: Named constants for use across all framework modules.
"""

# ---------------------------------------------------------------------------
# File extensions
# ---------------------------------------------------------------------------

EXT_CSV: str = ".csv"
EXT_TTL: str = ".ttl"
EXT_YAML: str = ".yaml"
EXT_JSON: str = ".json"
EXT_LOG: str = ".log"

ALLOWED_INPUT_EXTENSIONS: list[str] = [EXT_CSV]
ALLOWED_SHAPE_EXTENSIONS: list[str] = [EXT_TTL]
ALLOWED_CONFIG_EXTENSIONS: list[str] = [EXT_YAML]

# ---------------------------------------------------------------------------
# Dataset types
# ---------------------------------------------------------------------------

DATASET_TYPE_VALID: str = "VALID"
DATASET_TYPE_INVALID: str = "INVALID"
DATASET_TYPES: list[str] = [DATASET_TYPE_VALID, DATASET_TYPE_INVALID]

# ---------------------------------------------------------------------------
# Validation outcomes
# ---------------------------------------------------------------------------

VALIDATION_PASS: str = "PASS"
VALIDATION_FAIL: str = "FAIL"
VALIDATION_OUTCOMES: list[str] = [VALIDATION_PASS, VALIDATION_FAIL]

# ---------------------------------------------------------------------------
# Expected outcomes per dataset type
# A VALID dataset should produce no SHACL violations  → PASS
# An INVALID dataset should produce SHACL violations  → FAIL
# ---------------------------------------------------------------------------

EXPECTED_OUTCOME: dict[str, str] = {
    DATASET_TYPE_VALID: VALIDATION_PASS,
    DATASET_TYPE_INVALID: VALIDATION_FAIL,
}

# ---------------------------------------------------------------------------
# SDTM / SDTMIG identifiers
# ---------------------------------------------------------------------------

SDTMIG_VERSION: str = "3.4"
SDTM_REQUIRED: str = "Required"
SDTM_EXPECTED: str = "Expected"
SDTM_PERMISSIBLE: str = "Permissible"

VARIABLE_ROLES: list[str] = [SDTM_REQUIRED, SDTM_EXPECTED, SDTM_PERMISSIBLE]

# ---------------------------------------------------------------------------
# Output file name templates
# Use the output_file_name() helper in settings.py to resolve these.
# {rule_id} is replaced at runtime with the actual rule identifier.
# ---------------------------------------------------------------------------

DEFAULT_LOG_FILE: str = "run.log"

# Report file name templates — rule ID is prepended at runtime
TEMPLATE_COVERAGE_REPORT: str = "{rule_id}_coverage_report.csv"
TEMPLATE_SUMMARY_FILE: str = "{rule_id}_execution_summary.txt"
TEMPLATE_RESULT_FILE: str = "{rule_id}_expected_vs_actual.csv"
TEMPLATE_SHACL_REPORT: str = "{rule_id}_shacl_report.ttl"

# Dataset CSV file name — domain only (rule ID and dataset type are in the folder name)
# Example: DM.csv, AE.csv
TEMPLATE_DATASET_FILE: str = "{domain}.csv"

# Turtle file name — one file per dataset type folder, named after rule + type
# The API converts an entire CSV folder into a single Turtle file.
# Example: SD0002_VALID.ttl, SD0002_INVALID.ttl
TEMPLATE_TTL_FILE: str = "{rule_id}_{dataset_type}.ttl"

# SHACL report file name — one report per Turtle file (rule + type)
# Example: SD0002_VALID_shacl_report.ttl, SD0002_INVALID_shacl_report.ttl
TEMPLATE_SHACL_REPORT: str = "{rule_id}_{dataset_type}_shacl_report.ttl"

# ---------------------------------------------------------------------------
# Report column headers
# ---------------------------------------------------------------------------

REPORT_COL_RULE_ID: str = "Rule ID"
REPORT_COL_DOMAIN: str = "Domain"
REPORT_COL_VARIABLE: str = "Variable"
REPORT_COL_DATASET_TYPE: str = "Dataset Type"
REPORT_COL_EXPECTED: str = "Expected"
REPORT_COL_ACTUAL: str = "Actual"
REPORT_COL_STATUS: str = "Status"

RESULT_REPORT_COLUMNS: list[str] = [
    REPORT_COL_RULE_ID,
    REPORT_COL_DOMAIN,
    REPORT_COL_VARIABLE,
    REPORT_COL_DATASET_TYPE,
    REPORT_COL_EXPECTED,
    REPORT_COL_ACTUAL,
    REPORT_COL_STATUS,
]

COVERAGE_REPORT_COLUMNS: list[str] = [
    REPORT_COL_RULE_ID,
    REPORT_COL_DOMAIN,
    REPORT_COL_VARIABLE,
    REPORT_COL_STATUS,
]

# ---------------------------------------------------------------------------
# Log / status messages
# ---------------------------------------------------------------------------

MSG_RULE_LOADED: str = "Rule configuration loaded"
MSG_VARIABLES_IDENTIFIED: str = "Applicable variables identified"
MSG_DATASET_GENERATED: str = "Dataset generated"
MSG_CONVERSION_COMPLETE: str = "CSV-to-Turtle conversion complete"
MSG_VALIDATION_COMPLETE: str = "SHACL validation complete"
MSG_REPORT_WRITTEN: str = "Report written"
MSG_COVERAGE_COMPLETE: str = "Coverage validation complete"
