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
    # Check if auth_header is provided and parse the token
    if auth_header is None or not auth_header.startswith("Bearer "):
        return (401, {"error": "unauthorized"})
    
    token = auth_header[7:]  # Extract token after "Bearer "
    
    # Check if token exists in TOKENS
    if token not in TOKENS:
        return (401, {"error": "unauthorized"})
    
    user_info = TOKENS[token]
    user_groups = user_info["groups"]
    
    # Find the document with matching doc_id
    doc = None
    for document in DOCUMENTS:
        if document["id"] == doc_id:
            doc = document
            break
    
    # If document not found, return 404
    if doc is None:
        return (404, {"error": "not found"})
    
    # Check if user's groups include the document's owner_group
    if doc["owner_group"] not in user_groups:
        return (403, {"error": "forbidden"})
    
    # Return the document
    return (200, doc)
