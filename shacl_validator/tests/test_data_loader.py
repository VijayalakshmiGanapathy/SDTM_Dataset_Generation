"""Tests for RDF data graph loading."""

import pytest

from shacl_validator.core.data_loader import DataGraphLoader
from shacl_validator.exceptions import DataGraphLoadError


def test_loads_turtle_graph(turtle_file):
    assert len(DataGraphLoader().load(turtle_file)) == 1


def test_missing_data_graph_raises_custom_error(tmp_path):
    with pytest.raises(DataGraphLoadError, match="does not exist"):
        DataGraphLoader().load(tmp_path / "missing.ttl")


def test_malformed_data_graph_raises_custom_error(tmp_path):
    path = tmp_path / "bad.ttl"
    path.write_text("not valid turtle {", encoding="utf-8")

    with pytest.raises(DataGraphLoadError, match="Failed to load"):
        DataGraphLoader().load(path)
