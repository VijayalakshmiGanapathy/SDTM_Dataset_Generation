"""
ISO 8601 datetime generator for SDTM datetime variables.

Purpose:
    Generates a valid ISO 8601 datetime string (YYYY-MM-DDTHH:MM:SS) by
    reusing DateGenerator for the date portion and appending a randomly
    generated time component.

Workflow:
    1. Delegate date selection to DateGenerator.generate().
    2. Generate a random HH:MM:SS using a seeded RNG.
    3. Combine using the datetime_format from generation config.

Assumptions:
    - generation.datetime_format is a strftime format string.
    - The date portion respects the same window logic as DateGenerator.

Expected Input:  SDTMVariable with data_type 'Char' and a datetime-like name.
Expected Output: str — ISO 8601 datetime (e.g. '2023-04-15T09:30:00').
"""

import logging
import random
from datetime import datetime
from typing import Any

from dataset_generation.models.variable import SDTMVariable
from dataset_generation.utils.exceptions import ConfigurationError
from .base_generator import BaseGenerator
from .date_generator import DateGenerator

_log = logging.getLogger(__name__)


class DateTimeGenerator(BaseGenerator):
    """Generates ISO 8601 datetime strings for SDTM datetime variables."""

    def __init__(self) -> None:
        self._date_gen = DateGenerator()

    def generate(
        self,
        variable: SDTMVariable,
        study_config: dict,
        domain: str,
        subject_num: int,
    ) -> Any:
        """Return a valid ISO 8601 datetime string for the given variable.

        Args:
            variable:     SDTMVariable whose value should be a datetime.
            study_config: Parsed study.yaml dict.
            domain:       SDTM domain name (unused; present for interface parity).
            subject_num:  1-based subject index (used to seed the RNG).

        Returns:
            str: ISO 8601 datetime string (e.g. '2023-04-15T09:30:00').

        Raises:
            ConfigurationError: If required date bounds are missing.
        """
        date_str: str = self._date_gen.generate(variable, study_config, domain, subject_num)
        rng = self._rng(study_config, subject_num)
        hour = rng.randint(0, 23)
        minute = rng.randint(0, 59)
        second = rng.randint(0, 59)

        fmt = self._resolve_format(study_config, "datetime_format", "%Y-%m-%dT%H:%M:%S")
        try:
            from datetime import date as _date
            d = _date.fromisoformat(date_str) if "T" not in date_str else _date.fromisoformat(date_str.split("T")[0])
            dt = datetime(d.year, d.month, d.day, hour, minute, second)
        except ValueError as exc:
            raise ConfigurationError(
                f"DateTimeGenerator could not parse date string {date_str!r}"
            ) from exc

        value = dt.strftime(fmt)
        _log.debug("DateTimeGenerator: %s = %r", variable.qualified_name, value)
        return value

    @staticmethod
    def _resolve_format(cfg: dict, key: str, default: str) -> str:
        value = cfg.get("generation", {}).get(key)
        if value is None:
            return default
        if not isinstance(value, str) or not value.strip():
            raise ConfigurationError(f"study_config invalid format for generation.{key}: {value!r}")
        return value

    @staticmethod
    def _rng(cfg: dict, subject_num: int) -> random.Random:
        base_seed = cfg.get("generation", {}).get("random_seed", 42)
        # Offset seed to avoid collision with DateGenerator's RNG
        return random.Random(base_seed + subject_num + 10_000)
