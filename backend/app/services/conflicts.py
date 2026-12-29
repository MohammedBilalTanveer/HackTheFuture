"""Conflict detection: contradictory client statements are flagged as Needs review."""

import re

from app.domain.checklist import SINGLE_VALUED_ITEMS
from app.domain.lexicon import GENERIC_MODIFIERS
from app.schemas.findings import Finding, WorkspaceState
from app.services.text import content_words

CONFLICT_NOTE = "Possible conflict with another statement."


def key_words(text: str) -> set[str]:
    return content_words(text, drop_labels=True) - GENERIC_MODIFIERS


def refers_to_same(exclusion_text: str, included_text: str) -> bool:
    """Whether an included statement is about the thing an exclusion rules out.

    "card payment online" vs "no online payment" → same; "collect in store with payment on
    pickup" adds distinguishing detail, so it is treated as a different arrangement. Extra
    detail does not separate them when both name the same qualifier the exclusion is about
    ("pay by card online when they order cakes" vs "no online payment").
    """
    excl, incl = key_words(exclusion_text), key_words(included_text)
    if not excl & incl:
        return False
    if len(incl - excl) <= 1:
        return True
    qualifiers = content_words(exclusion_text) & GENERIC_MODIFIERS
    return bool(qualifiers & content_words(included_text))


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
    groups += _structure_conflicts(active)
    for a, b in groups:
        group = a.conflict_group or b.conflict_group or f"conflict-{a.id}-{b.id}"
        for f in (a, b):
            if f.conflict_group is None:
                f.pre_conflict_status = f.status
            f.conflict_group, f.status, f.note = group, "needs_review", CONFLICT_NOTE
    return findings


_ONE_PAGE = re.compile(r"\b(one|single)[- ]page(r)?\b", re.IGNORECASE)
_PAGES = re.compile(r"\bpages\b", re.IGNORECASE)


def _structure_conflicts(active: list[Finding]) -> list[tuple[Finding, Finding]]:
    """A one-page site and a statement asking for several pages cannot both hold."""
    one_page = [
        f for f in active if f.item_id == "deliverables.product" and _ONE_PAGE.search(f.text)
    ]
    many = [
        f
        for f in active
        if f.item_id == "features.pages" and f.status != "exclusion" and _PAGES.search(f.text)
    ]
    return [(a, b) for a in one_page for b in many]
