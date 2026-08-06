"""Centralized, immutable configuration for TTL conversion."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from ttl_converter.exceptions import ConfigurationError
import shared_paths


@dataclass(frozen=True)
class ConverterSettings:
    """All paths, filenames, formats, and namespaces used by the converter."""

    project_root: Path
    metadata_dir: Path
    variables_dir: Path
    study_path: Path
    terminology_path: Path
    output_dir: Path
    ttl_directory_name: str = "ttl"
    log_directory_name: str = "logs"
    log_filename: str = "ttl_converter.log"
    csv_extension: str = ".csv"
    metadata_extension: str = ".yaml"
    ttl_extension: str = ".ttl"
    valid_suffix: str = "valid"
    invalid_suffix: str = "invalid"
    encoding: str = "utf-8"
    serialization_format: str = "turtle"
    sdtmig_namespace: str = "http://rdf.cdisc.org/std/sdtmig-3-4#"
    xsd_namespace: str = "http://www.w3.org/2001/XMLSchema#"
    resource_namespace: str = "http://care2data.com/kwalify/{study_id}/SDTM/"

    @classmethod
    def default(cls) -> "ConverterSettings":
        """Build settings relative to the package's project root."""
        shared_paths.refresh()
        root = shared_paths.PROJECT_ROOT
        config = root / "dataset_generation" / "config"
        metadata = config / "metadata"
        return cls(
            project_root=root,
            metadata_dir=metadata,
            variables_dir=metadata / "variables",
            study_path=config / "study" / "study.yaml",
            terminology_path=config / "terminology" / "default.yaml",
            output_dir=shared_paths.OUTPUT_DIR,
        )

    @property
    def dataset_suffixes(self) -> frozenset[str]:
        """Return supported normalized dataset folder suffixes."""
        return frozenset((self.valid_suffix, self.invalid_suffix))

    @property
    def log_path(self) -> Path:
        """Return the standalone converter log path."""
        return self.output_dir / self.log_directory_name / self.log_filename

    def ttl_output_path(self, input_folder: Path) -> Path:
        """Derive a merged TTL path from a conventional dataset folder."""
        rule_id = input_folder.parent.name
        prefix = f"{rule_id}_"
        folder_name = input_folder.name
        suffix = (
            folder_name[len(prefix):].lower()
            if folder_name.lower().startswith(prefix.lower())
            else ""
        )
        if not rule_id or suffix not in self.dataset_suffixes:
            raise ConfigurationError(
                "Input folder must be named <rule_id>_Valid or "
                f"<rule_id>_Invalid: '{input_folder}'."
            )
        filename = f"{rule_id}_{suffix}{self.ttl_extension}"
        return self.output_dir / self.ttl_directory_name / filename

    def validate(self) -> None:
        """Validate required converter configuration paths."""
        required = (self.variables_dir, self.study_path, self.terminology_path)
        missing = [str(path) for path in required if not path.exists()]
        if missing:
            raise ConfigurationError(
                "Required converter configuration is missing: " + ", ".join(missing)
            )
