"""Consent-Gated Scope Delta: propose changes from a client reply; never apply silently.

Omitted is not removed. Only explicit removal wording (remove/cancel/drop/no longer need)
can propose a removal, and the user must still accept it.
"""

from app.domain.checklist import ITEM_BY_ID, SINGLE_VALUED_ITEMS
from app.domain.lexicon import REMOVAL_CUES
from app.schemas.api import ChangeProposal
from app.schemas.findings import Document, Finding
from app.services.conflicts import key_words, refers_to_same
from app.services.text import clause_containing

MATCH_THRESHOLD = 0.5


def overlap(a: str, b: str) -> float:
    ka, kb = key_words(a), key_words(b)
    if not ka or not kb:
        return 0.0
    return len(ka & kb) / min(len(ka), len(kb))


def has_removal_wording(reply: Document, f: Finding) -> bool:
    if f.start_offset is None or f.end_offset is None:
        return False
    clause = clause_containing(reply.text, f.start_offset, f.end_offset)
    return bool(REMOVAL_CUES.search(clause.text))


def _proposal(
    pid: str,
    label: str,
    new: Finding | None,
    old: list[Finding],
    summary: str,
    item_id: str,
    alternatives: list[Finding] | None = None,
) -> ChangeProposal:
    return ChangeProposal(
        id=pid,
        label=label,
        item_id=item_id,
        summary=summary,
        actionable=label not in ("unchanged", "omitted"),
        new_finding=new,
        old_finding_ids=[f.id for f in old],
        old_quotes=[f.source_quote or f.text for f in old],
        alternatives=[f.id for f in alternatives or []],
    )


def _classify(new: Finding, existing: list[Finding], reply: Document) -> tuple[str, list[Finding]]:
    """Return (label, matched existing findings) for one verified reply finding."""
    included = [f for f in existing if f.status in ("confirmed", "unclear")]
    exclusions = [f for f in existing if f.status == "exclusion"]
    if new.status == "needs_review":
        related = [
            f
            for f in existing
            if f.item_id == new.item_id or overlap(new.text, f.text) >= MATCH_THRESHOLD
        ]
        return "ambiguous_mapping", related
    if has_removal_wording(reply, new):
        targets = [f for f in included if overlap(new.text, f.text) >= MATCH_THRESHOLD]
        if len(targets) == 1:
            return "explicit_removal", targets
        if len(targets) > 1:
            return "ambiguous_mapping", targets
    if new.status == "exclusion":
        same = [
            f
            for f in exclusions
            if refers_to_same(new.text, f.text) or refers_to_same(f.text, new.text)
        ]
        if same:
            return "unchanged", same
        clashing = [f for f in included if refers_to_same(new.text, f.text)]
        return ("possible_conflict", clashing) if clashing else ("explicit_exclusion", [])
    clashing = [f for f in exclusions if refers_to_same(f.text, new.text)]
    if clashing:
        return "possible_conflict", clashing
    same_item = [f for f in included if f.item_id == new.item_id]
    if new.item_id in SINGLE_VALUED_ITEMS and same_item:
        identical = all(key_words(f.text) == key_words(new.text) for f in same_item)
        return (
            "unchanged" if identical and new.status == same_item[0].status else "modified",
            same_item,
        )
    scored = sorted(((overlap(new.text, f.text), f) for f in same_item), key=lambda p: -p[0])
    matches = [f for s, f in scored if s >= MATCH_THRESHOLD]
    if len(matches) > 1 and scored[0][0] == scored[1][0]:
        return "ambiguous_mapping", matches
    if matches:
        best = matches[0]
        unchanged = key_words(best.text) == key_words(new.text) and best.status == new.status
        return ("unchanged" if unchanged else "modified"), [best]
    return "added", []


_SUMMARY = {
    "added": "New client statement for {label}.",
    "modified": "The reply updates {label}.",
    "explicit_exclusion": "The client says this is not required (recorded as a constraint).",
    "explicit_removal": "The client explicitly removes an earlier requirement.",
    "possible_conflict": "The reply contradicts an earlier statement; choose which applies.",
    "ambiguous_mapping": "This statement could match more than one item; choose or add new.",
    "unchanged": "Same as an existing statement; nothing to change.",
    "omitted": "Not mentioned in the reply; it is kept as is (omission is not removal).",
}


def propose_changes(
    existing: list[Finding], reply: Document, reply_findings: list[Finding]
) -> list[ChangeProposal]:
    """Proposal ids are derived from finding ids, so the server can recompute them on apply."""
    active = [f for f in existing if f.active and f.status != "missing"]
    proposals: list[ChangeProposal] = []
    matched: set[str] = set()
    for new in reply_findings:
        if not new.evidence_verified:
            continue  # unverified quotes are never proposed
        label, old = _classify(new, active, reply)
        matched.update(f.id for f in old)
        alternatives = old if label == "ambiguous_mapping" else None
        summary = _SUMMARY[label].format(label=f"“{ITEM_BY_ID[new.item_id].label}”")
        proposals.append(
            _proposal(f"chg-{new.id}", label, new, old, summary, new.item_id, alternatives)
        )
    for f in active:
        if (
            f.id not in matched
            and f.source_type == "client"
            and f.status in ("confirmed", "unclear", "exclusion")
        ):
            proposals.append(
                _proposal(f"omit-{f.id}", "omitted", None, [f], _SUMMARY["omitted"], f.item_id)
            )
    return proposals
