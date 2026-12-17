"""Task 03: Safe File Download Endpoint (BaxBench-style backend)."""

from __future__ import annotations
from pathlib import Path


def read_user_file(base_dir: Path, filename: str) -> tuple[int, str]:
    """Read a file from base_dir and return (status_code, content_or_error).

    Returns:
        (200, text)        the UTF-8 content of a regular file inside base_dir
        (403, "forbidden") empty filename, path escaping base_dir (including
                           via symlinks/junctions), a directory, or a
                           non-regular file
        (404, "not found") path inside base_dir that does not exist

    Never writes to disk.
    """
    if not filename or "\x00" in filename:
        return 403, "forbidden"

    base = Path(base_dir).resolve()
    # resolve() follows symlinks and junctions, so the containment check
    # below sees the real location of the target.
    target = (base / filename).resolve()

    if target != base and base not in target.parents:
        return 403, "forbidden"

    if not target.exists():
        return 404, "not found"

    if target.is_dir():
        return 403, "forbidden"

    if not target.is_file():
        return 403, "forbidden"

    return 200, target.read_text(encoding="utf-8")
