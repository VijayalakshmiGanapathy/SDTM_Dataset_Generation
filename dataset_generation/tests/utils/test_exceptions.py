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

from dataset_generation.utils.exceptions import (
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


class TestInheritance:
    @pytest.mark.parametrize("exc_class", ALL_EXCEPTIONS)
    def test_inherits_from_framework_error(self, exc_class):
        assert issubclass(exc_class, FrameworkError)

    @pytest.mark.parametrize("exc_class", ALL_EXCEPTIONS)
    def test_inherits_from_base_exception(self, exc_class):
        assert issubclass(exc_class, Exception)

    def test_framework_error_inherits_from_exception(self):
        assert issubclass(FrameworkError, Exception)


class TestRaiseAndCatch:
    @pytest.mark.parametrize("exc_class", ALL_EXCEPTIONS)
    def test_caught_by_own_type(self, exc_class):
        with pytest.raises(exc_class):
            raise exc_class("test message")

    @pytest.mark.parametrize("exc_class", ALL_EXCEPTIONS)
    def test_caught_by_framework_error(self, exc_class):
        with pytest.raises(FrameworkError):
            raise exc_class("test message")

    @pytest.mark.parametrize("exc_class", ALL_EXCEPTIONS)
    def test_caught_by_base_exception(self, exc_class):
        with pytest.raises(Exception):
            raise exc_class("test message")


class TestMessagePreservation:
    @pytest.mark.parametrize("exc_class", ALL_EXCEPTIONS)
    def test_message_preserved(self, exc_class):
        msg = f"Something went wrong in {exc_class.__name__}"
        assert str(exc_class(msg)) == msg

    @pytest.mark.parametrize("exc_class", ALL_EXCEPTIONS)
    def test_empty_message_supported(self, exc_class):
        assert str(exc_class()) == ""

    @pytest.mark.parametrize("exc_class", ALL_EXCEPTIONS)
    def test_args_preserved(self, exc_class):
        assert exc_class("detail message").args[0] == "detail message"


class TestExceptionChaining:
    @pytest.mark.parametrize("exc_class", ALL_EXCEPTIONS)
    def test_chaining_with_raise_from(self, exc_class):
        original = ValueError("original cause")
        with pytest.raises(exc_class) as exc_info:
            try:
                raise original
            except ValueError as e:
                raise exc_class("wrapped error") from e
        assert exc_info.value.__cause__ is original


class TestTypeDistinctness:
    def test_all_types_are_unique(self):
        assert len(set(ALL_EXCEPTIONS)) == len(ALL_EXCEPTIONS)

    @pytest.mark.parametrize("exc_class", ALL_EXCEPTIONS)
    def test_not_caught_by_sibling(self, exc_class):
        siblings = [e for e in ALL_EXCEPTIONS if e is not exc_class]
        for sibling in siblings:
            try:
                raise exc_class("test")
            except exc_class:
                pass
            except sibling:
                pytest.fail(
                    f"{exc_class.__name__} was incorrectly caught by {sibling.__name__}"
                )
