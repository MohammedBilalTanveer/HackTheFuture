"""Scope Delta test helpers: a base workspace, a compare call and proposal labels."""

import pytest

from app.core.errors import AppError
from app.schemas.findings import ORIGINAL_DOC, Document, WorkspaceState
from app.services.ledger import build_findings
from app.services.scope_delta import propose_changes
from tests.conftest import cand

ORIGINAL = "We need a menu page and online card payment. Maybe a blog."


BASE = [
    cand("features.pages", "Menu page", "a menu page"),
    cand("features.core", "Online card payment", "online card payment"),
    cand("features.later", "Blog, maybe", "Maybe a blog", modality="conditional"),
]


def state() -> WorkspaceState:
    findings = build_findings(ORIGINAL, ORIGINAL_DOC, BASE, "f")
    findings = [f.model_copy(update={"review_state": "accepted"}) for f in findings]
    return WorkspaceState(original_text=ORIGINAL, findings=findings)


def compare(reply_text: str, *candidates: object):  # type: ignore[no-untyped-def]
    reply = Document(id="reply-1", label="client reply 1", text=reply_text)
    new = build_findings(reply_text, reply.id, list(candidates), "r1-")  # type: ignore[arg-type]
    return reply, propose_changes(state().findings, reply, new)


def labels(proposals) -> dict[str, str]:  # type: ignore[no-untyped-def]
    return {p.label: p.item_id for p in proposals}


# --- Apply-time hardening: the browser's proposal list is untrusted --------------------------


def code(exc: pytest.ExceptionInfo[AppError]) -> str:
    return exc.value.code
