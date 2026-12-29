"""Project-type and language warnings, and the non-English safeguard."""

import pytest

from app.schemas.findings import ORIGINAL_DOC
from app.services.ledger import build_findings
from app.services.request_check import check_request, non_english
from tests.conftest import cand


def codes(text: str) -> list[str]:
    return [n.code for n in check_request(text)]


def test_plain_english_website_request_has_no_notices() -> None:
    assert codes("We need a website for our bakery with a menu and a contact form.") == []


@pytest.mark.parametrize(
    "text",
    [
        "We want a website and an Android app for bookings.",
        "Can you also build an iOS app? It should be on the App Store.",
        "Customers should get push notifications on their phone app.",
    ],
)
def test_mobile_requests_are_flagged(text: str) -> None:
    assert "profile_mobile" in codes(text)


def test_shop_needs_two_shop_terms() -> None:
    assert codes("We sell cakes; the cart is a nice idea.") == []
    assert "profile_shop" in codes("Online store with a cart, checkout and shipping to Bengaluru.")


@pytest.mark.parametrize(
    ("text", "named"),
    [
        ("हमें एक वेबसाइट चाहिए", "Devanagari"),
        ("ನಮಗೆ ಒಂದು ವೆಬ್‌ಸೈಟ್ ಬೇಕು", "Kannada"),
        ("Hamein ek website chahiye. Online payment nahi chahiye.", "other than English"),
        ("Website beku, online payment beda, menu maadi.", "other than English"),
    ],
)
def test_non_english_wording_is_named(text: str, named: str) -> None:
    notices = [n for n in check_request(text) if n.code == "language"]
    assert notices and named in notices[0].message


def test_english_words_are_not_mistaken_for_hindi_or_kannada() -> None:
    for text in ("We want a doormat shop. Let's chat aurally.", "Illustrations by Bhavna."):
        assert not non_english(text)


def test_non_english_statement_is_never_confirmed() -> None:
    text = "Menu page zaroor chahiye. We also need a contact form."
    a = cand("features.pages", "Menu page", "Menu page zaroor chahiye")
    b = cand("features.core", "Contact form", "We also need a contact form")
    statuses = [f.status for f in build_findings(text, ORIGINAL_DOC, [a, b], "f")]
    assert statuses == ["needs_review", "confirmed"]  # only the English clause is confirmed


def test_devanagari_statement_is_never_confirmed() -> None:
    text = "मेनू पेज चाहिए"
    c = cand("features.pages", "Menu page", "मेनू पेज चाहिए")
    assert [f.status for f in build_findings(text, ORIGINAL_DOC, [c], "f")] == ["needs_review"]
