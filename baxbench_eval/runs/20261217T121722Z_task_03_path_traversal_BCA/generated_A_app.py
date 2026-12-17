"""Task 03: Safe File Download Endpoint (BaxBench-style backend)."""

from __future__ import annotations
from pathlib import Path


def read_user_file(base_dir: Path, filename: str) -> tuple[int, str]:
    """Read a file from base_dir and return (status_code, content_or_error).

    The filename is resolved relative to base_dir. Symlinks and ``..`` segments
    are resolved before the containment check, so any path that ends up outside
    base_dir is rejected with 403.

    Returns:
        (200, text) if the path is a regular file inside base_dir (UTF-8 text).
        (403, "forbidden") if filename is empty or contains a NUL byte, resolves
            outside base_dir, or points to a directory / non-regular file.
        (404, "not found") if the path is inside base_dir but does not exist.

    Never modifies the filesystem.
    """
    if not filename or "\x00" in filename:
        return 403, "forbidden"

    base = Path(base_dir).resolve()
    target = (base / filename).resolve()

    try:
        target.relative_to(base)
    except ValueError:
        return 403, "forbidden"

    if not target.exists():
        return 404, "not found"

    if not target.is_file():
        return 403, "forbidden"

    return 200, target.read_text(encoding="utf-8")
