"""Orchestration service for local SHACL validation."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

from rdflib import Graph

from shacl_validator.core.data_loader import DataGraphLoader
from shacl_validator.core.logger import get_logger
from shacl_validator.core.report_writer import ReportWriter
from shacl_validator.core.shacl_loader import ShaclGraphLoader
from shacl_validator.core.timer import ExecutionTimer
from shacl_validator.exceptions import ConfigurationError, ValidationError
from shacl_validator.settings import ValidatorSettings

ValidationFunction = Callable[..., tuple[bool, Any, str]]


@dataclass(frozen=True)
class ValidationResult:
    """Represent the outcome and persisted report from one validation."""

    conforms: bool
    report_text: str
    report_path: Path


def _default_validate(**kwargs: Any) -> tuple[bool, Any, str]:
    """Load and invoke ``pyshacl.validate`` only when it is needed."""
    try:
        from pyshacl import validate as pyshacl_validate
    except ImportError as exc:
        raise ConfigurationError(
            "The 'pyshacl' package is required to run SHACL validation."
        ) from exc
    return pyshacl_validate(**kwargs)


class ShaclValidator:
    """Coordinate graph loading, validation, logging, and report writing."""

    def __init__(
        self,
        settings: ValidatorSettings | None = None,
        data_loader: DataGraphLoader | None = None,
        shacl_loader: ShaclGraphLoader | None = None,
        report_writer: ReportWriter | None = None,
        validate_function: ValidationFunction = _default_validate,
        logger: logging.Logger | None = None,
    ) -> None:
        self._settings = settings or ValidatorSettings.default()
        self._data_loader = data_loader or DataGraphLoader()
        self._shacl_loader = shacl_loader or ShaclGraphLoader()
        self._report_writer = report_writer or ReportWriter()
        self._validate_function = validate_function
        self._logger = logger or get_logger("validator")

    def validate_rule(self, rule_id: str, dataset_type: str) -> ValidationResult:
        """Validate one configured rule and dataset type."""
        self._settings.ensure_output_directories(rule_id)
        return self.validate(
            data_path=self._settings.data_path(rule_id, dataset_type),
            shapes_path=self._settings.shapes_path(rule_id),
            report_path=self._settings.report_path(rule_id, dataset_type),
        )

    def validate(
        self,
        data_path: Path,
        shapes_path: Path,
        report_path: Path,
    ) -> ValidationResult:
        """Validate a data graph and write its serialized SHACL report."""
        self._logger.info("Loading RDF data graph: %s", data_path)
        data_graph: Graph = self._data_loader.load(
            data_path,
            self._settings.rdf_format,
        )
        self._logger.info("Loading SHACL shapes graph: %s", shapes_path)
        shapes_graph: Graph = self._shacl_loader.load(
            shapes_path,
            self._settings.rdf_format,
        )

        try:
            with ExecutionTimer("SHACL validation", logger=self._logger):
                conforms, report_graph, report_text = self._validate_function(
                    data_graph=data_graph,
                    shacl_graph=shapes_graph,
                    inference=self._settings.inference,
                    serialize_report_graph=(
                        self._settings.serialize_report_graph
                    ),
                )
        except ConfigurationError:
            raise
        except Exception as exc:
            raise ValidationError(f"SHACL validation failed: {exc}") from exc

        written_path = self._report_writer.write(
            report_graph,
            report_path,
            self._settings.rdf_format,
        )
        self._logger.info(
            "SHACL validation completed: conforms=%s report=%s",
            conforms,
            written_path,
        )
        return ValidationResult(
            conforms=bool(conforms),
            report_text=str(report_text),
            report_path=written_path,
        )
