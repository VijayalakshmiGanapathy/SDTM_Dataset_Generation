"""Shared fixtures for SHACL validator unit tests."""

from dataclasses import replace

import pytest

from shacl_validator.settings import ValidatorSettings


@pytest.fixture
def settings(tmp_path):
    """Return isolated validator settings rooted under ``tmp_path``."""
    return replace(
        ValidatorSettings.default(),
        project_root=tmp_path,
        input_dir=tmp_path / "data" / "input",
        output_dir=tmp_path / "data" / "output",
        log_dir=tmp_path / "data" / "output" / "logs",
    )


@pytest.fixture
def turtle_file(tmp_path):
    """Create and return a minimal valid Turtle graph."""
    path = tmp_path / "graph.ttl"
    path.write_text(
        "@prefix ex: <https://example.test/> .\nex:s ex:p ex:o .\n",
        encoding="utf-8",
    )
    return path
