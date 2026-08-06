"""
main.py — entry point for the SDTM Test Dataset Generation Framework.

Purpose:
    Runs both the valid and invalid dataset generation pipelines for the
    configured rule and domain, then reports the outcome.

Workflow:
    1. Start the run log header.
    2. Run ValidDatasetPipeline  → data/output/SD0002/SD0002_Valid/DM.csv
    3. Run InvalidDatasetPipeline → data/output/SD0002/SD0002_Invalid/DM.csv
    4. End the run log footer (COMPLETED or FAILED).

Usage:
    python main.py

Configuration:
    All runtime parameters are read from config/study/study.yaml and
    config/rules/sd0002.yaml.  Nothing is hardcoded in this file.
"""

import sys

from dataset_generation.pipeline import InvalidDatasetPipeline, ValidDatasetPipeline
from dataset_generation.utils.exceptions import FrameworkError
from dataset_generation.utils.logger import Timer, end_run, error, start_run, success

_RULE_ID: str = "SD0002"
_DOMAIN: str = "RELSPEC"


def main() -> int:
    """Run valid and invalid dataset generation pipelines.

    Returns:
        0 on success, 1 on failure.
    """
    start_run(_RULE_ID)

    with Timer("Total pipeline completed"):
        try:
            with Timer("Valid dataset generation completed"):
                valid_path = ValidDatasetPipeline().run(
                    rule_id=_RULE_ID, domain=_DOMAIN
                )
                success(f"Valid dataset written:   {valid_path}")

            with Timer("Invalid dataset generation completed"):
                invalid_path = InvalidDatasetPipeline().run(
                    rule_id=_RULE_ID, domain=_DOMAIN
                )
                success(f"Invalid dataset written: {invalid_path}")

            end_run(_RULE_ID, passed=True)
            return 0

        except FrameworkError as exc:
            error(f"Framework error: {exc}")
            end_run(_RULE_ID, passed=False)
            return 1

        except Exception as exc:  # noqa: BLE001
            error(f"Unexpected error: {exc}")
            end_run(_RULE_ID, passed=False)
            return 1


if __name__ == "__main__":
    sys.exit(main())
