"""Tests for SHACL validation orchestration."""

from unittest.mock import MagicMock

import pytest
from rdflib import Graph

from shacl_validator.core.validator import ShaclValidator
from shacl_validator.exceptions import ValidationError


def test_validator_preserves_reference_validation_options(settings, tmp_path):
    data_loader = MagicMock()
    shapes_loader = MagicMock()
    writer = MagicMock()
    data_graph = Graph()
    shapes_graph = Graph()
    data_loader.load.return_value = data_graph
    shapes_loader.load.return_value = shapes_graph
    report_path = tmp_path / "report.ttl"
    writer.write.return_value = report_path
    calls = {}

    def validate_function(**kwargs):
        calls.update(kwargs)
        return True, b"serialized report", "Conforms: True"

    result = ShaclValidator(
        settings=settings,
        data_loader=data_loader,
        shacl_loader=shapes_loader,
        report_writer=writer,
        validate_function=validate_function,
    ).validate(
        tmp_path / "data.ttl",
        tmp_path / "shapes.ttl",
        report_path,
    )

    assert result.conforms is True
    assert result.report_text == "Conforms: True"
    assert calls == {
        "data_graph": data_graph,
        "shacl_graph": shapes_graph,
        "inference": "rdfs",
        "serialize_report_graph": True,
    }
    writer.write.assert_called_once_with(
        b"serialized report",
        report_path,
        "turtle",
    )


def test_validate_rule_uses_configured_paths(settings):
    data_loader = MagicMock()
    shapes_loader = MagicMock()
    writer = MagicMock()
    data_loader.load.return_value = Graph()
    shapes_loader.load.return_value = Graph()
    expected_report = settings.report_path("SD0002", "VALID")
    writer.write.return_value = expected_report

    result = ShaclValidator(
        settings=settings,
        data_loader=data_loader,
        shacl_loader=shapes_loader,
        report_writer=writer,
        validate_function=lambda **kwargs: (False, b"report", "failed"),
    ).validate_rule("SD0002", "VALID")

    data_loader.load.assert_called_once_with(
        settings.data_path("SD0002", "VALID"),
        "turtle",
    )
    shapes_loader.load.assert_called_once_with(
        settings.shapes_path("SD0002"),
        "turtle",
    )
    assert result.conforms is False
    assert result.report_path == expected_report


def test_validation_engine_failure_raises_custom_error(settings, tmp_path):
    loader = MagicMock()
    loader.load.return_value = Graph()

    def fail(**kwargs):
        raise RuntimeError("engine stopped")

    validator = ShaclValidator(
        settings=settings,
        data_loader=loader,
        shacl_loader=loader,
        validate_function=fail,
    )

    with pytest.raises(ValidationError, match="engine stopped"):
        validator.validate(
            tmp_path / "data.ttl",
            tmp_path / "shapes.ttl",
            tmp_path / "report.ttl",
        )
