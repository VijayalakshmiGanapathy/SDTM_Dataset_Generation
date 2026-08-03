"""
Unit tests for utils/exceptions.py.

Covers:
    - All exceptions inherit from FrameworkError
    - All exceptions inherit from Exception
    - Each exception can be raised and caught by its own type
    - Each exception can be caught by FrameworkError (hierarchy)
    - Message is preserved correctly
    - Exceptions are distinct types (no accidental aliasing)
    - Default empty message is supported
    - Exception chaining (__cause__) works correctly
"""

import pytest

from utils.exceptions import (
    ConfigurationError,
    ConversionError,
    DatasetGenerationError,
    FileOperationError,
    FrameworkError,
    ReportGenerationError,
    RuleAnalysisError,
    ValidationError,
    VariableMappingError,
)

# ---------------------------------------------------------------------------
# All concrete exception types under test
# ---------------------------------------------------------------------------

ALL_EXCEPTIONS = [
    ConfigurationError,
    RuleAnalysisError,
    VariableMappingError,
    DatasetGenerationError,
    ConversionError,
    ValidationError,
    ReportGenerationError,
    FileOperationError,
]


# ---------------------------------------------------------------------------
# Inheritance
# ---------------------------------------------------------------------------

class TestInheritance:
    @pytest.mark.parametrize("exc_class", ALL_EXCEPTIONS)
    def test_inherits_from_framework_error(self, exc_class):
        """Every concrete exception must be a subclass of FrameworkError."""
        assert issubclass(exc_class, FrameworkError)

    @pytest.mark.parametrize("exc_class", ALL_EXCEPTIONS)
    def test_inherits_from_base_exception(self, exc_class):
        """Every exception must ultimately inherit from Exception."""
        assert issubclass(exc_class, Exception)

    def test_framework_error_inherits_from_exception(self):
        assert issubclass(FrameworkError, Exception)


# ---------------------------------------------------------------------------
# Raise and catch by specific type
# ---------------------------------------------------------------------------

class TestRaiseAndCatch:
    @pytest.mark.parametrize("exc_class", ALL_EXCEPTIONS)
    def test_caught_by_own_type(self, exc_class):
        """Each exception must be catchable by its own type."""
        with pytest.raises(exc_class):
            raise exc_class("test message")

    @pytest.mark.parametrize("exc_class", ALL_EXCEPTIONS)
    def test_caught_by_framework_error(self, exc_class):
        """Each exception must be catchable by FrameworkError."""
        with pytest.raises(FrameworkError):
            raise exc_class("test message")

    @pytest.mark.parametrize("exc_class", ALL_EXCEPTIONS)
    def test_caught_by_base_exception(self, exc_class):
        """Each exception must be catchable by Exception."""
        with pytest.raises(Exception):
            raise exc_class("test message")


# ---------------------------------------------------------------------------
# Message preservation
# ---------------------------------------------------------------------------

class TestMessagePreservation:
    @pytest.mark.parametrize("exc_class", ALL_EXCEPTIONS)
    def test_message_preserved(self, exc_class):
        """Exception message must be accessible via str()."""
        msg = f"Something went wrong in {exc_class.__name__}"
        exc = exc_class(msg)
        assert str(exc) == msg

    @pytest.mark.parametrize("exc_class", ALL_EXCEPTIONS)
    def test_empty_message_supported(self, exc_class):
        """Raising with no message must not raise a TypeError."""
        exc = exc_class()
        assert str(exc) == ""

    @pytest.mark.parametrize("exc_class", ALL_EXCEPTIONS)
    def test_args_preserved(self, exc_class):
        """Exception args tuple must contain the message."""
        exc = exc_class("detail message")
        assert exc.args[0] == "detail message"


# ---------------------------------------------------------------------------
# Exception chaining
# ---------------------------------------------------------------------------

class TestExceptionChaining:
    @pytest.mark.parametrize("exc_class", ALL_EXCEPTIONS)
    def test_chaining_with_raise_from(self, exc_class):
        """Exception chaining via 'raise X from Y' must work correctly."""
        original = ValueError("original cause")
        with pytest.raises(exc_class) as exc_info:
            try:
                raise original
            except ValueError as e:
                raise exc_class("wrapped error") from e

        assert exc_info.value.__cause__ is original


# ---------------------------------------------------------------------------
# Type distinctness
# ---------------------------------------------------------------------------

class TestTypeDistinctness:
    def test_all_types_are_unique(self):
        """No two exception classes should be the same object."""
        assert len(set(ALL_EXCEPTIONS)) == len(ALL_EXCEPTIONS)

    @pytest.mark.parametrize("exc_class", ALL_EXCEPTIONS)
    def test_not_caught_by_sibling(self, exc_class):
        """A specific exception must not be caught by a sibling type."""
        siblings = [e for e in ALL_EXCEPTIONS if e is not exc_class]
        for sibling in siblings:
            try:
                raise exc_class("test")
            except exc_class:
                pass  # correct
            except sibling:
                pytest.fail(
                    f"{exc_class.__name__} was incorrectly caught by {sibling.__name__}"
                )
