"""Client invitations and their responses. Every query is scoped by workspace id."""

import uuid
from datetime import datetime

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.db.models import ClientResponse, Invitation
from app.db.session import utcnow
from app.repositories.collab.workspaces import count_rows


def add_invitation(
    db: Session,
    workspace_id: str,
    token_hash: str,
    label: str,
    expires_at: datetime,
    passcode_hash: str | None = None,
) -> Invitation:
    inv = Invitation(
        id=uuid.uuid4().hex,
        workspace_id=workspace_id,
        token_hash=token_hash,
        label=label,
        created_at=utcnow(),
        expires_at=expires_at,
        passcode_hash=passcode_hash,
        passcode_failures=0,
    )
    db.add(inv)
    db.flush()
    return inv


def list_invitations(db: Session, workspace_id: str) -> list[Invitation]:
    return list(
        db.scalars(
            select(Invitation)
            .where(Invitation.workspace_id == workspace_id)
            .order_by(Invitation.created_at.desc())
        )
    )


def get_invitation(db: Session, workspace_id: str, invitation_id: str) -> Invitation | None:
    return db.scalar(
        select(Invitation).where(
            Invitation.id == invitation_id, Invitation.workspace_id == workspace_id
        )
    )


def get_invitation_by_hash(db: Session, token_hash: str) -> Invitation | None:
    return db.scalar(select(Invitation).where(Invitation.token_hash == token_hash))


def list_responses(
    db: Session, workspace_id: str, invitation_id: str | None = None
) -> list[ClientResponse]:
    query = select(ClientResponse).where(ClientResponse.workspace_id == workspace_id)
    if invitation_id is not None:
        query = query.where(ClientResponse.invitation_id == invitation_id)
    return list(db.scalars(query.order_by(ClientResponse.created_at.desc())))


def get_response(db: Session, workspace_id: str, response_id: str) -> ClientResponse | None:
    return db.scalar(
        select(ClientResponse).where(
            ClientResponse.id == response_id, ClientResponse.workspace_id == workspace_id
        )
    )


def count_invitations(db: Session, workspace_id: str) -> int:
    return count_rows(db, Invitation, workspace_id)


def count_responses(db: Session, workspace_id: str) -> int:
    return count_rows(db, ClientResponse, workspace_id)


def reserve_passcode_attempt(db: Session, invitation_id: str, limit: int) -> bool:
    """Count one passcode attempt in a single UPDATE; False once `limit` attempts are counted.

    A read-then-write counter lets parallel guesses read the same value and slip past the
    lockout; the database applies this increment and its limit check atomically.
    """
    counted = db.scalar(
        update(Invitation)
        .where(Invitation.id == invitation_id, Invitation.passcode_failures < limit)
        .values(passcode_failures=Invitation.passcode_failures + 1)
        .returning(Invitation.id)
    )
    return counted is not None


def refund_passcode_attempt(db: Session, invitation_id: str) -> None:
    """A correct passcode does not use up an attempt."""
    db.execute(
        update(Invitation)
        .where(Invitation.id == invitation_id)
        .values(passcode_failures=Invitation.passcode_failures - 1)
    )
