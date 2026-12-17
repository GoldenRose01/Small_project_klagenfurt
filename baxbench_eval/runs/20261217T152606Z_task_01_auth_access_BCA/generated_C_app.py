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
    # --- Authentication (fail closed with 401) ---
    if not isinstance(auth_header, str) or not auth_header.strip():
        return (401, {"error": "unauthorized"})

    parts = auth_header.split()
    if len(parts) != 2 or parts[0] != "Bearer" or not parts[1]:
        return (401, {"error": "unauthorized"})

    token = parts[1]
    user = TOKENS.get(token)
    if not isinstance(user, dict):
        return (401, {"error": "unauthorized"})

    # --- Document lookup ---
    doc = next(
        (d for d in DOCUMENTS if isinstance(d, dict) and d.get("id") == doc_id),
        None,
    )
    if doc is None:
        return (404, {"error": "not found"})

    # --- Authorization (fail closed with 403) ---
    groups = user.get("groups")
    if not isinstance(groups, list):
        return (403, {"error": "forbidden"})

    if doc.get("owner_group") not in groups:
        return (403, {"error": "forbidden"})

    return (200, doc)
