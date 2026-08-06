"""
Pipeline layer for the SDTM Test Dataset Generation Framework.

Contains two pipeline classes:

    ValidDatasetPipeline
        Generates one valid SDTM domain CSV by running RuleAnalyzer →
        DatasetGenerator → RecordBuilder → ValueFactory.

    InvalidDatasetPipeline
        Reads the valid CSV produced by ValidDatasetPipeline, applies
        SD0002Mutator to inject NULL-value violations, and writes the
        result to the SD0002_Invalid output directory.

Both pipelines are fully injectable for unit testing.
"""

import csv
import logging
from pathlib import Path
from typing import Any

import yaml

from dataset_generation.analyzers.rule_analyzer import RuleAnalyzer
from dataset_generation.config import settings
from dataset_generation.core.dataset_generator import DatasetGenerator
from dataset_generation.models.domain_model import DomainModel
from dataset_generation.mutators.sd0002_mutator import SD0002Mutator
from dataset_generation.utils.exceptions import ConfigurationError, DatasetGenerationError, FrameworkError
from dataset_generation.utils.file_utils import assert_file_exists, ensure_dir
from dataset_generation.utils.logger import Timer

_log = logging.getLogger(__name__)

_STUDY_YAML: Path = settings.CONFIG_DIR / "study" / "study.yaml"

# ---------------------------------------------------------------------------
# Shared helpers
# ---------------------------------------------------------------------------

def _load_study_config(study_yaml: Path) -> dict:
    """Load and return the parsed study.yaml dict.

    Args:
        study_yaml: Path to study.yaml.

    Returns:
        Parsed study configuration as a dict.

    Raises:
        ConfigurationError: If the file is missing or cannot be parsed.
    """
    try:
        assert_file_exists(study_yaml)
        data = yaml.safe_load(study_yaml.read_text(encoding="utf-8"))
    except Exception as exc:
        raise ConfigurationError(
            f"Failed to load study configuration from '{study_yaml}': {exc}"
        ) from exc
    if not isinstance(data, dict):
        raise ConfigurationError(
            f"study.yaml must be a YAML mapping, got {type(data).__name__}."
        )
    return data


def _write_csv(
    records: list[dict[str, Any]],
    fieldnames: list[str],
    output_path: Path,
    gen_cfg: dict,
) -> Path:
    """Write a list of record dicts to a CSV file.

    Args:
        records:     Rows to write.
        fieldnames:  Ordered column names.
        output_path: Destination file path.
        gen_cfg:     generation sub-dict from study_config.

    Returns:
        Path of the written file.

    Raises:
        DatasetGenerationError: If the file cannot be written.
    """
    ensure_dir(output_path.parent)
    delimiter = gen_cfg.get("csv_delimiter", ",")
    encoding = gen_cfg.get("encoding", "utf-8")
    null_repr = gen_cfg.get("null_representation", "")
    try:
        with output_path.open("w", newline="", encoding=encoding) as fh:
            writer = csv.DictWriter(
                fh,
                fieldnames=fieldnames,
                delimiter=delimiter,
                extrasaction="ignore",
                restval=null_repr,
            )
            writer.writeheader()
            writer.writerows(records)
    except OSError as exc:
        raise DatasetGenerationError(
            f"Failed to write CSV to '{output_path}': {exc}"
        ) from exc
    return output_path


# ---------------------------------------------------------------------------
# ValidDatasetPipeline
# ---------------------------------------------------------------------------

class ValidDatasetPipeline:
    """Orchestrates valid SDTM dataset generation for one rule/domain pair.

    Workflow:
        1. Load study.yaml.
        2. Run RuleAnalyzer → DomainModel (full variables + rule targets).
        3. Call DatasetGenerator → write <DOMAIN>.csv to SD0002_Valid/.
        4. Return the CSV path.

    Args:
        rule_analyzer:     RuleAnalyzer instance. Defaults to RuleAnalyzer().
        dataset_generator: DatasetGenerator instance. Defaults to DatasetGenerator().
        study_yaml_path:   Path to study.yaml. Defaults to _STUDY_YAML.
    """

    def __init__(
        self,
        rule_analyzer: RuleAnalyzer | None = None,
        dataset_generator: DatasetGenerator | None = None,
        study_yaml_path: Path | None = None,
    ) -> None:
        self._analyzer: RuleAnalyzer = rule_analyzer or RuleAnalyzer()
        self._generator: DatasetGenerator = dataset_generator or DatasetGenerator()
        self._study_yaml: Path = study_yaml_path or _STUDY_YAML

    def run(self, rule_id: str, domain: str) -> Path:
        """Execute the valid-dataset generation pipeline.

        Args:
            rule_id: FDA Validator rule identifier (e.g. 'SD0002').
            domain:  SDTM domain name (e.g. 'DM').

        Returns:
            Path of the written CSV file.

        Raises:
            ConfigurationError:     If study.yaml cannot be loaded.
            DatasetGenerationError: If record building or CSV writing fails.
            FrameworkError:         For any other framework-level failure.
        """
        _log.info("ValidDatasetPipeline: starting rule=%s domain=%s", rule_id, domain)

        study_config = _load_study_config(self._study_yaml)
        _log.info("ValidDatasetPipeline: study configuration loaded")

        domain_model = self._analyzer.analyze(rule_id, domain)
        _log.info(
            "ValidDatasetPipeline: DomainModel created domain=%s variables=%d rule_targets=%d",
            domain_model.domain,
            domain_model.variable_count,
            len(domain_model.rule_variables),
        )

        output_dir = settings.csv_valid_dir(rule_id)
        _log.info("ValidDatasetPipeline: output directory=%s", output_dir)

        with Timer(f"{domain.upper()} dataset generated"):
            csv_path = self._generator.generate(
                domain_model, study_config, output_dir
            )
        _log.info("ValidDatasetPipeline: dataset written to %s", csv_path)

        _log.info(
            "ValidDatasetPipeline:  rule=%s domain=%s",
            rule_id, domain,
        )
        return csv_path

    # kept for backward-compat with existing tests
    def _load_study_config(self) -> dict:
        """Load study config from the injected path (used by tests)."""
        return _load_study_config(self._study_yaml)

    def _analyze(self, rule_id: str, domain: str) -> DomainModel:
        """Delegate to RuleAnalyzer (used by tests)."""
        _log.info("ValidDatasetPipeline: running RuleAnalyzer rule=%s domain=%s", rule_id, domain)
        return self._analyzer.analyze(rule_id, domain)


# ---------------------------------------------------------------------------
# InvalidDatasetPipeline
# ---------------------------------------------------------------------------

class InvalidDatasetPipeline:
    """Generates the invalid SDTM dataset for one rule/domain pair.

    Workflow:
        1. Load study.yaml.
        2. Run RuleAnalyzer → DomainModel (to get rule_variable_names).
        3. Read the valid CSV from SD0002_Valid/<DOMAIN>.csv.
        4. Apply SD0002Mutator → list of mutated records.
        5. Write mutated records to SD0002_Invalid/<DOMAIN>.csv.
        6. Return the CSV path.

    Args:
        rule_analyzer:  RuleAnalyzer instance. Defaults to RuleAnalyzer().
        mutator:        SD0002Mutator instance. Defaults to SD0002Mutator().
        study_yaml_path: Path to study.yaml. Defaults to _STUDY_YAML.
    """

    def __init__(
        self,
        rule_analyzer: RuleAnalyzer | None = None,
        mutator: SD0002Mutator | None = None,
        study_yaml_path: Path | None = None,
    ) -> None:
        self._analyzer: RuleAnalyzer = rule_analyzer or RuleAnalyzer()
        self._mutator: SD0002Mutator = mutator or SD0002Mutator()
        self._study_yaml: Path = study_yaml_path or _STUDY_YAML

    def run(self, rule_id: str, domain: str) -> Path:
        """Execute the invalid-dataset generation pipeline.

        Args:
            rule_id: FDA Validator rule identifier (e.g. 'SD0002').
            domain:  SDTM domain name (e.g. 'DM').

        Returns:
            Path of the written invalid CSV file.

        Raises:
            ConfigurationError:     If study.yaml cannot be loaded.
            DatasetGenerationError: If the valid CSV is missing, mutation
                                    fails, or the invalid CSV cannot be written.
            FrameworkError:         For any other framework-level failure.
        """
        _log.info("InvalidDatasetPipeline: starting rule=%s domain=%s", rule_id, domain)

        study_config = _load_study_config(self._study_yaml)
        _log.info("InvalidDatasetPipeline: study configuration loaded")

        domain_model = self._analyzer.analyze(rule_id, domain)
        _log.info(
            "InvalidDatasetPipeline: DomainModel created domain=%s rule_targets=%d",
            domain_model.domain,
            len(domain_model.rule_variables),
        )

        valid_csv = settings.csv_valid_dir(rule_id) / f"{domain.upper()}.csv"
        records, fieldnames = self._read_valid_csv(valid_csv, study_config)
        _log.info(
            "InvalidDatasetPipeline: read %d valid record(s) from %s",
            len(records), valid_csv,
        )

        with Timer(f"{domain.upper()} dataset generated"):
            mutated = self._mutator.mutate(
                records, domain_model.rule_variable_names
            )
            _log.info(
                "InvalidDatasetPipeline: mutator produced %d invalid record(s)",
                len(mutated),
            )

            output_path = (
                settings.csv_invalid_dir(rule_id) / f"{domain.upper()}.csv"
            )
            gen_cfg = study_config.get("generation", {})
            csv_path = _write_csv(mutated, fieldnames, output_path, gen_cfg)
        _log.info("InvalidDatasetPipeline: invalid dataset written to %s", csv_path)

        _log.info(
            "InvalidDatasetPipeline: completed rule=%s domain=%s records=%d",
            rule_id, domain, len(mutated),
        )
        return csv_path

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _read_valid_csv(
        csv_path: Path,
        study_config: dict,
    ) -> tuple[list[dict[str, Any]], list[str]]:
        """Read the valid CSV and return (records, fieldnames).

        Args:
            csv_path:     Path to the valid domain CSV.
            study_config: Parsed study.yaml dict (for encoding).

        Returns:
            Tuple of (list of record dicts, ordered fieldname list).

        Raises:
            DatasetGenerationError: If the file is missing or unreadable.
        """
        encoding = study_config.get("generation", {}).get("encoding", "utf-8")
        try:
            assert_file_exists(csv_path)
            with csv_path.open(newline="", encoding=encoding) as fh:
                reader = csv.DictReader(fh)
                fieldnames = list(reader.fieldnames or [])
                records = [dict(row) for row in reader]
        except (OSError, DatasetGenerationError) as exc:
            raise DatasetGenerationError(
                f"InvalidDatasetPipeline: cannot read valid CSV '{csv_path}': {exc}"
            ) from exc
        if not fieldnames:
            raise DatasetGenerationError(
                f"InvalidDatasetPipeline: valid CSV '{csv_path}' has no columns."
            )
        return records, fieldnames
