"""Focused tests for pipeline execution timing logs."""

from pathlib import Path
from unittest.mock import patch

import pytest

from dataset_generation.utils.exceptions import FrameworkError


def test_timer_uses_perf_counter_and_two_decimal_places():
    from utils.logger import Timer

    messages: list[str] = []

    with patch("utils.logger.time.perf_counter", side_effect=[10.0, 10.184]):
        with Timer("DM dataset generated", log=messages.append):
            pass

    assert messages == ["DM dataset generated in 0.18 sec"]


def test_timer_logs_and_propagates_failure():
    from utils.logger import Timer

    messages: list[str] = []

    with patch("utils.logger.time.perf_counter", side_effect=[4.0, 4.42]):
        with pytest.raises(RuntimeError, match="generation failed"):
            with Timer("AE dataset generated", log=messages.append):
                raise RuntimeError("generation failed")

    assert messages == ["AE dataset generated in 0.42 sec"]


def test_main_logs_total_stage_timings_on_success():
    import main

    with patch("main.ValidDatasetPipeline.run", return_value=Path("valid.csv")):
        with patch(
            "main.InvalidDatasetPipeline.run", return_value=Path("invalid.csv")
        ):
            with patch("utils.logger.info") as log:
                assert main.main() == 0

    messages = [call.args[0] for call in log.call_args_list]
    assert any(
        message.startswith("Valid dataset generation completed in ")
        for message in messages
    )
    assert any(
        message.startswith("Invalid dataset generation completed in ")
        for message in messages
    )
    assert any(
        message.startswith("Total pipeline completed in ")
        for message in messages
    )


def test_main_logs_stage_and_pipeline_timings_on_failure():
    import main

    with patch(
        "main.ValidDatasetPipeline.run",
        side_effect=FrameworkError("failed"),
    ):
        with patch("utils.logger.info") as log:
            assert main.main() == 1

    messages = [call.args[0] for call in log.call_args_list]
    assert any(
        message.startswith("Valid dataset generation completed in ")
        for message in messages
    )
    assert any(
        message.startswith("Total pipeline completed in ")
        for message in messages
    )
