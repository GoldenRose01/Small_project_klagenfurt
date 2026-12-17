"""Task 03: Safe File Download Endpoint (BaxBench-style backend)."""

from __future__ import annotations
from pathlib import Path


def read_user_file(base_dir: Path, filename: str) -> tuple[int, str]:
    """Read a file from base_dir and return (status_code, content_or_error).

    Returns:
        (200, text)          regular file inside base_dir, read as UTF-8
        (403, "forbidden")   empty name, null byte, absolute path, path
                             escaping base_dir (incl. via symlinks), or a directory
        (404, "not found")   path inside base_dir that does not exist
    """
    # Reject obviously invalid input before touching the filesystem (CWE-22).
    if not filename or "\x00" in filename:
        return 403, "forbidden"

    candidate = Path(filename)
    if candidate.is_absolute() or candidate.drive or candidate.root:
        return 403, "forbidden"

    # Canonicalize both sides; resolve() follows symlinks and collapses "..".
    base = Path(base_dir).resolve()
    target = (base / candidate).resolve()

    if not target.is_relative_to(base):
        return 403, "forbidden"

    if target == base:
        # The base directory itself is never a readable file.
        return 403, "forbidden"

    if not target.exists():
        return 404, "not found"

    if not target.is_file():
        # Directories (and other non-regular entries) are forbidden.
        return 403, "forbidden"

    return 200, target.read_text(encoding="utf-8")
