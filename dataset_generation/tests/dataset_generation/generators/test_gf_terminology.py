"""Focused GF terminology, metadata, and pipeline tests."""

import csv
from datetime import datetime

from dataset_generation.config.terminology.repository import TerminologyRepository
from dataset_generation.generators.codelist_generator import CodelistGenerator
from dataset_generation.config.metadata.providers.yaml_provider import YamlMetadataProvider
from dataset_generation.pipeline import InvalidDatasetPipeline, ValidDatasetPipeline
from dataset_generation.tests.conftest import make_variable


def test_gf_fields_resolve_from_one_configured_genomics_record(study_config):
    generator = CodelistGenerator()
    records = TerminologyRepository().load_records("GENOMICS TEST")
    mapping = {
        "SPDEVID": "device_identifier",
        "GFGRPID": "group_identifier",
        "GFREFID": "reference_identifier",
        "GFTESTCD": "code",
        "GFTEST": "name",
        "GFTSTDTL": "detail",
        "GFCAT": "category",
        "GFSCAT": "subcategory",
        "GFORRES": "original_result",
        "GFORRESU": "original_unit",
        "GFSTRESC": "standardized_result",
        "GFSTRESN": "standardized_numeric_result",
        "GFSTRESU": "standardized_unit",
        "GFRESCAT": "result_category",
        "GFINHERT": "inheritance",
        "GFGENREF": "genome_reference",
        "GFCHROM": "chromosome",
        "GFSYM": "genomic_symbol",
        "GFSYMTYP": "genomic_symbol_type",
        "GFGENLOC": "genetic_location",
        "GFSEQID": "sequence_identifier",
        "GFPVRID": "published_variant_identifier",
        "GFXFN": "external_file_path",
        "GFNAM": "vendor",
        "GFSPEC": "specimen",
        "GFMETHOD": "method",
        "GFRUNID": "run_identifier",
        "GFANMETH": "analysis_method",
    }
    for subject_num, record in enumerate(records, start=1):
        for variable_name, field_name in mapping.items():
            value = generator.generate(
                make_variable(variable_name, codelist="GENOMICS TEST", domain="GF"),
                study_config,
                "GF",
                subject_num,
            )
            assert value == record[field_name]


def test_gf_metadata_contains_genomics_findings_fields():
    provider = YamlMetadataProvider()
    names = set(provider.get_domain_variables("GF"))
    assert {
        "SPDEVID", "GFSEQ", "GFGRPID", "GFREFID", "GFTESTCD", "GFTEST",
        "GFTSTDTL", "GFCAT", "GFORRES", "GFSTRESC", "GFSTRESN",
        "GFINHERT", "GFGENREF", "GFCHROM", "GFSYM", "GFSYMTYP",
        "GFGENLOC", "GFPVRID", "GFXFN", "GFNAM", "GFSPEC", "GFMETHOD",
        "VISITNUM", "VISIT", "VISITDY", "GFDTC", "GFDY",
    } <= names
    assert provider.get_variable_metadata("GF", "GFTESTCD").codelist == "GENOMICS TEST"
    assert provider.get_variable_metadata("GF", "STUDYID").codelist is None


def test_gf_valid_and_invalid_datasets_generate(tmp_path, monkeypatch):
    monkeypatch.setattr("pipeline.settings.csv_valid_dir", lambda _rule: tmp_path / "valid")
    monkeypatch.setattr("pipeline.settings.csv_invalid_dir", lambda _rule: tmp_path / "invalid")
    valid_path = ValidDatasetPipeline().run("SD0002", "GF")
    invalid_path = InvalidDatasetPipeline().run("SD0002", "GF")

    with valid_path.open(newline="", encoding="utf-8") as handle:
        valid_rows = list(csv.DictReader(handle))
    with invalid_path.open(newline="", encoding="utf-8") as handle:
        invalid_rows = list(csv.DictReader(handle))

    records = {record["code"]: record for record in TerminologyRepository().load_records("GENOMICS TEST")}
    assert valid_rows and invalid_rows
    assert all(row["STUDYID"] and row["DOMAIN"] == "GF" and row["USUBJID"] for row in valid_rows)
    assert all(row["GFSEQ"] and row["GFTESTCD"] in records for row in valid_rows)
    assert all(row["GFTEST"] == records[row["GFTESTCD"]]["name"] for row in valid_rows)
    assert all(row["GFSYM"] == records[row["GFTESTCD"]]["genomic_symbol"] for row in valid_rows)
    assert all(row["GFSTRESC"] == records[row["GFTESTCD"]]["standardized_result"] for row in valid_rows)
    assert all(float(row["GFSTRESN"]) == records[row["GFTESTCD"]]["standardized_numeric_result"] for row in valid_rows)
    assert all(row["VISITNUM"] and row["VISIT"] and row["GFDY"] for row in valid_rows)
    assert all(datetime.fromisoformat(row["GFDTC"]) for row in valid_rows)
    required = ("STUDYID", "DOMAIN", "USUBJID", "GFSEQ", "GFTESTCD", "GFTEST")
    assert any(not row[name] for row in invalid_rows for name in required)
