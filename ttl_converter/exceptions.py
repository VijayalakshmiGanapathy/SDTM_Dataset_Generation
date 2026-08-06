"""Exception hierarchy for the TTL conversion framework."""


class TTLConverterError(Exception):
    """Base exception for all converter failures."""


class ConfigurationError(TTLConverterError):
    """Raised when converter configuration is invalid."""


class CSVLoaderError(TTLConverterError):
    """Raised when CSV discovery or parsing fails."""


class MetadataError(TTLConverterError):
    """Raised when converter metadata cannot be loaded or interpreted."""


class GraphError(TTLConverterError):
    """Raised when an RDF graph operation fails."""


class SerializationError(TTLConverterError):
    """Raised when a completed graph cannot be serialized."""
