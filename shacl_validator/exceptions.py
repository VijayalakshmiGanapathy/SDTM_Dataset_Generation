"""Exception hierarchy for the standalone SHACL validation framework."""


class ShaclValidatorError(Exception):
    """Base exception for all framework failures."""


class ConfigurationError(ShaclValidatorError):
    """Raised when framework configuration is invalid."""


class DataGraphLoadError(ShaclValidatorError):
    """Raised when an RDF data graph cannot be loaded."""


class ShapesGraphLoadError(ShaclValidatorError):
    """Raised when a SHACL shapes graph cannot be loaded."""


class ValidationError(ShaclValidatorError):
    """Raised when the SHACL validation engine fails."""


class ReportWriteError(ShaclValidatorError):
    """Raised when a validation report cannot be written."""
