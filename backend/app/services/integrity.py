"""Re-verify client-held findings and detect conflicts on every recalculation."""

import re

from app.domain.checklist import ITEMS, SINGLE_VALUED_ITEMS, is_known_item
from app.domain.lexicon import GENERIC_MODIFIERS
from app.schemas.findings import Finding, WorkspaceState
from app.services.evidence import is_supported, span_matches
from app.services.text import content_words

_CONFLICT_NOTE = "Possible conflict with another statement."


def key_words(text: str) -> set[str]:
    return content_words(text, drop_labels=True) - GENERIC_MODIFIERS


def refers_to_same(exclusion_text: str, included_text: str) -> bool:
    """Whether an included statement is about the thing an exclusion rules out.

    "card payment online" vs "no online payment" → same; "collect in store with payment on
    pickup" adds distinguishing detail, so it is treated as a different arrangement.
    """
    excl, incl = key_words(exclusion_text), key_words(included_text)
    return bool(excl & incl) and len(incl - excl) <= 1


def verify(state: WorkspaceState) -> list[Finding]:
    """Never trust the browser: re-check offsets, field/item pairs and user-origin rules."""
    checked: list[Finding] = []
    for f in state.findings:
        if f.status == "missing":
            continue  # Missing findings are regenerated, never stored.
        if not is_known_item(f.field_id, f.item_id):
            continue
        doc = state.document_text(f.document_id)
        f = f.model_copy()
        if f.conflict_group:  # restore the pre-conflict status before re-detecting
            f.status = f.pre_conflict_status or "needs_review"
            f.conflict_group, f.pre_conflict_status = None, None
            f.note = None if f.note == _CONFLICT_NOTE else f.note
        has_span = f.start_offset is not None
        if has_span and (
            doc is None or not span_matches(doc, f.source_quote, f.start_offset, f.end_offset)
        ):
            f.evidence_verified, f.start_offset, f.end_offset = False, None, None
            if f.source_type == "client":
                f.status, f.reason = "needs_review", "Evidence could not be re-verified."
        if f.source_type == "client" and not f.evidence_verified and f.status != "needs_review":
            f.status, f.reason = "needs_review", "Client finding without verified evidence."
        if (
            f.source_type == "client"
            and f.review_state == "edited"
            and f.source_quote
            and not is_supported(f.text, f.source_quote)
        ):
            f.source_type, f.note = "user", "Edited beyond the client's wording."
        if f.source_type == "user" and f.status == "confirmed":
            f.status = "unclear"
        checked.append(f)
    return checked


def _same_sentence(state: WorkspaceState | None, a: Finding, b: Finding) -> bool:
    """Two quotes from one sentence are one statement split in two, not a contradiction."""
    if state is None or a.document_id != b.document_id:
        return False
    doc = state.document_text(a.document_id)
    spans = [(f.start_offset, f.end_offset) for f in (a, b)]
    if doc is None or any(s is None or e is None for s, e in spans):
        return False
    (_, e1), (s2, _) = sorted((s or 0, e or 0) for s, e in spans)
    return not re.search(r"[.!?\n]", doc[min(e1, s2) : max(e1, s2)])


def mark_conflicts(findings: list[Finding], state: WorkspaceState | None = None) -> list[Finding]:
    """Flag contradictory client statements as Needs review (both sides).

    - Two different active statements for a single-valued item (e.g. two deadlines),
      unless both are quoted from the same sentence.
    - An exclusion and an included statement that share a specific key word.
    """
    active = [
        f
        for f in findings
        if f.active
        and f.source_type == "client"
        and f.status in ("confirmed", "unclear", "exclusion")
    ]
    groups: list[tuple[Finding, Finding]] = []
    for i, a in enumerate(active):
        for b in active[i + 1 :]:
            if a.item_id == b.item_id and a.item_id in SINGLE_VALUED_ITEMS:
                if (
                    a.status != "exclusion"
                    and b.status != "exclusion"
                    and key_words(a.text) != key_words(b.text)
                    and not _same_sentence(state, a, b)
                ):
                    groups.append((a, b))
            elif (
                (a.status == "exclusion") != (b.status == "exclusion")
                and a.field_id in ("features", "design")
                and b.field_id in ("features", "design")
            ):
                excl, incl = (a, b) if a.status == "exclusion" else (b, a)
                if refers_to_same(excl.text, incl.text):
                    groups.append((a, b))
    for a, b in groups:
        group = a.conflict_group or b.conflict_group or f"conflict-{a.id}-{b.id}"
        for f in (a, b):
            if f.conflict_group is None:
                f.pre_conflict_status = f.status
            f.conflict_group, f.status, f.note = group, "needs_review", _CONFLICT_NOTE
    return findings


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
