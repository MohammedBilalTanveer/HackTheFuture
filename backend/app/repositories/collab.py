"""Collaboration data access. Every query is scoped by workspace id; no domain rules here."""

import json
import uuid
from datetime import datetime

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.db.models import AuditEvent, ClientResponse, Invitation, Workspace, WorkspaceVersion
from app.db.session import utcnow


def get_workspace_by_owner_hash(
    db: Session, workspace_id: str, token_hash: str
) -> Workspace | None:
    return db.scalar(
        select(Workspace).where(
            Workspace.id == workspace_id,
            Workspace.owner_token_hash == token_hash,
            Workspace.expires_at > utcnow(),
        )
    )


def lock_workspace(db: Session, workspace_id: str) -> None:
    """A no-op UPDATE: a row lock on PostgreSQL and the database write lock on SQLite, held
    until commit, so a following count-then-insert cannot interleave with another writer."""
    db.execute(
        update(Workspace)
        .where(Workspace.id == workspace_id)
        .values(updated_at=Workspace.updated_at)
    )


def count_invitations(db: Session, workspace_id: str) -> int:
    return (
        db.scalar(
            select(func.count())
            .select_from(Invitation)
            .where(Invitation.workspace_id == workspace_id)
        )
        or 0
    )


def get_invitation_by_hash(db: Session, token_hash: str) -> Invitation | None:
    return db.scalar(select(Invitation).where(Invitation.token_hash == token_hash))


def get_workspace(db: Session, workspace_id: str) -> Workspace | None:
    return db.scalar(
        select(Workspace).where(Workspace.id == workspace_id, Workspace.expires_at > utcnow())
    )


def add_workspace(db: Session, title: str, owner_hash: str, expires_at: datetime) -> Workspace:
    now = utcnow()
    ws = Workspace(
        id=str(uuid.uuid4()),
        owner_token_hash=owner_hash,
        title=title,
        created_at=now,
        updated_at=now,
        expires_at=expires_at,
    )
    db.add(ws)
    db.flush()
    return ws


def latest_version(db: Session, workspace_id: str) -> WorkspaceVersion | None:
    return db.scalar(
        select(WorkspaceVersion)
        .where(WorkspaceVersion.workspace_id == workspace_id)
        .order_by(WorkspaceVersion.number.desc())
        .limit(1)
    )


def get_version(db: Session, workspace_id: str, number: int) -> WorkspaceVersion | None:
    return db.scalar(
        select(WorkspaceVersion).where(
            WorkspaceVersion.workspace_id == workspace_id, WorkspaceVersion.number == number
        )
    )


def list_versions(db: Session, workspace_id: str) -> list[WorkspaceVersion]:
    return list(
        db.scalars(
            select(WorkspaceVersion)
            .where(WorkspaceVersion.workspace_id == workspace_id)
            .order_by(WorkspaceVersion.number.desc())
        )
    )


def add_version(
    db: Session, ws: Workspace, author: str, label: str, state_json: str, summary_json: str
) -> WorkspaceVersion:
    current = db.scalar(
        select(func.max(WorkspaceVersion.number)).where(WorkspaceVersion.workspace_id == ws.id)
    )
    version = WorkspaceVersion(
        workspace_id=ws.id,
        number=(current or 0) + 1,
        author=author,
        label=label,
        state_json=state_json,
        summary_json=summary_json,
        created_at=utcnow(),
    )
    db.add(version)
    ws.updated_at = version.created_at
    db.flush()  # the (workspace_id, number) unique constraint rejects a concurrent duplicate
    return version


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


def list_responses(
    db: Session, workspace_id: str, invitation_id: str | None = None
) -> list[ClientResponse]:
    query = select(ClientResponse).where(ClientResponse.workspace_id == workspace_id)
    if invitation_id is not None:
        query = query.where(ClientResponse.invitation_id == invitation_id)
    return list(db.scalars(query.order_by(ClientResponse.created_at.desc())))


def count_versions(db: Session, workspace_id: str) -> int:
    return (
        db.scalar(
            select(func.count())
            .select_from(WorkspaceVersion)
            .where(WorkspaceVersion.workspace_id == workspace_id)
        )
        or 0
    )


def count_responses(db: Session, workspace_id: str) -> int:
    return (
        db.scalar(
            select(func.count())
            .select_from(ClientResponse)
            .where(ClientResponse.workspace_id == workspace_id)
        )
        or 0
    )


def get_response(db: Session, workspace_id: str, response_id: str) -> ClientResponse | None:
    return db.scalar(
        select(ClientResponse).where(
            ClientResponse.id == response_id, ClientResponse.workspace_id == workspace_id
        )
    )


def audit(
    db: Session, workspace_id: str, actor: str, action: str, **detail: str | int | None
) -> None:
    db.add(
        AuditEvent(
            workspace_id=workspace_id,
            at=utcnow(),
            actor=actor,
            action=action,
            detail_json=json.dumps(detail, sort_keys=True),
        )
    )


def list_audit(db: Session, workspace_id: str, limit: int = 50) -> list[AuditEvent]:
    return list(
        db.scalars(
            select(AuditEvent)
            .where(AuditEvent.workspace_id == workspace_id)
            .order_by(AuditEvent.id.desc())
            .limit(limit)
        )
    )
