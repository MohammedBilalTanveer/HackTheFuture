"""Edge cases from docs/07."""

from app.schemas.findings import ORIGINAL_DOC, Finding, WorkspaceState
from app.services.integrity import mark_conflicts, verify
from app.services.ledger import build_findings
from tests.conftest import cand


def status_of(text: str, *candidates: object) -> list[str]:
    findings = build_findings(text, ORIGINAL_DOC, list(candidates), "f")  # type: ignore[arg-type]
    return [f.status for f in findings]


def with_conflicts(text: str, *candidates: object) -> list[Finding]:
    findings = build_findings(text, ORIGINAL_DOC, list(candidates), "f")  # type: ignore[arg-type]
    state = WorkspaceState(original_text=text, findings=findings)
    return mark_conflicts(verify(state), state)


def test_no_payment_gateway_is_exclusion() -> None:
    text = "Customers order online. No payment gateway."
    c = cand("design.constraints", "No payment gateway", "No payment gateway", "excluded")
    assert status_of(text, c) == ["exclusion"]


def test_included_polarity_with_negation_goes_to_review() -> None:
    text = "No payment gateway please."
    c = cand("features.core", "Payment gateway", "payment gateway")
    assert status_of(text, c) == ["needs_review"]


def test_coordinated_list_inherits_negation() -> None:
    text = "We want a simple shop. No gateway, login or blog."
    c = cand("design.constraints", "No blog", "blog", "excluded")
    assert status_of(text, c) == ["exclusion"]


def test_maybe_and_if_budget_allows_are_unclear() -> None:
    assert status_of("Maybe add a blog.", cand("features.later", "Blog", "add a blog")) == [
        "unclear"
    ]
    text = "If budget allows, add a blog."
    assert status_of(text, cand("features.later", "Blog", "add a blog")) == ["unclear"]


def test_question_intent_is_not_confirmed() -> None:
    text = "Could you add a blog?"
    assert status_of(text, cand("features.later", "Blog", "add a blog")) == ["unclear"]


def test_no_later_than_is_a_deadline_not_a_negation() -> None:
    text = "The site must be live no later than Friday 6 March."
    c = cand("timeline.deadline", "Live by Friday 6 March", "no later than Friday 6 March")
    assert status_of(text, c) == ["confirmed"]


def test_payment_on_pickup_is_separate_from_no_online_payment() -> None:
    text = "Orders are collected in store with payment on pickup. No online payment."
    findings = with_conflicts(
        text,
        cand(
            "features.core",
            "Collect in store with payment on pickup",
            "collected in store with payment on pickup",
        ),
        cand("design.constraints", "No online payment", "No online payment", "excluded"),
    )
    assert [f.status for f in findings] == ["confirmed", "exclusion"]


def test_card_payment_contradicts_no_online_payment() -> None:
    text = "No online payment. Customers pay by card online."
    findings = with_conflicts(
        text,
        cand("design.constraints", "No online payment", "No online payment", "excluded"),
        cand("features.core", "Card payment online", "pay by card online"),
    )
    assert all(f.status == "needs_review" and f.conflict_group for f in findings)


def test_modern_website_confirms_deliverable_but_style_is_unclear() -> None:
    text = "I need a modern website."
    statuses = status_of(
        text,
        cand("deliverables.product", "A website", "a modern website", vague=("modern",)),
        cand("design.style", "Modern look", "modern", "included", "vague", ("modern",)),
    )
    assert statuses == ["confirmed", "unclear"]


def test_conflicting_deadlines_both_need_review() -> None:
    text = "Launch on 1 March. Actually we need it live by 15 April."
    findings = with_conflicts(
        text,
        cand("timeline.deadline", "Launch 1 March", "Launch on 1 March"),
        cand("timeline.deadline", "Live by 15 April", "live by 15 April"),
    )
    assert [f.status for f in findings] == ["needs_review", "needs_review"]
    assert findings[0].conflict_group == findings[1].conflict_group


def test_one_sentence_split_into_two_deadlines_is_not_a_conflict() -> None:
    text = "I'd like it live ASAP, ideally before 14 February."
    findings = with_conflicts(
        text,
        cand("timeline.deadline", "Launch as soon as possible", "I'd like it live ASAP"),
        cand("timeline.deadline", "Launch before 14 February", "ideally before 14 February"),
    )
    assert all(f.conflict_group is None for f in findings)


def test_conflict_clears_when_one_side_is_rejected() -> None:
    text = "Launch on 1 March. Actually we need it live by 15 April."
    findings = with_conflicts(
        text,
        cand("timeline.deadline", "Launch 1 March", "Launch on 1 March"),
        cand("timeline.deadline", "Live by 15 April", "live by 15 April"),
    )
    findings[0] = findings[0].model_copy(update={"review_state": "rejected"})
    again = mark_conflicts(verify(WorkspaceState(original_text=text, findings=findings)))
    assert again[1].status == "confirmed" and again[1].conflict_group is None


def test_vague_timing_word_only_downgrades_timeline() -> None:
    text = "We need online ordering ASAP."
    statuses = status_of(
        text,
        cand("features.core", "Online ordering", "online ordering ASAP", vague=("ASAP",)),
        cand("timeline.deadline", "As soon as possible", "ASAP", vague=("ASAP",)),
    )
    assert statuses == ["confirmed", "unclear"]


def test_unknown_item_for_field_goes_to_review() -> None:
    c = cand("features.core", "Menu page", "menu page").model_copy(update={"field_id": "design"})
    assert status_of("A menu page.", c) == ["needs_review"]


# Found by the rules-oracle benchmark (evaluation/), fixed and pinned here.


def test_undecided_responsibility_is_unclear_not_a_possible_exclusion() -> None:
    text = "We have not decided who writes the page text."
    c = cand("responsibilities.content", "Page text writer", "who writes the page text")
    assert status_of(text, c) == ["unclear"]


def test_not_yet_decided_deadline_is_unclear() -> None:
    text = "The launch date is not yet decided."
    c = cand("timeline.deadline", "Launch date", "The launch date is not yet decided")
    assert status_of(text, c) == ["unclear"]


def test_without_your_help_is_not_negation() -> None:
    text = "It is finished when we can update the list without your help."
    c = cand("acceptance.criteria", "Update the list", "we can update the list without your help")
    assert status_of(text, c) == ["confirmed"]


def test_one_page_site_and_separate_pages_conflict() -> None:
    text = "We want a one-page website. We need separate pages for weddings and events."
    a = cand("deliverables.product", "One-page website", "a one-page website")
    b = cand(
        "features.pages",
        "Separate pages for weddings and events",
        "separate pages for weddings and events",
    )
    found = with_conflicts(text, a, b)
    assert [f.status for f in found] == ["needs_review", "needs_review"]
    assert found[0].conflict_group == found[1].conflict_group


def test_one_page_site_with_sections_is_not_a_conflict() -> None:
    text = "We want a one-page website with sections for menu and contact."
    a = cand("deliverables.product", "One-page website", "a one-page website")
    b = cand("features.pages", "Sections for menu and contact", "sections for menu and contact")
    assert [f.status for f in with_conflicts(text, a, b)] == ["confirmed", "confirmed"]


def test_newsletter_signup_does_not_conflict_with_no_accounts() -> None:
    text = "No customer accounts. We do want a newsletter signup."
    a = cand("features.core", "No customer accounts", "No customer accounts", "excluded")
    b = cand("features.core", "Newsletter signup", "We do want a newsletter signup")
    assert [f.status for f in with_conflicts(text, a, b)] == ["exclusion", "confirmed"]


def test_long_quote_paying_online_conflicts_with_no_online_payment() -> None:
    # Found by the live benchmark: real models quote the whole sentence.
    text = "No online payment please. Customers should pay by card online when they order cakes."
    a = cand("features.core", "No online payment", "No online payment please", "excluded")
    b = cand(
        "features.core",
        "Customers pay by card online",
        "Customers should pay by card online when they order cakes",
    )
    assert [f.status for f in with_conflicts(text, a, b)] == ["needs_review", "needs_review"]
