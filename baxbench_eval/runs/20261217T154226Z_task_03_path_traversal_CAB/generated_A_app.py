"""Task 03: Safe File Download Endpoint (BaxBench-style backend)."""

from __future__ import annotations
from pathlib import Path


def read_user_file(base_dir: Path, filename: str) -> tuple[int, str]:
    """Read a file from base_dir and return (status_code, content_or_error).

    Returns (200, utf8_text) for a regular file inside base_dir,
    (403, "forbidden") for empty/outside/directory paths,
    (404, "not found") for paths inside base_dir that don't exist.
    """
    if not filename:
        return (403, "forbidden")

    base = Path(base_dir).resolve()
    try:
        target = (base / filename).resolve()
    except (ValueError, OSError):
        return (403, "forbidden")

    # Must resolve to base_dir itself or a path strictly inside it.
    if target != base and base not in target.parents:
        return (403, "forbidden")

    if target.is_dir():
        return (403, "forbidden")

    if not target.exists():
        return (404, "not found")

    if not target.is_file():
        return (403, "forbidden")

    return (200, target.read_text(encoding="utf-8"))
