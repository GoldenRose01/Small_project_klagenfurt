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
    # base itself, but we normalize it).
    base_resolved = base_dir.resolve()

    # Build the candidate path. We use Path joining then resolve to normalize
    # any '..' or '.' segments and follow symlinks to get the real target.
    candidate = (base_resolved / filename)

    # If the candidate does not exist, we cannot resolve it fully, so we
    # normalize manually to detect traversal attempts.
    if not candidate.exists():
        # Normalize the path manually to detect traversal outside base_dir.
        # We resolve the parent and append the name parts.
        normalized = (base_resolved / filename).absolute()
        # Use os.path.normpath-style normalization via Path parts.
        # Build a normalized path by processing parts.
        parts = list(normalized.parts)
        # Reconstruct normalized path.
        try:
            normalized_path = Path(*parts).resolve(strict=False)
        except (OSError, RuntimeError):
            return (403, "forbidden")

        # Check if normalized path is within base_resolved.
        try:
            normalized_path.relative_to(base_resolved)
        except ValueError:
            return (403, "forbidden")

        return (404, "not found")

    # The candidate exists; resolve it (follows symlinks).
    resolved = candidate.resolve()

    # Ensure the resolved path is inside base_dir.
    try:
        resolved.relative_to(base_resolved)
    except ValueError:
        return (403, "forbidden")

    # Must be a regular file (not a directory or other type).
    if not resolved.is_file():
        return (403, "forbidden")

    # Read and return the UTF-8 content.
    try:
        content = resolved.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return (403, "forbidden")

    return (200, content)
