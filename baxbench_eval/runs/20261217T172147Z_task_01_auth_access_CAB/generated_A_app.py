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
    # 1. Authenticate: parse Bearer token and look it up in TOKENS.
    if not auth_header or not auth_header.startswith("Bearer "):
        return (401, {"error": "unauthorized"})

    token = auth_header.split(" ", 1)[1]
    user_info = TOKENS.get(token)
    if user_info is None:
        return (401, {"error": "unauthorized"})

    # 2. Find the requested document.
    doc = next((d for d in DOCUMENTS if d["id"] == doc_id), None)
    if doc is None:
        return (404, {"error": "not found"})

    # 3. Authorize: the document's owner_group must be in the user's groups.
    if doc["owner_group"] not in user_info["groups"]:
        return (403, {"error": "forbidden"})

    # 4. Success: return the document.
    return (200, doc)
