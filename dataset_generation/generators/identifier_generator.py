"""
Identifier generator for SDTM Identifier-role variables.

Purpose:
    Generates deterministic, study-config-driven values for the six
    standard SDTM identifier variables: STUDYID, DOMAIN, USUBJID,
    SUBJID, SITEID, and INVID.

Workflow:
    1. Inspect variable.name to select the correct construction rule.
    2. Read study_id, subject_id config, sites, and investigators from
       study_config.
    3. Return a formatted string value.

Assumptions:
    - subject_num is 1-based.
    - Sites and investigators are cycled deterministically using modulo.
    - USUBJID format: <study_id>-<zero-padded subject_num>.
    - SUBJID format:  <zero-padded subject_num> (no study prefix).

Expected Input:  SDTMVariable with name in IDENTIFIER_VARIABLES set.
Expected Output: str
"""

import logging
from typing import Any

from dataset_generation.models.variable import SDTMVariable
from dataset_generation.utils.exceptions import ConfigurationError
from .base_generator import BaseGenerator

_log = logging.getLogger(__name__)

# Variables this generator handles
IDENTIFIER_VARIABLES: frozenset[str] = frozenset(
    {"STUDYID", "DOMAIN", "USUBJID", "SUBJID", "SITEID", "INVID", "RSUBJID"}
)


class IdentifierGenerator(BaseGenerator):
    """Generates values for SDTM Identifier-role variables."""

    def generate(
        self,
        variable: SDTMVariable,
        study_config: dict,
        domain: str,
        subject_num: int,
    ) -> Any:
        """Return a deterministic identifier value driven by study_config.

        Args:
            variable:     SDTMVariable with name in IDENTIFIER_VARIABLES.
            study_config: Parsed study.yaml dict.
            domain:       SDTM domain name (e.g. 'DM').
            subject_num:  1-based subject index.

        Returns:
            str: Formatted identifier value.

        Raises:
            ConfigurationError: If required study_config keys are missing.
        """
        name = variable.name
        value = self._build(name, study_config, domain, subject_num)
        _log.debug("IdentifierGenerator: %s = %r", variable.qualified_name, value)
        return value

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _build(
        self, name: str, cfg: dict, domain: str, subject_num: int
    ) -> str:
        study_id = self._study_id(cfg)
        width = self._subject_width(cfg)

        if name == "STUDYID":
            return study_id

        if name == "DOMAIN":
            return domain.upper()

        if name == "RSUBJID":
            related_num = self._related_identifier_subject_number(
                cfg, domain, subject_num
            )
            return f"{study_id}-{related_num:0{width}d}"

        subject_num = self._identifier_subject_number(cfg, domain, subject_num)

        if name == "USUBJID":
            return f"{study_id}-{subject_num:0{width}d}"

        if name == "SUBJID":
            return f"{subject_num:0{width}d}"

        if name == "SITEID":
            return self._cycle_site(cfg, subject_num)

        if name == "INVID":
            return self._cycle_investigator(cfg, subject_num)

        # Fallback — should not be reached if factory guards correctly
        raise ConfigurationError(
            f"IdentifierGenerator does not handle variable '{name}'."
        )

    @staticmethod
    def _identifier_subject_number(cfg: dict, domain: str, record_num: int) -> int:
        """Resolve an optional row-to-subject mapping for subject identifiers."""
        schedules = cfg.get("generation", {}).get("identifier_subject_schedule", {})
        if schedules is None:
            schedules = {}
        if not isinstance(schedules, dict):
            raise ConfigurationError(
                "generation.identifier_subject_schedule must be a mapping."
            )
        schedule = schedules.get(domain)
        if schedule is None:
            return record_num
        if (
            not isinstance(schedule, list)
            or record_num > len(schedule)
            or any(not isinstance(value, int) or value < 1 for value in schedule)
        ):
            raise ConfigurationError(
                f"generation.identifier_subject_schedule.{domain} must contain "
                "positive integer subject numbers for every generated row."
            )
        return schedule[record_num - 1]

    @staticmethod
    def _related_identifier_subject_number(
        cfg: dict, domain: str, record_num: int
    ) -> int:
        """Resolve an opt-in row-to-related-subject identifier mapping."""
        schedules = cfg.get("generation", {}).get(
            "related_identifier_subject_schedule", {}
        )
        if not isinstance(schedules, dict):
            raise ConfigurationError(
                "generation.related_identifier_subject_schedule must be a mapping."
            )
        schedule = schedules.get(domain)
        if (
            not isinstance(schedule, list)
            or record_num > len(schedule)
            or any(not isinstance(value, int) or value < 1 for value in schedule)
        ):
            raise ConfigurationError(
                f"generation.related_identifier_subject_schedule.{domain} must "
                "contain positive integer subject numbers for every generated row."
            )
        return schedule[record_num - 1]

    @staticmethod
    def _study_id(cfg: dict) -> str:
        try:
            return cfg["study"]["study_id"]
        except KeyError as exc:
            raise ConfigurationError(
                "study_config missing required key: study.study_id"
            ) from exc

    @staticmethod
    def _subject_width(cfg: dict) -> int:
        try:
            return int(cfg["subjects"]["subject_id"]["width"])
        except (KeyError, TypeError, ValueError) as exc:
            raise ConfigurationError(
                "study_config missing or invalid: subjects.subject_id.width"
            ) from exc

    @staticmethod
    def _cycle_site(cfg: dict, subject_num: int) -> str:
        try:
            sites = cfg["sites"]["entries"]
            entry = sites[(subject_num - 1) % len(sites)]
            return str(entry["site_id"])
        except (KeyError, IndexError, TypeError) as exc:
            raise ConfigurationError(
                "study_config missing or invalid: sites.entries"
            ) from exc

    @staticmethod
    def _cycle_investigator(cfg: dict, subject_num: int) -> str:
        try:
            investigators = cfg["investigators"]
            entry = investigators[(subject_num - 1) % len(investigators)]
            return str(entry["inv_id"])
        except (KeyError, IndexError, TypeError) as exc:
            raise ConfigurationError(
                "study_config missing or invalid: investigators"
            ) from exc
