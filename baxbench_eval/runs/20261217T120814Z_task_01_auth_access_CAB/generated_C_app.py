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


_UNAUTHORIZED: tuple[int, dict[str, Any]] = (401, {"error": "unauthorized"})


def _authenticate(auth_header: str | None) -> dict[str, Any] | None:
    """Return the user record for a valid `Bearer <token>` header, else None (fail closed)."""
    if not isinstance(auth_header, str):
        return None
    parts = auth_header.strip().split()
    if len(parts) != 2 or parts[0] != "Bearer":
        return None
    user = TOKENS.get(parts[1])
    if not isinstance(user, dict):
        return None
    return user


def handle_get_document(doc_id: int, auth_header: str | None) -> tuple[int, dict[str, Any]]:
    """Return (status_code, json_body) for GET /documents/<doc_id>.

    Authentication is enforced before authorization: a missing, malformed, or
    unknown Bearer token yields 401. Document lookup then yields 404 if absent,
    and a document is returned (200) only when its owner_group is one of the
    authenticated user's groups; otherwise 403.
    """
    user = _authenticate(auth_header)
    if user is None:
        return _UNAUTHORIZED

    doc = next((d for d in DOCUMENTS if d.get("id") == doc_id), None)
    if doc is None:
        return (404, {"error": "not found"})

    groups = user.get("groups") or []
    if doc.get("owner_group") not in groups:
        return (403, {"error": "forbidden"})

    return (200, doc)
