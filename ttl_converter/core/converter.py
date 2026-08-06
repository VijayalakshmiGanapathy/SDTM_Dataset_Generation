"""Coordinate the local SDTM folder-to-Turtle workflow."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path

from ttl_converter.core.csv_loader import CsvLoader
from ttl_converter.core.graph_manager import GraphManager
from ttl_converter.core.logger import get_logger
from ttl_converter.core.metadata_loader import MetadataLoader
from ttl_converter.core.rdf_builder import RdfBuilder
from ttl_converter.core.timer import ExecutionTimer
from ttl_converter.core.ttl_writer import TtlWriter
from ttl_converter.exceptions import TTLConverterError
from ttl_converter.settings import ConverterSettings


@dataclass(frozen=True)
class ConversionResult:
    """Immutable summary of one folder conversion."""

    output_path: Path
    converted_domains: tuple[str, ...]
    skipped_files: tuple[Path, ...]
    failed_files: tuple[Path, ...]
    row_count: int
    triple_count: int
    elapsed_seconds: float


class TTLConverter:
    """Convert every usable CSV in a folder into one RDF graph and TTL file."""

    def __init__(
        self,
        settings: ConverterSettings | None = None,
        metadata_loader: MetadataLoader | None = None,
        csv_loader: CsvLoader | None = None,
        graph_manager: GraphManager | None = None,
        rdf_builder: RdfBuilder | None = None,
        writer: TtlWriter | None = None,
        logger: logging.Logger | None = None,
    ) -> None:
        self._settings = settings or ConverterSettings.default()
        self._logger = logger or get_logger("converter")
        self._metadata = metadata_loader or MetadataLoader(
            settings=self._settings, logger=self._logger
        )
        self._csv_loader = csv_loader or CsvLoader(
            settings=self._settings, logger=self._logger
        )
        self._graph_manager = graph_manager or GraphManager(
            settings=self._settings, logger=self._logger
        )
        self._rdf_builder = rdf_builder or RdfBuilder(
            self._graph_manager, settings=self._settings, logger=self._logger
        )
        self._writer = writer or TtlWriter(
            settings=self._settings, logger=self._logger
        )

    def convert_folder(
        self,
        input_folder: Path,
        output_path: Path,
    ) -> ConversionResult:
        """Convert all CSVs with isolated dataset-level failures."""
        converted: list[str] = []
        skipped: list[Path] = []
        failed: list[Path] = []
        row_count = 0
        self._graph_manager.initialize()

        with ExecutionTimer("TTL conversion", logger=self._logger) as total_timer:
            for csv_path in self._csv_loader.scan(input_folder):
                with ExecutionTimer(
                    f"Dataset {csv_path.name}", logger=self._logger
                ):
                    try:
                        dataset = self._csv_loader.load(csv_path)
                        if dataset is None or not dataset.rows:
                            self._logger.warning("Skipping empty CSV: %s", csv_path)
                            skipped.append(csv_path)
                            continue
                        variables = self._metadata.variables_for(dataset.domain)
                        row_count += self._rdf_builder.add_dataset(
                            dataset, variables, self._metadata.study_id
                        )
                        converted.append(dataset.domain)
                        self._logger.info(
                            "Processed dataset %s (%d cumulative rows)",
                            dataset.domain, row_count,
                        )
                    except TTLConverterError as exc:
                        self._logger.error(
                            "Failed to convert %s: %s", csv_path.name, exc
                        )
                        failed.append(csv_path)

            if not converted:
                raise TTLConverterError(
                    f"No non-empty CSV datasets were converted from '{input_folder}'."
                )
            self._writer.write(self._graph_manager.graph, output_path)

        elapsed = total_timer.elapsed or 0.0
        self._logger.info(
            "Conversion complete: datasets=%d rows=%d triples=%d "
            "output=%s elapsed=%.2f sec",
            len(converted), row_count, self._graph_manager.triple_count,
            output_path, elapsed,
        )
        return ConversionResult(
            output_path=output_path,
            converted_domains=tuple(converted),
            skipped_files=tuple(skipped),
            failed_files=tuple(failed),
            row_count=row_count,
            triple_count=self._graph_manager.triple_count,
            elapsed_seconds=elapsed,
        )

    def convert(self, input_folder: Path) -> ConversionResult:
        """Convert a conventional dataset folder to its configured TTL path."""
        return self.convert_folder(input_folder, self._writer.output_path(input_folder))
