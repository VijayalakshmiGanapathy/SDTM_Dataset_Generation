"""Load converter metadata and study configuration."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from ttl_converter.core.logger import get_logger
from ttl_converter.exceptions import MetadataError
from ttl_converter.settings import ConverterSettings


@dataclass(frozen=True)
class VariableMetadata:
    """RDF-relevant metadata for one SDTM variable."""

    name: str
    label: str
    role: str
    core: str
    data_type: str
    origin: str
    codelist: str | None
    length: int | None


class MetadataLoader:
    """Expose path-configured metadata through a cached typed API."""

    def __init__(
        self,
        variables_dir: Path | None = None,
        study_path: Path | None = None,
        terminology_path: Path | None = None,
        settings: ConverterSettings | None = None,
        logger: logging.Logger | None = None,
    ) -> None:
        self._settings = settings or ConverterSettings.default()
        self._variables_dir = variables_dir or self._settings.variables_dir
        self._logger = logger or get_logger("metadata_loader")
        self._study = self._load_yaml(study_path or self._settings.study_path)
        self._terminology = self._load_yaml(
            terminology_path or self._settings.terminology_path
        )
        self._domain_cache: dict[str, dict[str, VariableMetadata]] = {}

    @property
    def study(self) -> dict[str, Any]:
        """Return study configuration."""
        return self._study

    @property
    def terminology(self) -> dict[str, Any]:
        """Return controlled terminology configuration."""
        return self._terminology

    @property
    def study_id(self) -> str:
        """Return the required configured study identifier."""
        study_id = self._study.get("study", {}).get("study_id")
        if not study_id:
            raise MetadataError("study.study_id is missing from study YAML.")
        return str(study_id)

    def variables_for(self, domain: str) -> dict[str, VariableMetadata]:
        """Return typed variable metadata keyed by normalized name."""
        key = domain.upper()
        if key not in self._domain_cache:
            raw = self._load_yaml(
                self._variables_dir / f"{key}{self._settings.metadata_extension}"
            )
            domain_data = raw.get(key)
            if not isinstance(domain_data, dict):
                raise MetadataError(
                    f"Metadata file for '{key}' has no '{key}' mapping."
                )
            self._domain_cache[key] = {
                name.upper(): self._build_variable(name.upper(), values)
                for name, values in domain_data.items()
                if isinstance(values, dict)
            }
            self._logger.info(
                "Loaded %d metadata variable(s) for %s",
                len(self._domain_cache[key]), key,
            )
        return self._domain_cache[key]

    @staticmethod
    def _build_variable(name: str, values: dict[str, Any]) -> VariableMetadata:
        """Construct immutable variable metadata from YAML values."""
        return VariableMetadata(
            name=name,
            label=str(values.get("label", "")),
            role=str(values.get("role", "")),
            core=str(values.get("core", "")),
            data_type=str(values.get("data_type", "Char")),
            origin=str(values.get("origin", "")),
            codelist=values.get("codelist"),
            length=values.get("length"),
        )

    @staticmethod
    def _load_yaml(path: Path) -> dict[str, Any]:
        """Load a YAML mapping or raise a package-specific exception."""
        try:
            data = yaml.safe_load(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, yaml.YAMLError) as exc:
            raise MetadataError(f"Failed to load YAML '{path}': {exc}") from exc
        if not isinstance(data, dict):
            raise MetadataError(f"YAML root must be a mapping: '{path}'.")
        return data
