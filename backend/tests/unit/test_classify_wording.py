"""Edge cases from docs/07: undecided wording, idioms and page-structure conflicts."""

from tests.conftest import cand
from tests.unit.classify_helpers import status_of, with_conflicts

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
