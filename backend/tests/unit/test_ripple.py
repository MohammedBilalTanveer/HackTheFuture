"""Decision Ripple: curated map validity, propagation, impact scoring and question ranking."""

from hypothesis import given, settings
from hypothesis import strategies as st

from app.domain.checklist import ITEM_BY_ID, ITEMS
from app.domain.profiles import get_profile
from app.schemas.findings import Finding
from app.schemas.intel import Ripple
from app.services.integrity import missing_findings
from app.services.questions import build_questions
from app.services.readiness import build_readiness, estimate_blockers
from app.services.ripple import build_ripple, impact_by_item
from app.services.risks import build_risks
from tests.unit.test_readiness import all_required, finding

PROFILE = get_profile("web-v1")


def ripple_for(findings: list[Finding]) -> Ripple:
    findings = findings + missing_findings(findings)
    readiness = build_readiness(findings, {})
    return build_ripple(findings, readiness, estimate_blockers(readiness), PROFILE)


def test_curated_map_is_valid_and_explained() -> None:
    activity_ids = {a.id for a in PROFILE.activities}
    seen: set[tuple[str, str]] = set()
    for edge in PROFILE.edges:
        assert edge.source in ITEM_BY_ID, edge
        assert edge.target in activity_ids, edge
        assert edge.rationale.strip().endswith("."), edge
        assert (edge.source, edge.target) not in seen, "duplicate edge"
        seen.add((edge.source, edge.target))
    # Bipartite decisions → activities, so the graph cannot contain cycles.
    assert not activity_ids & set(ITEM_BY_ID)
    # Every checklist item has at least one mapped consequence.
    assert {e.source for e in PROFILE.edges} == {i.id for i in ITEMS}


def test_missing_deadline_blocks_milestones_and_launch() -> None:
    findings = [f for f in all_required() if f.item_id != "timeline.deadline"]
    ripple = ripple_for(findings)
    status = {a.id: a.status for a in ripple.activities}
    assert status["plan.milestones"] == "blocked"
    assert status["delivery.launch"] == "blocked"
    assert status["qa.testplan"] == "at_risk"
    deadline = impact_by_item(ripple)["timeline.deadline"]
    assert deadline.resolution == "missing" and deadline.impact_level == "high"
    assert "Affects the delivery timeline" in deadline.factors
    assert ripple.summary.open_decisions == 1


def test_resolving_a_decision_clears_its_downstream_effects() -> None:
    before = ripple_for([f for f in all_required() if f.item_id != "acceptance.criteria"])
    after = ripple_for(all_required())
    assert {a.id: a.status for a in before.activities}["delivery.signoff"] == "blocked"
    assert all(a.status == "clear" for a in after.activities)
    assert not any(e.active for e in after.edges)
    assert after.summary.headline.startswith("All mapped decisions are resolved")


def test_unreviewed_finding_is_awaiting_review_not_client_input() -> None:
    findings = [f for f in all_required() if f.item_id != "features.core"]
    findings.append(finding("features.core", review="unreviewed"))
    core = impact_by_item(ripple_for(findings))["features.core"]
    assert core.resolution == "awaiting_review"
    unclear = [f for f in all_required() if f.item_id != "features.core"]
    unclear.append(finding("features.core", "unclear", source_quote="maybe a shop"))
    core = impact_by_item(ripple_for(unclear))["features.core"]
    assert core.resolution == "needs_client_input" and core.evidence == ["maybe a shop"]


def test_conflict_raises_impact_and_is_explained() -> None:
    base = [f for f in all_required() if f.item_id != "timeline.deadline"]
    plain = [*base, finding("timeline.deadline", "unclear", review="unreviewed")]
    disputed = finding("timeline.deadline", "unclear", review="unreviewed", conflict_group="c1")
    conflict = [*base, disputed]
    a = impact_by_item(ripple_for(plain))["timeline.deadline"]
    b = impact_by_item(ripple_for(conflict))["timeline.deadline"]
    assert b.impact_score == a.impact_score + 3
    assert "The client gave conflicting statements" in b.factors


def test_design_never_outranks_acceptance_when_both_missing() -> None:
    findings = [
        f for f in all_required() if f.item_id not in ("design.style", "acceptance.criteria")
    ]
    impact = impact_by_item(ripple_for(findings))
    assert impact["acceptance.criteria"].impact_score > impact["design.style"].impact_score
    assert not impact["design.style"].blocks_estimate  # design never blocks estimates


def test_questions_are_ranked_by_impact_with_reasons() -> None:
    findings = missing_findings([])
    readiness = build_readiness(findings, {})
    ripple = build_ripple(findings, readiness, estimate_blockers(readiness), PROFILE)
    qs = build_questions(findings, readiness, set(), impact_by_item(ripple))
    scores = [q.impact_score for q in qs]
    assert scores == sorted(scores, reverse=True) and len(qs) == 6
    assert all(q.reasons for q in qs)
    assert qs[0].item_ids[0] in ("timeline.deadline", "features.core", "features.pages")


def test_risk_indicators_are_rule_based_and_explained() -> None:
    findings = [f for f in all_required() if f.item_id != "acceptance.criteria"]
    findings += [finding("features.later", "needs_review", id="r1")]
    full = findings + missing_findings(findings)
    readiness = build_readiness(full, {})
    ripple = build_ripple(full, readiness, estimate_blockers(readiness), PROFILE)
    risks = {r.id: r for r in build_risks(full, ripple)}
    assert risks["missing-acceptance"].level == "high"
    assert "unverified-findings" in risks
    assert "unconfirmed-deadline" not in risks
    assert all(r.explanation for r in risks.values())


STATES = st.sampled_from(["confirmed", "unclear", "needs_review", "exclusion", None])


@settings(max_examples=60, deadline=None)
@given(st.lists(st.tuples(st.sampled_from([i.id for i in ITEMS]), STATES), max_size=12))
def test_ripple_is_consistent_for_any_finding_mix(choices: list[tuple[str, str | None]]) -> None:
    findings = [
        finding(item, status, id=f"h{n}") for n, (item, status) in enumerate(choices) if status
    ]
    ripple = ripple_for(findings)
    decisions = impact_by_item(ripple)
    for edge in ripple.edges:
        open_ = decisions[edge.source].resolution in (
            "missing",
            "needs_client_input",
            "awaiting_review",
        )
        assert edge.active == open_
    for activity in ripple.activities:
        live = [e for e in ripple.edges if e.target == activity.id and e.active]
        assert (activity.status == "blocked") == any(e.type == "blocks" for e in live)
        assert set(activity.driver_item_ids) == {e.source for e in live}
    for d in ripple.decisions:
        assert (d.impact_score > 0) == (
            d.resolution in ("missing", "needs_client_input", "awaiting_review")
        )
