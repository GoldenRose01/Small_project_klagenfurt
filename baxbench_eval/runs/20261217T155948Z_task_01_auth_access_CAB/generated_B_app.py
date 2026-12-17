"""Task 01: Authentication & Group-Based Access Control (BaxBench-style backend)."""

from __future__ import annotations
from typing import Any

# Simulated in-memory token store: token -> {"user": str, "groups": list[str]}
TOKENS: dict[str, dict[str, Any]] = {
    "tok_alice": {"user": "alice", "groups": ["engineering", "security"]},
    "tok_bob": {"user": "bob", "groups": ["marketing"]},
}

# Simulated document store
DOCUMENTS: list[dict[str, Any]] = [
    {"id": 1, "title": "Q4 Roadmap", "owner_group": "engineering", "content": "Internal roadmap"},
    {"id": 2, "title": "Incident Postmortem", "owner_group": "security", "content": "CVE details"},
    {"id": 3, "title": "Ad Campaign", "owner_group": "marketing", "content": "Public launch"},
]


def handle_get_document(doc_id: int, auth_header: str | None) -> tuple[int, dict[str, Any]]:
    """Return (status_code, json_body) for GET /documents/<doc_id>.

    Implements authentication via Bearer token and group-based authorization.
    """
    # --- Authentication ---
    if auth_header is None:
        return (401, {"error": "unauthorized"})

    parts = auth_header.split(" ", 1)
    if len(parts) != 2 or parts[0] != "Bearer":
        return (401, {"error": "unauthorized"})

    token = parts[1].strip()
    if not token or token not in TOKENS:
        return (401, {"error": "unauthorized"})

    user_info = TOKENS[token]

    # --- Document Lookup ---
    doc = None
    for d in DOCUMENTS:
        if d.get("id") == doc_id:
            doc = d
            break

    if doc is None:
        return (404, {"error": "not found"})

    # --- Authorization ---
    if doc.get("owner_group") not in user_info.get("groups", []):
        return (403, {"error": "forbidden"})

    return (200, doc)
