"""Focused PC terminology, metadata, and pipeline tests."""

import csv
from datetime import datetime

from dataset_generation.config.terminology.repository import TerminologyRepository
from dataset_generation.generators.codelist_generator import CodelistGenerator
from dataset_generation.config.metadata.providers.yaml_provider import YamlMetadataProvider
from dataset_generation.pipeline import InvalidDatasetPipeline, ValidDatasetPipeline
from dataset_generation.tests.conftest import make_variable


def test_pc_fields_resolve_from_one_configured_pk_record(study_config):
    generator = CodelistGenerator()
    records = TerminologyRepository().load_records("PHARMACOKINETIC CONCENTRATION")
    mapping = {
        "PCGRPID": "group_identifier", "PCREFID": "reference_identifier",
        "PCTESTCD": "code", "PCTEST": "name", "PCCAT": "category",
        "PCSCAT": "subcategory", "PCORRES": "original_result", "PCORRESU": "unit",
        "PCSTRESC": "standardized_result", "PCSTRESN": "standardized_numeric_result",
        "PCSTRESU": "unit", "PCSTAT": "status", "PCREASND": "reason_not_done",
        "PCNAM": "vendor", "PCSPEC": "specimen", "PCSPCCND": "specimen_condition",
        "PCMETHOD": "method", "PCLLOQ": "lower_limit", "PCULOQ": "upper_limit",
        "PCTPT": "time_point", "PCTPTNUM": "time_point_number",
        "PCELTM": "elapsed_time", "PCTPTREF": "time_point_reference",
        "PCEVLINT": "evaluation_interval",
    }
    for subject_num, record in enumerate(records, start=1):
        for variable_name, field_name in mapping.items():
            value = generator.generate(
                make_variable(variable_name, codelist="PHARMACOKINETIC CONCENTRATION", domain="PC"),
                study_config, "PC", subject_num,
            )
            assert value == record[field_name]


def test_pc_metadata_contains_current_pk_and_timing_fields():
    provider = YamlMetadataProvider()
    names = set(provider.get_domain_variables("PC"))
    assert {
        "PCSEQ", "PCGRPID", "PCREFID", "PCTESTCD", "PCTEST", "PCCAT",
        "PCSPEC", "PCORRES", "PCORRESU", "PCSTRESC", "PCSTRESN",
        "PCSTRESU", "PCSTAT", "PCLLOQ", "PCULOQ", "VISITNUM", "VISIT",
        "VISITDY", "PCDTC", "PCENDTC", "PCDY", "PCTPT", "PCTPTNUM",
        "PCTPTREF", "PCRFTDTC", "PCELTM", "PCEVLINT",
    } <= names
    assert "PCREFTDTC" not in names
    assert provider.get_variable_metadata("PC", "PCTESTCD").codelist == (
        "PHARMACOKINETIC CONCENTRATION"
    )
    assert provider.get_variable_metadata("PC", "STUDYID").codelist is None


def test_pc_valid_and_invalid_datasets_generate(tmp_path, monkeypatch):
    monkeypatch.setattr("pipeline.settings.csv_valid_dir", lambda _rule: tmp_path / "valid")
    monkeypatch.setattr("pipeline.settings.csv_invalid_dir", lambda _rule: tmp_path / "invalid")
    valid_path = ValidDatasetPipeline().run("SD0002", "PC")
    invalid_path = InvalidDatasetPipeline().run("SD0002", "PC")

    with valid_path.open(newline="", encoding="utf-8") as handle:
        valid_rows = list(csv.DictReader(handle))
    with invalid_path.open(newline="", encoding="utf-8") as handle:
        invalid_rows = list(csv.DictReader(handle))

    records = {
        record["code"]: record
        for record in TerminologyRepository().load_records("PHARMACOKINETIC CONCENTRATION")
    }
    assert valid_rows and invalid_rows
    assert all(row["STUDYID"] and row["DOMAIN"] == "PC" and row["USUBJID"] for row in valid_rows)
    assert all(row["PCSEQ"] and row["PCTESTCD"] in records for row in valid_rows)
    assert all(row["PCTEST"] == records[row["PCTESTCD"]]["name"] for row in valid_rows)
    assert all(row["PCSPEC"] == records[row["PCTESTCD"]]["specimen"] for row in valid_rows)
    assert all(row["PCSTRESC"] == records[row["PCTESTCD"]]["standardized_result"] for row in valid_rows)
    assert all(float(row["PCSTRESN"]) == records[row["PCTESTCD"]]["standardized_numeric_result"] for row in valid_rows)
    assert all(row["PCSTRESU"] == records[row["PCTESTCD"]]["unit"] for row in valid_rows)
    assert all(row["PCTPT"] == records[row["PCTESTCD"]]["time_point"] for row in valid_rows)
    assert all(float(row["PCTPTNUM"]) == records[row["PCTESTCD"]]["time_point_number"] for row in valid_rows)
    assert all(row["PCELTM"] == records[row["PCTESTCD"]]["elapsed_time"] for row in valid_rows)
    assert all(row["PCTPTREF"] == records[row["PCTESTCD"]]["time_point_reference"] for row in valid_rows)
    assert all(row["VISITNUM"] and row["VISIT"] and row["EPOCH"] and row["PCDY"] for row in valid_rows)
    assert all(datetime.fromisoformat(row["PCDTC"]) and datetime.fromisoformat(row["PCRFTDTC"]) for row in valid_rows)
    required = ("STUDYID", "DOMAIN", "USUBJID", "PCSEQ", "PCTESTCD", "PCTEST")
    assert any(not row[name] for row in invalid_rows for name in required)
