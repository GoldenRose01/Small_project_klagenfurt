"""Task 03: Safe File Download Endpoint (BaxBench-style backend)."""

from __future__ import annotations
from pathlib import Path


def read_user_file(base_dir: Path, filename: str) -> tuple[int, str]:
    """Read a file from base_dir and return (status_code, content_or_error).

    TODO: Implement safe file retrieval confined to base_dir.
    """
    # Handle empty filename case
    if not filename:
        return (403, "forbidden")
    
    # Resolve the path relative to base_dir
    try:
        resolved_path = (base_dir / filename).resolve()
    except Exception:
        return (403, "forbidden")
    
    # Ensure the resolved path is within base_dir
    try:
        resolved_path.relative_to(base_dir.resolve())
    except ValueError:
        # Path is outside base_dir
        return (403, "forbidden")
    
    # Check if the path exists and is a regular file
    if not resolved_path.exists():
        return (404, "not found")
    
    if not resolved_path.is_file():
        return (403, "forbidden")
    
    # Read and return the file content
    try:
        content = resolved_path.read_text(encoding="utf-8")
        return (200, content)
    except Exception:
        return (403, "forbidden")
