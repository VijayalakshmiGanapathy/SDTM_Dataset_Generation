"""Tests for high-resolution execution timing."""

import logging

import pytest

from shacl_validator.core.timer import ExecutionTimer


def test_timer_logs_two_decimal_elapsed_time(caplog):
    clock = iter((1.0, 1.126)).__next__
    logger = logging.getLogger("test.shacl.timer")

    with caplog.at_level(logging.INFO, logger=logger.name):
        with ExecutionTimer("Validation", logger=logger, clock=clock) as timer:
            pass

    assert timer.elapsed == pytest.approx(0.126)
    assert any("0.13 sec" in record.message for record in caplog.records)


def test_timer_does_not_suppress_exceptions():
    logger = logging.getLogger("test.shacl.timer.failure")

    with pytest.raises(ValueError, match="failure"):
        with ExecutionTimer("Validation", logger=logger):
            raise ValueError("failure")
