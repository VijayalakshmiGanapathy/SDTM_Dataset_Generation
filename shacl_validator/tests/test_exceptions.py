"""Tests for the validator exception hierarchy."""

import pytest

from shacl_validator.exceptions import (
    ConfigurationError,
    DataGraphLoadError,
    ReportWriteError,
    ShaclValidatorError,
    ShapesGraphLoadError,
    ValidationError,
)


@pytest.mark.parametrize(
    "error_type",
    [
        ConfigurationError,
        DataGraphLoadError,
        ShapesGraphLoadError,
        ValidationError,
        ReportWriteError,
    ],
)
def test_specific_errors_share_framework_base(error_type):
    assert issubclass(error_type, ShaclValidatorError)
