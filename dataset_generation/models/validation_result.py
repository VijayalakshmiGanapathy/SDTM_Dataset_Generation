"""
ValidationResult model for the SDTM Test Dataset Generation Framework.

Purpose:
    Captures the complete outcome of one SHACL validation run against a
    single Turtle file. Consumed by result_verifier, coverage_report, and
    execution_summary to produce the final reports.

Expected Input:  Populated by validators/shacl_validator.py.
Expected Output: Consumed by reports/result_verifier.py,
                 reports/coverage_report.py, reports/execution_summary.py.
"""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class ValidationResult:
    """Immutable representation of one SHACL validation outcome.

    Attributes:
        rule_id:          FDA Validator rule that was validated (e.g. 'SD0002').
        dataset_type:     Dataset type that was validated — 'VALID' or 'INVALID'.
        ttl_file:         Name of the Turtle file that was validated
                          (e.g. 'SD0002_VALID.ttl').
        conforms:         True if the data graph conforms to the SHACL shapes
                          (no violations found).
        status:           Resolved validation status — 'PASS' or 'FAIL'.
                          Derived from conforms + dataset_type by the validator.
        messages:         List of SHACL violation messages. Empty when conforms
                          is True.
        execution_time_s: Elapsed validation time in seconds. None if not
                          measured.
        report_path:      Path string to the written SHACL report file.
                          Empty string if the report was not written.
    """

    rule_id: str
    dataset_type: str
    ttl_file: str
    conforms: bool
    status: str
    messages: list[str] = field(default_factory=list)
    execution_time_s: float | None = None
    report_path: str = ""

    @property
    def passed(self) -> bool:
        """Return True if the validation status is PASS."""
        return self.status == "PASS"

    @property
    def violation_count(self) -> int:
        """Return the number of SHACL violation messages."""
        return len(self.messages)
