"""
DatasetGenerator — builds and writes a complete SDTM domain CSV dataset.

Purpose:
    Generates N records for a single SDTM domain by calling RecordBuilder
    once per subject, then writes the result to a CSV file.  All behaviour
    is driven by DomainModel metadata and study configuration — no domain
    names or variable names are hardcoded here.

Workflow:
    1. Resolve record_count from study_config['generation']['record_count'].
    2. Call RecordBuilder.build() once per subject (1 … record_count).
    3. Collect all records into a list[dict[str, Any]].
    4. Write the list to <output_dir>/<DOMAIN>.csv using csv.DictWriter.
    5. Return the path of the written file.

Assumptions:
    - study_config is a fully parsed study.yaml dict.
    - output_dir exists or can be created by ensure_dir().
    - record_count is a positive integer in study_config['generation'].
    - CSV delimiter, encoding, and null_representation are read from
      study_config['generation'] with safe defaults.

Expected Input:
    domain_model  -- DomainModel instance with ≥1 variable.
    study_config  -- dict parsed from config/study/study.yaml.
    output_dir    -- pathlib.Path for the target CSV directory.

Expected Output:
    pathlib.Path — absolute path of the written CSV file.
"""

import csv
import logging
from pathlib import Path
from typing import Any

from dataset_generation.models.domain_model import DomainModel
from dataset_generation.utils.exceptions import DatasetGenerationError
from dataset_generation.utils.file_utils import ensure_dir
from .record_builder import RecordBuilder

_log = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Generation config defaults — used when keys are absent from study_config
# ---------------------------------------------------------------------------
_DEFAULT_RECORD_COUNT: int = 10
_DEFAULT_DELIMITER: str = ","
_DEFAULT_ENCODING: str = "utf-8"
_DEFAULT_NULL: str = ""


def _generation_cfg(study_config: dict) -> dict:
    """Return the generation sub-dict from study_config, or an empty dict."""
    return study_config.get("generation", {})


class DatasetGenerator:
    """Generates a complete SDTM domain CSV dataset from metadata.

    Builds N records via RecordBuilder and writes them to a single CSV file.
    The column set and order are determined entirely by DomainModel.variables.

    Args:
        record_builder: RecordBuilder instance.  A new one is created when
                        None is supplied (default).
    """

    def __init__(self, record_builder: RecordBuilder | None = None) -> None:
        """Initialise DatasetGenerator with an optional RecordBuilder.

        Args:
            record_builder: RecordBuilder to use for individual record
                            construction.  Defaults to RecordBuilder().
        """
        self._builder: RecordBuilder = record_builder or RecordBuilder()

    def generate(
        self,
        domain_model: DomainModel,
        study_config: dict,
        output_dir: Path,
    ) -> Path:
        """Generate a full domain dataset and write it to CSV.

        Args:
            domain_model: DomainModel containing the ordered variable list.
            study_config: Parsed study.yaml dict.
            output_dir:   Directory where the CSV file will be written.

        Returns:
            Path of the written CSV file.

        Raises:
            DatasetGenerationError: If record_count is invalid, any record
                                    fails to build, or the CSV cannot be written.
        """
        gen_cfg = _generation_cfg(study_config)
        record_count = gen_cfg.get("record_count", _DEFAULT_RECORD_COUNT)

        if not isinstance(record_count, int) or record_count < 1:
            raise DatasetGenerationError(
                f"generation.record_count must be a positive integer, "
                f"got {record_count!r}."
            )

        _log.info(
            "DatasetGenerator: starting domain=%s records=%d",
            domain_model.domain,
            record_count,
        )

        records = self._build_records(domain_model, study_config, record_count)
        csv_path = self._write_csv(domain_model, records, output_dir, gen_cfg)

        _log.info(
            "DatasetGenerator: completed domain=%s records=%d file=%s",
            domain_model.domain,
            len(records),
            csv_path,
        )
        return csv_path

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _build_records(
        self,
        domain_model: DomainModel,
        study_config: dict,
        record_count: int,
    ) -> list[dict[str, Any]]:
        """Build all records by calling RecordBuilder once per subject.

        Args:
            domain_model:  DomainModel for the target domain.
            study_config:  Parsed study.yaml dict.
            record_count:  Number of records to generate.

        Returns:
            List of record dicts, one per subject.

        Raises:
            DatasetGenerationError: Propagated from RecordBuilder.
        """
        records: list[dict[str, Any]] = []
        for subject_num in range(1, record_count + 1):
            try:
                record = self._builder.build(domain_model, study_config, subject_num)
            except DatasetGenerationError:
                raise
            except Exception as exc:
                raise DatasetGenerationError(
                    f"Unexpected error building record {subject_num} "
                    f"for domain '{domain_model.domain}': {exc}"
                ) from exc
            records.append(record)
            _log.debug(
                "DatasetGenerator: built record %d/%d for domain=%s",
                subject_num,
                record_count,
                domain_model.domain,
            )
        return records

    @staticmethod
    def _write_csv(
        domain_model: DomainModel,
        records: list[dict[str, Any]],
        output_dir: Path,
        gen_cfg: dict,
    ) -> Path:
        """Write records to a CSV file and return its path.

        Args:
            domain_model: DomainModel — provides domain name for the file name.
            records:      List of record dicts to write.
            output_dir:   Target directory.
            gen_cfg:      generation sub-dict from study_config.

        Returns:
            Path of the written CSV file.

        Raises:
            DatasetGenerationError: If the file cannot be written.
        """
        ensure_dir(output_dir)
        csv_path = output_dir / f"{domain_model.domain}.csv"
        delimiter = gen_cfg.get("csv_delimiter", _DEFAULT_DELIMITER)
        encoding = gen_cfg.get("encoding", _DEFAULT_ENCODING)
        null_repr = gen_cfg.get("null_representation", _DEFAULT_NULL)
        fieldnames = domain_model.variable_names

        try:
            with csv_path.open("w", newline="", encoding=encoding) as fh:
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
                f"Failed to write CSV for domain '{domain_model.domain}' "
                f"to '{csv_path}': {exc}"
            ) from exc

        _log.debug("DatasetGenerator: wrote %s", csv_path)
        return csv_path
