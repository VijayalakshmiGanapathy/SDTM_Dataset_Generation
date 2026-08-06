"""Focused tests for path-based converter metadata."""

from ttl_converter.core.metadata_loader import MetadataLoader


def test_loads_study_terminology_and_domain_metadata(tmp_path):
    variables = tmp_path / "variables"
    variables.mkdir()
    (variables / "DM.yaml").write_text(
        "DM:\n  STUDYID:\n    label: Study Identifier\n"
        "    role: Identifier\n    core: Req\n    data_type: Char\n"
        "    origin: Assigned\n    codelist: null\n    length: 20\n",
        encoding="utf-8",
    )
    study = tmp_path / "study.yaml"
    study.write_text("study:\n  study_id: TEST01\n", encoding="utf-8")
    terminology = tmp_path / "terminology.yaml"
    terminology.write_text("version: TEST\ncodelists: {}\n", encoding="utf-8")

    loader = MetadataLoader(variables, study, terminology)
    metadata = loader.variables_for("dm")["STUDYID"]

    assert loader.study_id == "TEST01"
    assert loader.terminology["version"] == "TEST"
    assert metadata.label == "Study Identifier"
    assert metadata.data_type == "Char"
