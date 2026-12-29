"""Owner endpoints for shared workspaces. Every call needs the owner bearer token."""

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.exc import IntegrityError

from app.api.deps import bearer_token, enforce_collab_limit, get_db
from app.core.config import Settings, get_settings
from app.core.errors import AppError
from app.db.session import Database, utcnow
from app.repositories import collab as repo
from app.schemas.api import AnalysisResponse
from app.schemas.collab import (
    AuditInfo,
    CreateInvitationRequest,
    CreateWorkspaceRequest,
    InvitationCreated,
    OwnerWorkspace,
    ResolveResponseRequest,
    ResponseInfo,
    SaveVersionRequest,
    VersionInfo,
    WorkspaceCreated,
)
from app.schemas.versions import VersionDiff, VersionSummary
from app.services import collaboration as svc
from app.services.passcode import hash_passcode
from app.services.versions import diff

router = APIRouter(
    prefix="/api/v1/workspaces",
    tags=["collaboration-owner"],
    dependencies=[Depends(enforce_collab_limit)],
)
Token = Annotated[str | None, Depends(bearer_token)]
Db = Annotated[Database, Depends(get_db)]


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
        ws = svc.owner_workspace(s, workspace_id, token)
        versions = repo.list_versions(s, ws.id)
        now = utcnow()
        return OwnerWorkspace(
            workspace_id=ws.id,
            title=ws.title,
            created_at=ws.created_at,
            expires_at=ws.expires_at,
            current_version=versions[0].number,
            result=svc.result_of(versions[0]),
            versions=[
                VersionInfo(
                    number=v.number,
                    label=v.label,
                    author=v.author,
                    created_at=v.created_at,
                    summary=VersionSummary.model_validate_json(v.summary_json),
                )
                for v in versions
            ],
            invitations=[svc.invitation_info(i, now) for i in repo.list_invitations(s, ws.id)],
            responses=[svc.response_info(r) for r in repo.list_responses(s, ws.id)],
            audit=[
                AuditInfo(
                    at=e.at, actor=e.actor, action=e.action, detail=svc.audit_detail(e.detail_json)
                )
                for e in repo.list_audit(s, ws.id)
            ],
        )


@router.post("/{workspace_id}/versions", response_model=VersionInfo, status_code=201)
def save(workspace_id: str, body: SaveVersionRequest, token: Token, db: Db) -> VersionInfo:
    try:
        with db.session() as s:
            ws = svc.owner_workspace(s, workspace_id, token)
            version, _ = svc.save_version(s, ws, body.state, "owner", body.label)
            repo.audit(s, ws.id, "owner", "version_saved", version=version.number)
            return VersionInfo(
                number=version.number,
                label=version.label,
                author=version.author,
                created_at=version.created_at,
                summary=VersionSummary.model_validate_json(version.summary_json),
            )
    except IntegrityError:
        raise AppError(409, "version_conflict", "Another save happened at the same time.") from None


@router.get("/{workspace_id}/versions/{number}", response_model=AnalysisResponse)
def version(workspace_id: str, number: int, token: Token, db: Db) -> AnalysisResponse:
    with db.session() as s:
        ws = svc.owner_workspace(s, workspace_id, token)
        v = repo.get_version(s, ws.id, number)
        if v is None:
            raise AppError(404, "not_found", "Version not found.")
        return svc.result_of(v)


@router.post("/{workspace_id}/versions/{number}/restore", response_model=VersionInfo)
def restore(workspace_id: str, number: int, token: Token, db: Db) -> VersionInfo:
    """Restoring never rewrites history: it copies an old version into a new one."""
    with db.session() as s:
        ws = svc.owner_workspace(s, workspace_id, token)
        old = repo.get_version(s, ws.id, number)
        if old is None:
            raise AppError(404, "not_found", "Version not found.")
        state = svc.result_of(old).state
        new, _ = svc.save_version(s, ws, state, "owner", f"Restored from version {number}")
        repo.audit(s, ws.id, "owner", "version_restored", source=number, version=new.number)
        return VersionInfo(
            number=new.number,
            label=new.label,
            author=new.author,
            created_at=new.created_at,
            summary=VersionSummary.model_validate_json(new.summary_json),
        )


@router.get("/{workspace_id}/diff", response_model=VersionDiff)
def compare_versions(
    workspace_id: str, base: int, target: int, token: Token, db: Db
) -> VersionDiff:
    with db.session() as s:
        ws = svc.owner_workspace(s, workspace_id, token)
        a, b = repo.get_version(s, ws.id, base), repo.get_version(s, ws.id, target)
        if a is None or b is None:
            raise AppError(404, "not_found", "Version not found.")
        return diff(svc.result_of(a), svc.result_of(b))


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
        return InvitationCreated(invitation=svc.invitation_info(inv), token=secret)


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
        return svc.response_info(r)


@router.post("/{workspace_id}/delete", response_model=dict[str, str])
def delete(workspace_id: str, token: Token, db: Db) -> dict[str, str]:
    with db.session() as s:
        ws = svc.owner_workspace(s, workspace_id, token)
        s.delete(ws)
        return {"status": "deleted"}
