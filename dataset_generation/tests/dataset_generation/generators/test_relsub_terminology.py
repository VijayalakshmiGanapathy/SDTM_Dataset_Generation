"""Focused RELSUB metadata, terminology, integrity, and pipeline tests."""

import csv

import yaml

from dataset_generation.config import settings
from dataset_generation.config.terminology.repository import TerminologyRepository
from dataset_generation.generators.codelist_generator import CodelistGenerator
from dataset_generation.generators.identifier_generator import IdentifierGenerator
from dataset_generation.config.metadata.providers.yaml_provider import YamlMetadataProvider
from dataset_generation.pipeline import InvalidDatasetPipeline, ValidDatasetPipeline, _load_study_config
from dataset_generation.tests.conftest import make_variable


def test_relsub_metadata_loads_with_sdtmig_attributes():
    provider = YamlMetadataProvider()
    assert provider.has_domain("RELSUB")
    assert provider.get_domain_variables("RELSUB") == [
        "STUDYID", "USUBJID", "POOLID", "RSUBJID", "SREL"
    ]
    expected = {
        "STUDYID": ("Identifier", "Req", None, 20),
        "USUBJID": ("Identifier", "Exp", None, 40),
        "POOLID": ("Identifier", "Perm", "SUBJECT RELATIONSHIP", 40),
        "RSUBJID": ("Identifier", "Req", None, 40),
        "SREL": ("Record Qualifier", "Req", "SUBJECT RELATIONSHIP", 20),
    }
    for name, (role, core, codelist, length) in expected.items():
        variable = provider.get_variable_metadata("RELSUB", name)
        assert (variable.role, variable.core, variable.codelist, variable.length) == (
            role, core, codelist, length
        )
        assert variable.data_type == "Char" and variable.origin == "Assigned"

    raw = yaml.safe_load(
        (settings.PROJECT_ROOT / "metadata" / "variables" / "RELSUB.yaml").read_text(
            encoding="utf-8"
        )
    )["RELSUB"]
    required_attributes = {
        "label", "role", "core", "data_type", "origin", "codelist", "length", "format"
    }
    assert all(required_attributes <= set(metadata) for metadata in raw.values())


def test_relsub_relationships_resolve_and_reference_generated_dm_subjects(study_config):
    generator = CodelistGenerator()
    records = TerminologyRepository().load_records("SUBJECT RELATIONSHIP")
    for record_num, record in enumerate(records, start=1):
        assert generator.generate(
            make_variable("POOLID", codelist="SUBJECT RELATIONSHIP", domain="RELSUB"),
            study_config, "RELSUB", record_num,
        ) == record["pool_identifier"]
        assert generator.generate(
            make_variable("SREL", codelist="SUBJECT RELATIONSHIP", domain="RELSUB"),
            study_config, "RELSUB", record_num,
        ) == record["relationship"]

    study = _load_study_config(settings.PROJECT_ROOT / "config" / "study" / "study.yaml")
    identifiers = IdentifierGenerator()
    dm_subjects = {
        identifiers.generate(make_variable("USUBJID"), study, "DM", number)
        for number in range(1, study["subjects"]["total"] + 1)
    }
    pairs = []
    for record_num, record in enumerate(records, start=1):
        subject = identifiers.generate(make_variable("USUBJID"), study, "RELSUB", record_num)
        related = identifiers.generate(make_variable("RSUBJID"), study, "RELSUB", record_num)
        assert subject in dm_subjects and related in dm_subjects and subject != related
        pairs.append((subject, related, record["relationship"]))
    inverse = {"SIBLING": "SIBLING", "PARENT": "CHILD", "CHILD": "PARENT", "SPOUSE": "SPOUSE", "TWIN": "TWIN"}
    assert all((related, subject, inverse[relationship]) in pairs for subject, related, relationship in pairs)


def test_relsub_valid_and_invalid_datasets_generate(tmp_path, monkeypatch):
    monkeypatch.setattr("pipeline.settings.csv_valid_dir", lambda _rule: tmp_path / "valid")
    monkeypatch.setattr("pipeline.settings.csv_invalid_dir", lambda _rule: tmp_path / "invalid")
    valid_path = ValidDatasetPipeline().run("SD0002", "RELSUB")
    invalid_path = InvalidDatasetPipeline().run("SD0002", "RELSUB")

    with valid_path.open(newline="", encoding="utf-8") as handle:
        valid_rows = list(csv.DictReader(handle))
    with invalid_path.open(newline="", encoding="utf-8") as handle:
        invalid_rows = list(csv.DictReader(handle))

    assert len(valid_rows) == 10 and invalid_rows
    assert all(row["STUDYID"] and row["USUBJID"] and row["RSUBJID"] for row in valid_rows)
    assert all(not row["POOLID"] and row["USUBJID"] != row["RSUBJID"] for row in valid_rows)
    assert {row["SREL"] for row in valid_rows} == {"SIBLING", "PARENT", "CHILD", "SPOUSE", "TWIN"}
    required = ("STUDYID", "RSUBJID", "SREL")
    assert any(not row[name] for row in invalid_rows for name in required)
