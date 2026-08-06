"""Focused TS terminology, metadata, and pipeline tests."""

import csv

from dataset_generation.config import settings
from dataset_generation.config.terminology.repository import TerminologyRepository
from dataset_generation.generators.codelist_generator import CodelistGenerator
from dataset_generation.config.metadata.providers.yaml_provider import YamlMetadataProvider
from dataset_generation.pipeline import InvalidDatasetPipeline, ValidDatasetPipeline, _load_study_config
from dataset_generation.tests.conftest import make_variable


def test_ts_fields_resolve_from_one_configured_summary_record(study_config):
    generator = CodelistGenerator()
    records = TerminologyRepository().load_records("TRIAL SUMMARY")
    mapping = {
        "TSSEQ": "sequence", "TSGRPID": "group_identifier",
        "TSPARMCD": "parameter_code", "TSPARM": "parameter", "TSVAL": "value",
        "TSVALNF": "null_flavor", "TSVALCD": "value_code",
        "TSVCDREF": "code_reference", "TSVCDVER": "code_version",
    }
    for record_num, record in enumerate(records, start=1):
        for variable_name, field_name in mapping.items():
            value = generator.generate(
                make_variable(variable_name, codelist="TRIAL SUMMARY", domain="TS"),
                study_config, "TS", record_num,
            )
            assert value == record[field_name]


def test_ts_metadata_and_study_summary_are_consistent():
    provider = YamlMetadataProvider()
    names = set(provider.get_domain_variables("TS"))
    assert {"STUDYID", "DOMAIN", "TSSEQ", "TSGRPID", "TSPARMCD", "TSPARM", "TSVAL", "TSVALNF", "TSVALCD", "TSVCDREF", "TSVCDVER"} == names
    assert provider.get_variable_metadata("TS", "TSPARMCD").codelist == "TRIAL SUMMARY"
    records = TerminologyRepository().load_records("TRIAL SUMMARY")
    study = _load_study_config(settings.PROJECT_ROOT / "config" / "study" / "study.yaml")
    by_code = {}
    for record in records:
        by_code.setdefault(record["parameter_code"], []).append(record)
    assert by_code["ACTSUB"][0]["value"] == str(study["subjects"]["total"])
    assert by_code["AGEMIN"][0]["value"] == f'P{study["demographics"]["age"]["min"]}Y'
    assert by_code["AGEMAX"][0]["value"] == f'P{study["demographics"]["age"]["max"]}Y'
    assert by_code["INDIC"][0]["value"].casefold() == study["study"]["indication"].casefold()
    assert {record["value"] for record in by_code["FCNTRY"]} == set(study["countries"])
    assert by_code["INTMODEL"][0]["value"] == "PARALLEL" and len(study["arms"]["planned"]) > 1


def test_ts_valid_and_invalid_datasets_generate(tmp_path, monkeypatch):
    monkeypatch.setattr("pipeline.settings.csv_valid_dir", lambda _rule: tmp_path / "valid")
    monkeypatch.setattr("pipeline.settings.csv_invalid_dir", lambda _rule: tmp_path / "invalid")
    valid_path = ValidDatasetPipeline().run("SD0002", "TS")
    invalid_path = InvalidDatasetPipeline().run("SD0002", "TS")

    with valid_path.open(newline="", encoding="utf-8") as handle:
        valid_rows = list(csv.DictReader(handle))
    with invalid_path.open(newline="", encoding="utf-8") as handle:
        invalid_rows = list(csv.DictReader(handle))

    records = {str(record["sequence"]): record for record in TerminologyRepository().load_records("TRIAL SUMMARY")}
    assert len(valid_rows) == len(records) == 10
    assert invalid_rows
    assert all(row["STUDYID"] and row["DOMAIN"] == "TS" for row in valid_rows)
    assert len({row["TSSEQ"] for row in valid_rows}) == len(valid_rows)
    assert all(row["TSSEQ"] in records and row["TSPARMCD"] == records[row["TSSEQ"]]["parameter_code"] for row in valid_rows)
    assert all(row["TSVAL"] and not row["TSVALNF"] for row in valid_rows)
    coded = [row for row in valid_rows if row["TSVALCD"]]
    uncoded = [row for row in valid_rows if not row["TSVALCD"]]
    assert all(row["TSVCDREF"] and row["TSVCDVER"] for row in coded)
    assert all(not row["TSVCDREF"] and not row["TSVCDVER"] for row in uncoded)
    assert {row["TSVAL"] for row in valid_rows if row["TSPARMCD"] == "FCNTRY"} == {"USA", "GBR", "DEU"}
    required = ("STUDYID", "DOMAIN", "TSSEQ", "TSPARMCD", "TSPARM")
    assert any(not row[name] for row in invalid_rows for name in required)
