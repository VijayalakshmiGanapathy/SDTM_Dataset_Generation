"""Focused CP terminology, metadata, and pipeline tests."""

import csv
from datetime import datetime

from dataset_generation.config.terminology.repository import TerminologyRepository
from dataset_generation.generators.codelist_generator import CodelistGenerator
from dataset_generation.config.metadata.providers.yaml_provider import YamlMetadataProvider
from dataset_generation.pipeline import InvalidDatasetPipeline, ValidDatasetPipeline
from dataset_generation.tests.conftest import make_variable


def test_cp_fields_resolve_from_one_configured_test_record(study_config):
    generator = CodelistGenerator()
    records = TerminologyRepository().load_records("CELL PHENOTYPE TEST")
    mapping = {
        "CPTESTCD": "code",
        "CPTEST": "name",
        "CPSBMRKS": "sublineage_markers",
        "CPCSMRKS": "cell_state_markers",
        "CPMRKSTR": "marker_string",
        "CPCAT": "category",
        "CPORRES": "original_result",
        "CPORRESU": "unit",
        "CPRESSCL": "result_scale",
        "CPRESTYP": "result_type",
        "CPSTRESC": "standardized_result",
        "CPSTRESN": "standardized_numeric_result",
        "CPSTRESU": "unit",
        "CPNAM": "vendor",
        "CPLOINC": "loinc",
        "CPSPEC": "specimen",
        "CPMETHOD": "method",
    }
    for subject_num, record in enumerate(records, start=1):
        for variable_name, field_name in mapping.items():
            value = generator.generate(
                make_variable(variable_name, codelist="CELL PHENOTYPE TEST", domain="CP"),
                study_config,
                "CP",
                subject_num,
            )
            assert value == record[field_name]


def test_cp_metadata_contains_cell_phenotype_findings_fields():
    provider = YamlMetadataProvider()
    names = set(provider.get_domain_variables("CP"))
    assert {
        "CPSEQ",
        "CPTESTCD",
        "CPTEST",
        "CPMRKSTR",
        "CPCAT",
        "CPORRES",
        "CPORRESU",
        "CPRESSCL",
        "CPRESTYP",
        "CPSTRESC",
        "CPSTRESN",
        "CPSTRESU",
        "CPSPEC",
        "CPMETHOD",
        "VISITNUM",
        "VISIT",
        "VISITDY",
        "EPOCH",
        "CPDTC",
        "CPDY",
    } <= names
    assert provider.get_variable_metadata("CP", "CPTESTCD").codelist == "CELL PHENOTYPE TEST"
    assert provider.get_variable_metadata("CP", "CPRESTYP").codelist == "CELL PHENOTYPE TEST"


def test_cp_valid_and_invalid_datasets_generate(tmp_path, monkeypatch):
    monkeypatch.setattr("pipeline.settings.csv_valid_dir", lambda _rule: tmp_path / "valid")
    monkeypatch.setattr("pipeline.settings.csv_invalid_dir", lambda _rule: tmp_path / "invalid")
    valid_path = ValidDatasetPipeline().run("SD0002", "CP")
    invalid_path = InvalidDatasetPipeline().run("SD0002", "CP")

    with valid_path.open(newline="", encoding="utf-8") as handle:
        valid_rows = list(csv.DictReader(handle))
    with invalid_path.open(newline="", encoding="utf-8") as handle:
        invalid_rows = list(csv.DictReader(handle))

    tests = {record["code"]: record for record in TerminologyRepository().load_records("CELL PHENOTYPE TEST")}
    assert valid_rows and invalid_rows
    assert all(row["STUDYID"] and row["DOMAIN"] == "CP" and row["USUBJID"] for row in valid_rows)
    assert all(row["CPSEQ"] and row["CPTESTCD"] in tests for row in valid_rows)
    assert all(row["CPTEST"] == tests[row["CPTESTCD"]]["name"] for row in valid_rows)
    assert all(row["CPMRKSTR"] == tests[row["CPTESTCD"]]["marker_string"] for row in valid_rows)
    assert all(row["CPSTRESC"] == tests[row["CPTESTCD"]]["standardized_result"] for row in valid_rows)
    assert all(float(row["CPSTRESN"]) == tests[row["CPTESTCD"]]["standardized_numeric_result"] for row in valid_rows)
    assert all(row["CPRESSCL"] == "QUANTITATIVE" for row in valid_rows)
    assert all(row["CPRESTYP"] == tests[row["CPTESTCD"]]["result_type"] for row in valid_rows)
    assert all(row["CPSPEC"] == tests[row["CPTESTCD"]]["specimen"] for row in valid_rows)
    assert all(row["CPMETHOD"] == tests[row["CPTESTCD"]]["method"] for row in valid_rows)
    assert all(row["VISITNUM"] and row["VISIT"] and row["VISITDY"] and row["EPOCH"] for row in valid_rows)
    assert all(datetime.fromisoformat(row["CPDTC"]) and row["CPDY"] for row in valid_rows)
    required = ("STUDYID", "DOMAIN", "USUBJID", "CPSEQ", "CPTESTCD", "CPTEST")
    assert any(not row[name] for row in invalid_rows for name in required)
