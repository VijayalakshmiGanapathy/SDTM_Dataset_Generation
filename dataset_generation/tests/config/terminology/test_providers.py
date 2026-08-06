"""Focused tests for the generic terminology provider framework."""

import pytest

from dataset_generation.config.terminology.providers import (
    BaseTerminologyProvider,
    HierarchicalTerminologyProvider,
    NullTerminologyProvider,
    TerminologyProviderRegistry,
)
from dataset_generation.config.terminology.repository import TerminologyDefinition


class TestNullTerminologyProvider:
    def test_returns_none_for_any_terminology(self):
        provider = NullTerminologyProvider()

        assert provider.can_resolve("UNRESOLVED", None, {})
        assert provider.resolve("UNRESOLVED", None, {}) is None


class TestTerminologyProviderRegistry:
    def test_default_registry_preserves_repository_values(self):
        definition = TerminologyDefinition(
            name="TEST",
            source="CDISC CT",
            values=("ONE", "TWO"),
        )

        result = TerminologyProviderRegistry.with_defaults().resolve("TEST", definition, {})

        assert result == ["ONE", "TWO"]

    def test_default_registry_resolves_study_config_path(self):
        definition = TerminologyDefinition(
            name="EPOCH",
            source="study_config",
            config_path="epochs",
        )

        result = TerminologyProviderRegistry.with_defaults().resolve(
            "EPOCH", definition, {"epochs": ["Screening", "Treatment"]}
        )

        assert result == ["Screening", "Treatment"]

    def test_dynamic_provider_is_registered_before_null_fallback(self):
        registry = TerminologyProviderRegistry.with_defaults()
        registry.register(_CustomProvider())

        assert registry.resolve("CUSTOM", None, {}) == ["CUSTOM-VALUE"]

    def test_rejects_objects_that_do_not_implement_provider_contract(self):
        with pytest.raises(TypeError, match="BaseTerminologyProvider"):
            TerminologyProviderRegistry().register(object())


class TestHierarchicalTerminologyProvider:
    def test_returns_one_complete_record_for_related_fields(self):
        provider = HierarchicalTerminologyProvider(
            {
                "EXAMPLE-HIERARCHY": [
                    {"term": "Term One", "term_code": "1001", "group": "Group A"},
                    {"term": "Term Two", "term_code": "1002", "group": "Group B"},
                ]
            }
        )
        registry = TerminologyProviderRegistry.with_defaults()
        registry.register(provider)

        record = registry.resolve_record("EXAMPLE-HIERARCHY", None, {}, record_index=1)

        assert record == {"term": "Term Two", "term_code": "1002", "group": "Group B"}

    def test_returns_independent_record_copies(self):
        provider = HierarchicalTerminologyProvider(
            {"EXAMPLE-HIERARCHY": [{"term": "Term One", "term_code": "1001"}]}
        )

        record = provider.resolve_record("EXAMPLE-HIERARCHY", None, {}, record_index=0)
        record["term"] = "Changed"

        assert provider.resolve_record("EXAMPLE-HIERARCHY", None, {}, record_index=0)["term"] == "Term One"

    def test_rejects_empty_record_collections(self):
        with pytest.raises(ValueError, match="non-empty mappings"):
            HierarchicalTerminologyProvider({"EXAMPLE-HIERARCHY": []})


class _CustomProvider(BaseTerminologyProvider):
    def can_resolve(self, codelist_name, definition, study_config):
        return codelist_name == "CUSTOM"

    def resolve(self, codelist_name, definition, study_config):
        return ["CUSTOM-VALUE"]
