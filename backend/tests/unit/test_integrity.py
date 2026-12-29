"""Evidence Ledger integrity: a browser-held workspace cannot forge facts or evidence."""

from typing import Any

import pytest

from app.schemas.findings import Document, Finding, WorkspaceState
from app.services.pipeline import derive
from tests.unit.integrity_helpers import TEXT, by_id, facts, findings, recalc, tamper


def test_untampered_workspace_keeps_its_facts() -> None:
    resp = recalc(findings())
    assert {"Menu page", "Online card payment", "Launch by 1 March"} <= set(facts(resp))
    assert by_id(resp, "f4").status == "unclear"
    assert by_id(resp, "f5").status == "needs_review"
    assert all(f.provenance for f in findings())


def test_forged_finding_with_verified_flag_but_no_span_is_not_a_fact() -> None:
    forged = Finding(
        id="x1",
        field_id="features",
        item_id="features.core",
        text="Free hosting for five years",
        status="confirmed",
        evidence_verified=True,
        review_state="accepted",
    )
    resp = recalc([*findings(), forged])
    assert by_id(resp, "x1").status == "needs_review"
    assert not by_id(resp, "x1").evidence_verified
    assert "Free hosting for five years" not in resp.brief.text


@pytest.mark.parametrize(
    "changes",
    [
        {"source_quote": None, "start_offset": None, "end_offset": None},
        {"start_offset": None, "end_offset": None},  # quote but no offsets
        {"source_quote": None},  # offsets but no quote
        {"end_offset": None},  # only one offset
        {"start_offset": 20, "end_offset": 10},  # reversed
        {"end_offset": 10_000},  # out of range
        {"start_offset": 0, "end_offset": 7},  # points at different words
        {"source_quote": "free logo design"},
        {"document_id": "reply-7"},  # document does not exist
        {"item_id": "features.pages"},  # remapped to another checklist item
        {"field_id": "design", "item_id": "design.style"},
        {"reason": "Confirmed by phone."},
        {"provenance": None},  # missing token
        {"provenance": "v1.forged.forged"},
        {"provenance": "v0.a.b"},
    ],
)
def test_tampered_provenance_never_yields_a_fact(changes: dict[str, Any]) -> None:
    resp = recalc(tamper("f2", **changes))
    f = by_id(resp, "f2")
    assert f.status == "needs_review" and not f.evidence_verified
    assert "Online card payment" not in facts(resp)


def test_unclear_finding_changed_to_confirmed_is_not_a_fact() -> None:
    resp = recalc(tamper("f4", status="confirmed"))
    assert by_id(resp, "f4").status == "needs_review"
    assert "Blog, maybe" not in facts(resp)


def test_fake_conflict_restore_cannot_upgrade_status() -> None:
    items = tamper("f4", status="needs_review", conflict_group="c", pre_conflict_status="confirmed")
    resp = recalc(items)
    assert by_id(resp, "f4").status == "needs_review"
    assert "Blog, maybe" not in facts(resp)


def test_unverified_finding_cannot_claim_evidence() -> None:
    resp = recalc(tamper("f5", evidence_verified=True, status="confirmed"))
    assert by_id(resp, "f5").status == "needs_review"
    assert "Mobile app" not in facts(resp)


def test_quote_moved_to_a_different_document_is_refused() -> None:
    reply = Document(id="reply-1", label="client reply 1", text=TEXT)  # same words, other doc
    resp = recalc(tamper("f2", document_id="reply-1"), replies=[reply])
    assert by_id(resp, "f2").status == "needs_review"


def test_token_is_bound_to_the_exact_document_text() -> None:
    altered = TEXT.replace("Maybe a blog.", "Maybe a shop.")
    resp = derive(WorkspaceState(original_text=altered, findings=findings()), "t")
    assert all(not f.evidence_verified for f in resp.findings if f.status != "missing")
    assert facts(resp).count("To be confirmed") == len(facts(resp))


def test_replayed_token_on_another_finding_is_refused() -> None:
    items = findings()
    menu, payment = items[0], items[1]
    replay = payment.model_copy(update={"id": "x9", "provenance": menu.provenance})
    resp = recalc([*items, replay])
    assert by_id(resp, "x9").status == "needs_review"


def test_duplicate_ids_count_once() -> None:
    items = findings()
    resp = recalc([*items, items[0]])
    assert facts(resp).count("Menu page") == 1
