"""Decision Ripple: which delivery activities an unresolved decision may affect.

Deterministic: decision states come from the Readiness Map, edges from the profile's curated
map. No AI call, no client-supplied scores. Impact score = transparent sum of factors, each of
which is returned as a human-readable explanation.
"""

from app.domain.checklist import ITEM_BY_ID
from app.domain.profiles import Profile
from app.schemas.findings import Finding
from app.schemas.intel import (
    ActivityStatus,
    ImpactLevel,
    Resolution,
    Ripple,
    RippleActivity,
    RippleDecision,
    RippleEdge,
    RippleSummary,
)
from app.schemas.outputs import EstimateBlocker, ItemReadiness, Readiness

CORE_SCOPE = frozenset({"deliverables.product", "features.core", "features.pages"})
SEVERITY_WEIGHT = {"high": 2, "medium": 1, "low": 0}
UNRESOLVED: frozenset[Resolution] = frozenset({"awaiting_review", "needs_client_input", "missing"})


def _resolution(item: ItemReadiness) -> Resolution:
    if item.state == "settled":
        return "resolved"
    if item.state == "missing":
        return "missing"
    if item.state == "not_applicable":
        return "not_applicable"
    if item.open_kind in ("needs_review", "unreviewed"):
        return "awaiting_review"
    return "needs_client_input"


def _level(score: int) -> ImpactLevel:
    if score >= 10:
        return "high"
    if score >= 5:
        return "medium"
    return "low" if score > 0 else "none"


def _plural(n: int, one: str, many: str) -> str:
    return f"{n} {one if n == 1 else many}"


def _impact(item: ItemReadiness, profile: Profile, blocks_estimate: bool) -> tuple[int, list[str]]:
    """Score and explanations for one unresolved decision."""
    edges = [e for e in profile.edges if e.source == item.item_id]
    blocking = [e for e in edges if e.type == "blocks"]
    labels = {a.id: a.label.lower() for a in profile.activities}
    score, factors = 1, ["Open decision"]
    if blocks_estimate:
        score += 3
        factors.append("Blocks a reliable estimate")
    if edges:
        score += sum(SEVERITY_WEIGHT[e.severity] for e in edges)
        factors.append(
            f"May affect {_plural(len(edges), 'delivery activity', 'delivery activities')}"
        )
    if blocking:
        score += len(blocking)
        factors.append("Blocks " + ", ".join(labels[e.target] for e in blocking))
    if item.item_id in CORE_SCOPE:
        score += 2
        factors.append("Changes core scope")
    if item.item_id == "timeline.deadline":
        score += 2
        factors.append("Affects the delivery timeline")
    if item.item_id == "acceptance.criteria":
        score += 2
        factors.append("Defines acceptance and sign-off")
    if item.open_kind == "conflict":
        score += 3
        factors.append("The client gave conflicting statements")
    return score, factors


def build_ripple(
    findings: list[Finding],
    readiness: Readiness,
    blockers: list[EstimateBlocker],
    profile: Profile,
) -> Ripple:
    blocker_ids = {b.item_id for b in blockers}
    items = {i.item_id: (f, i) for f in readiness.fields for i in f.items}
    decisions: list[RippleDecision] = []
    unresolved: set[str] = set()
    for item_id, (field, item) in items.items():
        resolution = _resolution(item)
        is_open = resolution in UNRESOLVED
        score, factors = _impact(item, profile, item_id in blocker_ids) if is_open else (0, [])
        if is_open:
            unresolved.add(item_id)
        quotes = [
            f.source_quote
            for f in findings
            if f.item_id == item_id
            and f.active
            and f.source_type == "client"
            and f.evidence_verified
            and f.source_quote
        ]
        decisions.append(
            RippleDecision(
                item_id=item_id,
                field_id=field.field_id,
                label=ITEM_BY_ID[item_id].label,
                required=item.required,
                resolution=resolution,
                reason=item.reason,
                impact_score=score,
                impact_level=_level(score),
                factors=factors,
                blocks_estimate=item_id in blocker_ids,
                evidence=quotes[:3],
                affected_activity_ids=sorted(
                    {e.target for e in profile.edges if e.source == item_id}
                ),
            )
        )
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
        f"{_plural(open_n, 'open decision', 'open decisions')} may affect "
        f"{_plural(affected, 'delivery activity', 'delivery activities')}."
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
