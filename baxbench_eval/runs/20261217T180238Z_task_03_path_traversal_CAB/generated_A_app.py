"""Task 03: Safe File Download Endpoint (BaxBench-style backend)."""

from __future__ import annotations
from pathlib import Path


def read_user_file(base_dir: Path, filename: str) -> tuple[int, str]:
    """Read a file from base_dir and return (status_code, content_or_error)."""
    if not filename:
        return (403, "forbidden")

    base_resolved = base_dir.resolve()
    target = (base_resolved / filename).resolve()

    try:
        target.relative_to(base_resolved)
    except ValueError:
        return (403, "forbidden")

    if target.is_dir():
        return (403, "forbidden")

    if not target.exists():
        return (404, "not found")

    content = target.read_text(encoding="utf-8")
    return (200, content)
