from app.domain.checklist import ITEMS
from app.schemas.findings import Finding
from app.services.integrity import missing_findings
from app.services.readiness import build_readiness, estimate_blockers


def finding(
    item: str, status: str = "confirmed", review: str = "accepted", **kw: object
) -> Finding:
    values: dict[str, object] = {
        "id": f"t-{item}-{status}-{review}",
        "field_id": item.split(".")[0],
        "item_id": item,
        "text": item,
        "status": status,
        "review_state": review,
        "evidence_verified": True,
        "source_quote": "q",
        "start_offset": 0,
        "end_offset": 1,
    }
    values.update(kw)
    return Finding.model_validate(values)


def all_required(status: str = "confirmed", review: str = "accepted") -> list[Finding]:
    return [finding(i.id, status, review) for i in ITEMS if i.required]


def test_all_settled_scores_100() -> None:
    r = build_readiness(all_required(), {})
    assert r.score == 100.0 and r.explicit == 6 and r.applicable == 6


def test_nothing_stated_scores_zero_not_unscoreable() -> None:
    r = build_readiness(missing_findings([]), {})
    assert r.score == 0.0 and r.not_stated == 6 and r.scoreable


def test_unreviewed_confirmed_is_partial() -> None:
    r = build_readiness(all_required(review="unreviewed"), {})
    assert r.partial == 6 and r.score == 50.0


def test_fixed_counts_mixed() -> None:
    findings = [f for f in all_required() if f.field_id != "timeline"]
    findings = [f for f in findings if f.item_id != "features.pages"]
    findings += missing_findings(findings)
    r = build_readiness(findings, {})
    # features partial (pages missing), timeline not stated, four explicit.
    assert (r.explicit, r.partial, r.not_stated) == (4, 1, 1)
    assert r.score == round((4 + 0.5) / 6 * 100, 1)


def test_accepted_unclear_stays_open() -> None:
    findings = [f for f in all_required() if f.item_id != "timeline.deadline"]
    findings.append(finding("timeline.deadline", "unclear", "accepted"))
    r = build_readiness(findings, {})
    timeline = next(f for f in r.fields if f.field_id == "timeline")
    assert timeline.state == "partial"


def test_user_created_counts_at_most_partial_and_blocks_estimate() -> None:
    findings = [f for f in all_required() if f.item_id != "acceptance.criteria"]
    findings.append(finding("acceptance.criteria", "unclear", "accepted", source_type="user"))
    r = build_readiness(findings, {})
    assert next(f for f in r.fields if f.field_id == "acceptance").state == "partial"
    assert [b.item_id for b in estimate_blockers(r)] == ["acceptance.criteria"]


def test_na_excludes_field_only_where_allowed() -> None:
    findings = [f for f in all_required() if f.field_id != "design"]
    r = build_readiness(findings, {"design": "Client supplies a finished design"})
    assert r.applicable == 5 and r.score == 100.0
    r2 = build_readiness(findings, {"deliverables": "nope"})
    assert next(f for f in r2.fields if f.field_id == "deliverables").state == "explicit"
    assert r2.applicable == 6


def test_exclusion_settles_an_item() -> None:
    findings = all_required()
    findings.append(finding("features.later", "exclusion", "accepted"))
    r = build_readiness(findings, {})
    later = next(i for f in r.fields for i in f.items if i.item_id == "features.later")
    assert later.state == "settled"


def test_design_never_blocks_estimate() -> None:
    findings = [f for f in all_required() if f.field_id != "design"]
    r = build_readiness(findings + missing_findings(findings), {})
    assert estimate_blockers(r) == []


def test_rejected_finding_reopens_item() -> None:
    findings = [f for f in all_required() if f.item_id != "features.core"]
    findings.append(finding("features.core", review="rejected"))
    findings += missing_findings(findings)
    r = build_readiness(findings, {})
    core = next(i for f in r.fields for i in f.items if i.item_id == "features.core")
    assert core.state == "missing"
