"""
ISO 8601 date generator for SDTM date variables.

Purpose:
    Generates a valid ISO 8601 date string (YYYY-MM-DD) for any SDTM
    variable whose label or name indicates a date value.  The date is
    drawn from the appropriate window defined in study_dates or
    date_generation, depending on the variable name.

Workflow:
    1. Resolve the date window (start, end) for the variable name.
    2. Pick a random date within that window using a seeded RNG.
    3. Format and return as an ISO 8601 date string.

Variable-to-window mapping:
    RFICDTC              → study_dates.consent_start / consent_end
    RFPENDTC             → study_dates.participation_end_start / _end
    RFSTDTC / RFENDTC /
    RFXSTDTC / RFXENDTC  → study_dates.reference_start / reference_end
    All others           → date_generation.earliest_date / latest_date

Assumptions:
    - All date strings in study.yaml are ISO 8601 (YYYY-MM-DD).
    - generation.date_format is a strftime format string.

Expected Input:  SDTMVariable with data_type 'Char' and a date-like name.
Expected Output: str — ISO 8601 date (e.g. '2023-04-15').
"""

import logging
import random
from datetime import date, timedelta
from typing import Any

from models.variable import SDTMVariable
from utils.exceptions import ConfigurationError
from .base_generator import BaseGenerator

_log = logging.getLogger(__name__)

# Variables that use the reference period window
_REFERENCE_DATE_VARS: frozenset[str] = frozenset(
    {"RFSTDTC", "RFENDTC", "RFXSTDTC", "RFXENDTC", "RFCSTDTC", "RFCENDTC"}
)


class DateGenerator(BaseGenerator):
    """Generates ISO 8601 date strings within study-config-defined windows."""

    def generate(
        self,
        variable: SDTMVariable,
        study_config: dict,
        domain: str,
        subject_num: int,
    ) -> Any:
        """Return a valid ISO 8601 date string for the given variable.

        Args:
            variable:     SDTMVariable whose value should be a date.
            study_config: Parsed study.yaml dict.
            domain:       SDTM domain name (unused; present for interface parity).
            subject_num:  1-based subject index (used to seed the RNG).

        Returns:
            str: ISO 8601 date string (e.g. '2023-04-15').

        Raises:
            ConfigurationError: If required date bounds are missing or unparseable.
        """
        start, end = self._window(variable.name, study_config)
        rng = self._rng(study_config, subject_num)
        delta = (end - start).days
        chosen: date = start + timedelta(days=rng.randint(0, max(delta, 0)))
        fmt: str = study_config.get("generation", {}).get("date_format", "%Y-%m-%d")
        value = chosen.strftime(fmt)
        _log.debug("DateGenerator: %s = %r", variable.qualified_name, value)
        return value

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _window(name: str, cfg: dict) -> tuple[date, date]:
        sd = cfg.get("study_dates", {})
        dg = cfg.get("date_generation", {})

        if name == "RFICDTC":
            return (
                DateGenerator._parse(sd.get("consent_start"), "study_dates.consent_start"),
                DateGenerator._parse(sd.get("consent_end"), "study_dates.consent_end"),
            )

        if name == "RFPENDTC":
            return (
                DateGenerator._parse(sd.get("participation_end_start"), "study_dates.participation_end_start"),
                DateGenerator._parse(sd.get("participation_end_end"), "study_dates.participation_end_end"),
            )

        if name in _REFERENCE_DATE_VARS:
            return (
                DateGenerator._parse(sd.get("reference_start"), "study_dates.reference_start"),
                DateGenerator._parse(sd.get("reference_end"), "study_dates.reference_end"),
            )

        # Default: full study window from date_generation
        return (
            DateGenerator._parse(dg.get("earliest_date"), "date_generation.earliest_date"),
            DateGenerator._parse(dg.get("latest_date"), "date_generation.latest_date"),
        )

    @staticmethod
    def _parse(value: str | None, key: str) -> date:
        if not value:
            raise ConfigurationError(f"study_config missing required date: {key}")
        try:
            return date.fromisoformat(str(value))
        except ValueError as exc:
            raise ConfigurationError(
                f"study_config invalid date format for {key}: {value!r}"
            ) from exc

    @staticmethod
    def _rng(cfg: dict, subject_num: int) -> random.Random:
        base_seed = cfg.get("generation", {}).get("random_seed", 42)
        return random.Random(base_seed + subject_num)
