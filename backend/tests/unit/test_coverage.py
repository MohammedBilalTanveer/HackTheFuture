from app.schemas.findings import ORIGINAL_DOC
from app.services.coverage import uncovered_spans
from app.services.ledger import build_findings, rule_findings
from tests.conftest import cand

TEXT = "Hi there! I need a menu page. We also cater weddings and corporate events.\nThanks, Sam"


def test_uncovered_substantive_text_is_reported() -> None:
    findings = build_findings(
        TEXT, ORIGINAL_DOC, [cand("features.pages", "Menu page", "a menu page")], "f"
    )
    spans = uncovered_spans(TEXT, findings, set())
    assert [s.text for s in spans] == ["We also cater weddings and corporate events"]
    s = spans[0]
    assert TEXT[s.start_offset : s.end_offset] == s.text


def test_greetings_and_signoffs_are_ignored() -> None:
    spans = uncovered_spans("Hello! Thanks, Sam", [], set())
    assert spans == []


def test_dismissed_span_is_hidden() -> None:
    spans = uncovered_spans(TEXT, [], set())
    hidden = uncovered_spans(TEXT, [], {spans[0].id})
    assert spans[0].id not in {s.id for s in hidden}


def test_nothing_is_dropped_when_no_findings() -> None:
    spans = uncovered_spans(TEXT, [], set())
    assert any("menu page" in s.text for s in spans)
    assert any("weddings" in s.text for s in spans)


def test_rule_findings_flag_vague_style_and_timing() -> None:
    text = "I want a sleek website ASAP."
    added = rule_findings(text, [])
    items = {f.item_id: f for f in added}
    assert set(items) == {"design.style", "timeline.deadline"}
    style = items["design.style"]
    assert style.status == "unclear"
    assert text[style.start_offset : style.end_offset] == "sleek website"  # type: ignore[misc]


def test_rule_findings_skip_items_already_covered() -> None:
    text = "A modern website."
    existing = build_findings(
        text, ORIGINAL_DOC, [cand("design.style", "Modern", "modern", modality="vague")], "f"
    )
    assert rule_findings(text, existing) == []
