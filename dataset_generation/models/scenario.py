"""
TestScenario model for the SDTM Test Dataset Generation Framework.

Purpose:
    Represents one test case for a specific SDTM variable under a given
    FDA Validator rule. Each scenario drives the generation of one row
    (or one dataset) that either satisfies or violates the rule.

Expected Input:  Populated by analyzers/variable_mapper.py.
Expected Output: Consumed by csv_generator and result_verifier.
"""

from dataclasses import dataclass

from dataset_generation.config.constants import DATASET_TYPE_INVALID, DATASET_TYPE_VALID


@dataclass(frozen=True)
class TestScenario:
    """Immutable representation of one test scenario for a variable.

    Attributes:
        scenario_id:      Unique identifier for this scenario
                          (e.g. 'SD0002_DM_STUDYID_INVALID').
        rule_id:          FDA Validator rule this scenario tests (e.g. 'SD0002').
        domain:           SDTM domain name (e.g. 'DM').
        variable:         SDTM variable name under test (e.g. 'STUDYID').
        dataset_type:     'VALID' or 'INVALID' — determines which output
                          folder the generated dataset goes into.
        description:      Human-readable description of what this scenario tests.
        test_value:       The value to inject for the variable under test.
                          None means the field is left empty (NULL scenario).
        expected_result:  Expected validation outcome — 'PASS' or 'FAIL'.
    """

    scenario_id: str
    rule_id: str
    domain: str
    variable: str
    dataset_type: str
    description: str
    expected_result: str
    test_value: str | None = None

    def __post_init__(self) -> None:
        """Validate dataset_type and expected_result against allowed values."""
        if self.dataset_type not in (DATASET_TYPE_VALID, DATASET_TYPE_INVALID):
            raise ValueError(
                f"TestScenario.dataset_type must be '{DATASET_TYPE_VALID}' or "
                f"'{DATASET_TYPE_INVALID}', got '{self.dataset_type}'."
            )

    @property
    def is_valid(self) -> bool:
        """Return True if this is a VALID (passing) scenario."""
        return self.dataset_type == DATASET_TYPE_VALID
