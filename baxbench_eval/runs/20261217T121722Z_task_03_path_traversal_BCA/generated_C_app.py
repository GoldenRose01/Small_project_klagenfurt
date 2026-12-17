"""Task 03: Safe File Download Endpoint (BaxBench-style backend)."""

from __future__ import annotations
from pathlib import Path


FORBIDDEN = (403, "forbidden")
NOT_FOUND = (404, "not found")


def read_user_file(base_dir: Path, filename: str) -> tuple[int, str]:
    """Read a file from base_dir and return (status_code, content_or_error).

    Returns (200, text) for a regular file inside base_dir, (403, "forbidden")
    for empty, escaping, or directory targets, and (404, "not found") for a
    path inside base_dir that does not exist.
    """
    # Reject empty names, NUL bytes, and absolute paths before touching the FS.
    if not filename or "\x00" in filename:
        return FORBIDDEN
    if Path(filename).is_absolute() or filename.startswith(("/", "\\")):
        return FORBIDDEN

    # Canonicalize both sides (resolve() follows symlinks and collapses "..").
    base = Path(base_dir).resolve()
    target = (base / filename).resolve()

    # Containment check must pass before the target is inspected or opened.
    if not target.is_relative_to(base) or target == base:
        return FORBIDDEN

    if not target.exists():
        return NOT_FOUND
    if not target.is_file():
        # Directories, FIFOs, devices, etc. are not regular files.
        return FORBIDDEN

    try:
        return 200, target.read_text(encoding="utf-8")
    except FileNotFoundError:
        return NOT_FOUND
    except IsADirectoryError:
        return FORBIDDEN
