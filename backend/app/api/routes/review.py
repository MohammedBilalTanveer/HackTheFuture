"""Invited-client endpoints. Read the latest brief and reply; never edit findings or scope."""

from datetime import timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, Header

from app.api.deps import bearer_token, enforce_collab_limit, get_db
from app.core.errors import AppError
from app.db.session import Database, utcnow
from app.repositories import collab as repo
from app.schemas.collab import ClientView, ResponseInfo, SubmitResponseRequest
from app.services import client_review
from app.services import collaboration as svc

router = APIRouter(
    prefix="/api/v1/review",
    tags=["collaboration-client"],
    dependencies=[Depends(enforce_collab_limit)],
)
Token = Annotated[str | None, Depends(bearer_token)]
Db = Annotated[Database, Depends(get_db)]
Passcode = Annotated[str | None, Header(alias="X-Review-Passcode", max_length=64)]


@router.get("", response_model=ClientView)
def view(token: Token, db: Db, passcode: Passcode = None) -> ClientView:
    with db.session() as s:
        inv, ws = svc.client_invitation(s, token, passcode)
        version = repo.latest_version(s, ws.id)
        if version is None:
            raise AppError(404, "not_found", "Nothing to review yet.")
        now = utcnow()
        if inv.last_used_at is None:
            repo.audit(s, ws.id, f"client:{inv.id[:8]}", "review_opened", version=version.number)
        # "Last used" is shown to the owner at minute precision; skip a write on every refresh.
        if inv.last_used_at is None or now - inv.last_used_at > timedelta(minutes=5):
            inv.last_used_at = now
        own = repo.list_responses(s, ws.id, inv.id)
        return client_review.client_view(ws, version, inv, own)


@router.post("/responses", response_model=ResponseInfo, status_code=201)
def respond(
    body: SubmitResponseRequest, token: Token, db: Db, passcode: Passcode = None
) -> ResponseInfo:
    with db.session() as s:
        inv, ws = svc.client_invitation(s, token, passcode)
        version = repo.latest_version(s, ws.id)
        if version is None:
            raise AppError(404, "not_found", "Nothing to review yet.")
        if body.version_number is not None and body.version_number != version.number:
            raise AppError(
                409,
                "stale_version",
                "The brief was updated after you opened it. Reload to see the latest version.",
            )
        response = client_review.record_response(s, ws, inv, version, body)
        s.flush()
        return svc.response_info(response)
