"""Serialize completed RDF graphs to configured Turtle output paths."""

from __future__ import annotations

import logging
from pathlib import Path

from rdflib import Graph

from ttl_converter.core.logger import get_logger
from ttl_converter.exceptions import SerializationError
from ttl_converter.settings import ConverterSettings


class TtlWriter:
    """Perform the converter's single serialization operation."""

    def __init__(
        self,
        settings: ConverterSettings | None = None,
        logger: logging.Logger | None = None,
    ) -> None:
        self._settings = settings or ConverterSettings.default()
        self._logger = logger or get_logger("ttl_writer")

    def write(self, graph: Graph, output_path: Path) -> Path:
        """Serialize ``graph`` once in the configured RDF format."""
        try:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            graph.serialize(
                destination=output_path,
                format=self._settings.serialization_format,
                encoding=self._settings.encoding,
            )
        except Exception as exc:
            raise SerializationError(
                f"Failed to serialize Turtle file '{output_path}': {exc}"
            ) from exc
        self._logger.info("Serialized %d triples to %s", len(graph), output_path)
        return output_path

    def output_path(self, input_folder: Path) -> Path:
        """Delegate output path construction to centralized settings."""
        return self._settings.ttl_output_path(input_folder)
