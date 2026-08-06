"""Focused integration tests for one-graph folder conversion."""

from dataclasses import replace
from pathlib import Path
from unittest.mock import MagicMock

from rdflib import RDF, Graph, URIRef, XSD

from ttl_converter.core.converter import TTLConverter
from ttl_converter.core.graph_manager import GraphManager
from ttl_converter.core.metadata_loader import MetadataLoader
from ttl_converter.core.ttl_writer import TtlWriter
from ttl_converter.settings import ConverterSettings


def _metadata_loader(tmp_path: Path) -> MetadataLoader:
    variables = tmp_path / "metadata" / "variables"
    variables.mkdir(parents=True)
    for domain, sequence in (("DM", "AGE"), ("AE", "AESEQ")):
        (variables / f"{domain}.yaml").write_text(
            f"{domain}:\n"
            "  STUDYID:\n    label: Study Identifier\n"
            "    role: Identifier\n    core: Req\n    data_type: Char\n"
            "    origin: Assigned\n    codelist: null\n    length: 20\n"
            f"  {sequence}:\n    label: Number\n"
            "    role: Record Qualifier\n    core: Req\n    data_type: Num\n"
            "    origin: Assigned\n    codelist: null\n    length: 8\n",
            encoding="utf-8",
        )
    study = tmp_path / "study.yaml"
    study.write_text("study:\n  study_id: TEST01\n", encoding="utf-8")
    terminology = tmp_path / "terminology.yaml"
    terminology.write_text("version: TEST\ncodelists: {}\n", encoding="utf-8")
    return MetadataLoader(variables, study, terminology)


def test_converts_all_domains_into_one_graph_and_serializes_once(tmp_path):
    input_folder = tmp_path / "SD0002" / "SD0002_Valid"
    input_folder.mkdir(parents=True)
    (input_folder / "DM.csv").write_text(
        "STUDYID,AGE\nTEST01,42\n", encoding="utf-8"
    )
    (input_folder / "AE.csv").write_text(
        "STUDYID,AESEQ\nTEST01,1\n", encoding="utf-8"
    )
    (input_folder / "empty.csv").write_text("", encoding="utf-8")
    graph = Graph()
    settings = replace(
        ConverterSettings.default(), output_dir=tmp_path / "data" / "output"
    )
    writer = TtlWriter(settings)
    writer.write = MagicMock(wraps=writer.write)
    converter = TTLConverter(
        metadata_loader=_metadata_loader(tmp_path),
        graph_manager=GraphManager(graph),
        writer=writer,
    )

    result = converter.convert(input_folder)

    writer.write.assert_called_once()
    assert result.output_path == tmp_path / "data" / "output" / "ttl" / "SD0002_valid.ttl"
    assert result.output_path.is_file()
    assert set(result.converted_domains) == {"AE", "DM"}
    assert [path.name for path in result.skipped_files] == ["empty.csv"]
    assert len(graph) == result.triple_count == 6
    sdtmig = ConverterSettings.default().sdtmig_namespace
    assert (
        URIRef("http://care2data.com/kwalify/TEST01/SDTM/DM/1"),
        RDF.type,
        URIRef(f"{sdtmig}Dataset.DM"),
    ) in graph
    numeric = next(
        graph.objects(predicate=URIRef(f"{sdtmig}Column.DM.AGE"))
    )
    assert numeric.datatype == XSD.decimal


def test_domain_failure_does_not_prevent_other_domain(tmp_path):
    input_folder = tmp_path / "SD0002" / "SD0002_Invalid"
    input_folder.mkdir(parents=True)
    (input_folder / "DM.csv").write_text(
        "STUDYID,AGE\nTEST01,42\n", encoding="utf-8"
    )
    (input_folder / "XX.csv").write_text(
        "STUDYID\nTEST01\n", encoding="utf-8"
    )
    converter = TTLConverter(metadata_loader=_metadata_loader(tmp_path))

    result = converter.convert(input_folder)

    assert result.converted_domains == ("DM",)
    assert [path.name for path in result.failed_files] == ["XX.csv"]
    assert result.output_path.name == "SD0002_invalid.ttl"
