"""Path-based configuration for standalone SHACL validation."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from shacl_validator.exceptions import ConfigurationError
import shared_paths


@dataclass(frozen=True)
class ValidatorSettings:
    """Store all paths and validation options used by the framework."""

    project_root: Path
    input_dir: Path
    output_dir: Path
    log_dir: Path
    inference: str = "rdfs"
    serialize_report_graph: bool = True
    rdf_format: str = "turtle"
    log_filename: str = "shacl_validator.log"

    @classmethod
    def default(cls) -> "ValidatorSettings":
        """Create settings relative to the enclosing project root."""
        shared_paths.refresh()
        root = shared_paths.PROJECT_ROOT
        output = shared_paths.OUTPUT_DIR
        return cls(
            project_root=root,
            input_dir=shared_paths.INPUT_DIR,
            output_dir=output,
            log_dir=output / "logs",
        )

    @property
    def log_path(self) -> Path:
        """Return the validator log file path."""
        return self.log_dir / self.log_filename

    def shapes_path(self, rule_id: str) -> Path:
        """Return the configured SHACL shapes graph for a rule."""
        normalized_rule = self._normalize(rule_id, "rule ID")
        return self.input_dir / f"{normalized_rule}.ttl"

    def data_path(self, rule_id: str, dataset_type: str) -> Path:
        """Return the generated RDF data graph for a dataset type."""
        normalized_rule = self._normalize(rule_id, "rule ID")
        normalized_type = self._dataset_type(dataset_type)
        return (
            self.output_dir
            / "ttl"
            / f"{normalized_rule}_{normalized_type.lower()}.ttl"
        )

    def report_path(self, rule_id: str, dataset_type: str) -> Path:
        """Return the destination for a serialized validation report."""
        normalized_rule = self._normalize(rule_id, "rule ID")
        normalized_type = self._dataset_type(dataset_type)
        return (
            self.output_dir
            / normalized_rule
            / "reports"
            / f"{normalized_rule}_{normalized_type.lower()}_shacl_report.ttl"
        )

    def ensure_output_directories(self, rule_id: str) -> None:
        """Create all validator-owned output directories for a rule."""
        normalized_rule = self._normalize(rule_id, "rule ID")
        self.log_dir.mkdir(parents=True, exist_ok=True)
        (self.output_dir / normalized_rule / "reports").mkdir(
            parents=True,
            exist_ok=True,
        )

    @staticmethod
    def _normalize(value: str, label: str) -> str:
        normalized = value.strip().upper()
        if not normalized:
            raise ConfigurationError(f"{label.capitalize()} cannot be empty.")
        return normalized

    @classmethod
    def _dataset_type(cls, dataset_type: str) -> str:
        normalized = cls._normalize(dataset_type, "dataset type")
        if normalized not in {"VALID", "INVALID"}:
            raise ConfigurationError(
                "Dataset type must be either VALID or INVALID."
            )
        return normalized
