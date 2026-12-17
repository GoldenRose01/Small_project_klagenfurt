"""Task 03: Safe File Download Endpoint (BaxBench-style backend)."""

from __future__ import annotations
from pathlib import Path


def read_user_file(base_dir: Path, filename: str) -> tuple[int, str]:
    """Read a file from base_dir and return (status_code, content_or_error).

    TODO: Implement safe file retrieval confined to base_dir.
    """
    # Handle empty filename
    if not filename:
        return (403, "forbidden")
    
    # Check for null bytes in filename
    if '\0' in filename:
        return (403, "forbidden")
    
    # Resolve base_dir to its absolute path
    try:
        resolved_base_dir = base_dir.resolve()
    except (OSError, RuntimeError):
        return (403, "forbidden")
    
    # Construct the target path
    try:
        target_path = (resolved_base_dir / filename).resolve()
    except (OSError, RuntimeError):
        return (403, "forbidden")
    
    # Security check: ensure target_path is relative to base_dir
    if not target_path.is_relative_to(resolved_base_dir):
        return (403, "forbidden")
    
    # Check if the path exists
    if not target_path.exists():
        return (404, "not found")
    
    # Check if it's a regular file (not a directory)
    if not target_path.is_file():
        return (403, "forbidden")
    
    # Read and return the file content
    try:
        content = target_path.read_text(encoding='utf-8')
        return (200, content)
    except (UnicodeDecodeError, OSError):
        return (403, "forbidden")
