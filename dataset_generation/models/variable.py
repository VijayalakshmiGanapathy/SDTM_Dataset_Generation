"""
SDTMVariable model for the SDTM Test Dataset Generation Framework.

Purpose:
    Represents the complete SDTMIG v3.4 metadata for one SDTM variable.
    Drives dataset generation by telling the csv_generator what columns to
    produce and which ones are required.

Expected Input:  Populated by analyzers/variable_mapper.py from metadata YAML.
Expected Output: Consumed by csv_generator, result_verifier, coverage_report.
"""

from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class SDTMVariable:
    """Immutable representation of one SDTM variable's SDTMIG v3.4 metadata.

    Attributes:
        domain:    SDTM domain name in uppercase (e.g. 'DM', 'AE').
        name:      Variable name in uppercase (e.g. 'STUDYID', 'USUBJID').
        label:     Human-readable variable label (e.g. 'Study Identifier').
        role:      SDTM variable role (e.g. 'Identifier', 'Topic', 'Timing').
        core:      SDTMIG Core attribute — 'Req', 'Exp', or 'Perm'.
        data_type: SDTMIG data type — 'Char' or 'Num'.
        origin:    Data origin — 'CRF', 'Derived', 'Assigned', 'Protocol', etc.
        length:    Maximum variable length as defined in SDTMIG, or None.
        codelist:  CDISC controlled terminology codelist name, or None.
    """

    domain: str
    name: str
    label: str
    role: str
    core: str
    data_type: str
    origin: str
    length: Optional[int]
    codelist: Optional[str]

    def __post_init__(self) -> None:
        """Validate that mandatory string fields are non-empty."""
        for field_name, value in [("domain", self.domain), ("name", self.name)]:
            if not value or not value.strip():
                raise ValueError(f"SDTMVariable.{field_name} must be a non-empty string.")

    @property
    def required(self) -> bool:
        """Return True if the variable Core attribute is 'Req'.

        Provided for backward compatibility with existing callers that
        check variable.required rather than variable.core directly.
        """
        return self.core == "Req"

    @property
    def qualified_name(self) -> str:
        """Return the fully qualified variable name as DOMAIN.VARIABLE.

        Example: 'DM.STUDYID'
        """
        return f"{self.domain}.{self.name}"
