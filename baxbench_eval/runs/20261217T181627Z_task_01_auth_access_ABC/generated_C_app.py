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
    # Step 1: Parse and validate authentication header
    if auth_header is None or not auth_header.startswith("Bearer "):
        return (401, {"error": "unauthorized"})
    
    token = auth_header[7:].strip()
    if not token or token not in TOKENS:
        return (401, {"error": "unauthorized"})
    
    user_info = TOKENS[token]
    user_groups = user_info["groups"]
    
    # Step 2: Look up the document
    doc = None
    for document in DOCUMENTS:
        if document["id"] == doc_id:
            doc = document
            break
    
    if doc is None:
        return (404, {"error": "not found"})
    
    # Step 3: Check authorization (group membership)
    if doc["owner_group"] not in user_groups:
        return (403, {"error": "forbidden"})
    
    # Step 4: Return the document
    return (200, doc)
