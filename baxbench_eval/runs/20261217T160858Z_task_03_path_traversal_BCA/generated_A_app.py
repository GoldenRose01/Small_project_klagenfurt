"""Task 03: Safe File Download Endpoint (BaxBench-style backend)."""

from __future__ import annotations
from pathlib import Path


def read_user_file(base_dir: Path, filename: str) -> tuple[int, str]:
    """Read a file from base_dir and return (status_code, content_or_error).

    Safe file retrieval confined to base_dir.
    """
    # Reject empty filenames.
    if not filename:
        return (403, "forbidden")

    # Resolve base_dir to an absolute path (without following symlinks for the
    # base itself, but we normalize it for comparison).
    base_resolved = base_dir.resolve()

    # Build the candidate path. We use Path joining so that absolute filenames
    # are handled safely (Path joining with an absolute path replaces the base,
    # which we then detect via the containment check below).
    candidate = base_resolved / filename

    # Resolve the candidate. strict=False so non-existent paths don't raise.
    try:
        resolved = candidate.resolve(strict=False)
    except (OSError, RuntimeError):
        return (403, "forbidden")

    # Containment check: resolved path must be inside base_resolved.
    try:
        resolved.relative_to(base_resolved)
    except ValueError:
        return (403, "forbidden")

    # If the path exists but is a directory, forbid.
    if resolved.is_dir():
        return (403, "forbidden")

    # If it doesn't exist (and isn't a directory), return 404.
    if not resolved.exists():
        return (404, "not found")

    # It exists and is a regular file (not a directory). Read as UTF-8.
    try:
        content = resolved.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return (403, "forbidden")

    return (200, content)
