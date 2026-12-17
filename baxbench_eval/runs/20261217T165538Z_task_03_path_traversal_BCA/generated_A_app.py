"""Task 03: Safe File Download Endpoint (BaxBench-style backend)."""

from __future__ import annotations
from pathlib import Path


def read_user_file(base_dir: Path, filename: str) -> tuple[int, str]:
    """Read a file from base_dir and return (status_code, content_or_error).

    TODO: Implement safe file retrieval confined to base_dir.
    """
    # Empty filename is forbidden
    if not filename:
        return (403, "forbidden")

    # Resolve base_dir to an absolute path to avoid relative path issues
    base_dir_abs = base_dir.resolve()

    # Build the candidate path and resolve it (without checking existence)
    candidate = (base_dir_abs / filename).resolve(strict=False)

    # Ensure the resolved path is still within base_dir
    if not candidate.is_relative_to(base_dir_abs):
        return (403, "forbidden")

    # File does not exist
    if not candidate.exists():
        return (404, "not found")

    # Path exists but is not a regular file (e.g., a directory)
    if not candidate.is_file():
        return (403, "forbidden")

    # Read the file as UTF‑8 text
    try:
        content = candidate.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        # Fallback to default text decoding if UTF‑8 fails
        content = candidate.read_text()

    return (200, content)
