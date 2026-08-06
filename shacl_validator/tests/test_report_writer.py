"""Tests for SHACL report serialization."""

import pytest
from rdflib import Graph, URIRef

from shacl_validator.core.report_writer import ReportWriter
from shacl_validator.exceptions import ReportWriteError


def test_writes_serialized_bytes_and_creates_parent(tmp_path):
    output = tmp_path / "nested" / "report.ttl"

    assert ReportWriter().write(b"report", output) == output
    assert output.read_bytes() == b"report"


def test_serializes_graph_once(tmp_path):
    graph = Graph()
    graph.add(
        (
            URIRef("https://example.test/s"),
            URIRef("https://example.test/p"),
            URIRef("https://example.test/o"),
        )
    )
    output = tmp_path / "report.ttl"

    ReportWriter().write(graph, output)

    parsed = Graph().parse(output, format="turtle")
    assert len(parsed) == 1


def test_rejects_nonserializable_report(tmp_path):
    with pytest.raises(ReportWriteError, match="not serializable"):
        ReportWriter().write(object(), tmp_path / "report.ttl")
