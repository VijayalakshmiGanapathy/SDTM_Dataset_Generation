"""SHACL shapes graph loading service."""

from pathlib import Path

from rdflib import Graph

from shacl_validator.exceptions import ShapesGraphLoadError


class ShaclGraphLoader:
    """Load a SHACL shapes graph from a local Turtle file."""

    def load(self, path: Path, rdf_format: str = "turtle") -> Graph:
        """Parse and return the SHACL shapes graph at ``path``."""
        if not path.is_file():
            raise ShapesGraphLoadError(
                f"SHACL shapes graph does not exist: '{path}'."
            )
        graph = Graph()
        try:
            graph.parse(path, format=rdf_format)
        except Exception as exc:  # rdflib exposes multiple parser exceptions
            raise ShapesGraphLoadError(
                f"Failed to load SHACL shapes graph '{path}': {exc}"
            ) from exc
        return graph
