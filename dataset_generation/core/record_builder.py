"""
RecordBuilder — metadata-driven single-record constructor.

Purpose:
    Builds one complete, valid SDTM record for any domain by iterating
    every variable defined in a DomainModel and delegating value generation
    to ValueFactory.  No domain-specific logic exists here; the record
    structure is entirely driven by the metadata loaded into DomainModel.

Workflow:
    1. Validate that DomainModel contains at least one variable.
    2. For each SDTMVariable in DomainModel.variables:
       a. Call ValueFactory.generate_value(variable, study_config, domain, subject_num).
       b. Store the result under the variable name key.
    3. Return the completed record dict.

Assumptions:
    - DomainModel.variables is the authoritative, ordered list of columns.
    - study_config is a fully parsed study.yaml dict.
    - subject_num is a 1-based integer.
    - ValueFactory is stateless and safe to share across calls.

Expected Input:
    domain_model  -- DomainModel instance with ≥1 variable.
    study_config  -- dict parsed from config/study/study.yaml.
    subject_num   -- 1-based integer identifying the current subject.

Expected Output:
    dict[str, Any] — one record whose keys are variable names and whose
    values are valid SDTM values produced by ValueFactory.
"""

import logging
from typing import Any

from dataset_generation.models.domain_model import DomainModel
from dataset_generation.utils.exceptions import DatasetGenerationError
from .value_factory import ValueFactory

_log = logging.getLogger(__name__)


class RecordBuilder:
    """Builds one complete SDTM record for any domain.

    The builder is metadata-driven: the set of columns and their generation
    strategy are determined entirely by the DomainModel and ValueFactory —
    no domain names or variable names are hardcoded here.

    Attributes:
        _factory: Shared ValueFactory instance used for all value generation.
    """

    def __init__(self, factory: ValueFactory | None = None) -> None:
        """Initialise RecordBuilder with an optional ValueFactory.

        Args:
            factory: ValueFactory instance to use.  A new instance is created
                     when None is supplied (default).
        """
        self._factory: ValueFactory = factory or ValueFactory()

    def build(
        self,
        domain_model: DomainModel,
        study_config: dict,
        subject_num: int,
    ) -> dict[str, Any]:
        """Build one complete SDTM record for the given domain.

        Args:
            domain_model: DomainModel containing the ordered variable list.
            study_config: Parsed study.yaml dict.
            subject_num:  1-based subject index.

        Returns:
            dict[str, Any] mapping each variable name to its generated value.
            The key order matches DomainModel.variables order.

        Raises:
            DatasetGenerationError: If DomainModel has no variables, or if
                                    ValueFactory fails to generate any value.
        """
        if not domain_model.variables:
            raise DatasetGenerationError(
                f"DomainModel for domain '{domain_model.domain}' contains no variables."
            )

        _log.debug(
            "RecordBuilder: building record for domain=%s subject=%d variables=%d",
            domain_model.domain,
            subject_num,
            domain_model.variable_count,
        )

        record: dict[str, Any] = {}

        for variable in domain_model.variables:
            try:
                value = self._factory.generate_value(
                    variable, study_config, domain_model.domain, subject_num
                )
            except DatasetGenerationError:
                raise
            except Exception as exc:
                raise DatasetGenerationError(
                    f"Failed to generate value for {variable.qualified_name}: {exc}"
                ) from exc

            record[variable.name] = value

        _log.info(
            "RecordBuilder: completed record for domain=%s subject=%d columns=%d",
            domain_model.domain,
            subject_num,
            len(record),
        )

        return record
