"""Focused QS terminology, metadata, and pipeline tests."""

import csv
from datetime import datetime

from dataset_generation.config.terminology.repository import TerminologyRepository
from dataset_generation.generators.codelist_generator import CodelistGenerator
from dataset_generation.config.metadata.providers.yaml_provider import YamlMetadataProvider
from dataset_generation.pipeline import InvalidDatasetPipeline, ValidDatasetPipeline
from dataset_generation.tests.conftest import make_variable


def test_qs_fields_resolve_from_one_configured_questionnaire_item(study_config):
    generator = CodelistGenerator()
    records = TerminologyRepository().load_records("QUESTIONNAIRE ITEM")
    mapping = {
        "QSGRPID": "group_identifier", "QSTESTCD": "code", "QSTEST": "name",
        "QSCAT": "category", "QSSCAT": "subcategory", "QSORRES": "original_result",
        "QSORRESU": "original_unit", "QSSTRESC": "standardized_result",
        "QSSTRESN": "standardized_numeric_result", "QSSTRESU": "standardized_unit",
        "QSSTAT": "status", "QSREASND": "reason_not_performed", "QSMETHOD": "method",
        "QSTPT": "time_point", "QSTPTNUM": "time_point_number",
        "QSELTM": "elapsed_time", "QSTPTREF": "time_point_reference",
        "QSEVLINT": "evaluation_interval", "QSEVINTX": "evaluation_interval_text",
    }
    for subject_num, record in enumerate(records, start=1):
        for variable_name, field_name in mapping.items():
            value = generator.generate(
                make_variable(variable_name, codelist="QUESTIONNAIRE ITEM", domain="QS"),
                study_config, "QS", subject_num,
            )
            assert value == record[field_name]


def test_qs_metadata_contains_questionnaire_and_timing_fields():
    provider = YamlMetadataProvider()
    names = set(provider.get_domain_variables("QS"))
    assert {
        "QSSEQ", "QSGRPID", "QSTESTCD", "QSTEST", "QSCAT", "QSSCAT",
        "QSORRES", "QSSTRESC", "QSSTRESN", "QSMETHOD", "QSLOBXFL",
        "QSBLFL", "QSDRVFL", "VISITNUM", "VISIT", "VISITDY", "EPOCH",
        "QSDTC", "QSDY", "QSTPT", "QSTPTNUM", "QSELTM", "QSTPTREF",
        "QSRFTDTC", "QSEVLINT", "QSEVINTX",
    } <= names
    assert provider.get_variable_metadata("QS", "QSTESTCD").codelist == "QUESTIONNAIRE ITEM"
    assert provider.get_variable_metadata("QS", "STUDYID").codelist is None


def test_qs_valid_and_invalid_datasets_generate(tmp_path, monkeypatch):
    monkeypatch.setattr("pipeline.settings.csv_valid_dir", lambda _rule: tmp_path / "valid")
    monkeypatch.setattr("pipeline.settings.csv_invalid_dir", lambda _rule: tmp_path / "invalid")
    valid_path = ValidDatasetPipeline().run("SD0002", "QS")
    invalid_path = InvalidDatasetPipeline().run("SD0002", "QS")

    with valid_path.open(newline="", encoding="utf-8") as handle:
        valid_rows = list(csv.DictReader(handle))
    with invalid_path.open(newline="", encoding="utf-8") as handle:
        invalid_rows = list(csv.DictReader(handle))

    records = {record["code"]: record for record in TerminologyRepository().load_records("QUESTIONNAIRE ITEM")}
    assert valid_rows and invalid_rows
    assert all(row["STUDYID"] and row["DOMAIN"] == "QS" and row["USUBJID"] for row in valid_rows)
    assert all(row["QSSEQ"] and row["QSTESTCD"] in records for row in valid_rows)
    assert all(row["QSTEST"] == records[row["QSTESTCD"]]["name"] for row in valid_rows)
    assert all(row["QSCAT"] == records[row["QSTESTCD"]]["category"] for row in valid_rows)
    assert all(row["QSORRES"] == records[row["QSTESTCD"]]["original_result"] for row in valid_rows)
    assert all(row["QSSTRESC"] == records[row["QSTESTCD"]]["standardized_result"] for row in valid_rows)
    assert all(float(row["QSSTRESN"]) == records[row["QSTESTCD"]]["standardized_numeric_result"] for row in valid_rows)
    assert len({row["QSCAT"] for row in valid_rows}) >= 3
    assert all(not row["QSORRESU"] and not row["QSSTRESU"] and not row["QSSTAT"] for row in valid_rows)
    assert all(row[name] in {"Y", "N"} for row in valid_rows for name in ("QSLOBXFL", "QSBLFL", "QSDRVFL"))
    assert all(row["VISITNUM"] and row["VISIT"] and row["EPOCH"] and row["QSDY"] for row in valid_rows)
    assert all(datetime.fromisoformat(row["QSDTC"]) for row in valid_rows)
    required = ("STUDYID", "DOMAIN", "USUBJID", "QSSEQ", "QSTESTCD", "QSTEST", "QSCAT")
    assert any(not row[name] for row in invalid_rows for name in required)
