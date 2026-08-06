"""Focused RELSPEC metadata, terminology, genealogy, and pipeline tests."""

import csv
from collections import defaultdict

import yaml

from dataset_generation.config import settings
from dataset_generation.config.terminology.repository import TerminologyRepository
from dataset_generation.generators.codelist_generator import CodelistGenerator
from dataset_generation.generators.identifier_generator import IdentifierGenerator
from dataset_generation.config.metadata.providers.yaml_provider import YamlMetadataProvider
from dataset_generation.pipeline import InvalidDatasetPipeline, ValidDatasetPipeline, _load_study_config
from dataset_generation.tests.conftest import make_variable


def test_relspec_metadata_loads_with_sdtmig_attributes():
    provider = YamlMetadataProvider()
    assert provider.has_domain("RELSPEC")
    assert provider.get_domain_variables("RELSPEC") == [
        "STUDYID", "USUBJID", "REFID", "SPEC", "PARENT", "LEVEL"
    ]
    expected = {
        "STUDYID": ("Identifier", "Req", "Char", None, 20),
        "USUBJID": ("Identifier", "Req", "Char", None, 40),
        "REFID": ("Identifier", "Req", "Char", "SPECIMEN GENEALOGY", 40),
        "SPEC": ("Variable Qualifier", "Perm", "Char", "SPECIMEN GENEALOGY", 40),
        "PARENT": ("Identifier", "Exp", "Char", "SPECIMEN GENEALOGY", 40),
        "LEVEL": ("Variable Qualifier", "Req", "Num", "SPECIMEN GENEALOGY", 8),
    }
    for name, values in expected.items():
        variable = provider.get_variable_metadata("RELSPEC", name)
        assert (
            variable.role, variable.core, variable.data_type,
            variable.codelist, variable.length,
        ) == values
        assert variable.origin == "Assigned"

    raw = yaml.safe_load(
        (settings.PROJECT_ROOT / "metadata" / "variables" / "RELSPEC.yaml").read_text(
            encoding="utf-8"
        )
    )["RELSPEC"]
    attributes = {
        "label", "role", "core", "data_type", "origin", "codelist", "length", "format"
    }
    assert all(attributes <= set(metadata) for metadata in raw.values())


def test_relspec_fields_resolve_and_form_valid_subject_genealogies(study_config):
    generator = CodelistGenerator()
    records = TerminologyRepository().load_records("SPECIMEN GENEALOGY")
    mapping = {
        "REFID": "reference_identifier", "SPEC": "specimen",
        "PARENT": "parent_identifier", "LEVEL": "level",
    }
    for record_num, record in enumerate(records, start=1):
        for variable_name, field_name in mapping.items():
            assert generator.generate(
                make_variable(
                    variable_name, codelist="SPECIMEN GENEALOGY", domain="RELSPEC"
                ),
                study_config, "RELSPEC", record_num,
            ) == record[field_name]

    study = _load_study_config(settings.PROJECT_ROOT / "config" / "study" / "study.yaml")
    identifiers = IdentifierGenerator()
    dm_subjects = {
        identifiers.generate(make_variable("USUBJID"), study, "DM", number)
        for number in range(1, study["subjects"]["total"] + 1)
    }
    schedule = study["generation"]["identifier_subject_schedule"]["RELSPEC"]
    by_subject = defaultdict(list)
    for record_num, (subject_num, record) in enumerate(zip(schedule, records), start=1):
        subject = identifiers.generate(
            make_variable("USUBJID"), study, "RELSPEC", record_num
        )
        assert subject in dm_subjects
        by_subject[subject].append(record)
    for genealogy in by_subject.values():
        by_id = {record["reference_identifier"]: record for record in genealogy}
        assert len(by_id) == len(genealogy) == 2
        for record in genealogy:
            parent = record["parent_identifier"]
            if parent is None:
                assert record["level"] == 1
            else:
                assert parent in by_id and record["level"] == by_id[parent]["level"] + 1


def test_relspec_valid_and_invalid_datasets_generate(tmp_path, monkeypatch):
    monkeypatch.setattr("pipeline.settings.csv_valid_dir", lambda _rule: tmp_path / "valid")
    monkeypatch.setattr("pipeline.settings.csv_invalid_dir", lambda _rule: tmp_path / "invalid")
    valid_path = ValidDatasetPipeline().run("SD0002", "RELSPEC")
    invalid_path = InvalidDatasetPipeline().run("SD0002", "RELSPEC")

    with valid_path.open(newline="", encoding="utf-8") as handle:
        valid_rows = list(csv.DictReader(handle))
    with invalid_path.open(newline="", encoding="utf-8") as handle:
        invalid_rows = list(csv.DictReader(handle))

    by_subject = defaultdict(list)
    for row in valid_rows:
        by_subject[row["USUBJID"]].append(row)
    assert len(valid_rows) == 10 and len(by_subject) == 5 and invalid_rows
    for genealogy in by_subject.values():
        by_id = {row["REFID"]: row for row in genealogy}
        assert len(by_id) == 2
        for row in genealogy:
            if row["PARENT"]:
                assert row["PARENT"] in by_id
                assert int(row["LEVEL"]) == int(by_id[row["PARENT"]]["LEVEL"]) + 1
            else:
                assert row["LEVEL"] == "1"
    required = ("STUDYID", "USUBJID", "REFID", "LEVEL")
    assert any(not row[name] for row in invalid_rows for name in required)
