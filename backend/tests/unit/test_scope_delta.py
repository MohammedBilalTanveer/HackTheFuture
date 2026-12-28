"""Scope Delta examples A–D: zero false removals, no change without acceptance."""

import pytest

from app.core.errors import AppError
from app.schemas.findings import ORIGINAL_DOC, Document, WorkspaceState
from app.services.ledger import build_findings
from app.services.scope_apply import apply_changes
from app.services.scope_delta import propose_changes
from tests.conftest import cand

ORIGINAL = "We need a menu page and online card payment. Maybe a blog."
BASE = [
    cand("features.pages", "Menu page", "a menu page"),
    cand("features.core", "Online card payment", "online card payment"),
    cand("features.later", "Blog, maybe", "Maybe a blog", modality="conditional"),
]


def state() -> WorkspaceState:
    findings = build_findings(ORIGINAL, ORIGINAL_DOC, BASE, "f")
    findings = [f.model_copy(update={"review_state": "accepted"}) for f in findings]
    return WorkspaceState(original_text=ORIGINAL, findings=findings)


def compare(reply_text: str, *candidates: object):  # type: ignore[no-untyped-def]
    reply = Document(id="reply-1", label="client reply 1", text=reply_text)
    new = build_findings(reply_text, reply.id, list(candidates), "r1-")  # type: ignore[arg-type]
    return reply, propose_changes(state().findings, reply, new)


def labels(proposals) -> dict[str, str]:  # type: ignore[no-untyped-def]
    return {p.label: p.item_id for p in proposals}


def test_example_a_new_blog_and_explicit_no_payment() -> None:
    text = "Yes, please add a blog. No online payment needed."
    _, props = compare(
        text,
        cand("features.later", "Blog included", "please add a blog"),
        cand("design.constraints", "No online payment", "No online payment", "excluded"),
    )
    by_label = {p.label for p in props}
    assert "modified" in by_label  # blog: maybe → yes
    assert "possible_conflict" in by_label  # contradicts confirmed card payment
    assert "explicit_removal" not in by_label


def test_example_b_omitted_payment_is_kept() -> None:
    reply, props = compare("Yes, add the blog.", cand("features.later", "Blog", "add the blog"))
    omitted = [p for p in props if p.label == "omitted"]
    assert any(p.item_id == "features.core" for p in omitted)
    assert all(not p.actionable for p in omitted)
    s = apply_changes(state(), reply, props, {p.id for p in props}, {})
    payment = next(f for f in s.findings if f.text == "Online card payment")
    assert payment.review_state == "accepted"  # zero false removals


def test_example_c_explicit_removal_requires_acceptance() -> None:
    text = "Please remove the online payment, we will take cash."
    reply, props = compare(
        text,
        cand("features.core", "Remove online payment", "remove the online payment", "excluded"),
    )
    removal = next(p for p in props if p.label == "explicit_removal")
    untouched = apply_changes(state(), reply, props, set(), {})
    assert all(f.review_state == "accepted" for f in untouched.findings)
    applied = apply_changes(state(), reply, props, {removal.id}, {})
    payment = next(f for f in applied.findings if f.text == "Online card payment")
    assert payment.review_state == "rejected"


def test_example_d_conflict_shows_both_quotes() -> None:
    text = "Actually, no online payment at all."
    _, props = compare(
        text, cand("design.constraints", "No online payment", "no online payment", "excluded")
    )
    conflict = next(p for p in props if p.label == "possible_conflict")
    assert conflict.old_quotes == ["online card payment"]
    assert conflict.new_finding and conflict.new_finding.source_quote == "no online payment"


def test_modified_supersedes_old_only_after_acceptance() -> None:
    reply, props = compare(
        "The blog is a must.", cand("features.later", "Blog is a must", "The blog is a must")
    )
    mod = next(p for p in props if p.label == "modified")
    applied = apply_changes(state(), reply, props, {mod.id}, {})
    old = next(f for f in applied.findings if f.text == "Blog, maybe")
    assert old.review_state == "rejected"
    assert any(f.text == "Blog is a must" and f.document_id == "reply-1" for f in applied.findings)


def test_unverified_reply_quotes_are_not_proposed() -> None:
    _, props = compare("Add a blog.", cand("features.later", "Shop", "an online shop"))
    assert all(p.label == "omitted" for p in props)


def test_tampered_removal_without_wording_is_refused() -> None:
    reply, props = compare("No blog.", cand("features.later", "No blog", "No blog", "excluded"))
    forged = props[0].model_copy(
        update={"label": "explicit_removal", "old_finding_ids": ["f2"], "actionable": True}
    )
    with pytest.raises(AppError):
        apply_changes(state(), reply, [forged], {forged.id}, {})


def test_tampered_evidence_is_refused() -> None:
    reply, props = compare("Add a blog.", cand("features.later", "Blog", "Add a blog"))
    bad = props[0].new_finding.model_copy(update={"start_offset": 0, "end_offset": 3})  # type: ignore[union-attr]
    forged = props[0].model_copy(update={"new_finding": bad})
    with pytest.raises(AppError):
        apply_changes(state(), reply, [forged], {forged.id}, {})


def test_removal_paraphrased_by_the_model_targets_the_right_item() -> None:
    # Live OpenAI output: the reply's removal mapped to constraints, worded differently.
    _, props = compare(
        "Let's drop the blog idea completely.",
        cand(
            "design.constraints",
            "Exclude the blog entirely.",
            "drop the blog idea completely",
            "excluded",
        ),
    )
    removal = next(p for p in props if p.new_finding is not None)
    assert removal.label == "explicit_removal"
    assert removal.old_quotes == ["Maybe a blog"]


def test_two_word_any_more_is_removal_wording() -> None:
    _, props = compare(
        "We don't need online card payment any more.",
        cand(
            "features.core",
            "No online card payment",
            "don't need online card payment any more",
            "excluded",
        ),
    )
    assert labels(props).get("explicit_removal") == "features.core"
