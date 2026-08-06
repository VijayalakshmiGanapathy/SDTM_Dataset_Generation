"""SHACL validation report serialization service."""

from __future__ import annotations

from pathlib import Path
from typing import Protocol

from shacl_validator.exceptions import ReportWriteError


class SerializableGraph(Protocol):
    """Describe an RDF graph that supports serialization."""

    def serialize(self, *, format: str, encoding: str) -> bytes:
        """Serialize the graph to bytes."""


class ReportWriter:
    """Write a serialized SHACL report graph exactly once."""

    def write(
        self,
        report_graph: bytes | str | SerializableGraph,
        output_path: Path,
        rdf_format: str = "turtle",
    ) -> Path:
        """Serialize ``report_graph`` to ``output_path`` and return the path."""
        try:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            content = self._serialize(report_graph, rdf_format)
            output_path.write_bytes(content)
        except Exception as exc:  # serializers may expose backend exceptions
            raise ReportWriteError(
                f"Failed to write SHACL report '{output_path}': {exc}"
            ) from exc
        return output_path

    @staticmethod
    def _serialize(
        report_graph: bytes | str | SerializableGraph,
        rdf_format: str,
    ) -> bytes:
        if isinstance(report_graph, bytes):
            return report_graph
        if isinstance(report_graph, str):
            return report_graph.encode("utf-8")
        if hasattr(report_graph, "serialize"):
            serialized = report_graph.serialize(
                format=rdf_format,
                encoding="utf-8",
            )
            return (
                serialized.encode("utf-8")
                if isinstance(serialized, str)
                else serialized
            )
        raise TypeError("Report graph is not serializable.")
