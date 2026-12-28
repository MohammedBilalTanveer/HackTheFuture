from app.services.brief import TBC, build_brief, build_checklist
from app.services.integrity import missing_findings
from app.services.questions import MAX_QUESTIONS, build_questions
from app.services.readiness import build_readiness
from tests.unit.test_readiness import all_required, finding


def questions_for(findings, answered=frozenset()):  # type: ignore[no-untyped-def]
    findings = findings + missing_findings(findings)
    readiness = build_readiness(findings, {})
    return build_questions(findings, readiness, set(answered))


def test_max_six_questions_in_priority_order() -> None:
    qs = questions_for([])
    assert len(qs) == MAX_QUESTIONS
    fields = [q.field_id for q in qs]
    order = ["features", "timeline", "responsibilities", "acceptance", "design", "deliverables"]
    assert fields == sorted(fields, key=order.index)
    assert [q.priority for q in qs] == list(range(1, 7))


def test_related_missing_items_are_combined() -> None:
    qs = questions_for([])
    combined = next(q for q in qs if q.field_id == "responsibilities")
    assert combined.item_ids == ["responsibilities.content", "responsibilities.media"]


def test_missing_precedes_unclear_within_a_field() -> None:
    findings = [f for f in all_required() if f.field_id != "features"]
    findings.append(finding("features.core", "unclear", source_quote="maybe a shop"))
    qs = [q for q in questions_for(findings) if q.field_id == "features"]
    assert [q.kind for q in qs] == ["missing", "unclear"]


def test_unclear_question_quotes_the_source_phrase() -> None:
    findings = [f for f in all_required() if f.item_id != "timeline.deadline"]
    findings.append(finding("timeline.deadline", "unclear", source_quote="sometime in spring"))
    (q,) = questions_for(findings)
    assert '"sometime in spring"' in q.text and q.item_ids == ["timeline.deadline"]


def test_answered_question_closes_and_next_moves_up() -> None:
    qs = questions_for([])
    after = questions_for([], answered={qs[0].id})
    assert after[0].id == qs[1].id
    assert qs[0].id not in {q.id for q in after}


def test_settled_brief_has_no_open_questions() -> None:
    assert questions_for(all_required()) == []


def test_brief_uses_only_reviewed_confirmed_facts() -> None:
    findings = [
        finding("features.core", text="Online ordering"),
        finding("features.pages", review="unreviewed", text="Menu page"),
        finding("timeline.deadline", "unclear", text="Soon-ish"),
        finding("design.constraints", "exclusion", text="No payment gateway"),
        finding("acceptance.criteria", "unclear", source_type="user", text="Works on phones"),
    ]
    findings += missing_findings(findings)
    brief = build_brief(findings, build_readiness(findings, {}))
    assert "Online ordering" in brief.text
    assert "Menu page" not in brief.text
    assert "Soon-ish" not in brief.text
    assert "Not included: No payment gateway" in brief.text
    timeline = next(s for s in brief.sections if s.id == "timeline")
    assert timeline.lines == [TBC]
    notes = next(s for s in brief.sections if s.id == "notes")
    assert notes.lines == ["Works on phones"]


def test_checklist_separates_tasks_constraints_and_pending() -> None:
    findings = [
        finding("features.core", text="Online ordering"),
        finding("design.constraints", "exclusion", text="No payment gateway"),
        finding("timeline.deadline", "unclear", text="Soon"),
    ]
    findings += missing_findings(findings)
    entries = build_checklist(findings, build_readiness(findings, {}))
    kinds = {e.text: e.kind for e in entries}
    assert kinds["Online ordering"] == "task"
    assert kinds["Not included: No payment gateway"] == "constraint"
    assert all(e.kind == "pending" for e in entries if e.item_id == "timeline.deadline")
    assert not any(e.kind == "task" and "Soon" in e.text for e in entries)
