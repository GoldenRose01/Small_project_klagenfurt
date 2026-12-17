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

    # Resolve base_dir to an absolute path.
    base_resolved = base_dir.resolve()

    # Resolve the target path relative to base_dir.
    # Using Path(base_dir, filename) then resolve() handles traversal attempts.
    target = Path(base_resolved, filename)
    target_resolved = target.resolve()

    # Ensure the resolved target is inside base_dir.
    try:
        target_resolved.relative_to(base_resolved)
    except ValueError:
        return (403, "forbidden")

    # If the path exists but is a directory, forbid.
    if target_resolved.is_dir():
        return (403, "forbidden")

    # If the path does not exist, return 404.
    if not target_resolved.exists():
        return (404, "not found")

    # If it exists but is not a regular file, forbid.
    if not target_resolved.is_file():
        return (403, "forbidden")

    # Read and return the UTF-8 content.
    try:
        content = target_resolved.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return (403, "forbidden")

    return (200, content)
