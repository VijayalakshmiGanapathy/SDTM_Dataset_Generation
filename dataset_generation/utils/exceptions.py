"""
Custom exception hierarchy for the SDTM Test Dataset Generation Framework.

Purpose:
    Defines all framework-specific exceptions in one place so that every
    pipeline layer raises and catches typed, meaningful errors rather than
    generic built-ins.

Hierarchy:
    FrameworkError                  (base — catch-all for the entire framework)
    ├── ConfigurationError          (config loading and validation)
    ├── RuleAnalysisError           (FDA rule parsing and analysis)
    ├── VariableMappingError        (SDTMIG domain/variable mapping)
    ├── DatasetGenerationError      (CSV dataset construction)
    ├── ConversionError             (CSV-to-RDF/Turtle conversion)
    ├── ValidationError             (SHACL validation execution)
    ├── ReportGenerationError       (report writing and verification)
    └── FileOperationError          (file and directory I/O)

Usage:
    from utils.exceptions import DatasetGenerationError
    raise DatasetGenerationError("Missing required column USUBJID in DM domain")

Design notes:
    - All exceptions accept a plain string message; no extra logic required.
    - FrameworkError is the single catch-all for main.py and the pipeline.
    - Adding support for a new FDA rule never requires changes to this module.
"""


class FrameworkError(Exception):
    """Base exception for the SDTM Test Dataset Generation Framework.

    All framework-specific exceptions inherit from this class, allowing
    callers to catch either a specific error type or any framework error
    with a single ``except FrameworkError`` clause.
    """


class ConfigurationError(FrameworkError):
    """Raised when configuration loading or validation fails.

    Examples:
        - Rule YAML file is missing or malformed.
        - A required configuration key is absent.
        - A setting value is outside the allowed range.

    Raised by:
        config/settings.py, config/ rule YAML loader.
    """


class RuleAnalysisError(FrameworkError):
    """Raised when FDA Validator rule analysis fails.

    Examples:
        - Rule ID not found in the rule registry.
        - Rule metadata is incomplete or structurally invalid.
        - SHACL shapes file referenced by the rule does not exist.

    Raised by:
        analyzers/rule_analyzer.py
    """


class VariableMappingError(FrameworkError):
    """Raised when SDTMIG domain or variable mapping fails.

    Examples:
        - A variable referenced in the rule is not present in SDTMIG metadata.
        - A domain has no applicable variables for the selected rule.
        - Variable metadata YAML is missing or malformed.

    Raised by:
        analyzers/variable_mapper.py
    """


class DatasetGenerationError(FrameworkError):
    """Raised when CSV dataset generation fails.

    Examples:
        - A required SDTM column cannot be constructed for a scenario.
        - A test scenario definition is missing or invalid.
        - Generated row data fails structural validation before writing.

    Raised by:
        dataset_generation/csv_generator.py
    """


class ConversionError(FrameworkError):
    """Raised when CSV-to-RDF/Turtle conversion fails.

    Examples:
        - The Turtle API call returns an error response.
        - The API is unreachable or times out.
        - The returned Turtle content is malformed or empty.

    Raised by:
        integrations/turtle_api_client.py
    """


class ValidationError(FrameworkError):
    """Raised when SHACL validation execution fails.

    Examples:
        - The SHACL shapes file cannot be loaded.
        - The pyshacl engine raises an unexpected error.
        - The validation report cannot be parsed.

    Note:
        This exception signals a failure *in the validation process itself*,
        not a SHACL rule violation found in the data.

    Raised by:
        validators/shacl_validator.py
    """


class ReportGenerationError(FrameworkError):
    """Raised when report generation or result verification fails.

    Examples:
        - Expected vs actual comparison encounters missing data.
        - Coverage calculation fails due to incomplete variable mapping.
        - Report file cannot be written to the output directory.

    Raised by:
        reports/result_verifier.py, reports/coverage_report.py,
        reports/execution_summary.py, reports/report_writer.py
    """


class FileOperationError(FrameworkError):
    """Raised when a file or directory operation fails.

    Examples:
        - Output directory cannot be created.
        - A CSV or Turtle file cannot be read or written.
        - A required input file does not exist at the expected path.

    Raised by:
        utils/file_utils.py
    """
