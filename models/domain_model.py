"""
DomainModel for the SDTM Test Dataset Generation Framework.

Purpose:
    Represents the complete metadata for one SDTM domain together with the
    subset of variables identified as targets by the active rule's filter.

    - variables:      The FULL ordered set of domain variables from
                      config/metadata/variables/<DOMAIN>.yaml. DatasetGenerator and
                      RecordBuilder always iterate this tuple — every column
                      in the output CSV comes from here.

    - rule_variables: The FILTERED subset produced by applying the rule's
                      variable_filter (e.g. core=Req for SD0002).  This tuple
                      is reserved for RuleMutator and reporting; it does NOT
                      control which columns are generated.

Expected Input:  Constructed by analyzers/rule_analyzer.py.
Expected Output: Consumed by dataset generators, rule mutators, and reports.
"""

from dataclasses import dataclass, field

from models.variable import SDTMVariable


@dataclass(frozen=True)
class DomainModel:
    """Complete domain metadata plus rule-scoped variable targets.

    Attributes:
        domain:         SDTM domain name in uppercase (e.g. 'DM').
        variables:      Full ordered tuple of every SDTMVariable defined in
                        config/metadata/variables/<DOMAIN>.yaml. This is the
                        authoritative column list for dataset generation.
        rule_variables: Filtered subset of variables that are targets of the
                        active rule (e.g. all Req variables for SD0002).
                        Used by RuleMutator and coverage reporting only.
    """

    domain: str
    variables: tuple[SDTMVariable, ...] = field(default_factory=tuple)
    rule_variables: tuple[SDTMVariable, ...] = field(default_factory=tuple)

    def __post_init__(self) -> None:
        """Validate domain is non-empty."""
        if not self.domain or not self.domain.strip():
            raise ValueError("DomainModel.domain must be a non-empty string.")

    @property
    def variable_names(self) -> list[str]:
        """Return the names of all domain variables in SDTMIG order."""
        return [v.name for v in self.variables]

    @property
    def rule_variable_names(self) -> list[str]:
        """Return the names of rule-target variables."""
        return [v.name for v in self.rule_variables]

    @property
    def variable_count(self) -> int:
        """Return the total number of domain variables."""
        return len(self.variables)
