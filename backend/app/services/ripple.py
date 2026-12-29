"""Decision Ripple: which delivery activities an unresolved decision may affect.

Deterministic: decision states come from the Readiness Map, edges from the profile's curated
map. No AI call, no client-supplied scores. Impact score = transparent sum of factors, each of
which is returned as a human-readable explanation (see `ripple_scoring.py`).
"""

from app.domain.checklist import ITEM_BY_ID
from app.domain.profiles import Profile
from app.schemas.findings import Finding
from app.schemas.intel import (
    ActivityStatus,
    Ripple,
    RippleActivity,
    RippleDecision,
    RippleEdge,
    RippleSummary,
)
from app.schemas.outputs import EstimateBlocker, ItemReadiness, Readiness
from app.services.ripple_scoring import UNRESOLVED, impact, level_of, plural, resolution_of


def build_ripple(
    findings: list[Finding],
    readiness: Readiness,
    blockers: list[EstimateBlocker],
    profile: Profile,
) -> Ripple:
    blocker_ids = {b.item_id for b in blockers}
    items = {i.item_id: (f.field_id, i) for f in readiness.fields for i in f.items}
    decisions: list[RippleDecision] = []
    unresolved: set[str] = set()
    for item_id, (field_id, item) in items.items():
        decision = _decision(item, field_id, findings, profile, item_id in blocker_ids)
        if decision.resolution in UNRESOLVED:
            unresolved.add(item_id)
        decisions.append(decision)
    edges = [
        RippleEdge(
            id=f"{e.source}->{e.target}",
            source=e.source,
            target=e.target,
            type=e.type,
            severity=e.severity,
            rationale=e.rationale,
            active=e.source in unresolved,
        )
        for e in profile.edges
    ]
    activities = [_activity_state(a.id, a.label, a.category, edges) for a in profile.activities]
    decisions.sort(key=lambda d: (-d.impact_score, d.resolution == "resolved", d.label))
    return Ripple(
        version=profile.ripple_version,
        profile_id=profile.id,
        summary=_summary(decisions, activities, edges),
        decisions=decisions,
        activities=activities,
        edges=edges,
    )


def _decision(
    item: ItemReadiness, field_id: str, findings: list[Finding], profile: Profile, blocks: bool
) -> RippleDecision:
    resolution = resolution_of(item)
    score, factors = impact(item, profile, blocks) if resolution in UNRESOLVED else (0, [])
    quotes = [
        f.source_quote
        for f in findings
        if f.item_id == item.item_id
        and f.active
        and f.source_type == "client"
        and f.evidence_verified
        and f.source_quote
    ]
    return RippleDecision(
        item_id=item.item_id,
        field_id=field_id,
        label=ITEM_BY_ID[item.item_id].label,
        required=item.required,
        resolution=resolution,
        reason=item.reason,
        impact_score=score,
        impact_level=level_of(score),
        factors=factors,
        blocks_estimate=blocks,
        evidence=quotes[:3],
        affected_activity_ids=sorted({e.target for e in profile.edges if e.source == item.item_id}),
    )


def _activity_state(
    activity_id: str, label: str, category: str, edges: list[RippleEdge]
) -> RippleActivity:
    live = [e for e in edges if e.target == activity_id and e.active]
    status: ActivityStatus = "clear"
    if any(e.type == "blocks" for e in live):
        status = "blocked"
    elif any(e.type != "informational" for e in live):
        status = "at_risk"
    return RippleActivity.model_validate(
        {
            "id": activity_id,
            "label": label,
            "category": category,
            "status": status,
            "driver_item_ids": sorted({e.source for e in live}),
        }
    )


def _summary(
    decisions: list[RippleDecision], activities: list[RippleActivity], edges: list[RippleEdge]
) -> RippleSummary:
    open_n = sum(d.resolution in UNRESOLVED for d in decisions)
    affected = sum(a.status != "clear" for a in activities)
    headline = (
        f"{plural(open_n, 'open decision', 'open decisions')} may affect "
        f"{plural(affected, 'delivery activity', 'delivery activities')}."
        if open_n
        else "All mapped decisions are resolved — no open ripple effects."
    )
    return RippleSummary(
        open_decisions=open_n,
        resolved_decisions=sum(d.resolution == "resolved" for d in decisions),
        high_impact_decisions=sum(d.impact_level == "high" for d in decisions),
        affected_activities=affected,
        blocked_activities=sum(a.status == "blocked" for a in activities),
        active_edges=sum(e.active for e in edges),
        headline=headline,
    )


def link_questions(ripple: Ripple, question_items: dict[str, str]) -> Ripple:
    """Attach the open client question (if any) that would resolve each decision."""
    decisions = [
        d.model_copy(update={"question_id": question_items.get(d.item_id)})
        for d in ripple.decisions
    ]
    return ripple.model_copy(update={"decisions": decisions})


def impact_by_item(ripple: Ripple) -> dict[str, RippleDecision]:
    return {d.item_id: d for d in ripple.decisions}
