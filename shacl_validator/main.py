"""Command-line entry point for standalone SHACL validation."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from shacl_validator.core.logger import configure_logging
from shacl_validator.core.timer import ExecutionTimer
from shacl_validator.core.validator import ShaclValidator
from shacl_validator.exceptions import ShaclValidatorError
from shacl_validator.settings import ValidatorSettings


def build_parser() -> argparse.ArgumentParser:
    """Create the command-line argument parser."""
    parser = argparse.ArgumentParser(
        description="Validate a generated RDF dataset against SHACL shapes."
    )
    parser.add_argument("rule_id", help="Rule identifier, for example SD0002.")
    parser.add_argument(
        "dataset_type",
        choices=("VALID", "INVALID", "valid", "invalid"),
        help="Generated dataset type to validate.",
    )
    return parser


def run(
    rule_id: str,
    dataset_type: str,
    settings: ValidatorSettings | None = None,
) -> int:
    """Run one validation and return a process-compatible status code."""
    configuration = settings or ValidatorSettings.default()
    logger = configure_logging(configuration.log_path)
    try:
        configuration.ensure_output_directories(rule_id)
        with ExecutionTimer("Total SHACL validator execution", logger=logger):
            result = ShaclValidator(
                settings=configuration,
                logger=logger,
            ).validate_rule(rule_id, dataset_type)
        logger.info(
            "Validation finished: conforms=%s report=%s",
            result.conforms,
            result.report_path,
        )
        return 0 if result.conforms else 2
    except ShaclValidatorError as exc:
        logger.error("Validation failed: %s", exc)
        return 1


def main(argv: list[str] | None = None) -> int:
    """Parse command-line arguments and run validation."""
    args = build_parser().parse_args(argv)
    return run(args.rule_id, args.dataset_type)


if __name__ == "__main__":
    raise SystemExit(main())
