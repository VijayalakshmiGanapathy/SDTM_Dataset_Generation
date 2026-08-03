"""
DomainModel for the SDTM Test Dataset Generation Framework.

Purpose:
    Represents the analysis result for one SDTM domain under a specific
    FDA Validator rule. Groups the domain name with the ordered list of
    SDTMVariable instances that satisfied the rule's variable_filter.

Expected Input:  Constructed by analyzers/rule_analyzer.py.
Expected Output: Consumed by dataset generators and report components.
"""

from dataclasses import dataclass, field

from models.variable import SDTMVariable


@dataclass(frozen=True)
class DomainModel:
    """Analysis result for one SDTM domain under a given rule.

    Attributes:
        domain:    SDTM domain name in uppercase (e.g. 'DM').
        variables: Ordered tuple of SDTMVariable instances that satisfied
                   the rule's variable_filter. The filter criteria are
                   rule-specific and defined in the rule YAML — this model
                   makes no assumption about which variables are included.
    """

    domain: str
    variables: tuple[SDTMVariable, ...] = field(default_factory=tuple)

    def __post_init__(self) -> None:
        """Validate domain is non-empty."""
        if not self.domain or not self.domain.strip():
            raise ValueError("DomainModel.domain must be a non-empty string.")

    @property
    def variable_names(self) -> list[str]:
        """Return the names of all variables in order."""
        return [v.name for v in self.variables]

    @property
    def variable_count(self) -> int:
        """Return the number of variables."""
        return len(self.variables)
