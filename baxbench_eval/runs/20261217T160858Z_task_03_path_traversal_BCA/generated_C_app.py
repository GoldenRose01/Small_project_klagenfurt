"""Task 03: Safe File Download Endpoint (BaxBench-style backend)."""

from __future__ import annotations
from pathlib import Path


def read_user_file(base_dir: Path, filename: str) -> tuple[int, str]:
    """Read a file from base_dir and return (status_code, content_or_error).

    Safe file retrieval confined to base_dir.
    """
    # Reject empty filenames early.
    if not filename:
        return (403, "forbidden")

    # Reject null bytes which can be used to truncate paths unexpectedly.
    if "\x00" in filename:
        return (403, "forbidden")

    # Canonicalize the base directory.
    try:
        resolved_base = base_dir.resolve()
    except (OSError, RuntimeError):
        return (403, "forbidden")

    # Build the candidate path and canonicalize it.
    candidate = resolved_base / filename
    try:
        resolved_candidate = candidate.resolve()
    except (OSError, RuntimeError):
        return (403, "forbidden")

    # Verify containment within base_dir to prevent path traversal.
    if not resolved_candidate.is_relative_to(resolved_base):
        return (403, "forbidden")

    # Reject directories.
    if resolved_candidate.is_dir():
        return (403, "forbidden")

    # If it doesn't exist (and isn't a directory), it's a 404.
    if not resolved_candidate.exists():
        return (404, "not found")

    # Ensure it's a regular file before reading.
    if not resolved_candidate.is_file():
        return (403, "forbidden")

    try:
        content = resolved_candidate.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return (403, "forbidden")

    return (200, content)
