"""
DomainDataset model for the SDTM Test Dataset Generation Framework.

Purpose:
    Groups the dataset type, its CSV source folder, and its target Turtle
    file path into one typed object. Eliminates passing three separate
    values through every pipeline phase that touches a dataset.

Expected Input:  Constructed by core/pipeline.py using config/settings.py helpers.
Expected Output: Consumed by csv_generator, turtle_api_client,
                 shacl_validator, and result_verifier.
"""

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class DomainDataset:
    """Immutable container linking a dataset type to its file system paths.

    Attributes:
        rule_id:      FDA Validator rule identifier (e.g. 'SD0002').
        dataset_type: Dataset type label — 'VALID' or 'INVALID'.
        csv_dir:      Path to the folder containing all domain CSV files
                      for this dataset type
                      (e.g. data/output/SD0002/SD0002_VALID/).
        ttl_file:     Path to the single Turtle file the API will produce
                      from the entire csv_dir
                      (e.g. data/output/SD0002/ttl/SD0002_VALID.ttl).
    """

    rule_id: str
    dataset_type: str
    csv_dir: Path
    ttl_file: Path

    @property
    def label(self) -> str:
        """Return a short human-readable label for logging.

        Example: 'SD0002 VALID'
        """
        return f"{self.rule_id} {self.dataset_type}"
