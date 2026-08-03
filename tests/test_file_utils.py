"""
Unit tests for utils/file_utils.py.

Covers:
    - ensure_dir: creates dir, returns path, raises on OSError
    - ensure_parent: creates parent of a file path
    - assert_dir_exists: passes for existing dir, raises for missing
    - exists: True/False for present/absent paths
    - assert_file_exists: passes for existing file, raises for missing
    - validate_extension: passes for allowed ext, raises for disallowed
    - list_files: returns sorted list, filters by extension, raises for missing dir
    - delete_file: deletes existing file, no-op for missing, raises on OSError
    - copy_file: copies file, creates parent, raises for missing src
    - move_file: moves file, creates parent, raises for missing src
    - read_text: returns content, raises for missing file
    - write_text: writes content, creates parent, raises on OSError
"""

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from utils.exceptions import FileOperationError


# ---------------------------------------------------------------------------
# ensure_dir
# ---------------------------------------------------------------------------

class TestEnsureDir:
    def test_creates_directory(self, tmp_path):
        from utils.file_utils import ensure_dir
        target = tmp_path / "new" / "nested"
        result = ensure_dir(target)
        assert result.is_dir()

    def test_returns_path(self, tmp_path):
        from utils.file_utils import ensure_dir
        result = ensure_dir(tmp_path / "dir")
        assert isinstance(result, Path)

    def test_accepts_string(self, tmp_path):
        from utils.file_utils import ensure_dir
        result = ensure_dir(str(tmp_path / "str_dir"))
        assert result.is_dir()

    def test_existing_dir_no_error(self, tmp_path):
        from utils.file_utils import ensure_dir
        ensure_dir(tmp_path)  # already exists — must not raise

    def test_raises_file_operation_error_on_oserror(self, tmp_path):
        from utils.file_utils import ensure_dir
        with patch("utils.file_utils.Path.mkdir", side_effect=OSError("permission denied")):
            with pytest.raises(FileOperationError, match="Cannot create directory"):
                ensure_dir(tmp_path / "blocked")


# ---------------------------------------------------------------------------
# ensure_parent
# ---------------------------------------------------------------------------

class TestEnsureParent:
    def test_creates_parent_directory(self, tmp_path):
        from utils.file_utils import ensure_parent
        file_path = tmp_path / "subdir" / "file.csv"
        ensure_parent(file_path)
        assert file_path.parent.is_dir()

    def test_returns_parent_path(self, tmp_path):
        from utils.file_utils import ensure_parent
        file_path = tmp_path / "subdir" / "file.csv"
        result = ensure_parent(file_path)
        assert result == file_path.parent


# ---------------------------------------------------------------------------
# assert_dir_exists
# ---------------------------------------------------------------------------

class TestAssertDirExists:
    def test_passes_for_existing_dir(self, tmp_path):
        from utils.file_utils import assert_dir_exists
        result = assert_dir_exists(tmp_path)
        assert result == tmp_path

    def test_raises_for_missing_dir(self, tmp_path):
        from utils.file_utils import assert_dir_exists
        with pytest.raises(FileOperationError, match="Required directory not found"):
            assert_dir_exists(tmp_path / "missing")

    def test_raises_when_path_is_a_file(self, tmp_path):
        from utils.file_utils import assert_dir_exists
        f = tmp_path / "file.txt"
        f.write_text("x")
        with pytest.raises(FileOperationError):
            assert_dir_exists(f)


# ---------------------------------------------------------------------------
# exists
# ---------------------------------------------------------------------------

class TestExists:
    def test_true_for_existing_file(self, tmp_path):
        from utils.file_utils import exists
        f = tmp_path / "file.txt"
        f.write_text("x")
        assert exists(f) is True

    def test_true_for_existing_dir(self, tmp_path):
        from utils.file_utils import exists
        assert exists(tmp_path) is True

    def test_false_for_missing_path(self, tmp_path):
        from utils.file_utils import exists
        assert exists(tmp_path / "ghost.txt") is False

    def test_accepts_string(self, tmp_path):
        from utils.file_utils import exists
        assert exists(str(tmp_path)) is True


# ---------------------------------------------------------------------------
# assert_file_exists
# ---------------------------------------------------------------------------

class TestAssertFileExists:
    def test_passes_for_existing_file(self, tmp_path):
        from utils.file_utils import assert_file_exists
        f = tmp_path / "file.csv"
        f.write_text("data")
        result = assert_file_exists(f)
        assert result == f

    def test_raises_for_missing_file(self, tmp_path):
        from utils.file_utils import assert_file_exists
        with pytest.raises(FileOperationError, match="Required file not found"):
            assert_file_exists(tmp_path / "missing.csv")

    def test_raises_when_path_is_a_directory(self, tmp_path):
        from utils.file_utils import assert_file_exists
        with pytest.raises(FileOperationError):
            assert_file_exists(tmp_path)


# ---------------------------------------------------------------------------
# validate_extension
# ---------------------------------------------------------------------------

class TestValidateExtension:
    def test_passes_for_allowed_extension(self, tmp_path):
        from utils.file_utils import validate_extension
        f = tmp_path / "data.csv"
        result = validate_extension(f, [".csv", ".ttl"])
        assert result == f

    def test_case_insensitive_match(self, tmp_path):
        from utils.file_utils import validate_extension
        f = tmp_path / "data.CSV"
        result = validate_extension(f, [".csv"])
        assert result == f

    def test_raises_for_disallowed_extension(self, tmp_path):
        from utils.file_utils import validate_extension
        f = tmp_path / "data.xlsx"
        with pytest.raises(FileOperationError, match="Invalid extension"):
            validate_extension(f, [".csv", ".ttl"])

    def test_raises_with_allowed_list_in_message(self, tmp_path):
        from utils.file_utils import validate_extension
        f = tmp_path / "data.json"
        with pytest.raises(FileOperationError, match=r"\.csv"):
            validate_extension(f, [".csv"])


# ---------------------------------------------------------------------------
# list_files
# ---------------------------------------------------------------------------

class TestListFiles:
    def test_returns_all_files(self, tmp_path):
        from utils.file_utils import list_files
        (tmp_path / "a.csv").write_text("")
        (tmp_path / "b.csv").write_text("")
        result = list_files(tmp_path)
        assert len(result) == 2

    def test_filters_by_extension(self, tmp_path):
        from utils.file_utils import list_files
        (tmp_path / "a.csv").write_text("")
        (tmp_path / "b.ttl").write_text("")
        result = list_files(tmp_path, ".csv")
        assert all(f.suffix == ".csv" for f in result)
        assert len(result) == 1

    def test_returns_sorted_list(self, tmp_path):
        from utils.file_utils import list_files
        (tmp_path / "c.csv").write_text("")
        (tmp_path / "a.csv").write_text("")
        (tmp_path / "b.csv").write_text("")
        result = list_files(tmp_path, ".csv")
        names = [f.name for f in result]
        assert names == sorted(names)

    def test_returns_empty_list_for_empty_dir(self, tmp_path):
        from utils.file_utils import list_files
        result = list_files(tmp_path)
        assert result == []

    def test_raises_for_missing_directory(self, tmp_path):
        from utils.file_utils import list_files
        with pytest.raises(FileOperationError):
            list_files(tmp_path / "missing")

    def test_excludes_subdirectories(self, tmp_path):
        from utils.file_utils import list_files
        (tmp_path / "subdir").mkdir()
        (tmp_path / "file.csv").write_text("")
        result = list_files(tmp_path)
        assert all(f.is_file() for f in result)


# ---------------------------------------------------------------------------
# delete_file
# ---------------------------------------------------------------------------

class TestDeleteFile:
    def test_deletes_existing_file(self, tmp_path):
        from utils.file_utils import delete_file
        f = tmp_path / "file.csv"
        f.write_text("data")
        delete_file(f)
        assert not f.exists()

    def test_no_op_for_missing_file(self, tmp_path):
        from utils.file_utils import delete_file
        delete_file(tmp_path / "ghost.csv")  # must not raise

    def test_raises_on_oserror(self, tmp_path):
        from utils.file_utils import delete_file
        f = tmp_path / "file.csv"
        f.write_text("data")
        with patch("utils.file_utils.Path.unlink", side_effect=OSError("locked")):
            with pytest.raises(FileOperationError, match="Cannot delete file"):
                delete_file(f)


# ---------------------------------------------------------------------------
# copy_file
# ---------------------------------------------------------------------------

class TestCopyFile:
    def test_copies_file_to_destination(self, tmp_path):
        from utils.file_utils import copy_file
        src = tmp_path / "src.csv"
        src.write_text("content")
        dst = tmp_path / "subdir" / "dst.csv"
        result = copy_file(src, dst)
        assert result.read_text() == "content"

    def test_creates_destination_parent(self, tmp_path):
        from utils.file_utils import copy_file
        src = tmp_path / "src.csv"
        src.write_text("x")
        dst = tmp_path / "new" / "nested" / "dst.csv"
        copy_file(src, dst)
        assert dst.parent.is_dir()

    def test_returns_destination_path(self, tmp_path):
        from utils.file_utils import copy_file
        src = tmp_path / "src.csv"
        src.write_text("x")
        dst = tmp_path / "dst.csv"
        result = copy_file(src, dst)
        assert result == dst

    def test_raises_for_missing_source(self, tmp_path):
        from utils.file_utils import copy_file
        with pytest.raises(FileOperationError):
            copy_file(tmp_path / "missing.csv", tmp_path / "dst.csv")


# ---------------------------------------------------------------------------
# move_file
# ---------------------------------------------------------------------------

class TestMoveFile:
    def test_moves_file_to_destination(self, tmp_path):
        from utils.file_utils import move_file
        src = tmp_path / "src.csv"
        src.write_text("content")
        dst = tmp_path / "subdir" / "dst.csv"
        move_file(src, dst)
        assert dst.read_text() == "content"
        assert not src.exists()

    def test_creates_destination_parent(self, tmp_path):
        from utils.file_utils import move_file
        src = tmp_path / "src.csv"
        src.write_text("x")
        dst = tmp_path / "new" / "dst.csv"
        move_file(src, dst)
        assert dst.parent.is_dir()

    def test_returns_destination_path(self, tmp_path):
        from utils.file_utils import move_file
        src = tmp_path / "src.csv"
        src.write_text("x")
        dst = tmp_path / "dst.csv"
        result = move_file(src, dst)
        assert result == dst

    def test_raises_for_missing_source(self, tmp_path):
        from utils.file_utils import move_file
        with pytest.raises(FileOperationError):
            move_file(tmp_path / "missing.csv", tmp_path / "dst.csv")


# ---------------------------------------------------------------------------
# read_text
# ---------------------------------------------------------------------------

class TestReadText:
    def test_returns_file_content(self, tmp_path):
        from utils.file_utils import read_text
        f = tmp_path / "file.txt"
        f.write_text("hello world", encoding="utf-8")
        assert read_text(f) == "hello world"

    def test_raises_for_missing_file(self, tmp_path):
        from utils.file_utils import read_text
        with pytest.raises(FileOperationError):
            read_text(tmp_path / "missing.txt")

    def test_raises_on_oserror(self, tmp_path):
        from utils.file_utils import read_text
        f = tmp_path / "file.txt"
        f.write_text("x")
        with patch("utils.file_utils.Path.read_text", side_effect=OSError("unreadable")):
            with pytest.raises(FileOperationError, match="Cannot read file"):
                read_text(f)

    def test_respects_encoding(self, tmp_path):
        from utils.file_utils import read_text
        f = tmp_path / "file.txt"
        f.write_text("café", encoding="utf-8")
        assert read_text(f, encoding="utf-8") == "café"


# ---------------------------------------------------------------------------
# write_text
# ---------------------------------------------------------------------------

class TestWriteText:
    def test_writes_content_to_file(self, tmp_path):
        from utils.file_utils import write_text
        f = tmp_path / "output.txt"
        write_text(f, "hello")
        assert f.read_text(encoding="utf-8") == "hello"

    def test_creates_parent_directory(self, tmp_path):
        from utils.file_utils import write_text
        f = tmp_path / "new" / "nested" / "output.txt"
        write_text(f, "data")
        assert f.parent.is_dir()

    def test_returns_written_path(self, tmp_path):
        from utils.file_utils import write_text
        f = tmp_path / "output.txt"
        result = write_text(f, "data")
        assert result == f

    def test_raises_on_oserror(self, tmp_path):
        from utils.file_utils import write_text
        f = tmp_path / "output.txt"
        with patch("utils.file_utils.Path.write_text", side_effect=OSError("disk full")):
            with pytest.raises(FileOperationError, match="Cannot write file"):
                write_text(f, "data")
