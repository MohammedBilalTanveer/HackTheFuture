"""What an invited client sees and how their replies are recorded.

The client projection is least-privilege: no owner notes, provenance, provider output or
controls. Clients reply; they never change findings, statuses or the accepted brief.
"""

import secrets

from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.db.models import ClientResponse, Invitation, Workspace, WorkspaceVersion
from app.db.session import utcnow
from app.domain.checklist import FIELD_BY_ID, ITEM_BY_ID
from app.repositories import collab as repo
from app.schemas.client_view import ClientQuestion, ClientRequirement, ClientView
from app.schemas.collab import SubmitResponseRequest
from app.services.brief import render
from app.services.collab_views import response_info
from app.services.collaboration import lock_workspace, result_of

MAX_RESPONSES = 200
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
