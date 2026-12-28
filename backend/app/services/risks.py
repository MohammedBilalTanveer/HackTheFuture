"""Deterministic project risk indicators. Heuristic flags with plain explanations — not
statistically validated risk predictions. Scope changes awaiting approval live in the browser
(pending Scope Delta proposals) and are added by the frontend.
"""

from app.schemas.findings import Finding
from app.schemas.intel import Ripple, RiskIndicator

_RESPONSIBILITIES = ("responsibilities.content", "responsibilities.media", "responsibilities.data")
_CORE = ("deliverables.product", "features.core", "features.pages")


def build_risks(findings: list[Finding], ripple: Ripple) -> list[RiskIndicator]:
    by_item = {d.item_id: d for d in ripple.decisions}
    unresolved = {
        d.item_id
        for d in ripple.decisions
        if d.resolution in ("missing", "needs_client_input", "awaiting_review")
    }
    risks: list[RiskIndicator] = []

    conflicts = sorted({f.item_id for f in findings if f.active and f.conflict_group is not None})
    if conflicts:
        risks.append(
            RiskIndicator(
                id="conflicting-requirements",
                label="Conflicting requirements",
                level="high",
                explanation="The client made statements that contradict each other; work built "
                "on either version may need redoing.",
                item_ids=conflicts,
            )
        )
    core = [i for i in _CORE if i in unresolved]
    if core:
        risks.append(
            RiskIndicator(
                id="unresolved-core-scope",
                label="Unresolved high-impact scope",
                level="high",
                explanation="What is being built is not fully settled, so estimates and "
                "development plans would rest on assumptions.",
                item_ids=core,
            )
        )
    acceptance = by_item.get("acceptance.criteria")
    if acceptance and acceptance.item_id in unresolved:
        risks.append(
            RiskIndicator(
                id="missing-acceptance",
                label="No agreed definition of done",
                level="high" if acceptance.resolution == "missing" else "medium",
                explanation="Without completion criteria, testing and client sign-off have no "
                "agreed target.",
                item_ids=["acceptance.criteria"],
            )
        )
    deadline = by_item.get("timeline.deadline")
    if deadline and deadline.item_id in unresolved:
        risks.append(
            RiskIndicator(
                id="unconfirmed-deadline",
                label="Unconfirmed deadline",
                level="high" if deadline.resolution == "missing" else "medium",
                explanation="Milestones and launch readiness cannot be planned against a firm "
                "date yet.",
                item_ids=["timeline.deadline"],
            )
        )
    owners = [i for i in _RESPONSIBILITIES if i in unresolved]
    if owners:
        risks.append(
            RiskIndicator(
                id="unclear-responsibilities",
                label="Unclear responsibilities",
                level="medium",
                explanation="It is not settled who supplies some content, which commonly "
                "delays content population and launch.",
                item_ids=owners,
            )
        )
    review = [f for f in findings if f.active and f.status == "needs_review"]
    if review:
        risks.append(
            RiskIndicator(
                id="unverified-findings",
                label="Findings awaiting verification",
                level="low",
                explanation=f"{len(review)} finding(s) need review before they can count "
                "towards the brief.",
                item_ids=sorted({f.item_id for f in review}),
            )
        )
    return risks
