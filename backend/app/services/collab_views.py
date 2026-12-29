"""Read models for the collaboration API: database rows -> response schemas. No rules here."""

import json
from datetime import datetime

from sqlalchemy.orm import Session

from app.db.models import ClientResponse, Invitation, Workspace, WorkspaceVersion
from app.db.session import utcnow
from app.repositories import collab as repo
from app.schemas.collab import AuditInfo, InvitationInfo, OwnerWorkspace, ResponseInfo, VersionInfo
from app.schemas.versions import VersionSummary
from app.services.collaboration import MAX_PASSCODE_FAILURES, result_of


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


def version_info(v: WorkspaceVersion) -> VersionInfo:
    return VersionInfo(
        number=v.number,
        label=v.label,
        author=v.author,
        created_at=v.created_at,
        summary=VersionSummary.model_validate_json(v.summary_json),
    )


def audit_detail(detail_json: str) -> dict[str, str | int | None]:
    data = json.loads(detail_json)
    return {str(k): v for k, v in data.items() if isinstance(v, str | int) or v is None}


def owner_workspace_view(db: Session, ws: Workspace) -> OwnerWorkspace:
    """Everything the owner page shows, newest first; the current version is re-verified."""
    versions = repo.list_versions(db, ws.id)
    current = repo.latest_version(db, ws.id)  # the only version whose full state is needed
    if current is None:  # every workspace is created with version 1
        raise RuntimeError("workspace has no versions")
    now = utcnow()
    return OwnerWorkspace(
        workspace_id=ws.id,
        title=ws.title,
        created_at=ws.created_at,
        expires_at=ws.expires_at,
        current_version=versions[0].number,
        result=result_of(current),
        versions=[version_info(v) for v in versions],
        invitations=[invitation_info(i, now) for i in repo.list_invitations(db, ws.id)],
        responses=[response_info(r) for r in repo.list_responses(db, ws.id)],
        audit=[
            AuditInfo(at=e.at, actor=e.actor, action=e.action, detail=audit_detail(e.detail_json))
            for e in repo.list_audit(db, ws.id)
        ],
    )
