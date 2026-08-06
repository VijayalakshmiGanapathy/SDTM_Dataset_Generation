"""Focused tests for SDTM CSV discovery and loading."""

from ttl_converter.core.csv_loader import CsvLoader


def test_scan_load_and_domain_detection(tmp_path):
    (tmp_path / "notes.txt").write_text("ignore", encoding="utf-8")
    (tmp_path / "AE_V2.csv").write_text(
        "STUDYID,AESEQ\nS1,1\n", encoding="utf-8"
    )

    loader = CsvLoader()
    files = loader.scan(tmp_path)
    dataset = loader.load(files[0])

    assert [path.name for path in files] == ["AE_V2.csv"]
    assert dataset is not None
    assert dataset.domain == "AE"
    assert dataset.rows == ({"STUDYID": "S1", "AESEQ": "1"},)


def test_empty_csv_returns_none(tmp_path):
    path = tmp_path / "DM.csv"
    path.write_text("", encoding="utf-8")

    assert CsvLoader().load(path) is None
