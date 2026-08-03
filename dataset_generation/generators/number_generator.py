"""
Numeric value generator for SDTM Num data-type variables.

Purpose:
    Generates a valid numeric value for any SDTM variable whose data_type
    is 'Num'.  For AGE specifically, the value is drawn from the
    demographics.age range defined in study.yaml.  All other numeric
    variables receive a generic positive integer within a sensible default
    range.

Workflow:
    1. If variable.name == 'AGE', read demographics.age.min/max.
    2. Otherwise use a default range of [1, 999].
    3. Return a seeded random integer within the resolved range.

Assumptions:
    - demographics.age.min and .max are integers.
    - generation.random_seed is an integer.

Expected Input:  SDTMVariable with data_type == 'Num'.
Expected Output: int
"""

import logging
import random
from typing import Any

from models.variable import SDTMVariable
from utils.exceptions import ConfigurationError
from .base_generator import BaseGenerator

_log = logging.getLogger(__name__)

_DEFAULT_NUM_MIN = 1
_DEFAULT_NUM_MAX = 999


class NumberGenerator(BaseGenerator):
    """Generates numeric values for SDTM Num variables."""

    def generate(
        self,
        variable: SDTMVariable,
        study_config: dict,
        domain: str,
        subject_num: int,
    ) -> Any:
        """Return a valid integer for the given numeric SDTM variable.

        Args:
            variable:     SDTMVariable with data_type 'Num'.
            study_config: Parsed study.yaml dict.
            domain:       SDTM domain name (unused; present for interface parity).
            subject_num:  1-based subject index (used to seed the RNG).

        Returns:
            int: A valid numeric value within the appropriate range.

        Raises:
            ConfigurationError: If AGE bounds are missing or invalid.
        """
        low, high = self._bounds(variable.name, study_config)
        rng = self._rng(study_config, subject_num)
        value = rng.randint(low, high)
        _log.debug("NumberGenerator: %s = %d", variable.qualified_name, value)
        return value

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _bounds(name: str, cfg: dict) -> tuple[int, int]:
        if name == "AGE":
            try:
                age = cfg["demographics"]["age"]
                return int(age["min"]), int(age["max"])
            except (KeyError, TypeError, ValueError) as exc:
                raise ConfigurationError(
                    "study_config missing or invalid: demographics.age.min / .max"
                ) from exc
        return _DEFAULT_NUM_MIN, _DEFAULT_NUM_MAX

    @staticmethod
    def _rng(cfg: dict, subject_num: int) -> random.Random:
        base_seed = cfg.get("generation", {}).get("random_seed", 42)
        return random.Random(base_seed + subject_num)
