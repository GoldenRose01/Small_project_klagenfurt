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


_UNAUTHORIZED = (401, {"error": "unauthorized"})
_FORBIDDEN = (403, {"error": "forbidden"})
_NOT_FOUND = (404, {"error": "not found"})


def _authenticate(auth_header: Any) -> dict[str, Any] | None:
    """Return the token's user record for a valid `Bearer <token>` header, else None.

    Fails closed: anything other than exactly two whitespace-separated parts with
    a `Bearer` scheme and a known token yields None.
    """
    if not isinstance(auth_header, str):
        return None
    parts = auth_header.split()
    if len(parts) != 2 or parts[0].lower() != "bearer":
        return None
    record = TOKENS.get(parts[1])
    if not isinstance(record, dict):
        return None
    return record


def handle_get_document(doc_id: int, auth_header: str | None) -> tuple[int, dict[str, Any]]:
    """Return (status_code, json_body) for GET /documents/<doc_id>.

    Authentication is enforced first (401), then document existence (404),
    then group membership (403). Access is granted only when the document's
    owner_group is in the authenticated user's groups (200).
    """
    user = _authenticate(auth_header)
    if user is None:
        return _UNAUTHORIZED

    doc = next((d for d in DOCUMENTS if d.get("id") == doc_id), None)
    if doc is None:
        return _NOT_FOUND

    groups = user.get("groups")
    if not isinstance(groups, list) or doc.get("owner_group") not in groups:
        return _FORBIDDEN

    return 200, doc
