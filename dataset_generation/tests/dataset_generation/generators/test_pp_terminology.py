"""Focused PP terminology, metadata, and pipeline tests."""

import csv
from datetime import datetime

from dataset_generation.config.terminology.repository import TerminologyRepository
from dataset_generation.generators.codelist_generator import CodelistGenerator
from dataset_generation.config.metadata.providers.yaml_provider import YamlMetadataProvider
from dataset_generation.pipeline import InvalidDatasetPipeline, ValidDatasetPipeline
from dataset_generation.tests.conftest import make_variable


def test_pp_fields_resolve_from_one_configured_parameter_record(study_config):
    generator = CodelistGenerator()
    records = TerminologyRepository().load_records("PHARMACOKINETIC PARAMETER")
    mapping = {
        "PPGRPID": "group_identifier", "PPTESTCD": "code", "PPTEST": "name",
        "PPCAT": "category", "PPSCAT": "subcategory", "PPORRES": "original_result",
        "PPORRESU": "unit", "PPSTRESC": "standardized_result",
        "PPSTRESN": "standardized_numeric_result", "PPSTRESU": "unit",
        "PPSTAT": "status", "PPREASND": "reason_not_calculated", "PPSPEC": "specimen",
        "PPANMETH": "analysis_method", "PPTPTREF": "time_point_reference",
        "PPSTINT": "interval_start", "PPENINT": "interval_end",
    }
    for subject_num, record in enumerate(records, start=1):
        for variable_name, field_name in mapping.items():
            value = generator.generate(
                make_variable(variable_name, codelist="PHARMACOKINETIC PARAMETER", domain="PP"),
                study_config, "PP", subject_num,
            )
            assert value == record[field_name]


def test_pp_metadata_contains_current_pk_parameter_fields():
    provider = YamlMetadataProvider()
    names = set(provider.get_domain_variables("PP"))
    assert {
        "PPSEQ", "PPGRPID", "PPTESTCD", "PPTEST", "PPCAT", "PPSCAT",
        "PPORRES", "PPORRESU", "PPSTRESC", "PPSTRESN", "PPSTRESU",
        "PPSPEC", "PPANMETH", "EPOCH", "PPDTC", "PPDY", "PPTPTREF",
        "PPRFTDTC", "PPSTINT", "PPENINT",
    } <= names
    assert {"VISITNUM", "VISIT", "VISITDY"}.isdisjoint(names)
    assert provider.get_variable_metadata("PP", "PPTESTCD").codelist == "PHARMACOKINETIC PARAMETER"
    assert provider.get_variable_metadata("PP", "STUDYID").codelist is None


def test_pp_valid_and_invalid_datasets_generate(tmp_path, monkeypatch):
    monkeypatch.setattr("pipeline.settings.csv_valid_dir", lambda _rule: tmp_path / "valid")
    monkeypatch.setattr("pipeline.settings.csv_invalid_dir", lambda _rule: tmp_path / "invalid")
    valid_path = ValidDatasetPipeline().run("SD0002", "PP")
    invalid_path = InvalidDatasetPipeline().run("SD0002", "PP")

    with valid_path.open(newline="", encoding="utf-8") as handle:
        valid_rows = list(csv.DictReader(handle))
    with invalid_path.open(newline="", encoding="utf-8") as handle:
        invalid_rows = list(csv.DictReader(handle))

    records = {
        (record["group_identifier"], record["code"]): record
        for record in TerminologyRepository().load_records("PHARMACOKINETIC PARAMETER")
    }
    assert valid_rows and invalid_rows
    assert all(row["STUDYID"] and row["DOMAIN"] == "PP" and row["USUBJID"] for row in valid_rows)
    assert all(row["PPSEQ"] and (row["PPGRPID"], row["PPTESTCD"]) in records for row in valid_rows)
    assert all(row["PPTEST"] == records[(row["PPGRPID"], row["PPTESTCD"])]["name"] for row in valid_rows)
    assert all(row["PPSTRESC"] == records[(row["PPGRPID"], row["PPTESTCD"])]["standardized_result"] for row in valid_rows)
    assert all(float(row["PPSTRESN"]) == records[(row["PPGRPID"], row["PPTESTCD"])]["standardized_numeric_result"] for row in valid_rows)
    assert all(row["PPSTRESU"] == records[(row["PPGRPID"], row["PPTESTCD"])]["unit"] for row in valid_rows)
    assert {"PARENT ANALYTE", "METABOLITE ANALYTE"} <= {row["PPCAT"] for row in valid_rows}
    assert {"CMAX", "TMAX", "AUCLAST", "LAMZHL", "VZO", "CLO"} <= {row["PPTESTCD"] for row in valid_rows}
    assert all(row["PPSTINT"] == "PT0H" and row["PPENINT"] == "PT24H" for row in valid_rows)
    assert all(row["EPOCH"] and row["PPDY"] and datetime.fromisoformat(row["PPDTC"]) for row in valid_rows)
    assert all(datetime.fromisoformat(row["PPRFTDTC"]) for row in valid_rows)
    required = ("STUDYID", "DOMAIN", "USUBJID", "PPSEQ", "PPTESTCD", "PPTEST")
    assert any(not row[name] for row in invalid_rows for name in required)
