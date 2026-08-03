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
    1. Variable name is in IDENTIFIER_VARIABLES  → IdentifierGenerator
    2. variable.codelist is non-null              → CodelistGenerator
    3. variable.data_type == 'Num'               → NumberGenerator
    4. variable.name ends with 'DTC' (datetime)  → DateTimeGenerator
    5. variable.name ends with 'DT' (date only)  → DateGenerator
    6. variable.role == 'Timing' and DTC suffix  → DateGenerator
    7. Char fallback                              → CharGenerator

Assumptions:
    - study_config is a fully parsed study.yaml dict (not a file path).
    - subject_num is a 1-based integer.
    - All generators are stateless and thread-safe.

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

from models.variable import SDTMVariable
from utils.exceptions import ConfigurationError, DatasetGenerationError
from .generators import (
    BaseGenerator,
    CharGenerator,
    CodelistGenerator,
    DateGenerator,
    DateTimeGenerator,
    IdentifierGenerator,
    NumberGenerator,
)
from .generators.identifier_generator import IDENTIFIER_VARIABLES

_log = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Type alias for a predicate function
# ---------------------------------------------------------------------------
_Predicate = Callable[[SDTMVariable], bool]


def _is_identifier(v: SDTMVariable) -> bool:
    return v.name in IDENTIFIER_VARIABLES


def _has_codelist(v: SDTMVariable) -> bool:
    return bool(v.codelist)


def _is_numeric(v: SDTMVariable) -> bool:
    return v.data_type == "Num"


def _is_datetime(v: SDTMVariable) -> bool:
    # SDTMIG datetime variables end with 'DTC' (19-char ISO 8601 datetime)
    return v.name.endswith("DTC") and (v.length is None or v.length > 10)


def _is_date(v: SDTMVariable) -> bool:
    # Date-only variables: end with 'DT' but not 'DTC', or length == 10
    return v.name.endswith("DT") or (v.name.endswith("DTC") and v.length == 10)


def _is_char(v: SDTMVariable) -> bool:
    return v.data_type == "Char"


class ValueFactory:
    """Metadata-driven factory that generates one valid value per SDTM variable.

    The factory owns a single shared instance of each generator and routes
    each call through an ordered predicate registry — no if/else chains in
    client code.
    """

    def __init__(self) -> None:
        # Instantiate generators once; they are stateless
        identifier = IdentifierGenerator()
        codelist = CodelistGenerator()
        number = NumberGenerator()
        datetime_gen = DateTimeGenerator()
        date_gen = DateGenerator()
        char = CharGenerator()

        # Ordered registry: (predicate, generator, label)
        # First match wins — order matters.
        self._registry: list[tuple[_Predicate, BaseGenerator, str]] = [
            (_is_identifier, identifier, "IdentifierGenerator"),
            (_has_codelist, codelist, "CodelistGenerator"),
            (_is_numeric, number, "NumberGenerator"),
            (_is_datetime, datetime_gen, "DateTimeGenerator"),
            (_is_date, date_gen, "DateGenerator"),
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
                _log.debug(
                    "ValueFactory: %s → %s", variable.qualified_name, label
                )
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
