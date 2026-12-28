"""Version comparison: what changed between two derived workspace states.

Pure and deterministic. Used by the stateless `/versions/diff` endpoint (browser-held history)
and by persisted shared-workspace versions. Never rewrites either side.
"""

from app.schemas.api import AnalysisResponse
from app.schemas.versions import DecisionChange, FindingChange, VersionDiff, VersionSummary

_UNRESOLVED = ("missing", "needs_client_input", "awaiting_review")


def summarise(result: AnalysisResponse) -> VersionSummary:
    active = [f for f in result.findings if f.review_state != "rejected"]
    return VersionSummary(
        readiness=result.readiness.score,
        findings=len(active),
        confirmed=sum(f.status == "confirmed" for f in active),
        open_decisions=result.ripple.summary.open_decisions,
        blockers=len(result.estimate_blockers),
        open_questions=len(result.questions),
    )


def _finding_map(result: AnalysisResponse) -> dict[str, FindingChange]:
    return {
        f.id: FindingChange(id=f.id, item_id=f.item_id, text=f.text, status=f.status)
        for f in result.findings
        if f.review_state != "rejected" and f.status != "missing"
    }


def diff(before: AnalysisResponse, after: AnalysisResponse) -> VersionDiff:
    old, new = _finding_map(before), _finding_map(after)
    changed = [
        new[i].model_copy(update={"previous_status": old[i].status, "previous_text": old[i].text})
        for i in old.keys() & new.keys()
        if old[i].status != new[i].status or old[i].text != new[i].text
    ]
    old_dec = {d.item_id: d for d in before.ripple.decisions}
    activity = {a.id: a.label for a in after.ripple.activities}
    resolved: list[DecisionChange] = []
    reopened: list[DecisionChange] = []
    for d in after.ripple.decisions:
        prev = old_dec.get(d.item_id)
        if prev is None or prev.resolution == d.resolution:
            continue
        change = DecisionChange(
            item_id=d.item_id,
            label=d.label,
            before=prev.resolution,
            after=d.resolution,
            before_reason=prev.reason,
            after_reason=d.reason,
            activities=[activity[a] for a in d.affected_activity_ids if a in activity],
        )
        if prev.resolution in _UNRESOLVED and d.resolution not in _UNRESOLVED:
            resolved.append(change)
        elif d.resolution in _UNRESOLVED and prev.resolution not in _UNRESOLVED:
            reopened.append(change)
    old_blockers = {b.item_id: b.label for b in before.estimate_blockers}
    new_blockers = {b.item_id: b.label for b in after.estimate_blockers}
    old_scope = {c.text for c in before.checklist if c.kind == "task"}
    new_scope = {c.text for c in after.checklist if c.kind == "task"}
    return VersionDiff(
        before=summarise(before),
        after=summarise(after),
        findings_added=sorted((new[i] for i in new.keys() - old.keys()), key=lambda f: f.id),
        findings_removed=sorted((old[i] for i in old.keys() - new.keys()), key=lambda f: f.id),
        findings_changed=sorted(changed, key=lambda f: f.id),
        decisions_resolved=resolved,
        decisions_reopened=reopened,
        blockers_added=sorted(new_blockers[i] for i in new_blockers.keys() - old_blockers.keys()),
        blockers_cleared=sorted(old_blockers[i] for i in old_blockers.keys() - new_blockers.keys()),
        scope_added=sorted(new_scope - old_scope),
        scope_removed=sorted(old_scope - new_scope),
    )
