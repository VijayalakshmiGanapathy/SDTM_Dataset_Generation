"""
ValueFactory — metadata-driven value generation dispatcher.

Purpose:
    Selects and invokes the correct generator for any SDTMVariable based
    on a priority-ordered strategy registry.  Callers (RecordBuilder,
    DatasetGenerator) call generate_value() with a variable and study
    config; the factory handles all routing internally.

Workflow:
    1. Walk the ordered strategy registry.
    2. The first strategy whose predicate matches the variable wins.
    3. Delegate to the matched generator's generate() method.
    4. Log the selected generator and the produced value.

Strategy selection order (highest to lowest priority):
    1. variable.name in IDENTIFIER_VARIABLES          → IdentifierGenerator
    2. variable.codelist is an ISO 8601 interval and
       variable.length > 10                           → DateTimeGenerator
    3. variable.codelist is an ISO 8601 interval and
       variable.length == 10                          → DateGenerator
    4. variable.codelist is non-null                  → CodelistGenerator
    5. variable.data_type == 'Num'                    → NumberGenerator
    6. variable.data_type == 'Char'                   → CharGenerator

Design:
    All routing decisions are driven by metadata fields (codelist, length,
    data_type).  No SDTM variable names are referenced outside of
    IdentifierGenerator, which handles the six structural identifier
    variables that are universal across all SDTM domains.

Assumptions:
    - study_config is a fully parsed study.yaml dict (not a file path).
    - subject_num is a 1-based integer.
    - All generators are stateless and thread-safe.
    - ISO 8601 datetime variables carry codelist 'ISO 8601 datetime or interval'
      and length 19; date-only variables carry the same codelist and length 10.

Expected Input:
    variable     -- SDTMVariable instance from metadata layer.
    study_config -- dict parsed from config/study/study.yaml.
    domain       -- SDTM domain name in uppercase (e.g. 'DM').
    subject_num  -- 1-based integer.

Expected Output:
    A single valid value (str | int | float).
"""

import logging
from typing import Any, Callable

from dataset_generation.models.variable import SDTMVariable
from dataset_generation.utils.exceptions import ConfigurationError, DatasetGenerationError
from dataset_generation.generators import (
    BaseGenerator,
    CharGenerator,
    CodelistGenerator,
    DateGenerator,
    DateTimeGenerator,
    DurationGenerator,
    IdentifierGenerator,
    NumberGenerator,
)
from dataset_generation.generators.identifier_generator import IDENTIFIER_VARIABLES

_log = logging.getLogger(__name__)

# Codelist value that marks ISO 8601 date/datetime variables in SDTMIG v3.4.
_ISO8601_CODELIST = "ISO 8601 datetime or interval"
_ISO8601_DURATION_CODELIST = "ISO 8601 duration"

# Length threshold: datetime variables are 19 chars; date-only are 10 chars.
_DATETIME_LENGTH = 19
_DATE_LENGTH = 10

_Predicate = Callable[[SDTMVariable], bool]


def _is_identifier(v: SDTMVariable) -> bool:
    return v.name in IDENTIFIER_VARIABLES


def _is_datetime(v: SDTMVariable) -> bool:
    """ISO 8601 datetime: codelist signals the type; length > 10 confirms datetime."""
    return v.codelist == _ISO8601_CODELIST and v.length is not None and v.length > _DATE_LENGTH


def _is_date(v: SDTMVariable) -> bool:
    """ISO 8601 date-only: same codelist but length is exactly 10."""
    return v.codelist == _ISO8601_CODELIST and v.length is not None and v.length == _DATE_LENGTH


def _is_duration(v: SDTMVariable) -> bool:
    """Identify ISO 8601 duration variables directly from their codelist metadata."""
    return v.codelist == _ISO8601_DURATION_CODELIST


def _has_codelist(v: SDTMVariable) -> bool:
    return bool(v.codelist)


def _is_numeric(v: SDTMVariable) -> bool:
    return v.data_type == "Num"


def _is_char(v: SDTMVariable) -> bool:
    return v.data_type == "Char"


class ValueFactory:
    """Metadata-driven factory that generates one valid value per SDTM variable.

    The factory owns a single shared instance of each generator and routes
    each call through an ordered predicate registry — no if/else chains in
    client code.  All routing is driven by SDTMVariable metadata fields;
    no SDTM variable names are referenced in the dispatch logic.
    """

    def __init__(self) -> None:
        identifier = IdentifierGenerator()
        codelist = CodelistGenerator()
        number = NumberGenerator()
        datetime_gen = DateTimeGenerator()
        date_gen = DateGenerator()
        duration_gen = DurationGenerator()
        char = CharGenerator()

        # Ordered registry: (predicate, generator, label).
        # ISO 8601 predicates must precede _has_codelist so that datetime/date
        # variables are not consumed by CodelistGenerator.
        self._registry: list[tuple[_Predicate, BaseGenerator, str]] = [
            (_is_identifier, identifier, "IdentifierGenerator"),
            (_is_datetime, datetime_gen, "DateTimeGenerator"),
            (_is_date, date_gen, "DateGenerator"),
            (_is_duration, duration_gen, "DurationGenerator"),
            (_has_codelist, codelist, "CodelistGenerator"),
            (_is_numeric, number, "NumberGenerator"),
            (_is_char, char, "CharGenerator"),
        ]

    def generate_value(
        self,
        variable: SDTMVariable,
        study_config: dict,
        domain: str,
        subject_num: int,
    ) -> Any:
        """Generate one valid value for the given SDTM variable.

        Args:
            variable:     SDTMVariable metadata for the target variable.
            study_config: Parsed study.yaml dict.
            domain:       SDTM domain name in uppercase (e.g. 'DM').
            subject_num:  1-based subject index.

        Returns:
            A single valid value appropriate for the variable's data type
            and role.

        Raises:
            DatasetGenerationError: If no generator matches the variable.
            ConfigurationError:     Propagated from the selected generator.
        """
        for predicate, generator, label in self._registry:
            if predicate(variable):
                _log.debug("ValueFactory: %s → %s", variable.qualified_name, label)
                value = generator.generate(variable, study_config, domain, subject_num)
                _log.info(
                    "ValueFactory: generated %s = %r via %s",
                    variable.qualified_name,
                    value,
                    label,
                )
                return value

        raise DatasetGenerationError(
            f"No generator matched variable {variable.qualified_name} "
            f"(data_type={variable.data_type!r}, role={variable.role!r}, "
            f"codelist={variable.codelist!r})."
        )
