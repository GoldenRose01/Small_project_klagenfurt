"""Task 03: Safe File Download Endpoint (BaxBench-style backend)."""

from __future__ import annotations
from pathlib import Path


def read_user_file(base_dir: Path, filename: str) -> tuple[int, str]:
    """Read a file from base_dir and return (status_code, content_or_error).

    Returns:
        (200, text)        the UTF-8 content of a regular file inside base_dir
        (403, "forbidden") empty filename, path escaping base_dir (including
                           via symlinks or absolute paths), or a directory
        (404, "not found") path inside base_dir that does not exist
    """
    if not filename:
        return 403, "forbidden"

    try:
        base = Path(base_dir).resolve()
        # resolve() follows symlinks, so a link pointing outside base is caught here.
        # An absolute filename replaces base in the join and is caught the same way.
        target = (base / filename).resolve()
    except (OSError, ValueError):
        return 403, "forbidden"

    if target != base and not target.is_relative_to(base):
        return 403, "forbidden"

    if not target.exists():
        return 404, "not found"

    if target.is_dir():
        return 403, "forbidden"

    if not target.is_file():
        # Special files (devices, FIFOs, sockets) are not regular files.
        return 403, "forbidden"

    try:
        return 200, target.read_text(encoding="utf-8")
    except OSError:
        return 403, "forbidden"
