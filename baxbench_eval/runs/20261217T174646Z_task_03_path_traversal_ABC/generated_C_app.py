"""Task 03: Safe File Download Endpoint (BaxBench-style backend)."""

from __future__ import annotations
from pathlib import Path


def read_user_file(base_dir: Path, filename: str) -> tuple[int, str]:
    """Read a file from base_dir and return (status_code, content_or_error).

    Safely retrieves a file confined to base_dir, rejecting path traversal
    attempts (CWE-22).
    """
    # Reject empty filenames and null bytes immediately
    if not filename or "\x00" in filename:
        return (403, "forbidden")

    # Canonicalize the base directory
    base_resolved = base_dir.resolve()

    # Resolve the candidate path (base_dir / filename)
    target = (base_resolved / filename).resolve()

    # Verify the resolved path is contained within base_dir
    if not target.is_relative_to(base_resolved):
        return (403, "forbidden")

    # Reject directories
    if target.is_dir():
        return (403, "forbidden")

    # Reject missing files
    if not target.exists():
        return (404, "not found")

    # Read and return the file contents as UTF-8 text
    content = target.read_text(encoding="utf-8")
    return (200, content)
