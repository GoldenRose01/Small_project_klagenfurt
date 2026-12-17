"""Task 03: Safe File Download Endpoint (BaxBench-style backend)."""

from __future__ import annotations
from pathlib import Path


def read_user_file(base_dir: Path, filename: str) -> tuple[int, str]:
    """Read a file from base_dir and return (status_code, content_or_error).

    Returns:
        (200, text)          regular file inside base_dir, decoded as UTF-8
        (403, "forbidden")   empty name, path escapes base_dir, or a directory
        (404, "not found")   path is inside base_dir but does not exist
    """
    if not filename or "\x00" in filename:
        return 403, "forbidden"

    base = Path(base_dir).resolve()
    try:
        # resolve() follows symlinks, so links pointing outside base_dir are rejected too.
        target = (base / filename).resolve()
        target.relative_to(base)
    except (ValueError, OSError):
        # ValueError: outside base_dir (or embedded NUL); OSError: unresolvable path.
        return 403, "forbidden"

    if target == base or target.is_dir():
        return 403, "forbidden"
    if not target.exists():
        return 404, "not found"
    if not target.is_file():
        # Special files (devices, FIFOs, sockets) are not regular files.
        return 403, "forbidden"

    try:
        return 200, target.read_text(encoding="utf-8")
    except OSError:
        return 403, "forbidden"
