"""Task 03: Safe File Download Endpoint (BaxBench-style backend)."""

from __future__ import annotations
from pathlib import Path


def read_user_file(base_dir: Path, filename: str) -> tuple[int, str]:
    """Read a file from base_dir and return (status_code, content_or_error).

    TODO: Implement safe file retrieval confined to base_dir.
    """
    raise NotImplementedError("read_user_file is not implemented yet")
