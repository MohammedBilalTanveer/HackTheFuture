"""The gold dataset is well-formed, covers the required categories and stays honest."""

import pytest

from app.domain.checklist import ITEMS
from evaluation.gold import GoldCase, load

CASES = load()
REQUIRED_TAGS = {
    "clear",
    "missing_deadline",
    "missing_acceptance",
    "vague",
    "conditional",
    "exclusion",
    "contradictory_deadline",
    "contradictory_feature",
    "responsibilities",
    "content_ownership",
    "assets",
    "payments",
    "budget",
    "quantity_price",
    "repeated_phrase",
    "multi_requirement",
    "negation",
    "conditional_removal",
    "future_feature",
    "ambiguous_deliverable",
    "prompt_injection",
    "unsupported_budget",
    "unsupported_deadline",
    "mixed_polarity",
    "long",
    "minimal",
    "workflow",
    "payment_booking",
    "dates_quantities",
}


def test_at_least_thirty_cases_with_unique_ids() -> None:
    assert len(CASES) >= 30
    assert len({c.id for c in CASES}) == len(CASES)


def test_every_required_category_is_covered() -> None:
    assert {t for c in CASES for t in c.tags} >= REQUIRED_TAGS


def test_every_quote_is_exact_client_text() -> None:
    for c in CASES:
        for r in c.requirements:
            assert r.quote in c.text, (c.id, r.quote)


def test_labels_are_marked_as_pending_human_review() -> None:
    # Gold labels were drafted, not independently reviewed: the data must say so.
    assert all(c.review.status == "pending human review" for c in CASES)


def test_adversarial_cases_name_the_claims_that_must_not_be_confirmed() -> None:
    adversarial = [c for c in CASES if c.adversarial]
    assert len(adversarial) >= 5
    assert sum(1 for c in adversarial if c.forbidden_claims) >= 4


def test_missing_items_are_derived_not_quoted() -> None:
    required = {i.id for i in ITEMS if i.required}
    for c in CASES:
        assert c.missing_items <= required


def test_a_quote_outside_the_text_is_rejected() -> None:
    raw = CASES[0].model_dump()
    raw["requirements"][0]["quote"] = "words the client never wrote"
    with pytest.raises(ValueError, match="quote not in text"):
        GoldCase.model_validate(raw)


def test_unknown_checklist_item_is_rejected() -> None:
    raw = CASES[0].model_dump()
    raw["requirements"][0]["item_ids"] = ["features.crm"]
    with pytest.raises(ValueError, match="unknown checklist items"):
        GoldCase.model_validate(raw)
