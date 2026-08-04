"""Generic terminology repository for loading controlled terminology values."""

from pathlib import Path
from typing import Any

import yaml

from config import settings
from utils.exceptions import ConfigurationError


class TerminologyRepository:
    """Load terminology values from YAML files under the terminology directory."""

    def __init__(self, base_dir: Path | None = None) -> None:
        self._base_dir = base_dir or settings.PROJECT_ROOT / "config" / "terminology"

    def load(self, codelist_name: str) -> list[str] | None:
        """Return values for the requested codelist from the repository files."""
        data: dict[str, Any] = {}
        for path in sorted(self._base_dir.glob("*.yaml")):
            loaded = self._read_yaml(path)
            if isinstance(loaded, dict):
                data.update(loaded)

        values = data.get(codelist_name)
        if not isinstance(values, list) or not values:
            normalized = {
                str(key).lower(): value for key, value in data.items() if isinstance(key, str)
            }
            values = normalized.get(str(codelist_name).lower())

        if not isinstance(values, list) or not values:
            return None
        return [str(value) for value in values]

    @staticmethod
    def _read_yaml(path: Path) -> Any:
        try:
            return yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        except Exception as exc:
            raise ConfigurationError(
                f"Failed to load terminology source '{path}': {exc}"
            ) from exc
