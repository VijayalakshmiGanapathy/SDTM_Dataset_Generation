"""High-resolution timing support for SHACL validation stages."""

from __future__ import annotations

import logging
import time
from types import TracebackType
from typing import Callable

from shacl_validator.core.logger import get_logger


class ExecutionTimer:
    """Measure a stage using ``time.perf_counter`` and log its duration."""

    def __init__(
        self,
        label: str,
        logger: logging.Logger | None = None,
        clock: Callable[[], float] = time.perf_counter,
    ) -> None:
        self.label = label
        self.elapsed: float | None = None
        self._logger = logger or get_logger("timer")
        self._clock = clock
        self._started_at: float | None = None

    def __enter__(self) -> "ExecutionTimer":
        self._started_at = self._clock()
        self._logger.info("Starting %s", self.label)
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: TracebackType | None,
    ) -> bool:
        if self._started_at is None:
            raise RuntimeError("Timer was not started.")
        self.elapsed = self._clock() - self._started_at
        level = logging.ERROR if exc_type is not None else logging.INFO
        self._logger.log(
            level,
            "%s completed in %.2f sec",
            self.label,
            self.elapsed,
        )
        return False
