"""
Abstract base class for all SDTM value generators.

Purpose:
    Defines the contract every concrete generator must fulfil.
    ValueFactory selects and calls generators through this interface,
    keeping the factory decoupled from any specific generation strategy.

Expected Input:
    variable     -- SDTMVariable metadata for the target variable.
    study_config -- Parsed study.yaml as a plain dict.
    domain       -- SDTM domain name (e.g. 'DM', 'AE').
    subject_num  -- 1-based integer identifying the current subject.

Expected Output:
    A single valid value (str | int | float) for the variable.
"""

from abc import ABC, abstractmethod
from typing import Any

from dataset_generation.models.variable import SDTMVariable


class BaseGenerator(ABC):
    """Abstract generator — all concrete generators inherit from this class."""

    @abstractmethod
    def generate(
        self,
        variable: SDTMVariable,
        study_config: dict,
        domain: str,
        subject_num: int,
    ) -> Any:
        """Generate one valid value for the given SDTM variable.

        Args:
            variable:     SDTMVariable metadata describing the target variable.
            study_config: Parsed study.yaml dict.
            domain:       SDTM domain name in uppercase (e.g. 'DM').
            subject_num:  1-based subject index used for deterministic IDs.

        Returns:
            A single valid value appropriate for the variable's data type.
        """
