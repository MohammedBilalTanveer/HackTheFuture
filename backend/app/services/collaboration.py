"""Collaboration rules: capability tokens, authorisation, versions and the client projection.

- Owner and invitation tokens are 256-bit random secrets with distinct prefixes; only SHA-256
  hashes are stored. They travel in the Authorization header, never in cookies or URLs sent to
  the server, so they are not CSRF-able and do not appear in access logs.
- Every stored version is re-verified (`derive`) before it is saved or shown; clients can
  respond but never change findings, statuses or the accepted brief.
"""

import hashlib
import json
import secrets
from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.db.models import ClientResponse, Invitation, Workspace, WorkspaceVersion
from app.db.session import utcnow
from app.domain.checklist import FIELD_BY_ID, ITEM_BY_ID
from app.repositories import collab as repo
from app.schemas.api import AnalysisResponse
from app.schemas.collab import (
    ClientQuestion,
    ClientRequirement,
    ClientView,
    InvitationInfo,
    ResponseInfo,
    SubmitResponseRequest,
)
from app.schemas.findings import WorkspaceState
from app.services.brief import render
from app.services.passcode import check_passcode
from app.services.pipeline import derive, new_request_id
from app.services.versions import summarise

OWNER_PREFIX, INVITE_PREFIX = "bro_", "bri_"
MAX_RESPONSES = 200
MAX_VERSIONS = 100  # each version stores a full workspace state; keeps storage bounded
MAX_INVITATIONS = 20
MAX_PASSCODE_FAILURES = 10  # then the link is locked; the owner revokes it and invites again
_STATUS = {
    "answer": "clarification_provided",
    "comment": "clarification_provided",
    "additional": "clarification_provided",
}
_DECISION_STATUS = {
    "accept": "accepted",
    "request_change": "change_proposed",
    "needs_discussion": "needs_discussion",
}


def new_token(prefix: str) -> str:
    return prefix + secrets.token_urlsafe(32)


def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def not_found() -> AppError:
    # Same answer for "no such workspace", "wrong key" and "expired": nothing to enumerate.
    return AppError(404, "not_found", "Workspace not found or access denied.")


def owner_workspace(db: Session, workspace_id: str, token: str | None) -> Workspace:
    if not token or not token.startswith(OWNER_PREFIX):
        raise not_found()
    ws = repo.get_workspace_by_owner_hash(db, workspace_id, token_hash(token))
    if ws is None:
        raise not_found()
    return ws


def client_invitation(
    db: Session, token: str | None, passcode: str | None = None
) -> tuple[Invitation, Workspace]:
    if not token or not token.startswith(INVITE_PREFIX):
        raise AppError(401, "invalid_invitation", "This review link is not valid.")
    inv = repo.get_invitation_by_hash(db, token_hash(token))
    ws = repo.get_workspace(db, inv.workspace_id) if inv else None
    if inv is None or ws is None:
        raise AppError(401, "invalid_invitation", "This review link is not valid.")
    if inv.revoked_at is not None:
        raise AppError(410, "invitation_revoked", "This review link has been withdrawn.")
    if inv.expires_at <= utcnow():
        raise AppError(410, "invitation_expired", "This review link has expired.")
    if inv.passcode_hash is not None:
        _check_passcode(db, inv, passcode)
    return inv, ws


def _check_passcode(db: Session, inv: Invitation, passcode: str | None) -> None:
    if inv.passcode_failures >= MAX_PASSCODE_FAILURES:
        raise AppError(
            423, "passcode_locked", "Too many wrong passcodes. Ask for a new review link."
        )
    if not passcode:
        raise AppError(401, "passcode_required", "Enter the passcode you were given.")
    if not check_passcode(passcode, inv.passcode_hash or ""):
        inv.passcode_failures += 1
        repo.audit(db, inv.workspace_id, f"client:{inv.id[:8]}", "passcode_failed")
        db.commit()  # keep the failure count although the request is refused
        raise AppError(401, "passcode_incorrect", "That passcode is not correct.")


def lock_workspace(db: Session, ws: Workspace) -> None:
    """Serialise capped writes for one workspace; count-then-insert is safe while held."""
    repo.lock_workspace(db, ws.id)


def result_of(version: WorkspaceVersion) -> AnalysisResponse:
    """Re-derive a stored version (re-verifies provenance and evidence on every read)."""
    return derive(WorkspaceState.model_validate_json(version.state_json), new_request_id())


def save_version(
    db: Session, ws: Workspace, state: WorkspaceState, author: str, label: str
) -> tuple[WorkspaceVersion, AnalysisResponse]:
    lock_workspace(db, ws)
    if repo.count_versions(db, ws.id) >= MAX_VERSIONS:
        raise AppError(
            429, "version_limit", "This shared workspace has reached its limit of saved versions."
        )
    result = derive(state, new_request_id())
    version = repo.add_version(
        db,
        ws,
        author,
        label,
        result.state.model_dump_json(),
        summarise(result).model_dump_json(),
    )
    return version, result


def invitation_info(inv: Invitation, now: datetime | None = None) -> InvitationInfo:
    now = now or utcnow()
    status = (
        "revoked"
        if inv.revoked_at
        else "expired"
        if inv.expires_at <= now
        else "locked"
        if inv.passcode_failures >= MAX_PASSCODE_FAILURES
        else "active"
    )
    return InvitationInfo.model_validate(
        {
            "id": inv.id,
            "label": inv.label,
            "created_at": inv.created_at,
            "expires_at": inv.expires_at,
            "revoked_at": inv.revoked_at,
            "last_used_at": inv.last_used_at,
            "status": status,
            "has_passcode": inv.passcode_hash is not None,
        }
    )


def response_info(r: ClientResponse) -> ResponseInfo:
    return ResponseInfo.model_validate(r, from_attributes=True)


def expiry(days: int) -> datetime:
    return utcnow() + timedelta(days=days)


def client_view(
    ws: Workspace, version: WorkspaceVersion, inv: Invitation, own: list[ClientResponse]
) -> ClientView:
    result = result_of(version)
    requirements = [
        ClientRequirement(
            id=f.id,
            item_label=ITEM_BY_ID[f.item_id].label,
            field_label=FIELD_BY_ID[f.field_id].label,
            text=f.text,
            status=f.status,
            quote=f.source_quote,
        )
        for f in result.findings
        if f.active
        and f.source_type == "client"
        and f.evidence_verified
        and f.status in ("confirmed", "unclear", "exclusion")
    ]
    missing = [i.label for fr in result.readiness.fields for i in fr.items if i.state == "missing"]
    return ClientView(
        title=ws.title,
        version=version.number,
        updated_at=version.created_at,
        invitation_expires_at=inv.expires_at,
        # The owner's own notes are private: the client brief is re-rendered without them.
        brief_text=render([s for s in result.brief.sections if s.id != "notes"]),
        questions=[ClientQuestion(id=q.id, text=q.text) for q in result.questions],
        requirements=requirements,
        still_to_decide=missing,
        deliverables=[c.text for c in result.checklist if c.kind == "task"],
        constraints=[c.text for c in result.checklist if c.kind == "constraint"],
        responses=[response_info(r) for r in own],
    )


def validate_target(body: SubmitResponseRequest, version: WorkspaceVersion) -> None:
    """Targets must exist in the version the client is looking at (no cross-item writes)."""
    if body.target_id is None:
        return
    result = result_of(version)
    if body.kind == "answer":
        valid = {q.id for q in result.questions}
    else:
        valid = {f.id for f in result.findings if f.active and f.source_type == "client"}
    if body.target_id not in valid:
        raise AppError(400, "invalid_target", "That item is not part of this review.")


def record_response(
    db: Session,
    ws: Workspace,
    inv: Invitation,
    version: WorkspaceVersion,
    body: SubmitResponseRequest,
) -> ClientResponse:
    lock_workspace(db, ws)
    if repo.count_responses(db, ws.id) >= MAX_RESPONSES:
        raise AppError(429, "response_limit", "This review has reached its response limit.")
    validate_target(body, version)
    status = _DECISION_STATUS[body.decision] if body.decision else _STATUS[body.kind]
    response = ClientResponse(
        id=secrets.token_hex(16),
        workspace_id=ws.id,
        invitation_id=inv.id,
        version_number=version.number,
        kind=body.kind,
        target_id=body.target_id,
        decision=body.decision,
        body=body.body.strip(),
        status=status,
        created_at=utcnow(),
    )
    db.add(response)
    repo.audit(
        db,
        ws.id,
        f"client:{inv.id[:8]}",
        "response_submitted",
        response_id=response.id,
        kind=body.kind,
        target=body.target_id,
    )
    return response


def audit_detail(detail_json: str) -> dict[str, str | int | None]:
    data = json.loads(detail_json)
    return {str(k): v for k, v in data.items() if isinstance(v, str | int) or v is None}
