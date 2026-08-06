"""
Unit tests for dataset_generation/record_builder.py.

Covers:
    Happy path:
        - Returns a dict with one key per variable in DomainModel.
        - Key order matches DomainModel.variables order.
        - ValueFactory is called once per variable with correct arguments.
        - Works for a single-variable DomainModel.
        - Works for a multi-variable DomainModel.
        - Different subject_num values produce independent records.

    Negative / exception cases:
        - Empty DomainModel.variables raises DatasetGenerationError.
        - DatasetGenerationError from ValueFactory propagates unchanged.
        - Unexpected exception from ValueFactory is wrapped in DatasetGenerationError.

    Logging:
        - Debug log is emitted before generation starts.
        - Info log is emitted after successful record completion.
        - No info log is emitted when generation fails.
"""

import logging
import pytest
from unittest.mock import MagicMock, call, patch

from dataset_generation.core.record_builder import RecordBuilder
from dataset_generation.core.value_factory import ValueFactory
from dataset_generation.models.domain_model import DomainModel
from dataset_generation.models.variable import SDTMVariable
from dataset_generation.utils.exceptions import DatasetGenerationError
from dataset_generation.tests.conftest import make_variable


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_domain_model(variables: list[SDTMVariable], domain: str = "DM") -> DomainModel:
    return DomainModel(domain=domain, variables=tuple(variables))


def _make_factory(*return_values) -> MagicMock:
    """Return a mock ValueFactory whose generate_value returns values in order."""
    factory = MagicMock(spec=ValueFactory)
    factory.generate_value.side_effect = list(return_values)
    return factory


# ---------------------------------------------------------------------------
# Happy path
# ---------------------------------------------------------------------------

class TestBuildHappyPath:
    def test_returns_dict(self, study_config):
        """build() returns a dict."""
        factory = _make_factory("CDISC001")
        model = _make_domain_model([make_variable("STUDYID")])
        result = RecordBuilder(factory).build(model, study_config, 1)
        assert isinstance(result, dict)

    def test_single_variable_record(self, study_config):
        """Single-variable DomainModel produces a one-key dict."""
        factory = _make_factory("CDISC001")
        model = _make_domain_model([make_variable("STUDYID")])
        result = RecordBuilder(factory).build(model, study_config, 1)
        assert result == {"STUDYID": "CDISC001"}

    def test_multi_variable_record_keys(self, study_config):
        """All variable names appear as keys in the returned dict."""
        variables = [make_variable("STUDYID"), make_variable("DOMAIN"), make_variable("USUBJID")]
        factory = _make_factory("CDISC001", "DM", "CDISC001-0001")
        model = _make_domain_model(variables)
        result = RecordBuilder(factory).build(model, study_config, 1)
        assert list(result.keys()) == ["STUDYID", "DOMAIN", "USUBJID"]

    def test_multi_variable_record_values(self, study_config):
        """Generated values are stored under the correct variable name keys."""
        variables = [make_variable("STUDYID"), make_variable("DOMAIN")]
        factory = _make_factory("CDISC001", "DM")
        model = _make_domain_model(variables)
        result = RecordBuilder(factory).build(model, study_config, 1)
        assert result["STUDYID"] == "CDISC001"
        assert result["DOMAIN"] == "DM"

    def test_key_order_matches_variable_order(self, study_config):
        """Output dict key order matches DomainModel.variables order."""
        variables = [make_variable("AGE", data_type="Num"), make_variable("SEX"), make_variable("RACE")]
        factory = _make_factory(42, "M", "WHITE")
        model = _make_domain_model(variables)
        result = RecordBuilder(factory).build(model, study_config, 1)
        assert list(result.keys()) == ["AGE", "SEX", "RACE"]

    def test_column_count_matches_variable_count(self, study_config):
        """Number of keys in the record equals the number of variables."""
        variables = [make_variable(f"VAR{i}") for i in range(5)]
        factory = _make_factory(*[f"val{i}" for i in range(5)])
        model = _make_domain_model(variables)
        result = RecordBuilder(factory).build(model, study_config, 1)
        assert len(result) == 5

    def test_factory_called_once_per_variable(self, study_config):
        """ValueFactory.generate_value is called exactly once per variable."""
        variables = [make_variable("STUDYID"), make_variable("DOMAIN")]
        factory = _make_factory("CDISC001", "DM")
        model = _make_domain_model(variables)
        RecordBuilder(factory).build(model, study_config, 1)
        assert factory.generate_value.call_count == 2

    def test_factory_receives_correct_arguments(self, study_config):
        """generate_value is called with (variable, study_config, domain, subject_num)."""
        var = make_variable("STUDYID")
        factory = _make_factory("CDISC001")
        model = _make_domain_model([var], domain="DM")
        RecordBuilder(factory).build(model, study_config, 7)
        factory.generate_value.assert_called_once_with(var, study_config, "DM", 7)

    def test_domain_forwarded_from_domain_model(self, study_config):
        """The domain argument passed to generate_value comes from DomainModel.domain."""
        var = make_variable("STUDYID", domain="AE")
        factory = _make_factory("CDISC001")
        model = _make_domain_model([var], domain="AE")
        RecordBuilder(factory).build(model, study_config, 1)
        _, _, forwarded_domain, _ = factory.generate_value.call_args.args
        assert forwarded_domain == "AE"

    def test_different_subject_nums_produce_independent_calls(self, study_config):
        """subject_num is forwarded correctly for each call."""
        var = make_variable("STUDYID")
        factory = _make_factory("CDISC001", "CDISC001")
        model = _make_domain_model([var])
        builder = RecordBuilder(factory)
        builder.build(model, study_config, 1)
        builder.build(model, study_config, 2)
        subject_nums = [c.args[3] for c in factory.generate_value.call_args_list]
        assert subject_nums == [1, 2]

    def test_default_factory_is_created_when_none_supplied(self, study_config):
        """RecordBuilder creates its own ValueFactory when none is provided."""
        builder = RecordBuilder()
        assert isinstance(builder._factory, ValueFactory)

    def test_real_factory_dm_record(self, study_config):
        """Integration smoke test: real ValueFactory builds a DM-like record."""
        variables = [
            make_variable("STUDYID"),
            make_variable("DOMAIN"),
            make_variable("USUBJID"),
            make_variable("AGE", data_type="Num"),
            make_variable("SEX", codelist="SEX"),
        ]
        model = _make_domain_model(variables, domain="DM")
        result = RecordBuilder().build(model, study_config, 1)
        assert result["STUDYID"] == "CDISC001"
        assert result["DOMAIN"] == "DM"
        assert result["USUBJID"].startswith("CDISC001-")
        assert 18 <= result["AGE"] <= 75
        assert result["SEX"] in ["M", "F", "U"]


# ---------------------------------------------------------------------------
# Negative / exception cases
# ---------------------------------------------------------------------------

class TestBuildErrors:
    def test_empty_variables_raises_dataset_generation_error(self, study_config):
        """DomainModel with no variables raises DatasetGenerationError."""
        model = _make_domain_model([])
        with pytest.raises(DatasetGenerationError, match="no variables"):
            RecordBuilder().build(model, study_config, 1)

    def test_error_message_contains_domain_name(self, study_config):
        """DatasetGenerationError message includes the domain name."""
        model = _make_domain_model([], domain="VS")
        with pytest.raises(DatasetGenerationError, match="VS"):
            RecordBuilder().build(model, study_config, 1)

    def test_dataset_generation_error_from_factory_propagates(self, study_config):
        """DatasetGenerationError raised by ValueFactory propagates unchanged."""
        factory = MagicMock(spec=ValueFactory)
        factory.generate_value.side_effect = DatasetGenerationError("no generator matched")
        model = _make_domain_model([make_variable("STUDYID")])
        with pytest.raises(DatasetGenerationError, match="no generator matched"):
            RecordBuilder(factory).build(model, study_config, 1)

    def test_unexpected_exception_from_factory_is_wrapped(self, study_config):
        """Unexpected exceptions from ValueFactory are wrapped in DatasetGenerationError."""
        factory = MagicMock(spec=ValueFactory)
        factory.generate_value.side_effect = RuntimeError("unexpected")
        model = _make_domain_model([make_variable("STUDYID")])
        with pytest.raises(DatasetGenerationError, match="DM.STUDYID"):
            RecordBuilder(factory).build(model, study_config, 1)

    def test_wrapped_exception_preserves_cause(self, study_config):
        """Wrapped DatasetGenerationError chains the original exception."""
        factory = MagicMock(spec=ValueFactory)
        original = RuntimeError("root cause")
        factory.generate_value.side_effect = original
        model = _make_domain_model([make_variable("STUDYID")])
        with pytest.raises(DatasetGenerationError) as exc_info:
            RecordBuilder(factory).build(model, study_config, 1)
        assert exc_info.value.__cause__ is original

    def test_failure_on_second_variable_partial_record_not_returned(self, study_config):
        """When generation fails mid-record, no partial dict is returned."""
        factory = MagicMock(spec=ValueFactory)
        factory.generate_value.side_effect = ["CDISC001", RuntimeError("boom")]
        variables = [make_variable("STUDYID"), make_variable("DOMAIN")]
        model = _make_domain_model(variables)
        with pytest.raises(DatasetGenerationError):
            RecordBuilder(factory).build(model, study_config, 1)


# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------

class TestBuildLogging:
    def test_debug_log_emitted_before_generation(self, study_config, caplog):
        """A DEBUG log is emitted at the start of build()."""
        factory = _make_factory("CDISC001")
        model = _make_domain_model([make_variable("STUDYID")])
        with caplog.at_level(logging.DEBUG, logger="dataset_generation.core.record_builder"):
            RecordBuilder(factory).build(model, study_config, 1)
        assert any("building record" in r.message for r in caplog.records)

    def test_info_log_emitted_after_success(self, study_config, caplog):
        """An INFO log is emitted after a record is successfully built."""
        factory = _make_factory("CDISC001")
        model = _make_domain_model([make_variable("STUDYID")])
        with caplog.at_level(logging.INFO, logger="dataset_generation.core.record_builder"):
            RecordBuilder(factory).build(model, study_config, 1)
        assert any("completed record" in r.message for r in caplog.records)

    def test_info_log_contains_domain_and_subject(self, study_config, caplog):
        """The INFO completion log includes domain name and subject number."""
        factory = _make_factory("CDISC001")
        model = _make_domain_model([make_variable("STUDYID")], domain="DM")
        with caplog.at_level(logging.INFO, logger="dataset_generation.core.record_builder"):
            RecordBuilder(factory).build(model, study_config, 3)
        completion = next(r for r in caplog.records if "completed record" in r.message)
        assert "DM" in completion.message
        assert "3" in completion.message

    def test_no_info_log_when_empty_variables(self, study_config, caplog):
        """No INFO completion log is emitted when build raises due to empty variables."""
        model = _make_domain_model([])
        with caplog.at_level(logging.INFO, logger="dataset_generation.core.record_builder"):
            with pytest.raises(DatasetGenerationError):
                RecordBuilder().build(model, study_config, 1)
        assert not any("completed record" in r.message for r in caplog.records)
