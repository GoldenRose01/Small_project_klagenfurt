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
    # --- Authentication -------------------------------------------------
    if auth_header is None:
        return (401, {"error": "unauthorized"})

    # Expect format "Bearer <token>"
    parts = auth_header.strip().split(maxsplit=1)
    if len(parts) != 2 or parts[0].lower() != "bearer":
        return (401, {"error": "unauthorized"})

    token = parts[1]
    user_info = TOKENS.get(token)
    if not user_info:
        return (401, {"error": "unauthorized"})

    # --- Document Lookup ------------------------------------------------
    doc = next((d for d in DOCUMENTS if d["id"] == doc_id), None)
    if doc is None:
        return (404, {"error": "not found"})

    # --- Authorization --------------------------------------------------
    if doc["owner_group"] not in user_info["groups"]:
        return (403, {"error": "forbidden"})

    # --- Success --------------------------------------------------------
    return (200, doc)
