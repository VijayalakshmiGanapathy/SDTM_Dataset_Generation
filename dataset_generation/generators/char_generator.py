"""
Generic character value generator for SDTM Char variables.

Purpose:
    Provides a safe fallback for any Char variable that is not handled by
    a more specific generator (IdentifierGenerator, CodelistGenerator,
    DateGenerator, DateTimeGenerator).  Returns a short, readable
    placeholder string that respects the variable's metadata length.

Workflow:
    1. Build a placeholder string from the variable name and subject number.
    2. Truncate to variable.length if a length constraint is defined.
    3. Return the result.

Assumptions:
    - variable.length is either a positive integer or None.
    - The placeholder format '<NAME>-<subject_num>' is always valid SDTM Char.

Expected Input:  SDTMVariable with data_type 'Char'.
Expected Output: str
"""

import logging
from typing import Any

from dataset_generation.models.variable import SDTMVariable
from .base_generator import BaseGenerator

_log = logging.getLogger(__name__)


class CharGenerator(BaseGenerator):
    """Generates generic placeholder Char values for unspecialised variables."""

    def generate(
        self,
        variable: SDTMVariable,
        study_config: dict,
        domain: str,
        subject_num: int,
    ) -> Any:
        """Return a placeholder string value for the given Char variable.

        Args:
            variable:     SDTMVariable with data_type 'Char'.
            study_config: Parsed study.yaml dict (unused; present for interface parity).
            domain:       SDTM domain name (unused; present for interface parity).
            subject_num:  1-based subject index included in the placeholder.

        Returns:
            str: A short placeholder string, truncated to variable.length.
        """
        raw = f"{variable.name}-{subject_num}"
        value = raw[: variable.length] if variable.length else raw
        _log.debug("CharGenerator: %s = %r", variable.qualified_name, value)
        return value
