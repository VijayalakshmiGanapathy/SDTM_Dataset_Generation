"""Focused tests for the configured representative MedDRA record repository."""

from dataset_generation.config.terminology.providers import (
    HierarchicalTerminologyProvider,
    TerminologyProviderRegistry,
)
from dataset_generation.config.terminology.repository import TerminologyRepository


def test_loads_complete_representative_hierarchy_records():
    records = TerminologyRepository().load_records("MedDRA")

    assert records is not None
    assert len(records) == 3
    assert set(records[0]) == {
        "llt", "llt_code", "pt", "pt_code", "hlt", "hlt_code",
        "hlgt", "hlgt_code", "soc", "soc_code",
    }
    assert records[1]["pt"] == "Dyspnoea"
    assert records[1]["soc_code"] == "10038738"


def test_repository_records_are_available_through_hierarchical_provider():
    repository = TerminologyRepository()
    provider = HierarchicalTerminologyProvider.from_repository(repository, ["MedDRA"])
    registry = TerminologyProviderRegistry.with_defaults()
    registry.register(provider)

    record = registry.resolve_record("MedDRA", repository.get_definition("MedDRA"), {}, 2)

    assert record == {
        "llt": "Hypoalbuminaemia",
        "llt_code": None,
        "pt": "Hypoalbuminaemia",
        "pt_code": "10020944",
        "hlt": "Protein metabolism disorders",
        "hlt_code": "10060816",
        "hlgt": "Protein and amino acid metabolism disorders",
        "hlgt_code": "10067088",
        "soc": "Metabolism and nutrition disorders",
        "soc_code": "10027433",
    }
