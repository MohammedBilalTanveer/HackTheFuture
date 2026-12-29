"""Owner endpoints for shared workspaces and their client links. Every call needs the owner
bearer token. Version endpoints live in `workspace_versions.py`."""

from fastapi import APIRouter, Depends

from app.api.deps import Db, Token, enforce_collab_limit
from app.core.config import Settings, get_settings
from app.core.errors import AppError
from app.db.session import utcnow
from app.repositories import collab as repo
from app.schemas.collab import (
    CreateInvitationRequest,
    CreateWorkspaceRequest,
    InvitationCreated,
    OwnerWorkspace,
    ResolveResponseRequest,
    ResponseInfo,
    WorkspaceCreated,
)
from app.services import collaboration as svc
from app.services.collab_views import invitation_info, owner_workspace_view, response_info
from app.services.passcode import hash_passcode

router = APIRouter(
    prefix="/api/v1/workspaces",
    tags=["collaboration-owner"],
    dependencies=[Depends(enforce_collab_limit)],
)


@router.post("", response_model=WorkspaceCreated, status_code=201)
def create(
    body: CreateWorkspaceRequest, db: Db, settings: Settings = Depends(get_settings)
) -> WorkspaceCreated:
    token = svc.new_token(svc.OWNER_PREFIX)
    with db.session() as s:
        ws = repo.add_workspace(
            s, body.title, svc.token_hash(token), svc.expiry(settings.workspace_retention_days)
        )
        version, _ = svc.save_version(s, ws, body.state, "owner", "Shared from workspace")
        repo.audit(s, ws.id, "owner", "workspace_created", version=version.number)
        return WorkspaceCreated(
            workspace_id=ws.id, owner_token=token, version=version.number, expires_at=ws.expires_at
        )


@router.get("/{workspace_id}", response_model=OwnerWorkspace)
def get(workspace_id: str, token: Token, db: Db) -> OwnerWorkspace:
    with db.session() as s:
        return owner_workspace_view(s, svc.owner_workspace(s, workspace_id, token))


@router.post("/{workspace_id}/invitations", response_model=InvitationCreated, status_code=201)
def invite(
    workspace_id: str,
    body: CreateInvitationRequest,
    token: Token,
    db: Db,
    settings: Settings = Depends(get_settings),
) -> InvitationCreated:
    days = min(body.expires_in_days, settings.invite_max_days)
    secret = svc.new_token(svc.INVITE_PREFIX)
    with db.session() as s:
        ws = svc.owner_workspace(s, workspace_id, token)
        svc.lock_workspace(s, ws)
        if repo.count_invitations(s, ws.id) >= svc.MAX_INVITATIONS:
            raise AppError(429, "invitation_limit", "This workspace has reached its link limit.")
        expires = min(svc.expiry(days), ws.expires_at)  # never outlives the workspace
        code_hash = hash_passcode(body.passcode) if body.passcode else None
        inv = repo.add_invitation(s, ws.id, svc.token_hash(secret), body.label, expires, code_hash)
        repo.audit(
            s,
            ws.id,
            "owner",
            "invitation_created",
            invitation=inv.id[:8],
            days=days,
            passcode=int(code_hash is not None),
        )
        return InvitationCreated(invitation=invitation_info(inv), token=secret)


@router.post("/{workspace_id}/invitations/{invitation_id}/revoke", response_model=dict[str, str])
def revoke(workspace_id: str, invitation_id: str, token: Token, db: Db) -> dict[str, str]:
    with db.session() as s:
        ws = svc.owner_workspace(s, workspace_id, token)
        inv = repo.get_invitation(s, ws.id, invitation_id)
        if inv is None:
            raise AppError(404, "not_found", "Invitation not found.")
        if inv.revoked_at is None:
            inv.revoked_at = utcnow()
            repo.audit(s, ws.id, "owner", "invitation_revoked", invitation=inv.id[:8])
        return {"status": "revoked"}


@router.post("/{workspace_id}/responses/{response_id}/resolve", response_model=ResponseInfo)
def resolve(
    workspace_id: str, response_id: str, body: ResolveResponseRequest, token: Token, db: Db
) -> ResponseInfo:
    """Records the owner's decision. The brief itself only changes through Scope Delta."""
    with db.session() as s:
        ws = svc.owner_workspace(s, workspace_id, token)
        r = repo.get_response(s, ws.id, response_id)
        if r is None:
            raise AppError(404, "not_found", "Response not found.")
        r.owner_status, r.resolved_at = body.status, utcnow()
        repo.audit(s, ws.id, "owner", "response_resolved", response_id=r.id, status=body.status)
        return response_info(r)


@router.post("/{workspace_id}/delete", response_model=dict[str, str])
def delete(workspace_id: str, token: Token, db: Db) -> dict[str, str]:
    with db.session() as s:
        ws = svc.owner_workspace(s, workspace_id, token)
        s.delete(ws)
        return {"status": "deleted"}
