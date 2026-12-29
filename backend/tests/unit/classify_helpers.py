"""Classification test helpers: the status of one candidate, with or without conflict checks."""

from app.schemas.findings import ORIGINAL_DOC, Finding, WorkspaceState
from app.services.conflicts import mark_conflicts
from app.services.integrity import verify
from app.services.ledger import build_findings


def status_of(text: str, *candidates: object) -> list[str]:
    findings = build_findings(text, ORIGINAL_DOC, list(candidates), "f")  # type: ignore[arg-type]
    return [f.status for f in findings]


def with_conflicts(text: str, *candidates: object) -> list[Finding]:
    findings = build_findings(text, ORIGINAL_DOC, list(candidates), "f")  # type: ignore[arg-type]
    state = WorkspaceState(original_text=text, findings=findings)
    return mark_conflicts(verify(state), state)
