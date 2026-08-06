"""Build metadata-driven RDF triples from parsed CSV datasets."""

from __future__ import annotations

import logging
from decimal import Decimal, InvalidOperation
from urllib.parse import quote

from rdflib import Literal, RDF, URIRef, XSD

from ttl_converter.core.csv_loader import CsvDataset
from ttl_converter.core.graph_manager import GraphManager
from ttl_converter.core.logger import get_logger
from ttl_converter.core.metadata_loader import VariableMetadata
from ttl_converter.exceptions import GraphError
from ttl_converter.settings import ConverterSettings


class RdfBuilder:
    """Translate rows to RDF without owning or serializing the graph."""

    def __init__(
        self,
        graph_manager: GraphManager,
        settings: ConverterSettings | None = None,
        logger: logging.Logger | None = None,
    ) -> None:
        self._graph_manager = graph_manager
        self._settings = settings or ConverterSettings.default()
        self._logger = logger or get_logger("rdf_builder")

    def add_dataset(
        self,
        dataset: CsvDataset,
        variables: dict[str, VariableMetadata],
        study_id: str,
    ) -> int:
        """Add one dataset to the shared graph and return processed rows."""
        try:
            rdf_class = self._sdtmig_uri(f"Dataset.{dataset.domain}")
            for row_number, row in enumerate(dataset.rows, start=1):
                subject = self._subject(study_id, dataset.domain, row_number)
                self._graph_manager.add((subject, RDF.type, rdf_class))
                self._add_row_values(subject, dataset, row, variables)
        except GraphError:
            raise
        except Exception as exc:
            raise GraphError(
                f"Failed to build RDF for {dataset.path.name}: {exc}"
            ) from exc
        self._logger.info(
            "Added domain %s to graph (%d row(s))",
            dataset.domain, len(dataset.rows),
        )
        return len(dataset.rows)

    def _add_row_values(
        self,
        subject: URIRef,
        dataset: CsvDataset,
        row: dict[str, str],
        variables: dict[str, VariableMetadata],
    ) -> None:
        for column in dataset.columns:
            metadata = variables.get(column.upper())
            if metadata is None:
                self._logger.warning(
                    "Ignoring column without metadata: %s.%s",
                    dataset.domain, column,
                )
                continue
            predicate = self._sdtmig_uri(
                f"Column.{dataset.domain}.{metadata.name}"
            )
            self._graph_manager.add(
                (subject, predicate, self._literal(row.get(column), metadata))
            )

    def _subject(self, study_id: str, domain: str, row_number: int) -> URIRef:
        namespace = self._settings.resource_namespace.format(
            study_id=quote(study_id, safe="")
        )
        return URIRef(f"{namespace}{quote(domain, safe='')}/{row_number}")

    def _sdtmig_uri(self, local_name: str) -> URIRef:
        return URIRef(f"{self._settings.sdtmig_namespace}{local_name}")

    @staticmethod
    def _literal(value: str | None, metadata: VariableMetadata) -> Literal:
        text = "" if value is None else str(value)
        if metadata.data_type.casefold() == "num":
            try:
                return Literal(Decimal(text), datatype=XSD.decimal)
            except InvalidOperation:
                return Literal(text, datatype=XSD.string)
        return Literal(text, datatype=XSD.string)
