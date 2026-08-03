"""
Codelist generator for SDTM variables with a controlled terminology codelist.

Purpose:
    Selects a valid coded value from the controlled_terminology section of
    study.yaml.  When a demographic distribution is defined for the codelist
    (SEX, RACE, ETHNIC), the selection is weighted; otherwise a uniform
    random choice is made.

Workflow:
    1. Resolve the codelist name from variable.codelist.
    2. Look up the codelist in study_config['controlled_terminology'].
    3. If a demographic distribution exists for this codelist, use it as
       weights; otherwise choose uniformly.
    4. Use a seeded Random instance for reproducibility.

Assumptions:
    - variable.codelist is a non-empty string matching a key in
      controlled_terminology.
    - generation.random_seed in study_config is an integer.

Expected Input:  SDTMVariable with a non-null codelist field.
Expected Output: str — one value from the resolved codelist.
"""

import logging
import random
from typing import Any

from models.variable import SDTMVariable
from utils.exceptions import ConfigurationError, DatasetGenerationError
from .base_generator import BaseGenerator

_log = logging.getLogger(__name__)

# Maps codelist name → demographics sub-key that holds a distribution dict.
_DEMOGRAPHIC_DISTRIBUTIONS: dict[str, str] = {
    "SEX": "sex",
    "RACE": "race",
    "ETHNIC": "ethnicity",
}


class CodelistGenerator(BaseGenerator):
    """Generates values from CDISC controlled terminology codelists."""

    def generate(
        self,
        variable: SDTMVariable,
        study_config: dict,
        domain: str,
        subject_num: int,
    ) -> Any:
        """Return one valid coded value for the variable's codelist.

        Args:
            variable:     SDTMVariable with a non-null codelist.
            study_config: Parsed study.yaml dict.
            domain:       SDTM domain name (unused; present for interface parity).
            subject_num:  1-based subject index (used to seed the RNG).

        Returns:
            str: A valid controlled terminology value.

        Raises:
            ConfigurationError:     If the codelist is absent from study_config.
            DatasetGenerationError: If the codelist resolves to an empty list.
        """
        codelist_name = variable.codelist
        if not codelist_name:
            raise ConfigurationError(
                f"{variable.qualified_name}: CodelistGenerator requires a non-null codelist."
            )

        values, weights = self._resolve(codelist_name, study_config)
        rng = self._rng(study_config, subject_num)
        value = rng.choices(values, weights=weights, k=1)[0]
        _log.debug("CodelistGenerator: %s = %r (codelist=%s)", variable.qualified_name, value, codelist_name)
        return value

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _resolve(
        codelist_name: str, cfg: dict
    ) -> tuple[list[str], list[float] | None]:
        """Return (values, weights) for the given codelist name.

        weights is None when no distribution is defined (uniform choice).
        """
        ct: dict = cfg.get("controlled_terminology", {})
        values: list[str] = ct.get(codelist_name, [])
        if not values:
            raise ConfigurationError(
                f"Codelist '{codelist_name}' not found in controlled_terminology."
            )

        # Check for a demographic distribution
        demo_key = _DEMOGRAPHIC_DISTRIBUTIONS.get(codelist_name)
        if demo_key:
            dist: dict = (
                cfg.get("demographics", {}).get(demo_key, {}).get("distribution", {})
            )
            if dist:
                # Align weights to the values list; default 0.0 for unlisted entries
                weights = [float(dist.get(v, 0.0)) for v in values]
                if any(w > 0 for w in weights):
                    return values, weights

        return values, None

    @staticmethod
    def _rng(cfg: dict, subject_num: int) -> random.Random:
        base_seed = cfg.get("generation", {}).get("random_seed", 42)
        return random.Random(base_seed + subject_num)
