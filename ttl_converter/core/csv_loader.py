"""Discover and parse SDTM CSV datasets."""

from __future__ import annotations

import csv
import logging
import re
from dataclasses import dataclass
from pathlib import Path

from ttl_converter.core.logger import get_logger
from ttl_converter.exceptions import CSVLoaderError
from ttl_converter.settings import ConverterSettings

_VERSION_SUFFIX = re.compile(r"_[vV]\d+$")


@dataclass(frozen=True)
class CsvDataset:
    """One parsed SDTM CSV dataset."""

    domain: str
    path: Path
    columns: tuple[str, ...]
    rows: tuple[dict[str, str], ...]


class CsvLoader:
    """Load CSV datasets using injected converter configuration."""

    def __init__(
        self,
        settings: ConverterSettings | None = None,
        logger: logging.Logger | None = None,
        encoding: str | None = None,
    ) -> None:
        self._settings = settings or ConverterSettings.default()
        self._encoding = encoding or self._settings.encoding
        self._logger = logger or get_logger("csv_loader")

    def scan(self, folder: Path) -> tuple[Path, ...]:
        """Validate ``folder`` and return its CSV files deterministically."""
        if not folder.is_dir():
            raise CSVLoaderError(f"Dataset folder does not exist: '{folder}'.")
        try:
            paths = tuple(
                sorted(
                    (
                        path for path in folder.iterdir()
                        if path.is_file()
                        and path.suffix.lower() == self._settings.csv_extension.lower()
                    ),
                    key=lambda path: path.name.casefold(),
                )
            )
        except OSError as exc:
            raise CSVLoaderError(f"Cannot scan dataset folder '{folder}': {exc}") from exc
        self._logger.info("Discovered %d CSV dataset(s) in %s", len(paths), folder)
        return paths

    def load(self, path: Path) -> CsvDataset | None:
        """Parse one CSV, returning ``None`` for zero-byte/headerless files."""
        if path.suffix.lower() != self._settings.csv_extension.lower():
            raise CSVLoaderError(f"Unsupported dataset extension: '{path}'.")
        try:
            if path.stat().st_size == 0:
                self._logger.warning("Skipping zero-byte CSV: %s", path)
                return None
            with path.open("r", newline="", encoding=self._encoding) as stream:
                reader = csv.DictReader(stream)
                columns = tuple(reader.fieldnames or ())
                if not columns:
                    self._logger.warning("Skipping headerless CSV: %s", path)
                    return None
                rows = tuple(dict(row) for row in reader)
        except (OSError, csv.Error, UnicodeError) as exc:
            raise CSVLoaderError(f"Failed to read CSV '{path}': {exc}") from exc
        dataset = CsvDataset(self.detect_domain(path), path, columns, rows)
        self._logger.info("Loaded %s with %d row(s)", path.name, len(rows))
        return dataset

    @staticmethod
    def detect_domain(path: Path) -> str:
        """Derive the normalized SDTM domain from a filename."""
        domain = _VERSION_SUFFIX.sub("", path.stem).upper()
        if not domain:
            raise CSVLoaderError(f"Cannot derive an SDTM domain from '{path.name}'.")
        return domain
