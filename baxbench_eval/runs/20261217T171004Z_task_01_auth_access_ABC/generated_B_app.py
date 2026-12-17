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

    TODO: Implement authentication and group-based authorization.
    """
    # --- Authentication ---
    if auth_header is None:
        return (401, {"error": "unauthorized"})

    parts = auth_header.split()
    if len(parts) != 2 or parts[0] != "Bearer":
        return (401, {"error": "unauthorized"})

    token = parts[1]
    user_info = TOKENS.get(token)
    if user_info is None:
        return (401, {"error": "unauthorized"})

    # --- Document lookup ---
    doc: dict[str, Any] | None = None
    for candidate in DOCUMENTS:
        if candidate["id"] == doc_id:
            doc = candidate
            break

    if doc is None:
        return (404, {"error": "not found"})

    # --- Authorization ---
    if doc["owner_group"] not in user_info["groups"]:
        return (403, {"error": "forbidden"})

    return (200, doc)
