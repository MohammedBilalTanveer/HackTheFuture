from app.schemas.findings import ORIGINAL_DOC
from app.services.evidence import (
    choose_occurrence,
    find_occurrences,
    is_supported,
    span_matches,
)
from app.services.ledger import build_findings
from tests.conftest import cand


def test_exact_quote_offsets() -> None:
    text = "We need a menu page and a contact form."
    spans = find_occurrences(text, "a contact form")
    assert spans == [(text.index("a contact form"), text.index("a contact form") + 14)]


def test_normalized_quote_maps_back_to_original_offsets() -> None:
    text = "It\u2019s for  my   bakery \u2014 Rosie\u2019s Bakes."
    spans = find_occurrences(text, "It's for my bakery - Rosie's Bakes")
    assert len(spans) == 1
    start, end = spans[0]
    assert text[start:end] == "It\u2019s for  my   bakery \u2014 Rosie\u2019s Bakes"


def test_repeated_phrase_maps_to_correct_occurrence() -> None:
    text = "Add a gallery for weddings. Also add a gallery for birthdays."
    spans = find_occurrences(text, "add a gallery")
    assert len(spans) == 2
    chosen = choose_occurrence(text, spans, "Gallery of birthday cakes", set())
    assert chosen == spans[1]


def test_repeated_identical_candidates_use_distinct_occurrences() -> None:
    text = "Make it simple. Keep checkout simple. Keep the menu simple."
    findings = build_findings(
        text,
        ORIGINAL_DOC,
        [
            cand("design.style", "Simple look", "simple"),
            cand("features.core", "Simple checkout", "simple"),
        ],
        "f",
    )
    assert findings[0].start_offset != findings[1].start_offset


def test_quote_not_found_is_needs_review_without_offsets() -> None:
    findings = build_findings(
        "I need a website for my bakery.",
        ORIGINAL_DOC,
        [cand("features.core", "Online booking", "online booking system")],
        "f",
    )
    assert findings[0].status == "needs_review"
    assert findings[0].start_offset is None
    assert not findings[0].evidence_verified


def test_unsupported_quote_is_needs_review() -> None:
    text = "I need a website for my bakery."
    findings = build_findings(
        text, ORIGINAL_DOC, [cand("features.core", "Online payment and login", "my bakery")], "f"
    )
    assert findings[0].evidence_verified
    assert findings[0].status == "needs_review"


def test_support_uses_aliases_and_stems() -> None:
    assert is_supported("Customers can order cakes online", "online ordering for cakes")
    assert is_supported("Card payments", "pay by card")
    assert not is_supported("Customer login and blog", "a gallery of cakes")
    # Wordings seen in live Gemini/OpenAI output.
    assert is_supported("Build a website", "need a website")
    assert not is_supported("Live a week before 1 March", "live a week before that")
    assert is_supported("Launch by 15 March", "live by the 15th of March")
    assert is_supported(
        "Unclear who will write text content", "I’m not sure who will write the text"
    )
    assert is_supported("Customers pay when they pick up orders", "with payment on pickup")
    assert is_supported("Give the website a modern look", "a modern website")
    assert is_supported(
        "It is not yet clear who will write the text", "I'm not sure who will write the text"
    )


def test_dates_and_days_must_match_the_quote_exactly() -> None:
    assert not is_supported("Launch by 1 June", "Launch by 1 March")
    assert not is_supported("Delivery on Friday", "delivery on Monday")
    assert not is_supported("Launch in Sept", "Launch in October")
    assert is_supported("Launch by 1 March", "launch by 1 March")
    assert is_supported("We may add a blog", "maybe a blog")  # "may" is not a month here


def test_span_matches_rejects_tampered_offsets() -> None:
    text = "We need a menu page."
    assert span_matches(text, "a menu page", 8, 19)
    assert not span_matches(text, "a menu page", 0, 11)
    assert not span_matches(text, "a menu page", 8, 999)
