"""Owner endpoints for a shared workspace's immutable version history."""

from fastapi import APIRouter, Depends
from sqlalchemy.exc import IntegrityError

from app.api.deps import Db, Token, enforce_collab_limit
from app.core.errors import AppError
from app.repositories import collab as repo
from app.schemas.api import AnalysisResponse
from app.schemas.collab import SaveVersionRequest, VersionInfo
from app.schemas.versions import VersionDiff
from app.services import collaboration as svc
from app.services.collab_views import version_info
from app.services.versions import diff

router = APIRouter(
    prefix="/api/v1/workspaces",
    tags=["collaboration-owner"],
    dependencies=[Depends(enforce_collab_limit)],
)


@router.post("/{workspace_id}/versions", response_model=VersionInfo, status_code=201)
def save(workspace_id: str, body: SaveVersionRequest, token: Token, db: Db) -> VersionInfo:
    try:
        with db.session() as s:
            ws = svc.owner_workspace(s, workspace_id, token)
            version, _ = svc.save_version(s, ws, body.state, "owner", body.label)
            repo.audit(s, ws.id, "owner", "version_saved", version=version.number)
            return version_info(version)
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
        return version_info(new)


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
