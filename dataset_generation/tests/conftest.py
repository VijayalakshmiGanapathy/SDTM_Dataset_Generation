"""
Shared pytest fixtures and helpers for the entire test suite.

Fixtures defined here are available to every test module without import.
"""

import sys

import pytest

from dataset_generation import analyzers, config, models, mutators, utils
from dataset_generation import tests as dataset_tests
from dataset_generation import pipeline as dataset_pipeline
from dataset_generation import main as dataset_main
from dataset_generation.analyzers import rule_analyzer, rule_loader, variable_filter
from dataset_generation.config import settings
from dataset_generation.config.metadata.providers import base, yaml_provider
from dataset_generation.config.terminology import providers, repository
from dataset_generation.models import domain_model, variable
from dataset_generation.mutators import base_mutator, sd0002_mutator
from dataset_generation.utils import exceptions, file_utils, logger

# Compatibility aliases for tests and downstream callers that still exercise
# the framework's pre-relocation top-level import paths.
sys.modules.setdefault("analyzers", analyzers)
sys.modules.setdefault("config", config)
sys.modules.setdefault("models", models)
sys.modules.setdefault("mutators", mutators)
sys.modules.setdefault("utils", utils)
sys.modules.setdefault("pipeline", dataset_pipeline)
sys.modules.setdefault("main", dataset_main)
sys.modules.setdefault("tests", dataset_tests)
sys.modules.setdefault("tests.conftest", sys.modules[__name__])
sys.modules.setdefault("analyzers.rule_analyzer", rule_analyzer)
sys.modules.setdefault("analyzers.rule_loader", rule_loader)
sys.modules.setdefault("analyzers.variable_filter", variable_filter)
sys.modules.setdefault("config.settings", settings)
sys.modules.setdefault("config.metadata.providers.base", base)
sys.modules.setdefault("config.metadata.providers.yaml_provider", yaml_provider)
sys.modules.setdefault("config.terminology.providers", providers)
sys.modules.setdefault("config.terminology.repository", repository)
sys.modules.setdefault("models.domain_model", domain_model)
sys.modules.setdefault("models.variable", variable)
sys.modules.setdefault("mutators.base_mutator", base_mutator)
sys.modules.setdefault("mutators.sd0002_mutator", sd0002_mutator)
sys.modules.setdefault("utils.exceptions", exceptions)
sys.modules.setdefault("utils.file_utils", file_utils)
sys.modules.setdefault("utils.logger", logger)

from dataset_generation.models.variable import SDTMVariable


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
