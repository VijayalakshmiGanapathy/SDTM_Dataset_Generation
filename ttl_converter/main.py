"""Command-line entry point for standalone TTL conversion."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ttl_converter.core.converter import TTLConverter
from ttl_converter.core.logger import configure_logging
from ttl_converter.core.timer import ExecutionTimer
from ttl_converter.exceptions import TTLConverterError
from ttl_converter.settings import ConverterSettings


def build_parser() -> argparse.ArgumentParser:
    """Build the converter command-line parser."""
    parser = argparse.ArgumentParser(
        description="Convert an SDTM CSV folder into one Turtle file."
    )
    parser.add_argument(
        "input_folder",
        type=Path,
        help="Folder named <rule_id>_Valid or <rule_id>_Invalid.",
    )
    return parser


def run(input_folder: Path, settings: ConverterSettings | None = None) -> int:
    """Configure and run conversion, returning a process status code."""
    configuration = settings or ConverterSettings.default()
    logger = configure_logging(configuration.log_path)
    try:
        configuration.validate()
        logger.info("TTL conversion execution started: %s", input_folder)
        with ExecutionTimer("Total execution", logger=logger):
            result = TTLConverter(settings=configuration, logger=logger).convert(
                input_folder
            )
        logger.info(
            "TTL conversion execution ended: datasets=%d rows=%d "
            "triples=%d output=%s",
            len(result.converted_domains), result.row_count,
            result.triple_count, result.output_path,
        )
        return 0
    except TTLConverterError as exc:
        logger.error("TTL conversion failed: %s", exc)
        return 1


def main(argv: list[str] | None = None) -> int:
    """Parse command-line arguments and execute conversion."""
    args = build_parser().parse_args(argv)
    return run(args.input_folder)


if __name__ == "__main__":
    raise SystemExit(main())
