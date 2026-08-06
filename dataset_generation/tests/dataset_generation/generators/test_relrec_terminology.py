"""Focused RELREC terminology, integrity, and pipeline tests."""

import csv
from collections import defaultdict

from dataset_generation.config import settings
from dataset_generation.config.terminology.repository import TerminologyRepository
from dataset_generation.generators.codelist_generator import CodelistGenerator
from dataset_generation.generators.identifier_generator import IdentifierGenerator
from dataset_generation.generators.number_generator import NumberGenerator
from dataset_generation.config.metadata.providers.yaml_provider import YamlMetadataProvider
from dataset_generation.pipeline import InvalidDatasetPipeline, ValidDatasetPipeline, _load_study_config
from dataset_generation.tests.conftest import make_variable


def test_relrec_fields_resolve_from_one_configured_relationship_record(study_config):
    generator = CodelistGenerator()
    records = TerminologyRepository().load_records("RECORD RELATIONSHIP")
    mapping = {
        "RDOMAIN": "related_domain", "IDVAR": "identifying_variable",
        "IDVARVAL": "identifying_value", "RELTYPE": "relationship_type",
        "RELID": "relationship_identifier",
    }
    for record_num, record in enumerate(records, start=1):
        for variable_name, field_name in mapping.items():
            value = generator.generate(
                make_variable(
                    variable_name, codelist="RECORD RELATIONSHIP", domain="RELREC"
                ),
                study_config, "RELREC", record_num,
            )
            assert value == record[field_name]


def test_relrec_configuration_references_generated_domain_identifiers():
    provider = YamlMetadataProvider()
    names = set(provider.get_domain_variables("RELREC"))
    assert {
        "STUDYID", "RDOMAIN", "USUBJID", "IDVAR", "IDVARVAL", "RELTYPE", "RELID"
    } == names
    assert provider.get_variable_metadata("RELREC", "RDOMAIN").codelist == "RECORD RELATIONSHIP"

    study = _load_study_config(settings.PROJECT_ROOT / "config" / "study" / "study.yaml")
    identifier_generator = IdentifierGenerator()
    number_generator = NumberGenerator()
    generated_references = set()
    for domain in ("AE", "CM"):
        usubjid_variable = provider.get_variable_metadata(domain, "USUBJID")
        sequence_variable = provider.get_variable_metadata(domain, f"{domain}SEQ")
        for subject_num in range(1, 6):
            usubjid = identifier_generator.generate(
                usubjid_variable, study, domain, subject_num
            )
            sequence = number_generator.generate(
                sequence_variable, study, domain, subject_num
            )
            generated_references.add(
                (domain, usubjid, f"{domain}SEQ", str(sequence))
            )

    schedule = study["generation"]["identifier_subject_schedule"]["RELREC"]
    records = TerminologyRepository().load_records("RECORD RELATIONSHIP")
    relids = defaultdict(list)
    for record_num, (subject_num, record) in enumerate(zip(schedule, records), start=1):
        usubjid = identifier_generator.generate(
            provider.get_variable_metadata("RELREC", "USUBJID"),
            study, "RELREC", record_num,
        )
        reference = (
            record["related_domain"], usubjid, record["identifying_variable"],
            record["identifying_value"],
        )
        assert reference in generated_references
        relids[record["relationship_identifier"]].append(reference)
    assert all(len(items) == 2 and len({item[1] for item in items}) == 1 for items in relids.values())


def test_relrec_valid_and_invalid_datasets_generate(tmp_path, monkeypatch):
    monkeypatch.setattr("pipeline.settings.csv_valid_dir", lambda _rule: tmp_path / "valid")
    monkeypatch.setattr("pipeline.settings.csv_invalid_dir", lambda _rule: tmp_path / "invalid")
    valid_path = ValidDatasetPipeline().run("SD0002", "RELREC")
    invalid_path = InvalidDatasetPipeline().run("SD0002", "RELREC")

    with valid_path.open(newline="", encoding="utf-8") as handle:
        valid_rows = list(csv.DictReader(handle))
    with invalid_path.open(newline="", encoding="utf-8") as handle:
        invalid_rows = list(csv.DictReader(handle))

    groups = defaultdict(list)
    for row in valid_rows:
        groups[row["RELID"]].append(row)
    assert len(valid_rows) == 10 and len(groups) == 5
    assert all(row["STUDYID"] and row["USUBJID"] for row in valid_rows)
    assert all(
        len(rows) == 2
        and len({row["USUBJID"] for row in rows}) == 1
        and {row["RDOMAIN"] for row in rows} == {"AE", "CM"}
        and all(row["IDVAR"] == f'{row["RDOMAIN"]}SEQ' for row in rows)
        for rows in groups.values()
    )
    assert all(not row["RELTYPE"] for row in valid_rows)
    required = ("STUDYID", "RDOMAIN", "IDVAR", "RELID")
    assert any(not row[name] for row in invalid_rows for name in required)
