"""
ValidationRule model for the SDTM Test Dataset Generation Framework.

Purpose:
    Represents one FDA Validator rule and all metadata required to drive
    the full pipeline — dataset generation, conversion, validation, and
    reporting.

Expected Input:  Populated by analyzers/rule_analyzer.py from a YAML config.
Expected Output: Consumed by pipeline, csv_generator, shacl_validator,
                 and report_writer.
"""

from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class ValidationRule:
    """Immutable representation of one FDA Validator rule.

    Attributes:
        rule_id:          FDA Validator rule identifier (e.g. 'SD0002').
        description:      Human-readable description of what the rule checks.
        domains:          List of SDTM domain names the rule applies to
                          (e.g. ['DM', 'AE', 'CM']).
        variables:        List of variable names applicable to this rule
                          (e.g. ['STUDYID', 'USUBJID', 'DOMAIN']).
        shacl_file:       Path to the SHACL shapes (.ttl) file for this rule.
        expected_behavior: Plain-text description of the expected validation
                           outcome (e.g. 'NULL value in Required variable
                           must trigger a violation').
    """

    rule_id: str
    description: str
    domains: list[str] = field(default_factory=list)
    variables: list[str] = field(default_factory=list)
    shacl_file: Path = field(default=Path())
    expected_behavior: str = ""

    def __post_init__(self) -> None:
        """Validate that mandatory fields are non-empty strings."""
        if not self.rule_id or not self.rule_id.strip():
            raise ValueError("ValidationRule.rule_id must be a non-empty string.")
        if not self.description or not self.description.strip():
            raise ValueError("ValidationRule.description must be a non-empty string.")
