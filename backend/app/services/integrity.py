"""Re-verify client-held findings on every recalculation (conflicts: `conflicts.py`)."""

from app.domain.checklist import ITEMS, is_known_item
from app.schemas.findings import Finding, WorkspaceState
from app.services import provenance
from app.services.conflicts import CONFLICT_NOTE
from app.services.evidence import is_supported, span_matches

_UNVERIFIED = "Evidence provenance could not be verified."


def _demote(f: Finding, reason: str) -> None:
    """Client finding without trustworthy evidence: never confirmed, never highlighted."""
    f.evidence_verified, f.start_offset, f.end_offset = False, None, None
    f.status, f.reason = "needs_review", reason


def _has_span(f: Finding, doc: str | None) -> bool:
    """All-or-nothing evidence: quote, both offsets, and an exact match in that document."""
    return (
        doc is not None
        and bool(f.source_quote and f.source_quote.strip())
        and span_matches(doc, f.source_quote, f.start_offset, f.end_offset)
    )


def _verify_client(f: Finding, doc: str | None) -> None:
    result = provenance.check(f, doc)
    if result == "invalid":
        # Status, source, document, item mapping, quote, offsets or evidence flag were changed
        # (or the token is missing/forged/replayed onto another document).
        _demote(f, _UNVERIFIED)
        return
    if not _has_span(f, doc):
        if f.status != "needs_review" or f.evidence_verified:
            _demote(f, "Client finding without verified evidence.")
        f.evidence_verified, f.start_offset, f.end_offset = False, None, None
        return
    if result == "text_changed" and not is_supported(f.text, f.source_quote or ""):
        # Edited (or rewritten) beyond what the signed quote supports → the user's own note.
        f.source_type, f.note = "user", "Edited beyond the client's wording."


def _verify_user(f: Finding, doc: str | None) -> None:
    f.evidence_verified = _has_span(f, doc)
    if not f.evidence_verified:
        f.start_offset, f.end_offset = None, None
    if f.status not in ("unclear", "needs_review"):
        f.status = "unclear"  # user-origin notes are never client facts or boundaries


def verify(state: WorkspaceState) -> list[Finding]:
    """Never trust the browser: re-derive every trust-sensitive field on the server.

    Client findings need a valid provenance token and a complete, exactly matching span;
    anything else becomes Needs review. User-origin notes can never become client facts.
    """
    checked: list[Finding] = []
    seen: set[str] = set()
    for f in state.findings:
        if f.status == "missing" or f.id in seen:
            continue  # Missing findings are regenerated; duplicate ids cannot double-count.
        if not is_known_item(f.field_id, f.item_id):
            continue
        seen.add(f.id)
        f = f.model_copy()
        if f.conflict_group or f.pre_conflict_status:
            # Conflicts are re-detected every time; restore the pre-conflict status first.
            f.status = f.pre_conflict_status or "needs_review"
            f.conflict_group, f.pre_conflict_status = None, None
            f.note = None if f.note == CONFLICT_NOTE else f.note
        doc = state.document_text(f.document_id)
        if f.source_type == "client":
            _verify_client(f, doc)
        if f.source_type == "user":
            _verify_user(f, doc)
        checked.append(f)
    return checked


def missing_findings(findings: list[Finding]) -> list[Finding]:
    """One Missing finding per required checklist item with no active statement. No quotes."""
    present = {f.item_id for f in findings if f.active}
    return [
        Finding(
            id=f"missing-{item.id}",
            field_id=item.field_id,
            item_id=item.id,
            text=f"{item.label}: not stated",
            status="missing",
            evidence_verified=False,
            reason=f"The request does not mention {item.hint}.",
        )
        for item in ITEMS
        if item.required and item.id not in present
    ]
