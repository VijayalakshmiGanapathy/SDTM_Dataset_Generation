"""RDF data graph loading service."""

from pathlib import Path

from rdflib import Graph

from shacl_validator.exceptions import DataGraphLoadError


class DataGraphLoader:
    """Load an RDF data graph from a local Turtle file."""

    def load(self, path: Path, rdf_format: str = "turtle") -> Graph:
        """Parse and return the RDF data graph at ``path``."""
        if not path.is_file():
            raise DataGraphLoadError(f"Data graph does not exist: '{path}'.")
        graph = Graph()
        try:
            graph.parse(path, format=rdf_format)
        except Exception as exc:  # rdflib exposes multiple parser exceptions
            raise DataGraphLoadError(
                f"Failed to load data graph '{path}': {exc}"
            ) from exc
        return graph
