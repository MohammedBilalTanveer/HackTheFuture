"""Applying accepted Scope Delta changes: stable ids, tamper refusal, survival on recalculation."""

import pytest

from app.core.errors import AppError
from app.services.scope_apply import apply_changes
from tests.conftest import cand
from tests.unit.scope_helpers import code, compare, state


def test_ids_are_stable_and_derived_from_findings() -> None:
    _, props = compare("Yes, add the blog.", cand("features.later", "Blog", "add the blog"))
    assert props[0].id == "chg-r1-1"
    assert {p.id for p in props if p.label == "omitted"} >= {"omit-f1", "omit-f2"}


@pytest.mark.parametrize(
    "changes",
    [
        {"label": "explicit_removal"},  # modified → removal
        {"old_finding_ids": ["f1"]},  # valid proposal pointed at an unrelated finding
        {"item_id": "features.pages"},
        {"alternatives": ["f1"]},
        {"actionable": False},
    ],
)
def test_tampered_proposal_fields_are_refused(changes: dict[str, object]) -> None:
    reply, props = compare(
        "The blog is a must.", cand("features.later", "Blog is a must", "The blog is a must")
    )
    mod = next(p for p in props if p.label == "modified")
    forged = [mod.model_copy(update=changes) if p.id == mod.id else p for p in props]
    with pytest.raises(AppError) as exc:
        apply_changes(state(), reply, forged, [mod.id], {})
    assert code(exc) == "stale_proposal"


def test_removal_cannot_be_redirected_to_another_requirement() -> None:
    text = "Please remove the online payment, we will take cash."
    reply, props = compare(
        text,
        cand("features.core", "Remove online payment", "remove the online payment", "excluded"),
    )
    removal = next(p for p in props if p.label == "explicit_removal")
    forged = removal.model_copy(update={"old_finding_ids": ["f1"]})  # the menu page
    with pytest.raises(AppError):
        apply_changes(state(), reply, [forged], [removal.id], {})


def test_token_from_a_different_reply_is_refused() -> None:
    reply, props = compare("Add a blog.", cand("features.later", "Blog", "Add a blog"))
    other = reply.model_copy(update={"text": "Add a blog. And a shop."})
    with pytest.raises(AppError) as exc:
        apply_changes(state(), other, props, [props[0].id], {})
    assert code(exc) == "invalid_change"


def test_new_finding_changed_after_compare_is_refused() -> None:
    reply, props = compare("Add a blog.", cand("features.later", "Blog", "Add a blog"))
    for change in (
        {"text": "Blog and shop"},
        {"status": "exclusion"},
        {"item_id": "features.core"},
    ):
        bad = props[0].new_finding.model_copy(update=change)  # type: ignore[union-attr]
        forged = [props[0].model_copy(update={"new_finding": bad}), *props[1:]]
        with pytest.raises(AppError):
            apply_changes(state(), reply, forged, [props[0].id], {})


def test_unknown_and_duplicate_accepted_ids_are_refused() -> None:
    reply, props = compare("Add a blog.", cand("features.later", "Blog", "Add a blog"))
    with pytest.raises(AppError):
        apply_changes(state(), reply, props, ["chg-nope"], {})
    with pytest.raises(AppError):
        apply_changes(state(), reply, props, [props[0].id, props[0].id], {})


def test_choice_outside_server_alternatives_is_refused() -> None:
    reply, props = compare(
        "No blog please.",
        cand("features.later", "Blog", "blog"),  # negation → needs review
    )
    amb = next(p for p in props if p.label == "ambiguous_mapping")
    assert amb.alternatives == ["f3"]
    with pytest.raises(AppError):
        apply_changes(state(), reply, props, [amb.id], {amb.id: "f1"})
    chosen = apply_changes(state(), reply, props, [amb.id], {amb.id: "f3"})
    assert next(f for f in chosen.findings if f.id == "f3").review_state == "rejected"
    added_new = apply_changes(state(), reply, props, [amb.id], {amb.id: None})
    assert all(f.review_state == "accepted" for f in added_new.findings)


def test_one_valid_change_touches_only_its_target() -> None:
    reply, props = compare(
        "The blog is a must.", cand("features.later", "Blog is a must", "The blog is a must")
    )
    mod = next(p for p in props if p.label == "modified")
    before = {f.id: f for f in state().findings}
    after = apply_changes(state(), reply, props, [mod.id], {})
    changed = [f.id for f in after.findings if f.id in before and f != before[f.id]]
    assert changed == ["f3"]
    assert [d.id for d in after.replies] == ["reply-1"]


def test_reply_must_be_new_to_the_workspace() -> None:
    reply, props = compare("Add a blog.", cand("features.later", "Blog", "Add a blog"))
    twice = state().model_copy(update={"replies": [reply]})
    with pytest.raises(AppError):
        apply_changes(twice, reply, props, [], {})
    with pytest.raises(AppError):
        apply_changes(state(), reply.model_copy(update={"id": "original"}), props, [], {})


def test_applied_reply_findings_survive_recalculation() -> None:
    from app.services.pipeline import derive

    reply, props = compare(
        "The blog is a must.", cand("features.later", "Blog is a must", "The blog is a must")
    )
    mod = next(p for p in props if p.label == "modified")
    resp = derive(apply_changes(state(), reply, props, [mod.id], {}), "t")
    new = next(f for f in resp.findings if f.id == "r1-1")
    assert new.evidence_verified and new.status == "confirmed"
    assert "Blog is a must" in resp.brief.text
