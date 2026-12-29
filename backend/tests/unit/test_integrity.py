"""Evidence Ledger integrity: a browser-held workspace cannot forge confirmed facts."""

from typing import Any

import pytest
from pydantic import ValidationError

from app.core.config import Settings
from app.schemas.api import AnalysisResponse
from app.schemas.findings import ORIGINAL_DOC, Document, Finding, WorkspaceState
from app.services import provenance
from app.services.ledger import build_findings
from app.services.pipeline import derive
from tests.conftest import cand

TEXT = "We need a menu page and online card payment. Launch by 1 March. Maybe a blog."
CANDIDATES = [
    cand("features.pages", "Menu page", "a menu page"),
    cand("features.core", "Online card payment", "online card payment"),
    cand("timeline.deadline", "Launch by 1 March", "Launch by 1 March"),
    cand("features.later", "Blog, maybe", "Maybe a blog", modality="conditional"),
    cand("features.core", "Mobile app", "a mobile app"),  # quote not in text → needs review
]


def findings() -> list[Finding]:
    found = build_findings(TEXT, ORIGINAL_DOC, CANDIDATES, "f")  # type: ignore[arg-type]
    return [f.model_copy(update={"review_state": "accepted"}) for f in found]


def recalc(items: list[Finding], **state: Any) -> AnalysisResponse:
    values: dict[str, Any] = {"original_text": TEXT, "findings": items, **state}
    return derive(WorkspaceState(**values), "test")


def facts(resp: AnalysisResponse) -> list[str]:
    skip = {"open", "notes", "constraints"}
    return [line for s in resp.brief.sections if s.id not in skip for line in s.lines]


def by_id(resp: AnalysisResponse, fid: str) -> Finding:
    return next(f for f in resp.findings if f.id == fid)


def tamper(fid: str, **changes: Any) -> list[Finding]:
    return [f.model_copy(update=changes) if f.id == fid else f for f in findings()]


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


def test_user_note_switched_to_client_is_not_a_fact() -> None:
    note = Finding(
        id="user-1",
        field_id="features",
        item_id="features.core",
        text="Loyalty points",
        status="confirmed",
        source_type="client",
        evidence_verified=True,
        review_state="accepted",
    )
    resp = recalc([*findings(), note])
    assert by_id(resp, "user-1").status == "needs_review"
    assert "Loyalty points" not in resp.brief.text


def test_user_origin_confirmed_note_stays_non_factual() -> None:
    start = TEXT.index("online card payment")
    note = Finding(
        id="user-2",
        field_id="features",
        item_id="features.core",
        text="Card payment online",
        status="confirmed",
        source_type="user",
        source_quote="online card payment",
        start_offset=start,
        end_offset=start + len("online card payment"),
        evidence_verified=True,
        review_state="accepted",
    )
    items = [f for f in findings() if f.id != "f2"]
    resp = recalc([*items, note])
    out = by_id(resp, "user-2")
    assert out.status == "unclear" and out.source_type == "user"
    assert "Card payment online" not in facts(resp)
    notes = next(s for s in resp.brief.sections if s.id == "notes")
    assert notes.lines == ["Card payment online"]


def test_user_span_claim_is_reverified() -> None:
    note = Finding(
        id="user-3",
        field_id="features",
        item_id="features.core",
        text="Gift cards",
        status="unclear",
        source_type="user",
        source_quote="gift cards",
        start_offset=0,
        end_offset=10,
        evidence_verified=True,
    )
    out = by_id(recalc([*findings(), note]), "user-3")
    assert not out.evidence_verified and out.start_offset is None


def test_supported_edit_stays_client_and_enters_brief() -> None:
    resp = recalc(tamper("f1", text="A menu page", review_state="edited"))
    assert by_id(resp, "f1").source_type == "client"
    assert "A menu page" in facts(resp)


def test_unsupported_edit_becomes_user_note() -> None:
    resp = recalc(tamper("f1", text="Menu page with delivery tracking", review_state="edited"))
    out = by_id(resp, "f1")
    assert out.source_type == "user" and out.status == "unclear"
    assert "Menu page with delivery tracking" not in facts(resp)


def test_text_rewritten_without_edit_flag_is_still_checked() -> None:
    resp = recalc(tamper("f3", text="Launch by 1 June"))
    assert by_id(resp, "f3").source_type == "user"
    assert "Launch by 1 June" not in facts(resp)


def test_reject_and_restore_still_work() -> None:
    rejected = recalc(tamper("f1", review_state="rejected"))
    assert "Menu page" not in facts(rejected)
    restored = recalc(tamper("f1", review_state="unreviewed"))
    assert by_id(restored, "f1").status == "confirmed"
    assert "Menu page" not in facts(restored)  # awaiting review is not yet a fact


def test_recalculated_state_round_trips() -> None:
    first = recalc(findings())
    again = derive(first.state, "t2")
    assert facts(again) == facts(first)


def test_tokens_from_another_key_are_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    items = findings()
    monkeypatch.setattr(provenance, "_key", provenance._key)  # restored after the test
    provenance.configure("another-deployment-secret-" + "x" * 20)
    assert "Menu page" not in facts(recalc(items))


def test_signing_secret_must_be_strong() -> None:
    with pytest.raises(ValidationError):
        Settings(_env_file=None, workspace_signing_secret="short")  # type: ignore[call-arg]
    ok = Settings(_env_file=None, workspace_signing_secret="z" * 32)  # type: ignore[call-arg]
    assert ok.signing_secret() == "z" * 32
    blank = Settings(_env_file=None, workspace_signing_secret="  ")  # type: ignore[call-arg]
    assert blank.signing_secret() is None


def test_non_ascii_provenance_is_rejected_not_a_crash() -> None:
    resp = recalc(tamper("f1", provenance="v1.é.x"))  # raised TypeError (HTTP 500) before
    assert by_id(resp, "f1").status == "needs_review"
