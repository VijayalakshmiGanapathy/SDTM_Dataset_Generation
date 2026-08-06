"""Generic provider contracts for SDTM terminology resolution.

Providers resolve configured terminology values without coupling generators to a
particular terminology source.  Future external or hierarchical providers can
implement :class:`BaseTerminologyProvider` and register with the registry.
"""

from abc import ABC, abstractmethod
from collections.abc import Iterable, Mapping
from typing import Any

from config.terminology.repository import TerminologyDefinition, TerminologyRepository


class BaseTerminologyProvider(ABC):
    """Contract for a terminology value source."""

    @abstractmethod
    def can_resolve(
        self,
        codelist_name: str,
        definition: TerminologyDefinition | None,
        study_config: dict,
    ) -> bool:
        """Return whether this provider can resolve the requested codelist."""

    @abstractmethod
    def resolve(
        self,
        codelist_name: str,
        definition: TerminologyDefinition | None,
        study_config: dict,
    ) -> list[str] | None:
        """Return configured values, or ``None`` when no values are available."""

    def resolve_record(
        self,
        codelist_name: str,
        definition: TerminologyDefinition | None,
        study_config: dict,
        record_index: int,
    ) -> dict[str, Any] | None:
        """Return one complete terminology record when the provider supports records."""
        return None


class NullTerminologyProvider(BaseTerminologyProvider):
    """Final provider that safely represents an unresolved terminology source."""

    def can_resolve(
        self,
        codelist_name: str,
        definition: TerminologyDefinition | None,
        study_config: dict,
    ) -> bool:
        return True

    def resolve(
        self,
        codelist_name: str,
        definition: TerminologyDefinition | None,
        study_config: dict,
    ) -> None:
        return None


class RepositoryTerminologyProvider(BaseTerminologyProvider):
    """Resolve finite controlled terminology values stored in the repository."""

    def can_resolve(
        self,
        codelist_name: str,
        definition: TerminologyDefinition | None,
        study_config: dict,
    ) -> bool:
        return definition is not None and definition.has_values

    def resolve(
        self,
        codelist_name: str,
        definition: TerminologyDefinition | None,
        study_config: dict,
    ) -> list[str] | None:
        return list(definition.values) if definition is not None else None


class StudyConfigTerminologyProvider(BaseTerminologyProvider):
    """Resolve terminology values declared in study configuration."""

    def can_resolve(
        self,
        codelist_name: str,
        definition: TerminologyDefinition | None,
        study_config: dict,
    ) -> bool:
        return bool(
            (definition and definition.source.casefold() == "study_config" and definition.config_path)
            or codelist_name in study_config.get("controlled_terminology", {})
        )

    def resolve(
        self,
        codelist_name: str,
        definition: TerminologyDefinition | None,
        study_config: dict,
    ) -> list[str] | None:
        if definition and definition.source.casefold() == "study_config":
            values = self._at_path(study_config, definition.config_path)
            if values is not None:
                return values

        values = study_config.get("controlled_terminology", {}).get(codelist_name)
        return self._as_values(values)

    @staticmethod
    def _at_path(study_config: dict, path: str | None) -> list[str] | None:
        value: Any = study_config
        for component in (path or "").split("."):
            if not component or not isinstance(value, dict) or component not in value:
                return None
            value = value[component]
        return StudyConfigTerminologyProvider._as_values(value)

    @staticmethod
    def _as_values(value: Any) -> list[str] | None:
        if not isinstance(value, (list, tuple)) or not value:
            return None
        return [str(item) for item in value]


class HierarchicalTerminologyProvider(BaseTerminologyProvider):
    """Select complete records for any configured hierarchical terminology.

    Records are registered as mappings so a future caller can populate all of
    its related variables from one consistently selected record.  This class
    deliberately knows nothing about SDTM domains, variable names, or a
    particular terminology.
    """

    def __init__(
        self,
        records_by_terminology: Mapping[str, Iterable[Mapping[str, Any]]] | None = None,
    ) -> None:
        self._records: dict[str, tuple[dict[str, Any], ...]] = {}
        for name, records in (records_by_terminology or {}).items():
            self.register_records(name, records)

    @classmethod
    def from_repository(
        cls,
        repository: TerminologyRepository,
        terminology_names: Iterable[str],
    ) -> "HierarchicalTerminologyProvider":
        """Build a provider from configured record files for any terminology names."""
        provider = cls()
        for terminology_name in terminology_names:
            records = repository.load_records(terminology_name)
            if records is not None:
                provider.register_records(terminology_name, records)
        return provider

    def register_records(
        self,
        terminology_name: str,
        records: Iterable[Mapping[str, Any]],
    ) -> None:
        """Register complete records for one terminology source."""
        if not isinstance(terminology_name, str) or not terminology_name.strip():
            raise ValueError("terminology_name must be a non-empty string.")

        normalized = tuple(dict(record) for record in records)
        if not normalized or any(not record for record in normalized):
            raise ValueError("Hierarchical terminology records must be non-empty mappings.")
        self._records[terminology_name.casefold()] = normalized

    def can_resolve(
        self,
        codelist_name: str,
        definition: TerminologyDefinition | None,
        study_config: dict,
    ) -> bool:
        return codelist_name.casefold() in self._records

    def resolve(
        self,
        codelist_name: str,
        definition: TerminologyDefinition | None,
        study_config: dict,
    ) -> None:
        """Records are exposed through resolve_record(), not as flat codelist values."""
        return None

    def resolve_record(
        self,
        codelist_name: str,
        definition: TerminologyDefinition | None,
        study_config: dict,
        record_index: int,
    ) -> dict[str, Any] | None:
        """Return a deterministic copy of one complete configured record."""
        if not isinstance(record_index, int):
            raise TypeError("record_index must be an integer.")
        records = self._records.get(codelist_name.casefold())
        if not records:
            return None
        return dict(records[record_index % len(records)])


class TerminologyProviderRegistry:
    """Ordered registry that delegates terminology resolution to providers."""

    def __init__(self, providers: Iterable[BaseTerminologyProvider] = ()) -> None:
        self._providers: list[BaseTerminologyProvider] = []
        for provider in providers:
            self.register(provider)

    @classmethod
    def with_defaults(cls) -> "TerminologyProviderRegistry":
        """Build the standard registry for repository and study configuration values."""
        return cls(
            (
                RepositoryTerminologyProvider(),
                StudyConfigTerminologyProvider(),
                HierarchicalTerminologyProvider(),
                NullTerminologyProvider(),
            )
        )

    def register(self, provider: BaseTerminologyProvider) -> None:
        """Register a provider dynamically, before the null fallback if present."""
        if not isinstance(provider, BaseTerminologyProvider):
            raise TypeError("Terminology providers must implement BaseTerminologyProvider.")

        if isinstance(provider, NullTerminologyProvider):
            self._providers.append(provider)
            return

        null_index = next(
            (index for index, item in enumerate(self._providers) if isinstance(item, NullTerminologyProvider)),
            len(self._providers),
        )
        self._providers.insert(null_index, provider)

    def resolve(
        self,
        codelist_name: str,
        definition: TerminologyDefinition | None,
        study_config: dict,
    ) -> list[str] | None:
        """Resolve the first available configured value list from registered providers."""
        for provider in self._providers:
            if provider.can_resolve(codelist_name, definition, study_config):
                values = provider.resolve(codelist_name, definition, study_config)
                if values is not None:
                    return values
        return None

    def resolve_record(
        self,
        codelist_name: str,
        definition: TerminologyDefinition | None,
        study_config: dict,
        record_index: int = 0,
    ) -> dict[str, Any] | None:
        """Return one complete terminology record from a registered provider."""
        for provider in self._providers:
            if provider.can_resolve(codelist_name, definition, study_config):
                record = provider.resolve_record(
                    codelist_name, definition, study_config, record_index
                )
                if record is not None:
                    return record
        return None
