"""Focused TI terminology, metadata, and pipeline tests."""

import csv

from dataset_generation.config.terminology.repository import TerminologyRepository
from dataset_generation.generators.codelist_generator import CodelistGenerator
from dataset_generation.config.metadata.providers.yaml_provider import YamlMetadataProvider
from dataset_generation.pipeline import InvalidDatasetPipeline, ValidDatasetPipeline
from dataset_generation.tests.conftest import make_variable


def test_ti_fields_resolve_from_one_configured_criterion_record(study_config):
    generator = CodelistGenerator()
    records = TerminologyRepository().load_records("TRIAL ELIGIBILITY CRITERION")
    mapping = {
        "IETESTCD": "code", "IETEST": "name", "IECAT": "category",
        "IESCAT": "subcategory", "TIRL": "rule", "TIVERS": "protocol_version",
    }
    for record_num, record in enumerate(records, start=1):
        for variable_name, field_name in mapping.items():
            value = generator.generate(
                make_variable(variable_name, codelist="TRIAL ELIGIBILITY CRITERION", domain="TI"),
                study_config, "TI", record_num,
            )
            assert value == record[field_name]


def test_ti_metadata_and_ie_criteria_are_consistent():
    provider = YamlMetadataProvider()
    names = set(provider.get_domain_variables("TI"))
    assert {"STUDYID", "DOMAIN", "IETESTCD", "IETEST", "IECAT", "IESCAT", "TIRL", "TIVERS"} == names
    assert provider.get_variable_metadata("TI", "IETESTCD").codelist == "TRIAL ELIGIBILITY CRITERION"
    ti_records = {record["code"]: record for record in TerminologyRepository().load_records("TRIAL ELIGIBILITY CRITERION")}
    ie_records = TerminologyRepository().load_records("INCLUSION EXCLUSION CRITERION")
    assert {record["code"] for record in ie_records} <= set(ti_records)
    assert all(ti_records[record["code"]]["name"] == record["name"] for record in ie_records)
    assert all(ti_records[record["code"]]["category"] == record["category"] for record in ie_records)
    assert all(ti_records[record["code"]]["subcategory"] == record["subcategory"] for record in ie_records)


def test_ti_valid_and_invalid_datasets_generate(tmp_path, monkeypatch):
    monkeypatch.setattr("pipeline.settings.csv_valid_dir", lambda _rule: tmp_path / "valid")
    monkeypatch.setattr("pipeline.settings.csv_invalid_dir", lambda _rule: tmp_path / "invalid")
    valid_path = ValidDatasetPipeline().run("SD0002", "TI")
    invalid_path = InvalidDatasetPipeline().run("SD0002", "TI")

    with valid_path.open(newline="", encoding="utf-8") as handle:
        valid_rows = list(csv.DictReader(handle))
    with invalid_path.open(newline="", encoding="utf-8") as handle:
        invalid_rows = list(csv.DictReader(handle))

    records = {record["code"]: record for record in TerminologyRepository().load_records("TRIAL ELIGIBILITY CRITERION")}
    assert len(valid_rows) == len(records) == 10
    assert invalid_rows
    assert all(row["STUDYID"] and row["DOMAIN"] == "TI" for row in valid_rows)
    assert len({row["IETESTCD"] for row in valid_rows}) == len(valid_rows)
    assert all(row["IETESTCD"] in records and row["IETEST"] == records[row["IETESTCD"]]["name"] for row in valid_rows)
    assert {"INCLUSION", "EXCLUSION"} == {row["IECAT"] for row in valid_rows}
    assert sum(row["IECAT"] == "INCLUSION" for row in valid_rows) == 5
    assert sum(row["IECAT"] == "EXCLUSION" for row in valid_rows) == 5
    assert all(row["IESCAT"] and row["TIRL"] and row["TIVERS"] == "2.0" for row in valid_rows)
    required = ("STUDYID", "DOMAIN", "IETESTCD", "IETEST", "IECAT")
    assert any(not row[name] for row in invalid_rows for name in required)
