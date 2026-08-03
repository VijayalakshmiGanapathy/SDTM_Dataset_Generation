"""
RuleConfig model for the SDTM Test Dataset Generation Framework.

Purpose:
    Represents the parsed contents of a rule YAML configuration file.
    Provides a strongly typed, immutable view of the rule definition
    consumed by RuleAnalyzer.

Expected Input:  Populated by analyzers/rule_loader.py from a rule YAML file.
Expected Output: Consumed by analyzers/rule_analyzer.py.
"""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class RuleConfig:
    """Immutable representation of one FDA Validator rule configuration.

    Attributes:
        rule_id:         FDA Validator rule identifier (e.g. 'SD0002').
        description:     Human-readable description of the rule.
        domain_scope:    'ALL' or a list of specific domain names.
        variable_filter: Dict describing the filter strategy
                         (e.g. {'core': 'Req'}).
        shacl_file:      Filename of the SHACL shapes file for this rule.
    """

    rule_id: str
    description: str
    domain_scope: str | list[str]
    variable_filter: dict = field(default_factory=dict)
    shacl_file: str = ""

    def __post_init__(self) -> None:
        """Validate mandatory fields are non-empty."""
        if not self.rule_id or not self.rule_id.strip():
            raise ValueError("RuleConfig.rule_id must be a non-empty string.")
        if not self.description or not self.description.strip():
            raise ValueError("RuleConfig.description must be a non-empty string.")

    @property
    def applies_to_all_domains(self) -> bool:
        """Return True if the rule applies to all SDTM domains."""
        return isinstance(self.domain_scope, str) and self.domain_scope.upper() == "ALL"
