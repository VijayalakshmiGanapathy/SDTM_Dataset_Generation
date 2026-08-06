"""Single authority for project-level shared data locations."""

from __future__ import annotations

import os
from pathlib import Path

def refresh() -> None:
    """Refresh shared locations from environment overrides."""
    global PROJECT_ROOT, DATA_DIR, INPUT_DIR, OUTPUT_DIR, STATIC_DIR, LOG_DIR, TTL_DIR
    PROJECT_ROOT = Path(
        os.environ.get("SDTM_PROJECT_ROOT", Path(__file__).resolve().parent)
    )
    DATA_DIR = Path(os.environ.get("SDTM_DATA_DIR", PROJECT_ROOT / "data"))
    INPUT_DIR = Path(os.environ.get("SDTM_INPUT_DIR", DATA_DIR / "input"))
    OUTPUT_DIR = Path(os.environ.get("SDTM_OUTPUT_DIR", DATA_DIR / "output"))
    STATIC_DIR = Path(os.environ.get("SDTM_STATIC_DIR", DATA_DIR / "static"))
    LOG_DIR = Path(
        os.environ.get("LOG_DIR", os.environ.get("SDTM_LOG_DIR", OUTPUT_DIR / "logs"))
    )
    TTL_DIR = OUTPUT_DIR / "ttl"


refresh()

def rule_output_dir(rule_id: str) -> Path:
    return OUTPUT_DIR / rule_id.upper()

def csv_valid_dir(rule_id: str) -> Path:
    normalized = rule_id.upper()
    return rule_output_dir(normalized) / f"{normalized}_VALID"

def csv_invalid_dir(rule_id: str) -> Path:
    normalized = rule_id.upper()
    return rule_output_dir(normalized) / f"{normalized}_INVALID"

def reports_dir(rule_id: str) -> Path:
    return rule_output_dir(rule_id) / "reports"

def ttl_file_path(rule_id: str, dataset_type: str) -> Path:
    return TTL_DIR / f"{rule_id.upper()}_{dataset_type.lower()}.ttl"

def shacl_input_path(rule_id: str) -> Path:
    return INPUT_DIR / f"{rule_id.upper()}.ttl"
