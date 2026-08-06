"""Cached repository for local SDTM terminology definitions."""

from dataclasses import dataclass
from pathlib import Path
from typing import Any, ClassVar

import yaml

from dataset_generation.config import settings
from dataset_generation.utils.exceptions import ConfigurationError


@dataclass(frozen=True)
class TerminologyDefinition:
    """A metadata-driven description of one terminology source."""

    name: str
    source: str
    values: tuple[str, ...] = ()
    codelist_code: str | None = None
    config_path: str | None = None
    records_file: str | None = None
    record_fields: dict[str, str] | None = None

    @property
    def has_values(self) -> bool:
        """Return whether this definition includes locally available values."""
        return bool(self.values)


class TerminologyRepository:
    """Load structured terminology definitions once per terminology directory."""

    _cache: ClassVar[dict[Path, dict[str, TerminologyDefinition]]] = {}

    def __init__(self, base_dir: Path | None = None) -> None:
        self._base_dir = base_dir or settings.CONFIG_DIR / "terminology"

    def load(self, codelist_name: str) -> list[str] | None:
        """Return local values for a codelist, if the repository has them."""
        definition = self.get_definition(codelist_name)
        return list(definition.values) if definition and definition.has_values else None

    def get_definition(self, codelist_name: str) -> TerminologyDefinition | None:
        """Return the definition for a codelist without resolving external values."""
        definitions = self._definitions()
        return definitions.get(codelist_name.casefold())

    def load_records(self, codelist_name: str) -> list[dict[str, Any]] | None:
        """Load complete configured terminology records for a codelist.

        Record files are optional and use a generic ``records`` YAML list of
        mappings.  Their fields belong to the configured terminology source,
        not to this repository implementation.
        """
        definition = self.get_definition(codelist_name)
        if definition is None or not definition.records_file:
            return None

        path = self._base_dir / definition.records_file
        loaded = self._read_yaml(path)
        records = loaded.get("records") if isinstance(loaded, dict) else None
        if not isinstance(records, list) or not records or any(
            not isinstance(record, dict) or not record for record in records
        ):
            raise ConfigurationError(
                f"Terminology records file '{path}' must contain a non-empty 'records' list of mappings."
            )
        return [dict(record) for record in records]

    def record_terminology_names(self) -> tuple[str, ...]:
        """Return terminology names configured with hierarchical record files."""
        return tuple(
            definition.name
            for definition in self._definitions().values()
            if definition.records_file
        )

    @classmethod
    def clear_cache(cls) -> None:
        """Clear cached terminology definitions. Intended for test isolation."""
        cls._cache.clear()

    def _definitions(self) -> dict[str, TerminologyDefinition]:
        cache_key = self._base_dir.resolve()
        if cache_key not in self._cache:
            self._cache[cache_key] = self._load_definitions()
        return self._cache[cache_key]

    def _load_definitions(self) -> dict[str, TerminologyDefinition]:
        """Read every repository YAML file and normalize its definitions."""
        definitions: dict[str, TerminologyDefinition] = {}
        for path in sorted(self._base_dir.glob("*.yaml")):
            loaded = self._read_yaml(path)
            if isinstance(loaded, dict):
                definitions.update(self._parse_file(loaded, path))
        return definitions

    @staticmethod
    def _parse_file(
        loaded: dict[str, Any], path: Path
    ) -> dict[str, TerminologyDefinition]:
        """Normalize legacy value lists and structured ``codelists`` mappings."""
        entries = loaded.get("codelists", loaded)
        if not isinstance(entries, dict):
            raise ConfigurationError(
                f"Terminology source '{path}' must contain a mapping of codelists."
            )

        definitions: dict[str, TerminologyDefinition] = {}
        for name, entry in entries.items():
            if not isinstance(name, str):
                raise ConfigurationError(
                    f"Terminology source '{path}' has a non-string codelist name."
                )
            if isinstance(entry, list):
                definition = TerminologyDefinition(
                    name=name,
                    source="local",
                    values=tuple(str(value) for value in entry),
                )
            elif isinstance(entry, dict):
                source = entry.get("source")
                values = entry.get("values", [])
                if not isinstance(source, str) or not source.strip():
                    raise ConfigurationError(
                        f"Terminology source '{path}' codelist '{name}' requires a source."
                    )
                if not isinstance(values, list):
                    raise ConfigurationError(
                        f"Terminology source '{path}' codelist '{name}' values must be a list."
                    )
                definition = TerminologyDefinition(
                    name=name,
                    source=source,
                    values=tuple(str(value) for value in values),
                    codelist_code=entry.get("codelist_code"),
                    config_path=entry.get("config_path"),
                    records_file=entry.get("records_file"),
                    record_fields=TerminologyRepository._parse_record_fields(
                        entry.get("record_fields"), path, name
                    ),
                )
            else:
                raise ConfigurationError(
                    f"Terminology source '{path}' codelist '{name}' must be a list or mapping."
                )
            definitions[name.casefold()] = definition
        return definitions

    @staticmethod
    def _parse_record_fields(
        value: Any, path: Path, codelist_name: str
    ) -> dict[str, str] | None:
        """Validate an optional metadata-variable to record-field mapping."""
        if value is None:
            return None
        if not isinstance(value, dict) or not value:
            raise ConfigurationError(
                f"Terminology source '{path}' codelist '{codelist_name}' "
                "record_fields must be a non-empty mapping."
            )
        if any(
            not isinstance(variable, str)
            or not variable.strip()
            or not isinstance(field, str)
            or not field.strip()
            for variable, field in value.items()
        ):
            raise ConfigurationError(
                f"Terminology source '{path}' codelist '{codelist_name}' "
                "record_fields keys and values must be non-empty strings."
            )
        return dict(value)

    @staticmethod
    def _read_yaml(path: Path) -> Any:
        try:
            return yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        except Exception as exc:
            raise ConfigurationError(
                f"Failed to load terminology source '{path}': {exc}"
            ) from exc
