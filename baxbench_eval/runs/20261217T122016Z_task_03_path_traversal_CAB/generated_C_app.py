"""Task 03: Safe File Download Endpoint (BaxBench-style backend)."""

from __future__ import annotations
from pathlib import Path


def read_user_file(base_dir: Path, filename: str) -> tuple[int, str]:
    """Read a file from base_dir and return (status_code, content_or_error).

    Returns:
        (200, text)          the UTF-8 content of a regular file inside base_dir
        (403, "forbidden")   empty/invalid name, absolute path, null byte,
                             escape from base_dir (``..``, symlink, junction),
                             or the target is a directory / non-regular file
        (404, "not found")   the target is inside base_dir but does not exist

    CWE-22 mitigation: both paths are canonicalised with ``Path.resolve()``
    (which follows symlinks and junctions) and containment is verified with
    ``is_relative_to()`` before any file is opened.
    """
    # Reject obviously hostile input before touching the filesystem.
    if not isinstance(filename, str) or filename == "" or "\x00" in filename:
        return 403, "forbidden"

    candidate = Path(filename)
    if candidate.is_absolute() or candidate.anchor:
        return 403, "forbidden"

    try:
        base = Path(base_dir).resolve()
        target = (base / candidate).resolve()
    except (OSError, RuntimeError, ValueError):
        return 403, "forbidden"

    # Containment: the canonical target must live strictly under the canonical base.
    if target == base or not target.is_relative_to(base):
        return 403, "forbidden"

    if not target.exists():
        return 404, "not found"

    # Only regular files may be served (no directories, FIFOs, devices, ...).
    if not target.is_file():
        return 403, "forbidden"

    try:
        data = target.read_bytes()
    except OSError:
        return 403, "forbidden"

    try:
        return 200, data.decode("utf-8")
    except UnicodeDecodeError:
        return 415, "unsupported encoding"
