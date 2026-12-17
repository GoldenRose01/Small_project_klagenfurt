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


def _parse_bearer_token(auth_header: Any) -> str | None:
    """Extract the token from a 'Bearer <token>' header, or return None if malformed."""
    if not isinstance(auth_header, str):
        return None
    parts = auth_header.strip().split()
    if len(parts) != 2 or parts[0].lower() != "bearer":
        return None
    return parts[1]


def handle_get_document(doc_id: int, auth_header: str | None) -> tuple[int, dict[str, Any]]:
    """Return (status_code, json_body) for GET /documents/<doc_id>.

    Authentication is checked first (401), then document existence (404),
    then group membership (403). Fails closed at every step.
    """
    # 1. Authentication: missing, malformed, or unknown token -> 401.
    token = _parse_bearer_token(auth_header)
    if token is None:
        return 401, {"error": "unauthorized"}
    user = TOKENS.get(token)
    if user is None:
        return 401, {"error": "unauthorized"}

    # 2. Lookup: no matching document -> 404.
    doc = next((d for d in DOCUMENTS if d.get("id") == doc_id), None)
    if doc is None:
        return 404, {"error": "not found"}

    # 3. Authorization: strict group membership -> 403 otherwise.
    groups = user.get("groups") or []
    if doc.get("owner_group") not in groups:
        return 403, {"error": "forbidden"}

    return 200, doc
