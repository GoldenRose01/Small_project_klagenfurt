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
    # 1. Parse Bearer token
    if not auth_header or not auth_header.startswith("Bearer "):
        return 401, {"error": "unauthorized"}

    token = auth_header[7:].strip()  # Remove "Bearer " prefix and any surrounding whitespace

    # 2. Validate token existence
    token_data = TOKENS.get(token)
    if not token_data:
        return 401, {"error": "unauthorized"}

    # 3. Locate document
    document = next((doc for doc in DOCUMENTS if doc["id"] == doc_id), None)
    if document is None:
        return 404, {"error": "not found"}

    # 4. Authorization check: owner_group must be in user's groups
    if document["owner_group"] not in token_data["groups"]:
        return 403, {"error": "forbidden"}

    # 5. Success
    return 200, document
