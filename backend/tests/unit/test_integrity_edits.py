"""Evidence Ledger integrity: user notes, edits, round trips and signing keys."""

import pytest
from pydantic import ValidationError

from app.core.config import Settings
from app.schemas.findings import Finding
from app.services import provenance
from app.services.pipeline import derive
from tests.unit.integrity_helpers import TEXT, by_id, facts, findings, recalc, tamper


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
