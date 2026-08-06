"""
BaseMutator — abstract contract for all rule-specific dataset mutators.

Purpose:
    Defines the interface every concrete mutator must implement.
    Pipeline and test code depend only on this interface, keeping them
    decoupled from any specific rule's mutation strategy.

Expected Input:
    records       -- list of valid record dicts (read-only source).
    rule_variables -- names of the variables targeted by the active rule.

Expected Output:
    list[dict[str, Any]] — mutated records, each guaranteed to violate
    the rule at least once.
"""

from abc import ABC, abstractmethod
from typing import Any


class BaseMutator(ABC):
    """Abstract base class for all rule-specific dataset mutators.

    Concrete subclasses implement mutate() to inject rule violations into
    a copy of a valid dataset.  The original records must never be modified.
    """

    @abstractmethod
    def mutate(
        self,
        records: list[dict[str, Any]],
        rule_variable_names: list[str],
    ) -> list[dict[str, Any]]:
        """Produce a list of mutated records that violate the rule.

        Args:
            records:            List of valid record dicts.  Must not be
                                modified in place.
            rule_variable_names: Names of variables targeted by the rule
                                 (e.g. all Req variable names for SD0002).

        Returns:
            New list of record dicts, each containing at least one
            rule-violating mutation.

        Raises:
            DatasetGenerationError: If mutation cannot be applied.
        """
