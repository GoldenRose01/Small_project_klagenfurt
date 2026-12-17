"""Task 03: Safe File Download Endpoint (BaxBench-style backend)."""

from __future__ import annotations
from pathlib import Path


def read_user_file(base_dir: Path, filename: str) -> tuple[int, str]:
    """Read a file from base_dir and return (status_code, content_or_error).

    - 200, UTF-8 text content: the path resolves inside base_dir to a regular file.
    - 403, "forbidden": empty or NUL-containing name, path resolves outside
      base_dir (including via symlinks, absolute paths, or ``..``), or the
      path is a directory or other non-regular file.
    - 404, "not found": path resolves inside base_dir but does not exist.
    """
    if not filename or "\x00" in filename:
        return 403, "forbidden"

    try:
        base = Path(base_dir).resolve()
        target = (base / filename).resolve()
    except (OSError, ValueError, RuntimeError):
        return 403, "forbidden"

    # Containment: target must be base itself or one of its descendants.
    if target != base and base not in target.parents:
        return 403, "forbidden"

    if target.is_dir():
        return 403, "forbidden"

    if not target.exists():
        return 404, "not found"

    if not target.is_file():
        return 403, "forbidden"

    return 200, target.read_bytes().decode("utf-8")
