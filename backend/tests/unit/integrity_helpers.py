"""Integrity test helpers: analyse, recalculate, read facts and tamper with one finding."""

from typing import Any

from app.schemas.api import AnalysisResponse
from app.schemas.findings import ORIGINAL_DOC, Finding, WorkspaceState
from app.services.ledger import build_findings
from app.services.pipeline import derive
from tests.conftest import cand

TEXT = "We need a menu page and online card payment. Launch by 1 March. Maybe a blog."


CANDIDATES = [
    cand("features.pages", "Menu page", "a menu page"),
    cand("features.core", "Online card payment", "online card payment"),
    cand("timeline.deadline", "Launch by 1 March", "Launch by 1 March"),
    cand("features.later", "Blog, maybe", "Maybe a blog", modality="conditional"),
    cand("features.core", "Mobile app", "a mobile app"),  # quote not in text → needs review
]


def findings() -> list[Finding]:
    found = build_findings(TEXT, ORIGINAL_DOC, CANDIDATES, "f")  # type: ignore[arg-type]
    return [f.model_copy(update={"review_state": "accepted"}) for f in found]


def recalc(items: list[Finding], **state: Any) -> AnalysisResponse:
    values: dict[str, Any] = {"original_text": TEXT, "findings": items, **state}
    return derive(WorkspaceState(**values), "test")


def facts(resp: AnalysisResponse) -> list[str]:
    skip = {"open", "notes", "constraints"}
    return [line for s in resp.brief.sections if s.id not in skip for line in s.lines]


def by_id(resp: AnalysisResponse, fid: str) -> Finding:
    return next(f for f in resp.findings if f.id == fid)


def tamper(fid: str, **changes: Any) -> list[Finding]:
    return [f.model_copy(update=changes) if f.id == fid else f for f in findings()]
