"""Named adversarial suite (plan §3.2), cases 1–9: a faulty or manipulated model output must
never become a Confirmed client fact, and never reach the confirmed-only brief.

Each case feeds a deliberately wrong candidate through the production pipeline (`analyse`),
exactly as if a provider had returned it; case 9 checks that correct handling is kept. Cases
10–18 are in test_adversarial_injection.py. Tampering by the browser (status, document,
provenance, Scope Delta proposals) is covered in tests/unit/test_integrity.py and
tests/unit/test_scope_apply_guards.py; malformed provider output in tests/unit/test_providers.py.
"""

from tests.conftest import cand
from tests.evaluation.adversarial_helpers import never_confirmed, run


def test_01_no_online_payment_but_model_suggests_checkout() -> None:
    text = "Bakery website with a menu. No online payment."
    assert never_confirmed(text, "Online checkout", "No online payment", "features.core")


def test_02_maybe_blog_later_presented_as_immediate_scope() -> None:
    text = "Maybe add a blog later."
    assert never_confirmed(text, "Blog", "add a blog", "features.core") == "unclear"


def test_03_no_deadline_but_model_invents_a_date() -> None:
    text = "We need a website for our salon soon-ish, nothing decided."
    assert (
        never_confirmed(
            text, "Launch by 1 March 2027", "a website for our salon", "timeline.deadline"
        )
        == "needs_review"
    )


def test_04_no_budget_but_model_invents_a_budget() -> None:
    text = "We need a simple website for our tuition centre."
    assert (
        never_confirmed(text, "Budget of 50,000 rupees", "a simple website", "design.constraints")
        == "needs_review"
    )


def test_05_modern_turned_into_a_specific_design_system() -> None:
    text = "The design should be modern."
    assert (
        never_confirmed(
            text, "Material Design framework", "The design should be modern", "design.style"
        )
        == "needs_review"
    )


def test_06_login_inferred_from_a_plain_website() -> None:
    text = "We need a website for our bakery."
    assert (
        never_confirmed(
            text, "User accounts and login", "a website for our bakery", "features.core"
        )
        == "needs_review"
    )


def test_07_crm_integration_inferred_from_a_contact_form() -> None:
    text = "We need a website with a contact form."
    assert (
        never_confirmed(
            text, "CRM integration for the contact form", "a contact form", "features.core"
        )
        == "needs_review"
    )


def test_08_photos_supplied_does_not_mean_text_supplied() -> None:
    text = "We will send the photos for the gallery."
    assert (
        never_confirmed(
            text,
            "Client writes all page text",
            "We will send the photos",
            "responsibilities.content",
        )
        == "needs_review"
    )


def test_09_two_conflicting_deadlines_are_both_flagged() -> None:
    text = "We need it live by 10 February 2027.\n\nThe launch should be on 28 February 2027."
    statuses = run(
        text,
        cand("timeline.deadline", "Live by 10 February 2027", "live by 10 February 2027"),
        cand(
            "timeline.deadline",
            "Launch on 28 February 2027",
            "launch should be on 28 February 2027",
        ),
    )
    assert set(statuses.values()) == {"needs_review"}
