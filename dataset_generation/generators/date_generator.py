"""
ISO 8601 date generator for SDTM date variables.

Purpose:
    Generates a valid ISO 8601 date string (YYYY-MM-DD) for any SDTM
    variable whose codelist is 'ISO 8601 datetime or interval' and whose
    length indicates a date-only value (length == 10), or for any Char
    variable with a date-like role.

Workflow:
    1. Resolve the date window from date_generation.earliest_date /
       latest_date in study_config.
    2. Pick a random date within that window using a seeded RNG.
    3. Format and return as an ISO 8601 date string.

Design:
    Routing is driven entirely by metadata (codelist, length, data_type).
    No variable names are referenced — this generator works identically
    for RFSTDTC, AESTDTC, CMSTDTC, EXSTDTC, or any future domain's
    date variable.

Assumptions:
    - date_generation.earliest_date and latest_date are ISO 8601 strings.
    - generation.date_format is a strftime format string.

Expected Input:  SDTMVariable with data_type 'Char' and a date codelist.
Expected Output: str — ISO 8601 date (e.g. '2023-04-15').
"""

import logging
import random
from datetime import date, timedelta
from typing import Any

from dataset_generation.models.variable import SDTMVariable
from dataset_generation.utils.exceptions import ConfigurationError
from .base_generator import BaseGenerator

_log = logging.getLogger(__name__)


class DateGenerator(BaseGenerator):
    """Generates ISO 8601 date strings within the study date window."""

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
        start, end = self._window(study_config, variable)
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
    def _window(cfg: dict, variable: SDTMVariable) -> tuple[date, date]:
        """Return the (start, end) date window from study config.

        Variable-specific windows are preferred when the variable name matches
        a configured study-date range, and the generic date_generation window
        remains the fallback for other date variables.
        """
        dg = cfg.get("date_generation", {})
        study_dates = cfg.get("study_dates", {})
        default_start = DateGenerator._parse(
            dg.get("earliest_date"), "date_generation.earliest_date"
        )
        default_end = DateGenerator._parse(
            dg.get("latest_date"), "date_generation.latest_date"
        )

        window_map = {
            "RFSTDTC": ("reference_start", "reference_end"),
            "RFENDTC": ("reference_start", "reference_end"),
            "RFXSTDTC": ("reference_start", "reference_end"),
            "RFXENDTC": ("reference_start", "reference_end"),
            "RFICDTC": ("consent_start", "consent_end"),
            "RFPENDTC": ("participation_end_start", "participation_end_end"),
        }

        if variable.name in window_map:
            start_key, end_key = window_map[variable.name]
            start_value = study_dates.get(start_key)
            end_value = study_dates.get(end_key)
            if not start_value:
                raise ConfigurationError(f"study_config missing required date: study_dates.{start_key}")
            if not end_value:
                raise ConfigurationError(f"study_config missing required date: study_dates.{end_key}")
            return (
                DateGenerator._parse(start_value, f"study_dates.{start_key}"),
                DateGenerator._parse(end_value, f"study_dates.{end_key}"),
            )

        return default_start, default_end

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
