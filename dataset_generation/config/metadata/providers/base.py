"""
Abstract metadata provider interface for the SDTM Test Dataset Generation Framework.

Purpose:
    Defines the contract that every metadata source must implement.
    Business logic modules (RuleAnalyzer, ValueFactory, DatasetGenerator)
    depend only on this interface — never on a concrete source such as YAML.

Design:
    Open/Closed Principle — new metadata sources are added by subclassing.
    No existing consumer module needs to change when a new provider is added.

Current Implementation:
    YamlMetadataProvider (config/metadata/providers/yaml_provider.py)

Future Providers (add when required):
    ExcelMetadataProvider, ApiMetadataProvider, DatabaseMetadataProvider, etc.
"""

from abc import ABC, abstractmethod

from dataset_generation.models.variable import SDTMVariable


class MetadataProvider(ABC):
    """Abstract base class defining the metadata provider contract.

    All concrete providers must implement every method below.
    Callers receive typed models and primitives — never raw dicts.
    """

    # ------------------------------------------------------------------
    # Domain-level queries
    # ------------------------------------------------------------------

    @abstractmethod
    def get_domains(self) -> list[str]:
        """Return all available SDTM domain names.

        Returns:
            Sorted list of domain name strings (e.g. ['AE', 'CM', 'DM']).

        Raises:
            VariableMappingError: If the domain list cannot be retrieved.
        """

    @abstractmethod
    def has_domain(self, domain: str) -> bool:
        """Return True if the domain exists in the metadata, False otherwise.

        Never raises — safe to use as a guard without try/except.

        Args:
            domain: SDTM domain name (case-insensitive).

        Returns:
            True if the domain is present, False otherwise.
        """

    # ------------------------------------------------------------------
    # Variable-level queries
    # ------------------------------------------------------------------

    @abstractmethod
    def get_domain_variables(self, domain: str) -> list[str]:
        """Return all variable names defined for a given domain.

        Args:
            domain: SDTM domain name (case-insensitive).

        Returns:
            Ordered list of variable name strings in SDTMIG definition order.

        Raises:
            VariableMappingError: If the domain is not found in the metadata.
        """

    @abstractmethod
    def get_variable_metadata(self, domain: str, variable: str) -> SDTMVariable:
        """Return the SDTMIG metadata for a specific domain variable.

        Args:
            domain:   SDTM domain name (case-insensitive).
            variable: Variable name (case-insensitive).

        Returns:
            SDTMVariable instance populated with SDTMIG metadata.

        Raises:
            VariableMappingError: If the domain or variable is not found.
        """

    @abstractmethod
    def get_all_variable_metadata(self, domain: str) -> list[SDTMVariable]:
        """Return metadata for every variable in a domain, in SDTMIG order.

        Args:
            domain: SDTM domain name (case-insensitive).

        Returns:
            Ordered list of SDTMVariable instances.

        Raises:
            VariableMappingError: If the domain is not found.
        """

    @abstractmethod
    def get_variables_by_filter(self, domain: str, **filters: object) -> list[SDTMVariable]:
        """Return variables whose attributes match all supplied filter criteria.

        Filters are combined with AND logic. Each keyword argument must
        correspond to a valid SDTMVariable attribute name.

        Args:
            domain:   SDTM domain name (case-insensitive).
            **filters: Attribute-value pairs to match against SDTMVariable
                       fields (e.g. core='Req', role='Timing').

        Returns:
            Ordered list of matching SDTMVariable instances.

        Raises:
            VariableMappingError: If the domain is not found or a filter
                                  key is not a valid SDTMVariable attribute.
        """

    @abstractmethod
    def get_required_variables(self, domain: str) -> list[SDTMVariable]:
        """Return all variables whose core attribute is 'Req'.

        Convenience wrapper around get_variables_by_filter(domain, core='Req').

        Args:
            domain: SDTM domain name (case-insensitive).

        Returns:
            Ordered list of required SDTMVariable instances.

        Raises:
            VariableMappingError: If the domain is not found.
        """

    @abstractmethod
    def has_variable(self, domain: str, variable: str) -> bool:
        """Return True if the variable exists in the domain, False otherwise.

        Never raises — safe to use as a guard without try/except.

        Args:
            domain:   SDTM domain name (case-insensitive).
            variable: Variable name (case-insensitive).

        Returns:
            True if the variable is present, False otherwise.
        """
