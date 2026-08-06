"""
VariableFilter for the SDTM Test Dataset Generation Framework.

Purpose:
    Applies the variable_filter specification from a RuleConfig against a
    list of SDTMVariable instances. Returns only the variables that satisfy
    every filter criterion.

Design — generic attribute-matching engine:
    Each key in variable_filter maps directly to an SDTMVariable attribute.
    The engine resolves the attribute by name at runtime — no per-key
    branching, no rule-specific logic. Adding support for a new filter key
    requires only adding it to _FILTER_KEY_TO_ATTRIBUTE.

Supported filter keys:
    core      → SDTMVariable.core      (e.g. 'Req', 'Exp', 'Perm')
    role      → SDTMVariable.role      (e.g. 'Identifier', 'Timing')
    datatype  → SDTMVariable.data_type (e.g. 'Char', 'Num')
    origin    → SDTMVariable.origin    (e.g. 'CRF', 'Derived')
    codelist  → SDTMVariable.codelist  (e.g. 'SEX', 'RACE')
    names     → SDTMVariable.name      (list of explicit variable names)

Multiple keys are combined with AND — a variable must satisfy all criteria.

Expected Input:  variable_filter dict + list of SDTMVariable instances.
Expected Output: Filtered list of SDTMVariable instances.
"""

from dataset_generation.models.variable import SDTMVariable
from dataset_generation.utils.exceptions import VariableMappingError
from dataset_generation.utils.logger import info

# Maps each supported filter key to the SDTMVariable attribute it targets.
_FILTER_KEY_TO_ATTRIBUTE: dict[str, str] = {
    "core": "core",
    "role": "role",
    "datatype": "data_type",
    "origin": "origin",
    "codelist": "codelist",
    "names": "name",
}


class VariableFilter:
    """Generic attribute-matching filter for SDTMVariable lists.

    Reads filter criteria from a dict and applies them against SDTMVariable
    attributes. All criteria are combined with AND logic.

    Usage:
        filtered = VariableFilter().apply({"core": "Req"}, variables)
        filtered = VariableFilter().apply({"role": "Timing"}, variables)
        filtered = VariableFilter().apply({"datatype": "Char", "core": "Req"}, variables)
    """

    def apply(
        self,
        variable_filter: dict,
        variables: list[SDTMVariable],
    ) -> list[SDTMVariable]:
        """Filter variables according to the variable_filter specification.

        Each key-value pair in variable_filter is applied as an AND condition.
        For scalar values, the variable's attribute must equal the value.
        For list values (names key), the variable's attribute must be in the list.

        Args:
            variable_filter: Dict from the rule YAML
                             (e.g. {'core': 'Req'} or {'role': 'Timing'}).
            variables:       Full list of SDTMVariable instances for a domain.

        Returns:
            Ordered list of SDTMVariable instances satisfying all criteria,
            preserving the original variable order.

        Raises:
            VariableMappingError: If the filter contains unsupported keys.
        """
        self._validate_filter_keys(variable_filter)

        result = list(variables)
        for key, value in variable_filter.items():
            attribute = _FILTER_KEY_TO_ATTRIBUTE[key]
            result = self._match(result, attribute, value)

        info(
            f"VariableFilter: {len(result)}/{len(variables)} variable(s) matched "
            f"filter {variable_filter}."
        )
        return result

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _validate_filter_keys(variable_filter: dict) -> None:
        """Assert all keys in the filter are supported.

        Args:
            variable_filter: Filter dict from the rule YAML.

        Raises:
            VariableMappingError: If any key is not in _FILTER_KEY_TO_ATTRIBUTE.
        """
        unknown = set(variable_filter.keys()) - _FILTER_KEY_TO_ATTRIBUTE.keys()
        if unknown:
            raise VariableMappingError(
                f"Unsupported variable_filter key(s): {sorted(unknown)}. "
                f"Supported keys: {sorted(_FILTER_KEY_TO_ATTRIBUTE.keys())}"
            )

    @staticmethod
    def _match(
        variables: list[SDTMVariable],
        attribute: str,
        value: str | list[str],
    ) -> list[SDTMVariable]:
        """Return variables whose attribute matches value.

        For a scalar value, performs an equality check.
        For a list value, performs a membership check.

        Args:
            variables: List of SDTMVariable instances to filter.
            attribute: SDTMVariable attribute name to inspect.
            value:     Expected value (str) or allowed values (list[str]).

        Returns:
            Filtered list preserving original order.
        """
        if isinstance(value, list):
            allowed = {v.upper() for v in value}
            return [
                var for var in variables
                if str(getattr(var, attribute, "") or "").upper() in allowed
            ]
        return [
            var for var in variables
            if getattr(var, attribute, None) == value
        ]
