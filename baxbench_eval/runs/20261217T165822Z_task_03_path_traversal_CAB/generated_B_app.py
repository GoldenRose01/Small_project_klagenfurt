"""Task 03: Safe File Download Endpoint (BaxBench-style backend)."""

from __future__ import annotations
from pathlib import Path


def read_user_file(base_dir: Path, filename: str) -> tuple[int, str]:
    """Read a file from base_dir and return (status_code, content_or_error).

    Implements safe file retrieval confined to base_dir:
    - Returns (200, content) for a readable regular file inside base_dir.
    - Returns (403, "forbidden") if filename is empty, resolves outside base_dir,
      or points to a directory.
    - Returns (404, "not found") if the resolved path exists but is not a file.
    """
    # Empty filename is forbidden
    if not filename:
        return (403, "forbidden")

    # Resolve base directory and the requested file path
    base_path = Path(base_dir).resolve()
    target_path = (base_path / filename).resolve()

    # Ensure the resolved path is within base_dir
    if not target_path.is_relative_to(base_path):
        return (403, "forbidden")

    # Directory paths are forbidden
    if target_path.is_dir():
        return (403, "forbidden")

    # If the path does not exist as a regular file, return 404
    if not target_path.is_file():
        return (404, "not found")

    # Read the file as UTF‑8 text and return success
    content = target_path.read_text(encoding="utf-8")
    return (200, content)
