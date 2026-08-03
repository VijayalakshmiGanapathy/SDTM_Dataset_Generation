"""
Shared pytest fixtures and helpers for the entire test suite.

Fixtures defined here are available to every test module without import.
"""

import pytest

from models.variable import SDTMVariable


# ---------------------------------------------------------------------------
# Shared fixture
# ---------------------------------------------------------------------------

@pytest.fixture()
def study_config() -> dict:
    """Minimal study.yaml dict sufficient for all generator and factory tests."""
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
            "ethnicity": {
                "distribution": {
                    "NOT HISPANIC OR LATINO": 0.8,
                    "HISPANIC OR LATINO": 0.2,
                }
            },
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


# ---------------------------------------------------------------------------
# Shared helper
# ---------------------------------------------------------------------------

def make_variable(
    name: str,
    data_type: str = "Char",
    role: str = "Record Qualifier",
    core: str = "Req",
    codelist: str | None = None,
    length: int | None = None,
    domain: str = "DM",
) -> SDTMVariable:
    """Build a minimal SDTMVariable for use in generator tests."""
    return SDTMVariable(
        domain=domain,
        name=name,
        label=name,
        role=role,
        core=core,
        data_type=data_type,
        origin="Assigned",
        length=length,
        codelist=codelist,
    )
