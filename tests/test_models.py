"""
Unit tests for all models in the models/ package.

Covers:
    ValidationRule  — construction, immutability, field validation
    SDTMVariable    — construction, immutability, qualified_name property
    TestScenario    — construction, dataset_type validation, is_valid property
    ValidationResult — construction, passed/violation_count properties
    DomainDataset   — construction, label property
    models/__init__ — all models importable from package root
"""

from pathlib import Path

import pytest


# ===========================================================================
# ValidationRule
# ===========================================================================

class TestValidationRule:
    def _make(self, **kwargs):
        from models.rule import ValidationRule
        defaults = dict(
            rule_id="SD0002",
            description="NULL value in Required variable",
            domains=["DM", "AE"],
            variables=["STUDYID", "USUBJID"],
            shacl_file=Path("SD0002.ttl"),
            expected_behavior="Violation raised for NULL Required variable",
        )
        defaults.update(kwargs)
        return ValidationRule(**defaults)

    def test_construction(self):
        rule = self._make()
        assert rule.rule_id == "SD0002"
        assert rule.description == "NULL value in Required variable"
        assert rule.domains == ["DM", "AE"]
        assert rule.variables == ["STUDYID", "USUBJID"]

    def test_immutable(self):
        rule = self._make()
        with pytest.raises((AttributeError, TypeError)):
            rule.rule_id = "SD0003"  # type: ignore[misc]

    def test_default_domains_is_empty_list(self):
        from models.rule import ValidationRule
        rule = ValidationRule(rule_id="SD0002", description="desc")
        assert rule.domains == []

    def test_default_variables_is_empty_list(self):
        from models.rule import ValidationRule
        rule = ValidationRule(rule_id="SD0002", description="desc")
        assert rule.variables == []

    def test_default_shacl_file_is_empty_path(self):
        from models.rule import ValidationRule
        rule = ValidationRule(rule_id="SD0002", description="desc")
        assert rule.shacl_file == Path()

    def test_empty_rule_id_raises(self):
        with pytest.raises(ValueError, match="rule_id"):
            self._make(rule_id="")

    def test_blank_rule_id_raises(self):
        with pytest.raises(ValueError, match="rule_id"):
            self._make(rule_id="   ")

    def test_empty_description_raises(self):
        with pytest.raises(ValueError, match="description"):
            self._make(description="")

    def test_equality(self):
        assert self._make() == self._make()

    def test_inequality_different_rule_id(self):
        assert self._make(rule_id="SD0002") != self._make(rule_id="SD0003",
                                                           description="other")


# ===========================================================================
# SDTMVariable
# ===========================================================================

class TestSDTMVariable:
    def _make(self, **kwargs):
        from models.variable import SDTMVariable
        defaults = dict(
            domain="DM",
            name="STUDYID",
            label="Study Identifier",
            data_type="Char",
            required=True,
        )
        defaults.update(kwargs)
        return SDTMVariable(**defaults)

    def test_construction(self):
        var = self._make()
        assert var.domain == "DM"
        assert var.name == "STUDYID"
        assert var.label == "Study Identifier"
        assert var.data_type == "Char"
        assert var.required is True

    def test_immutable(self):
        var = self._make()
        with pytest.raises((AttributeError, TypeError)):
            var.name = "DOMAIN"  # type: ignore[misc]

    def test_default_required_is_false(self):
        from models.variable import SDTMVariable
        var = SDTMVariable(domain="DM", name="DMDTC", label="Date", data_type="Char")
        assert var.required is False

    def test_qualified_name(self):
        var = self._make(domain="AE", name="AETERM")
        assert var.qualified_name == "AE.AETERM"

    def test_empty_domain_raises(self):
        with pytest.raises(ValueError, match="domain"):
            self._make(domain="")

    def test_blank_domain_raises(self):
        with pytest.raises(ValueError, match="domain"):
            self._make(domain="  ")

    def test_empty_name_raises(self):
        with pytest.raises(ValueError, match="name"):
            self._make(name="")

    def test_equality(self):
        assert self._make() == self._make()

    def test_inequality_different_domain(self):
        assert self._make(domain="DM") != self._make(domain="AE")


# ===========================================================================
# TestScenario
# ===========================================================================

class TestTestScenario:
    def _make(self, **kwargs):
        from models.scenario import TestScenario
        defaults = dict(
            scenario_id="SD0002_DM_STUDYID_INVALID",
            rule_id="SD0002",
            domain="DM",
            variable="STUDYID",
            dataset_type="INVALID",
            description="STUDYID is NULL — should trigger violation",
            expected_result="FAIL",
            test_value=None,
        )
        defaults.update(kwargs)
        return TestScenario(**defaults)

    def test_construction(self):
        s = self._make()
        assert s.scenario_id == "SD0002_DM_STUDYID_INVALID"
        assert s.rule_id == "SD0002"
        assert s.domain == "DM"
        assert s.variable == "STUDYID"
        assert s.dataset_type == "INVALID"
        assert s.expected_result == "FAIL"
        assert s.test_value is None

    def test_immutable(self):
        s = self._make()
        with pytest.raises((AttributeError, TypeError)):
            s.dataset_type = "VALID"  # type: ignore[misc]

    def test_is_valid_false_for_invalid(self):
        assert self._make(dataset_type="INVALID").is_valid is False

    def test_is_valid_true_for_valid(self):
        assert self._make(dataset_type="VALID", expected_result="PASS").is_valid is True

    def test_test_value_can_be_string(self):
        s = self._make(test_value="STUDY001")
        assert s.test_value == "STUDY001"

    def test_invalid_dataset_type_raises(self):
        with pytest.raises(ValueError, match="dataset_type"):
            self._make(dataset_type="UNKNOWN")

    def test_equality(self):
        assert self._make() == self._make()

    def test_inequality_different_type(self):
        a = self._make(dataset_type="VALID", expected_result="PASS")
        b = self._make(dataset_type="INVALID", expected_result="FAIL")
        assert a != b


# ===========================================================================
# ValidationResult
# ===========================================================================

class TestValidationResult:
    def _make(self, **kwargs):
        from models.validation_result import ValidationResult
        defaults = dict(
            rule_id="SD0002",
            dataset_type="INVALID",
            ttl_file="SD0002_INVALID.ttl",
            conforms=False,
            status="FAIL",
            messages=["NULL value in STUDYID", "NULL value in DOMAIN"],
            execution_time_s=1.23,
            report_path="data/output/SD0002/reports/SD0002_INVALID_shacl_report.ttl",
        )
        defaults.update(kwargs)
        return ValidationResult(**defaults)

    def test_construction(self):
        r = self._make()
        assert r.rule_id == "SD0002"
        assert r.dataset_type == "INVALID"
        assert r.ttl_file == "SD0002_INVALID.ttl"
        assert r.conforms is False
        assert r.status == "FAIL"

    def test_immutable(self):
        r = self._make()
        with pytest.raises((AttributeError, TypeError)):
            r.status = "PASS"  # type: ignore[misc]

    def test_passed_false_when_fail(self):
        assert self._make(status="FAIL").passed is False

    def test_passed_true_when_pass(self):
        assert self._make(status="PASS", conforms=True).passed is True

    def test_violation_count(self):
        r = self._make(messages=["msg1", "msg2", "msg3"])
        assert r.violation_count == 3

    def test_violation_count_zero_when_no_messages(self):
        r = self._make(messages=[])
        assert r.violation_count == 0

    def test_default_messages_is_empty_list(self):
        from models.validation_result import ValidationResult
        r = ValidationResult(
            rule_id="SD0002", dataset_type="VALID",
            ttl_file="SD0002_VALID.ttl", conforms=True, status="PASS"
        )
        assert r.messages == []

    def test_default_execution_time_is_none(self):
        from models.validation_result import ValidationResult
        r = ValidationResult(
            rule_id="SD0002", dataset_type="VALID",
            ttl_file="SD0002_VALID.ttl", conforms=True, status="PASS"
        )
        assert r.execution_time_s is None

    def test_default_report_path_is_empty_string(self):
        from models.validation_result import ValidationResult
        r = ValidationResult(
            rule_id="SD0002", dataset_type="VALID",
            ttl_file="SD0002_VALID.ttl", conforms=True, status="PASS"
        )
        assert r.report_path == ""

    def test_equality(self):
        assert self._make() == self._make()


# ===========================================================================
# DomainDataset
# ===========================================================================

class TestDomainDataset:
    def _make(self, **kwargs):
        from models.domain_dataset import DomainDataset
        defaults = dict(
            rule_id="SD0002",
            dataset_type="VALID",
            csv_dir=Path("data/output/SD0002/SD0002_VALID"),
            ttl_file=Path("data/output/SD0002/ttl/SD0002_VALID.ttl"),
        )
        defaults.update(kwargs)
        return DomainDataset(**defaults)

    def test_construction(self):
        d = self._make()
        assert d.rule_id == "SD0002"
        assert d.dataset_type == "VALID"
        assert d.csv_dir == Path("data/output/SD0002/SD0002_VALID")
        assert d.ttl_file == Path("data/output/SD0002/ttl/SD0002_VALID.ttl")

    def test_immutable(self):
        d = self._make()
        with pytest.raises((AttributeError, TypeError)):
            d.dataset_type = "INVALID"  # type: ignore[misc]

    def test_label_valid(self):
        assert self._make(dataset_type="VALID").label == "SD0002 VALID"

    def test_label_invalid(self):
        assert self._make(dataset_type="INVALID").label == "SD0002 INVALID"

    def test_equality(self):
        assert self._make() == self._make()

    def test_inequality_different_type(self):
        a = self._make(dataset_type="VALID",
                       csv_dir=Path("data/output/SD0002/SD0002_VALID"),
                       ttl_file=Path("data/output/SD0002/ttl/SD0002_VALID.ttl"))
        b = self._make(dataset_type="INVALID",
                       csv_dir=Path("data/output/SD0002/SD0002_INVALID"),
                       ttl_file=Path("data/output/SD0002/ttl/SD0002_INVALID.ttl"))
        assert a != b


# ===========================================================================
# models/__init__.py — package-level imports
# ===========================================================================

class TestModelsPackageImports:
    def test_all_models_importable_from_package(self):
        from models import (
            DomainDataset,
            SDTMVariable,
            TestScenario,
            ValidationResult,
            ValidationRule,
        )
        assert all([ValidationRule, SDTMVariable, TestScenario,
                    ValidationResult, DomainDataset])

    def test_all_exports_in_dunder_all(self):
        import models
        for name in ["ValidationRule", "SDTMVariable", "TestScenario",
                     "ValidationResult", "DomainDataset"]:
            assert name in models.__all__
