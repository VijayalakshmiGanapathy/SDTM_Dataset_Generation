"""
SD0002Mutator — NULL-injection mutator for FDA Validator rule SD0002.

Purpose:
    Generates all meaningful NULL-value scenarios for SD0002:
    "Required variables cannot be NULL."

    Reads a valid dataset and produces a single invalid dataset containing
    one record per scenario.  Every record violates SD0002 by having at
    least one Required variable set to the null representation.

Workflow:
    Given N required variable names the mutator produces:

    Tier 1 — Single-variable NULL (N records):
        One record per required variable with that variable set to null.

    Tier 2 — Two-variable NULL (representative combinations):
        Uses itertools.combinations(required_vars, 2).
        Capped at MAX_COMBINATIONS_PER_TIER to keep the dataset tractable.

    Tier 3 — Three-variable NULL (representative combinations):
        Uses itertools.combinations(required_vars, 3).
        Capped at MAX_COMBINATIONS_PER_TIER.

    Tier 4 — All-required-variables NULL (1 record):
        Every required variable is set to null in a single record.

    Total records = N + min(C(N,2), cap) + min(C(N,3), cap) + 1

Assumptions:
    - records is a non-empty list of dicts with identical key sets.
    - rule_variable_names contains only names that exist as keys in records.
    - The null representation is "" (empty string) — matching SDTMIG convention
      and the null_representation setting in study.yaml.
    - Records are cycled round-robin as base templates so every scenario
      starts from a realistic, fully-populated row.
    - The original records list is never mutated.

Expected Input:
    records:             list[dict[str, Any]] — valid dataset rows.
    rule_variable_names: list[str] — Required variable names for the domain.

Expected Output:
    list[dict[str, Any]] — invalid dataset rows, one per scenario.
"""

import copy
import itertools
import logging
from typing import Any

from .base_mutator import BaseMutator
from dataset_generation.utils.exceptions import DatasetGenerationError

_log = logging.getLogger(__name__)

# Maximum combinations generated per tier (2-var and 3-var).
# Keeps the invalid dataset tractable for large domains.
MAX_COMBINATIONS_PER_TIER: int = 20

# Value written for a NULL field — matches SDTMIG and study.yaml convention.
NULL_VALUE: str = ""


class SD0002Mutator(BaseMutator):
    """Generates NULL-injection scenarios for SD0002.

    Produces one invalid dataset containing all four scenario tiers.
    No domain names or variable names are hardcoded — the mutator works
    for any SDTM domain whose Required variables are supplied at call time.

    Args:
        max_combinations: Maximum records per tier 2 and tier 3.
                          Defaults to MAX_COMBINATIONS_PER_TIER (20).
        null_value:       String written for NULL fields.
                          Defaults to NULL_VALUE ("").
    """

    def __init__(
        self,
        max_combinations: int = MAX_COMBINATIONS_PER_TIER,
        null_value: str = NULL_VALUE,
    ) -> None:
        self._max_combinations = max_combinations
        self._null_value = null_value

    def mutate(
        self,
        records: list[dict[str, Any]],
        rule_variable_names: list[str],
    ) -> list[dict[str, Any]]:
        """Produce all NULL-injection scenarios for SD0002.

        Args:
            records:             Valid dataset rows (not modified).
            rule_variable_names: Required variable names for the domain.

        Returns:
            List of mutated records covering all four scenario tiers.

        Raises:
            DatasetGenerationError: If records is empty or rule_variable_names
                                    contains names absent from the records.
        """
        if not records:
            raise DatasetGenerationError(
                "SD0002Mutator.mutate() received an empty records list."
            )

        if not rule_variable_names:
            _log.warning(
                "SD0002Mutator: no required variables supplied — "
                "returning empty invalid dataset."
            )
            return []

        self._validate_variable_names(records[0], rule_variable_names)

        mutated: list[dict[str, Any]] = []

        mutated.extend(self._tier1_single(records, rule_variable_names))
        mutated.extend(self._tier2_pairs(records, rule_variable_names))
        mutated.extend(self._tier3_triples(records, rule_variable_names))
        mutated.extend(self._tier4_all(records, rule_variable_names))

        _log.info(
            "SD0002Mutator: generated %d invalid record(s) across 4 tiers "
            "for %d required variable(s).",
            len(mutated),
            len(rule_variable_names),
        )
        return mutated

    # ------------------------------------------------------------------
    # Scenario tiers
    # ------------------------------------------------------------------

    def _tier1_single(
        self,
        records: list[dict[str, Any]],
        req_vars: list[str],
    ) -> list[dict[str, Any]]:
        """Tier 1: one record per required variable with that variable NULL."""
        result = []
        for i, var in enumerate(req_vars):
            row = self._base_record(records, i)
            row[var] = self._null_value
            result.append(row)
        _log.debug("SD0002Mutator tier1: %d record(s)", len(result))
        return result

    def _tier2_pairs(
        self,
        records: list[dict[str, Any]],
        req_vars: list[str],
    ) -> list[dict[str, Any]]:
        """Tier 2: representative two-variable NULL combinations."""
        if len(req_vars) < 2:
            return []
        combos = list(itertools.combinations(req_vars, 2))
        combos = combos[: self._max_combinations]
        result = []
        for i, pair in enumerate(combos):
            row = self._base_record(records, i)
            for var in pair:
                row[var] = self._null_value
            result.append(row)
        _log.debug("SD0002Mutator tier2: %d record(s)", len(result))
        return result

    def _tier3_triples(
        self,
        records: list[dict[str, Any]],
        req_vars: list[str],
    ) -> list[dict[str, Any]]:
        """Tier 3: representative three-variable NULL combinations."""
        if len(req_vars) < 3:
            return []
        combos = list(itertools.combinations(req_vars, 3))
        combos = combos[: self._max_combinations]
        result = []
        for i, triple in enumerate(combos):
            row = self._base_record(records, i)
            for var in triple:
                row[var] = self._null_value
            result.append(row)
        _log.debug("SD0002Mutator tier3: %d record(s)", len(result))
        return result

    def _tier4_all(
        self,
        records: list[dict[str, Any]],
        req_vars: list[str],
    ) -> list[dict[str, Any]]:
        """Tier 4: one record with every required variable NULL."""
        row = self._base_record(records, 0)
        for var in req_vars:
            row[var] = self._null_value
        _log.debug("SD0002Mutator tier4: 1 record")
        return [row]

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _base_record(
        self, records: list[dict[str, Any]], index: int
    ) -> dict[str, Any]:
        """Return a deep copy of records[index % len(records)].

        Cycling ensures every scenario has a realistic base even when
        the number of scenarios exceeds the number of valid records.

        Args:
            records: Source valid records.
            index:   Scenario index (modulo-wrapped).

        Returns:
            Independent deep copy of the selected record.
        """
        return copy.deepcopy(records[index % len(records)])

    def _validate_variable_names(
        self,
        sample_record: dict[str, Any],
        rule_variable_names: list[str],
    ) -> None:
        """Assert every required variable name exists in the record keys.

        Args:
            sample_record:       First record from the valid dataset.
            rule_variable_names: Required variable names to validate.

        Raises:
            DatasetGenerationError: If any name is absent from the record.
        """
        missing = [n for n in rule_variable_names if n not in sample_record]
        if missing:
            raise DatasetGenerationError(
                f"SD0002Mutator: required variable(s) {missing} not found "
                f"in dataset columns {list(sample_record.keys())}."
            )
