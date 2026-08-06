"""Focused MB terminology, metadata, and pipeline tests."""

import csv
from datetime import datetime

from dataset_generation.config.terminology.repository import TerminologyRepository
from dataset_generation.generators.codelist_generator import CodelistGenerator
from dataset_generation.config.metadata.providers.yaml_provider import YamlMetadataProvider
from dataset_generation.pipeline import InvalidDatasetPipeline, ValidDatasetPipeline
from dataset_generation.tests.conftest import make_variable


def test_mb_fields_resolve_from_one_configured_microbiology_record(study_config):
    generator = CodelistGenerator()
    records = TerminologyRepository().load_records("MICROBIOLOGY TEST")
    mapping = {
        "MBGRPID": "group_identifier",
        "MBREFID": "reference_identifier",
        "MBTESTCD": "code",
        "MBTEST": "name",
        "MBTSTDTL": "detail",
        "MBCAT": "category",
        "MBSCAT": "subcategory",
        "MBORRES": "original_result",
        "MBORRESU": "original_unit",
        "MBSTRESC": "standardized_result",
        "MBSTRESN": "standardized_numeric_result",
        "MBSTRESU": "standardized_unit",
        "MBRESCAT": "result_category",
        "MBNAM": "vendor",
        "MBLOINC": "loinc",
        "MBSPEC": "specimen",
        "MBSPCCND": "specimen_condition",
        "MBLOC": "location",
        "MBLAT": "laterality",
        "MBDIR": "directionality",
        "MBMETHOD": "method",
    }
    for subject_num, record in enumerate(records, start=1):
        for variable_name, field_name in mapping.items():
            value = generator.generate(
                make_variable(variable_name, codelist="MICROBIOLOGY TEST", domain="MB"),
                study_config,
                "MB",
                subject_num,
            )
            assert value == record[field_name]


def test_mb_metadata_defines_complete_microbiology_findings_structure():
    provider = YamlMetadataProvider()
    names = set(provider.get_domain_variables("MB"))
    assert {
        "MBSEQ", "MBGRPID", "MBREFID", "MBTESTCD", "MBTEST", "MBTSTDTL",
        "MBCAT", "MBSCAT", "MBORRES", "MBORRESU", "MBSTRESC",
        "MBSTRESN", "MBSTRESU", "MBRESCAT", "MBNAM", "MBLOINC",
        "MBSPEC", "MBSPCCND", "MBLOC", "MBLAT", "MBDIR", "MBMETHOD",
        "VISITNUM", "VISIT", "VISITDY", "EPOCH", "MBDTC", "MBDY", "MBTPT",
    } <= names
    assert provider.get_variable_metadata("MB", "MBTESTCD").codelist == "MICROBIOLOGY TEST"
    assert provider.get_variable_metadata("MB", "STUDYID").codelist is None


def test_mb_valid_and_invalid_datasets_generate(tmp_path, monkeypatch):
    monkeypatch.setattr("pipeline.settings.csv_valid_dir", lambda _rule: tmp_path / "valid")
    monkeypatch.setattr("pipeline.settings.csv_invalid_dir", lambda _rule: tmp_path / "invalid")
    valid_path = ValidDatasetPipeline().run("SD0002", "MB")
    invalid_path = InvalidDatasetPipeline().run("SD0002", "MB")

    with valid_path.open(newline="", encoding="utf-8") as handle:
        valid_rows = list(csv.DictReader(handle))
    with invalid_path.open(newline="", encoding="utf-8") as handle:
        invalid_rows = list(csv.DictReader(handle))

    records = {record["code"]: record for record in TerminologyRepository().load_records("MICROBIOLOGY TEST")}
    assert valid_rows and invalid_rows
    assert all(row["STUDYID"] and row["DOMAIN"] == "MB" and row["USUBJID"] for row in valid_rows)
    assert all(row["MBSEQ"] and row["MBTESTCD"] in records for row in valid_rows)
    assert all(row["MBTEST"] == records[row["MBTESTCD"]]["name"] for row in valid_rows)
    assert all(row["MBORRES"] == records[row["MBTESTCD"]]["original_result"] for row in valid_rows)
    assert all(row["MBSTRESC"] == records[row["MBTESTCD"]]["standardized_result"] for row in valid_rows)
    assert all(row["MBSPEC"] == records[row["MBTESTCD"]]["specimen"] for row in valid_rows)
    assert all(row["MBMETHOD"] == records[row["MBTESTCD"]]["method"] for row in valid_rows)
    quantitative_rows = [row for row in valid_rows if records[row["MBTESTCD"]]["standardized_numeric_result"] is not None]
    qualitative_rows = [row for row in valid_rows if records[row["MBTESTCD"]]["standardized_numeric_result"] is None]
    assert quantitative_rows and all(float(row["MBSTRESN"]) > 0 and row["MBSTRESU"] for row in quantitative_rows)
    assert qualitative_rows and all(not row["MBSTRESN"] and not row["MBSTRESU"] for row in qualitative_rows)
    assert all(row["VISITNUM"] and row["VISIT"] and row["EPOCH"] and row["MBDY"] for row in valid_rows)
    assert all(datetime.fromisoformat(row["MBDTC"]) for row in valid_rows)
    required = ("STUDYID", "DOMAIN", "USUBJID", "MBSEQ", "MBTESTCD", "MBTEST")
    assert any(not row[name] for row in invalid_rows for name in required)
