"""Invited-client endpoints. Read the latest brief and reply; never edit findings or scope."""

from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.deps import bearer_token, enforce_collab_limit, get_db
from app.core.errors import AppError
from app.db.session import Database, utcnow
from app.repositories import collab as repo
from app.schemas.collab import ClientView, ResponseInfo, SubmitResponseRequest
from app.services import collaboration as svc

router = APIRouter(
    prefix="/api/v1/review",
    tags=["collaboration-client"],
    dependencies=[Depends(enforce_collab_limit)],
)
Token = Annotated[str | None, Depends(bearer_token)]
Db = Annotated[Database, Depends(get_db)]


@router.get("", response_model=ClientView)
def view(token: Token, db: Db) -> ClientView:
    with db.session() as s:
        inv, ws = svc.client_invitation(s, token)
        version = repo.latest_version(s, ws.id)
        if version is None:
            raise AppError(404, "not_found", "Nothing to review yet.")
        if inv.last_used_at is None:
            repo.audit(s, ws.id, f"client:{inv.id[:8]}", "review_opened", version=version.number)
        inv.last_used_at = utcnow()
        own = repo.list_responses(s, ws.id, inv.id)
        return svc.client_view(ws, version, inv, own)


@router.post("/responses", response_model=ResponseInfo, status_code=201)
def respond(body: SubmitResponseRequest, token: Token, db: Db) -> ResponseInfo:
    with db.session() as s:
        inv, ws = svc.client_invitation(s, token)
        version = repo.latest_version(s, ws.id)
        if version is None:
            raise AppError(404, "not_found", "Nothing to review yet.")
        response = svc.record_response(s, ws, inv, version, body)
        s.flush()
        return svc.response_info(response)
