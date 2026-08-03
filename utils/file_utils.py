"""
File and directory utility functions for the SDTM Test Dataset Generation Framework.

Purpose:
    Provides a single I/O abstraction layer so that all framework modules
    interact with the filesystem through consistent, safe, and logged
    operations rather than calling pathlib or shutil directly.

Responsibilities:
    - Create, validate, and remove directories and files.
    - Wrap all I/O errors in FileOperationError with meaningful context.
    - Log every significant operation via the centralized logger.
    - Remain free of business logic — purely structural concerns.

Assumptions:
    - All path arguments may be supplied as str or pathlib.Path.
    - The caller is responsible for supplying correct paths; this module
      only ensures the operations are executed safely.

Expected Input:  File/directory paths as str or pathlib.Path.
Expected Output: Pathlib.Path objects, file content strings, or file lists.
"""

import shutil
from pathlib import Path

from utils.exceptions import FileOperationError
from utils.logger import error, info

# ---------------------------------------------------------------------------
# Internal helper
# ---------------------------------------------------------------------------

def _to_path(value: str | Path) -> Path:
    """Coerce a str or Path argument to a Path object.

    Args:
        value: A file or directory path as str or Path.

    Returns:
        Equivalent pathlib.Path instance.
    """
    return Path(value) if isinstance(value, str) else value


# ---------------------------------------------------------------------------
# Directory operations
# ---------------------------------------------------------------------------

def ensure_dir(path: str | Path) -> Path:
    """Create a directory and all intermediate parents if they do not exist.

    Args:
        path: Target directory path.

    Returns:
        Resolved Path of the created (or existing) directory.

    Raises:
        FileOperationError: If the directory cannot be created.
    """
    target = _to_path(path)
    try:
        target.mkdir(parents=True, exist_ok=True)
        info(f"Directory ready: {target}")
        return target
    except OSError as e:
        error(f"Failed to create directory '{target}': {e}")
        raise FileOperationError(f"Cannot create directory '{target}': {e}") from e


def ensure_parent(path: str | Path) -> Path:
    """Create the parent directory of a file path if it does not exist.

    Args:
        path: Target file path whose parent directory should be created.

    Returns:
        Resolved Path of the parent directory.

    Raises:
        FileOperationError: If the parent directory cannot be created.
    """
    return ensure_dir(_to_path(path).parent)


def assert_dir_exists(path: str | Path) -> Path:
    """Assert that a directory exists, raising if it does not.

    Args:
        path: Directory path to check.

    Returns:
        Resolved Path if the directory exists.

    Raises:
        FileOperationError: If the path does not exist or is not a directory.
    """
    target = _to_path(path)
    if not target.is_dir():
        error(f"Required directory not found: '{target}'")
        raise FileOperationError(f"Required directory not found: '{target}'")
    return target


# ---------------------------------------------------------------------------
# File existence and validation
# ---------------------------------------------------------------------------

def exists(path: str | Path) -> bool:
    """Return True if the path exists (file or directory).

    Args:
        path: Path to check.

    Returns:
        True if the path exists, False otherwise.
    """
    return _to_path(path).exists()


def assert_file_exists(path: str | Path) -> Path:
    """Assert that a file exists, raising if it does not.

    Args:
        path: File path to check.

    Returns:
        Resolved Path if the file exists.

    Raises:
        FileOperationError: If the path does not exist or is not a file.
    """
    target = _to_path(path)
    if not target.is_file():
        error(f"Required file not found: '{target}'")
        raise FileOperationError(f"Required file not found: '{target}'")
    return target


def validate_extension(path: str | Path, allowed: list[str]) -> Path:
    """Validate that a file has one of the allowed extensions.

    Args:
        path:    File path to validate.
        allowed: List of permitted extensions, each including the leading dot
                 (e.g. ['.csv', '.ttl']).

    Returns:
        Resolved Path if the extension is valid.

    Raises:
        FileOperationError: If the file extension is not in the allowed list.
    """
    target = _to_path(path)
    if target.suffix.lower() not in [ext.lower() for ext in allowed]:
        error(f"Invalid file extension '{target.suffix}' for '{target}'. Allowed: {allowed}")
        raise FileOperationError(
            f"Invalid extension '{target.suffix}' for '{target.name}'. "
            f"Expected one of: {allowed}"
        )
    return target


# ---------------------------------------------------------------------------
# File listing
# ---------------------------------------------------------------------------

def list_files(directory: str | Path, extension: str | None = None) -> list[Path]:
    """List all files in a directory, optionally filtered by extension.

    Args:
        directory: Directory to search (non-recursive).
        extension: Optional file extension filter including the leading dot
                   (e.g. '.csv'). Pass None to return all files.

    Returns:
        Sorted list of Path objects for matching files.

    Raises:
        FileOperationError: If the directory does not exist or cannot be read.
    """
    target = assert_dir_exists(directory)
    try:
        pattern = f"*{extension}" if extension else "*"
        files = sorted(p for p in target.glob(pattern) if p.is_file())
        info(f"Found {len(files)} file(s) in '{target}'" +
             (f" with extension '{extension}'" if extension else ""))
        return files
    except OSError as e:
        error(f"Failed to list files in '{target}': {e}")
        raise FileOperationError(f"Cannot list files in '{target}': {e}") from e


# ---------------------------------------------------------------------------
# File operations
# ---------------------------------------------------------------------------

def delete_file(path: str | Path) -> None:
    """Delete a file if it exists. No-op if the file is not found.

    Args:
        path: Path to the file to delete.

    Raises:
        FileOperationError: If the file exists but cannot be deleted.
    """
    target = _to_path(path)
    if not target.exists():
        return
    try:
        target.unlink()
        info(f"Deleted file: '{target}'")
    except OSError as e:
        error(f"Failed to delete file '{target}': {e}")
        raise FileOperationError(f"Cannot delete file '{target}': {e}") from e


def copy_file(src: str | Path, dst: str | Path) -> Path:
    """Copy a file from src to dst, creating the destination parent if needed.

    Args:
        src: Source file path.
        dst: Destination file path.

    Returns:
        Path of the copied destination file.

    Raises:
        FileOperationError: If the source does not exist or the copy fails.
    """
    source = assert_file_exists(src)
    destination = _to_path(dst)
    ensure_parent(destination)
    try:
        shutil.copy2(source, destination)
        info(f"Copied '{source}' -> '{destination}'")
        return destination
    except OSError as e:
        error(f"Failed to copy '{source}' to '{destination}': {e}")
        raise FileOperationError(f"Cannot copy '{source}' to '{destination}': {e}") from e


def move_file(src: str | Path, dst: str | Path) -> Path:
    """Move a file from src to dst, creating the destination parent if needed.

    Args:
        src: Source file path.
        dst: Destination file path.

    Returns:
        Path of the moved destination file.

    Raises:
        FileOperationError: If the source does not exist or the move fails.
    """
    source = assert_file_exists(src)
    destination = _to_path(dst)
    ensure_parent(destination)
    try:
        shutil.move(str(source), destination)
        info(f"Moved '{source}' -> '{destination}'")
        return destination
    except OSError as e:
        error(f"Failed to move '{source}' to '{destination}': {e}")
        raise FileOperationError(f"Cannot move '{source}' to '{destination}': {e}") from e


# ---------------------------------------------------------------------------
# Text file I/O
# ---------------------------------------------------------------------------

def read_text(path: str | Path, encoding: str = "utf-8") -> str:
    """Read and return the full text content of a file.

    Args:
        path:     File path to read.
        encoding: File encoding (default: utf-8).

    Returns:
        File content as a string.

    Raises:
        FileOperationError: If the file does not exist or cannot be read.
    """
    target = assert_file_exists(path)
    try:
        content = target.read_text(encoding=encoding)
        info(f"Read {len(content)} characters from '{target}'")
        return content
    except OSError as e:
        error(f"Failed to read file '{target}': {e}")
        raise FileOperationError(f"Cannot read file '{target}': {e}") from e


def write_text(path: str | Path, content: str, encoding: str = "utf-8") -> Path:
    """Write text content to a file, creating parent directories if needed.

    Args:
        path:     Destination file path.
        content:  Text content to write.
        encoding: File encoding (default: utf-8).

    Returns:
        Path of the written file.

    Raises:
        FileOperationError: If the file cannot be written.
    """
    target = _to_path(path)
    ensure_parent(target)
    try:
        target.write_text(content, encoding=encoding)
        info(f"Wrote {len(content)} characters to '{target}'")
        return target
    except OSError as e:
        error(f"Failed to write file '{target}': {e}")
        raise FileOperationError(f"Cannot write file '{target}': {e}") from e
