"""Focused IS terminology, metadata, and pipeline tests."""

import csv
from datetime import datetime

from dataset_generation.config.terminology.repository import TerminologyRepository
from dataset_generation.generators.codelist_generator import CodelistGenerator
from dataset_generation.config.metadata.providers.yaml_provider import YamlMetadataProvider
from dataset_generation.pipeline import InvalidDatasetPipeline, ValidDatasetPipeline
from dataset_generation.tests.conftest import make_variable


def test_is_fields_resolve_from_one_configured_immunogenicity_record(study_config):
    generator = CodelistGenerator()
    records = TerminologyRepository().load_records("IMMUNOGENICITY TEST")
    mapping = {
        "ISGRPID": "group_identifier",
        "ISREFID": "reference_identifier",
        "ISTESTCD": "code",
        "ISTEST": "name",
        "ISTSTCND": "test_condition",
        "ISBDAGNT": "binding_agent",
        "ISTSTOPO": "operational_objective",
        "ISTSTDTL": "detail",
        "ISCAT": "category",
        "ISSCAT": "subcategory",
        "ISORRES": "original_result",
        "ISORRESU": "unit",
        "ISORNRLO": "original_lower_limit",
        "ISORNRHI": "original_upper_limit",
        "ISSTRESC": "standardized_result",
        "ISSTRESN": "standardized_numeric_result",
        "ISSTRESU": "unit",
        "ISSTNRLO": "standardized_lower_limit",
        "ISSTNRHI": "standardized_upper_limit",
        "ISNAM": "vendor",
        "ISSPEC": "specimen",
        "ISSPCCND": "specimen_condition",
        "ISMETHOD": "method",
    }
    for subject_num, record in enumerate(records, start=1):
        for variable_name, field_name in mapping.items():
            value = generator.generate(
                make_variable(variable_name, codelist="IMMUNOGENICITY TEST", domain="IS"),
                study_config,
                "IS",
                subject_num,
            )
            assert value == record[field_name]


def test_is_metadata_contains_immunogenicity_findings_fields():
    provider = YamlMetadataProvider()
    names = set(provider.get_domain_variables("IS"))
    assert {
        "ISSEQ", "ISGRPID", "ISREFID", "ISTESTCD", "ISTEST", "ISBDAGNT",
        "ISTSTOPO", "ISCAT", "ISSCAT", "ISORRES", "ISORRESU",
        "ISSTRESC", "ISSTRESN", "ISSTRESU", "ISSPEC", "ISMETHOD",
        "VISITNUM", "VISIT", "VISITDY", "EPOCH", "ISDTC", "ISENDTC",
        "ISDY", "ISENDY",
    } <= names
    assert provider.get_variable_metadata("IS", "ISTESTCD").codelist == "IMMUNOGENICITY TEST"
    assert provider.get_variable_metadata("IS", "STUDYID").codelist is None


def test_is_valid_and_invalid_datasets_generate(tmp_path, monkeypatch):
    monkeypatch.setattr("pipeline.settings.csv_valid_dir", lambda _rule: tmp_path / "valid")
    monkeypatch.setattr("pipeline.settings.csv_invalid_dir", lambda _rule: tmp_path / "invalid")
    valid_path = ValidDatasetPipeline().run("SD0002", "IS")
    invalid_path = InvalidDatasetPipeline().run("SD0002", "IS")

    with valid_path.open(newline="", encoding="utf-8") as handle:
        valid_rows = list(csv.DictReader(handle))
    with invalid_path.open(newline="", encoding="utf-8") as handle:
        invalid_rows = list(csv.DictReader(handle))

    records = {record["code"]: record for record in TerminologyRepository().load_records("IMMUNOGENICITY TEST")}
    assert valid_rows and invalid_rows
    assert all(row["STUDYID"] and row["DOMAIN"] == "IS" and row["USUBJID"] for row in valid_rows)
    assert all(row["ISSEQ"] and row["ISTESTCD"] in records for row in valid_rows)
    assert all(row["ISTEST"] == records[row["ISTESTCD"]]["name"] for row in valid_rows)
    assert all(row["ISBDAGNT"] == records[row["ISTESTCD"]]["binding_agent"] for row in valid_rows)
    assert all(row["ISSTRESC"] == records[row["ISTESTCD"]]["standardized_result"] for row in valid_rows)
    assert all(float(row["ISSTRESN"]) == records[row["ISTESTCD"]]["standardized_numeric_result"] for row in valid_rows)
    assert all(row["ISSTRESU"] == records[row["ISTESTCD"]]["unit"] for row in valid_rows)
    assert all(row["VISITNUM"] and row["VISIT"] and row["EPOCH"] and row["ISDY"] for row in valid_rows)
    assert all(datetime.fromisoformat(row["ISDTC"]) for row in valid_rows)
    required = ("STUDYID", "DOMAIN", "USUBJID", "ISSEQ", "ISTESTCD", "ISTEST")
    assert any(not row[name] for row in invalid_rows for name in required)
