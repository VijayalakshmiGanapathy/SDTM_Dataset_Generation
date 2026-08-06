"""Generic ISO 8601 duration generator for SDTM duration variables."""

import logging
import random
from typing import Any

from dataset_generation.models.variable import SDTMVariable
from dataset_generation.utils.exceptions import ConfigurationError
from .base_generator import BaseGenerator

_log = logging.getLogger(__name__)

_DEFAULT_MIN_DAYS = 0
_DEFAULT_MAX_DAYS = 30
_DEFAULT_MIN_HOURS = 0
_DEFAULT_MAX_HOURS = 23


class DurationGenerator(BaseGenerator):
    """Generate valid ISO 8601 day/hour duration strings from study configuration."""

    def generate(
        self,
        variable: SDTMVariable,
        study_config: dict,
        domain: str,
        subject_num: int,
    ) -> Any:
        """Return a valid duration such as ``P7D``, ``PT12H``, or ``P2DT6H``."""
        min_days, max_days, min_hours, max_hours = self._bounds(study_config)
        rng = self._rng(study_config, subject_num)
        days = rng.randint(min_days, max_days)
        hours = rng.randint(min_hours, max_hours)

        if days == 0 and hours == 0:
            if max_days > 0:
                days = 1
            elif max_hours > 0:
                hours = 1
            else:
                raise ConfigurationError(
                    "duration_generation must allow a non-zero day or hour duration."
                )

        value = self._format(days, hours)
        _log.debug("DurationGenerator: %s = %r", variable.qualified_name, value)
        return value

    @staticmethod
    def _bounds(cfg: dict) -> tuple[int, int, int, int]:
        settings = cfg.get("duration_generation", {})
        values = (
            settings.get("min_days", _DEFAULT_MIN_DAYS),
            settings.get("max_days", _DEFAULT_MAX_DAYS),
            settings.get("min_hours", _DEFAULT_MIN_HOURS),
            settings.get("max_hours", _DEFAULT_MAX_HOURS),
        )
        try:
            min_days, max_days, min_hours, max_hours = (int(value) for value in values)
        except (TypeError, ValueError) as exc:
            raise ConfigurationError(
                "duration_generation bounds must be integers."
            ) from exc

        if min_days < 0 or min_hours < 0 or max_days < min_days or max_hours < min_hours:
            raise ConfigurationError(
                "duration_generation bounds must be non-negative with minimum values no greater than maximum values."
            )
        return min_days, max_days, min_hours, max_hours

    @staticmethod
    def _format(days: int, hours: int) -> str:
        if days and hours:
            return f"P{days}DT{hours}H"
        if days:
            return f"P{days}D"
        return f"PT{hours}H"

    @staticmethod
    def _rng(cfg: dict, subject_num: int) -> random.Random:
        base_seed = cfg.get("generation", {}).get("random_seed", 42)
        return random.Random(base_seed + subject_num + 20_000)
