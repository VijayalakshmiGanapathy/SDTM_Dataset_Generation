"""Tests for SHACL shapes graph loading."""

import pytest

from shacl_validator.core.shacl_loader import ShaclGraphLoader
from shacl_validator.exceptions import ShapesGraphLoadError


def test_loads_shapes_graph(turtle_file):
    assert len(ShaclGraphLoader().load(turtle_file)) == 1


def test_missing_shapes_graph_raises_custom_error(tmp_path):
    with pytest.raises(ShapesGraphLoadError, match="does not exist"):
        ShaclGraphLoader().load(tmp_path / "missing.ttl")


def test_malformed_shapes_graph_raises_custom_error(tmp_path):
    path = tmp_path / "bad.ttl"
    path.write_text("not valid turtle {", encoding="utf-8")

    with pytest.raises(ShapesGraphLoadError, match="Failed to load"):
        ShaclGraphLoader().load(path)
