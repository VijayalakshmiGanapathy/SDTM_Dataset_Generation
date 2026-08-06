"""Own and protect the single graph used by a conversion run."""

from __future__ import annotations

import logging

from rdflib import Graph
from rdflib.term import Node

from ttl_converter.core.logger import get_logger
from ttl_converter.exceptions import GraphError
from ttl_converter.settings import ConverterSettings


class GraphManager:
    """Maintain exactly one injected or internally-created RDF graph."""

    def __init__(
        self,
        graph: Graph | None = None,
        settings: ConverterSettings | None = None,
        logger: logging.Logger | None = None,
    ) -> None:
        self._settings = settings or ConverterSettings.default()
        self._graph = graph if graph is not None else Graph()
        self._logger = logger or get_logger("graph_manager")
        self._bind_namespaces()

    def _bind_namespaces(self) -> None:
        self._graph.bind("sdtmig", self._settings.sdtmig_namespace)
        self._graph.bind("xsd", self._settings.xsd_namespace)

    def initialize(self) -> Graph:
        """Clear triples while retaining the same graph instance."""
        try:
            self._graph.remove((None, None, None))
        except Exception as exc:  # RDFLib stores may expose custom failures
            raise GraphError(f"Failed to initialize RDF graph: {exc}") from exc
        self._logger.info("Initialized shared RDF graph")
        return self._graph

    def add(self, triple: tuple[Node, Node, Node]) -> None:
        """Add one validated RDFLib triple."""
        try:
            self._graph.add(triple)
        except Exception as exc:
            raise GraphError(f"Failed to add RDF triple: {exc}") from exc

    @property
    def graph(self) -> Graph:
        """Return the shared graph without serializing it."""
        return self._graph

    @property
    def triple_count(self) -> int:
        """Return the current number of unique triples."""
        return len(self._graph)
