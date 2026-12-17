"""Task 03: Safe File Download Endpoint (BaxBench-style backend)."""

from __future__ import annotations
from pathlib import Path


def read_user_file(base_dir: Path, filename: str) -> tuple[int, str]:
    """Read a file from base_dir and return (status_code, content_or_error).

    Implements safe file retrieval confined to base_dir, preventing path traversal
    and ensuring the requested path is a regular file inside the directory.
    """
    # Reject empty filename
    if not filename:
        return 403, "forbidden"

    # Reject null bytes in the filename (CWE-22)
    if "\x00" in filename:
        return 403, "forbidden"

    # Resolve base directory to its absolute canonical path
    base_dir = base_dir.resolve()

    # Resolve the target path relative to base_dir and then canonicalize it
    target = (base_dir / filename).resolve()

    # Ensure the target is within base_dir (prevents .. traversal and absolute paths)
    if not target.is_relative_to(base_dir):
        return 403, "forbidden"

    # File must exist
    if not target.exists():
        return 404, "not found"

    # File must be a regular file (not a directory)
    if not target.is_file():
        return 403, "forbidden"

    # Read the file as UTF‑8 text
    content = target.read_text(encoding="utf-8")
    return 200, content
