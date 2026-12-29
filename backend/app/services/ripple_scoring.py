"""Decision Ripple scoring: a transparent sum of factors, each returned as an explanation."""

from app.domain.profiles import Profile
from app.schemas.intel import ImpactLevel, Resolution
from app.schemas.outputs import ItemReadiness

CORE_SCOPE = frozenset({"deliverables.product", "features.core", "features.pages"})
SEVERITY_WEIGHT = {"high": 2, "medium": 1, "low": 0}
UNRESOLVED: frozenset[Resolution] = frozenset({"awaiting_review", "needs_client_input", "missing"})


def resolution_of(item: ItemReadiness) -> Resolution:
    if item.state == "settled":
        return "resolved"
    if item.state == "missing":
        return "missing"
    if item.state == "not_applicable":
        return "not_applicable"
    if item.open_kind in ("needs_review", "unreviewed"):
        return "awaiting_review"
    return "needs_client_input"


def level_of(score: int) -> ImpactLevel:
    if score >= 10:
        return "high"
    if score >= 5:
        return "medium"
    return "low" if score > 0 else "none"


def plural(n: int, one: str, many: str) -> str:
    return f"{n} {one if n == 1 else many}"


def impact(item: ItemReadiness, profile: Profile, blocks_estimate: bool) -> tuple[int, list[str]]:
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
            f"May affect {plural(len(edges), 'delivery activity', 'delivery activities')}"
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
