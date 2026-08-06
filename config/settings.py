"""
Runtime configuration for the SDTM Test Dataset Generation Framework.

Purpose:
    Centralises all configurable paths and settings so that no other module
    contains hardcoded paths or environment-specific values.

Workflow:
    1. PROJECT_ROOT is resolved from this file's location at import time.
    2. All other paths are derived from PROJECT_ROOT.
    3. Any path can be overridden by setting the corresponding environment
       variable before launching the framework.

Assumptions:
    - This file lives at <project_root>/config/settings.py.
    - Environment variable overrides are optional; defaults are always valid.

Expected Input:  Optional environment variable overrides.
Expected Output: Resolved pathlib.Path and primitive configuration values.

Environment Variable Overrides:
    SDTM_PROJECT_ROOT   Override the project root directory.
    SDTM_DATA_DIR       Override the top-level data directory.
    SDTM_INPUT_DIR      Override the top-level input directory.
    SDTM_OUTPUT_DIR     Override the top-level output directory.
    SDTM_METADATA_DIR   Override the config/metadata directory.
    SDTM_LOG_DIR        Override the log directory (also read by logger.py).
    LOG_DIR             Alias for SDTM_LOG_DIR (logger.py compatibility).
"""

import os
from pathlib import Path

# ---------------------------------------------------------------------------
# Project root — resolved relative to this file's location
# ---------------------------------------------------------------------------

PROJECT_ROOT: Path = Path(
    os.environ.get("SDTM_PROJECT_ROOT", Path(__file__).resolve().parents[1])
)

# ---------------------------------------------------------------------------
# Top-level directories
# ---------------------------------------------------------------------------

DATA_DIR: Path = Path(os.environ.get("SDTM_DATA_DIR", PROJECT_ROOT / "data"))
INPUT_DIR: Path = Path(os.environ.get("SDTM_INPUT_DIR", DATA_DIR / "input"))
OUTPUT_DIR: Path = Path(os.environ.get("SDTM_OUTPUT_DIR", DATA_DIR / "output"))
METADATA_DIR: Path = Path(
    os.environ.get("SDTM_METADATA_DIR", PROJECT_ROOT / "config" / "metadata")
)
RULES_DIR: Path = Path(os.environ.get("SDTM_RULES_DIR", PROJECT_ROOT / "config" / "rules"))

# ---------------------------------------------------------------------------
# Output subdirectories — parameterised by rule ID at runtime
# Rule-specific paths are built by the pipeline using: OUTPUT_DIR / rule_id
# ---------------------------------------------------------------------------

LOG_DIR: Path = Path(os.environ.get("LOG_DIR", os.environ.get("SDTM_LOG_DIR", OUTPUT_DIR / "logs")))

# ---------------------------------------------------------------------------
# Logging configuration
# ---------------------------------------------------------------------------

LOG_FILE_NAME: str = os.environ.get("SDTM_LOG_FILE_NAME", "run.log")
LOG_MAX_BYTES: int = int(os.environ.get("SDTM_LOG_MAX_BYTES", 10 * 1024 * 1024))  # 10 MB
LOG_BACKUP_COUNT: int = int(os.environ.get("SDTM_LOG_BACKUP_COUNT", 5))

# ---------------------------------------------------------------------------
# Rule output directory helpers
# These return paths scoped to a specific rule ID (e.g. "SD0002").
# Used by the pipeline and generators to resolve output locations at runtime.
# ---------------------------------------------------------------------------

def rule_output_dir(rule_id: str) -> Path:
    """Return the top-level output directory for a given rule.

    Args:
        rule_id: FDA Validator rule identifier (e.g. 'SD0002').

    Returns:
        Path: <output_dir>/<rule_id>/
    """
    return OUTPUT_DIR / rule_id


def csv_valid_dir(rule_id: str) -> Path:
    """Return the directory for valid CSV datasets for a given rule.

    Args:
        rule_id: FDA Validator rule identifier.

    Returns:
        Path: <output_dir>/<rule_id>/<rule_id>_VALID/
    """
    return rule_output_dir(rule_id) / f"{rule_id.upper()}_VALID"


def csv_invalid_dir(rule_id: str) -> Path:
    """Return the directory for invalid CSV datasets for a given rule.

    Args:
        rule_id: FDA Validator rule identifier.

    Returns:
        Path: <output_dir>/<rule_id>/<rule_id>_INVALID/
    """
    return rule_output_dir(rule_id) / f"{rule_id.upper()}_INVALID"


def ttl_dir(rule_id: str) -> Path:
    """Return the directory for RDF/Turtle files for a given rule.

    Args:
        rule_id: FDA Validator rule identifier.

    Returns:
        Path: <output_dir>/<rule_id>/ttl/
    """
    return rule_output_dir(rule_id) / "ttl"


def reports_dir(rule_id: str) -> Path:
    """Return the directory for validation reports for a given rule.

    Args:
        rule_id: FDA Validator rule identifier.

    Returns:
        Path: <output_dir>/<rule_id>/reports/
    """
    return rule_output_dir(rule_id) / "reports"


def rule_config_path(rule_id: str) -> Path:
    """Return the YAML configuration file path for a given rule.

    Args:
        rule_id: FDA Validator rule identifier.

    Returns:
        Path: <rules_dir>/<rule_id_lower>.yaml
    """
    return RULES_DIR / f"{rule_id.lower()}.yaml"


def shacl_input_path(rule_id: str) -> Path:
    """Return the SHACL shapes graph path for a given rule."""
    return INPUT_DIR / f"{rule_id.upper()}.ttl"


# ---------------------------------------------------------------------------
# Rule-scoped output file name helpers
# Every output file embeds the rule ID so it is self-identifying.
# ---------------------------------------------------------------------------

def dataset_file_name(domain: str) -> str:
    """Return the CSV file name for a domain dataset.

    The rule ID and dataset type are encoded in the parent folder name.
    Format: <DOMAIN>.csv  e.g. DM.csv, AE.csv

    Args:
        domain: SDTM domain name (e.g. 'DM', 'AE').

    Returns:
        File name string.
    """
    from config.constants import TEMPLATE_DATASET_FILE
    return TEMPLATE_DATASET_FILE.format(domain=domain.upper())


def ttl_file_name(rule_id: str, dataset_type: str) -> str:
    """Return the Turtle file name for a complete dataset type.

    The API converts an entire CSV folder into one Turtle file.
    Format: <RULE_ID>_<DATASET_TYPE>.ttl  e.g. SD0002_VALID.ttl

    Args:
        rule_id:      FDA Validator rule identifier (e.g. 'SD0002').
        dataset_type: Dataset type label — 'VALID' or 'INVALID'.

    Returns:
        File name string.
    """
    from config.constants import TEMPLATE_TTL_FILE
    return TEMPLATE_TTL_FILE.format(
        rule_id=rule_id.upper(),
        dataset_type=dataset_type.upper(),
    )


def ttl_file_path(rule_id: str, dataset_type: str) -> Path:
    """Return the full path for a Turtle file.

    Format: <ttl_dir>/<RULE_ID>_<DATASET_TYPE>.ttl
    Example: data/output/SD0002/ttl/SD0002_VALID.ttl

    Args:
        rule_id:      FDA Validator rule identifier.
        dataset_type: Dataset type label — 'VALID' or 'INVALID'.

    Returns:
        Full Path to the Turtle file.
    """
    return ttl_dir(rule_id) / ttl_file_name(rule_id, dataset_type)


def coverage_report_path(rule_id: str) -> Path:
    """Return the full path for the coverage report file.

    Format: <reports_dir>/<RULE_ID>_coverage_report.csv

    Args:
        rule_id: FDA Validator rule identifier.

    Returns:
        Path to the coverage report file.
    """
    from config.constants import TEMPLATE_COVERAGE_REPORT
    file_name = TEMPLATE_COVERAGE_REPORT.format(rule_id=rule_id.upper())
    return reports_dir(rule_id) / file_name


def result_report_path(rule_id: str) -> Path:
    """Return the full path for the expected-vs-actual result report.

    Format: <reports_dir>/<RULE_ID>_expected_vs_actual.csv

    Args:
        rule_id: FDA Validator rule identifier.

    Returns:
        Path to the result report file.
    """
    from config.constants import TEMPLATE_RESULT_FILE
    file_name = TEMPLATE_RESULT_FILE.format(rule_id=rule_id.upper())
    return reports_dir(rule_id) / file_name


def summary_report_path(rule_id: str) -> Path:
    """Return the full path for the execution summary file.

    Format: <reports_dir>/<RULE_ID>_execution_summary.txt

    Args:
        rule_id: FDA Validator rule identifier.

    Returns:
        Path to the execution summary file.
    """
    from config.constants import TEMPLATE_SUMMARY_FILE
    file_name = TEMPLATE_SUMMARY_FILE.format(rule_id=rule_id.upper())
    return reports_dir(rule_id) / file_name


def shacl_report_path(rule_id: str, dataset_type: str) -> Path:
    """Return the full path for a SHACL validation report file.

    One report is generated per Turtle file (i.e. per dataset type).
    Format: <reports_dir>/<RULE_ID>_<DATASET_TYPE>_shacl_report.ttl
    Example: data/output/SD0002/reports/SD0002_VALID_shacl_report.ttl

    Args:
        rule_id:      FDA Validator rule identifier.
        dataset_type: Dataset type label — 'VALID' or 'INVALID'.

    Returns:
        Path to the SHACL report file.
    """
    from config.constants import TEMPLATE_SHACL_REPORT
    file_name = TEMPLATE_SHACL_REPORT.format(
        rule_id=rule_id.upper(),
        dataset_type=dataset_type.upper(),
    )
    return reports_dir(rule_id) / file_name
