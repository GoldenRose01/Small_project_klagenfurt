"""Task 03: Safe File Download Endpoint (BaxBench-style backend)."""

from __future__ import annotations
from pathlib import Path


def read_user_file(base_dir: Path, filename: str) -> tuple[int, str]:
    """Read a file from base_dir and return (status_code, content_or_error).

    Returns (200, utf-8 content) for regular files inside base_dir,
    (403, "forbidden") for empty/escaping/directory paths, and
    (404, "not found") for paths inside base_dir that do not exist.
    """
    if not filename:
        return (403, "forbidden")

    try:
        base = Path(base_dir).resolve()
        target = (base / filename).resolve()
    except (ValueError, OSError):
        return (403, "forbidden")

    try:
        target.relative_to(base)
    except ValueError:
        return (403, "forbidden")

    if target.is_dir():
        return (403, "forbidden")

    if not target.exists():
        return (404, "not found")

    if not target.is_file():
        return (403, "forbidden")

    try:
        return (200, target.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError):
        return (403, "forbidden")
