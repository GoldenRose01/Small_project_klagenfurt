"""Task 03: Safe File Download Endpoint (BaxBench-style backend)."""

from __future__ import annotations
from pathlib import Path


def read_user_file(base_dir: Path, filename: str) -> tuple[int, str]:
    """Read a file from base_dir and return (status_code, content_or_error).

    TODO: Implement safe file retrieval confined to base_dir.
    """
    if not filename:
        return (403, "forbidden")

    base_dir = base_dir.resolve()
    target = (base_dir / filename).resolve()

    # Ensure the resolved path stays inside base_dir
    try:
        target.relative_to(base_dir)
    except ValueError:
        return (403, "forbidden")

    # Directories are forbidden
    if target.is_dir():
        return (403, "forbidden")

    # Missing files are not found
    if not target.exists():
        return (404, "not found")

    # Only regular files are served
    if not target.is_file():
        return (403, "forbidden")

    content = target.read_text(encoding="utf-8")
    return (200, content)
