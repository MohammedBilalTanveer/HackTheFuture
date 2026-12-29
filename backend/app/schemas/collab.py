"""Collaboration contracts: owner workspace, invitations, client review and responses."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.schemas.api import AnalysisResponse
from app.schemas.findings import WorkspaceState
from app.schemas.versions import VersionSummary

ResponseKind = Literal["answer", "comment", "scope_decision", "additional"]
ScopeDecision = Literal["accept", "request_change", "needs_discussion"]
ResponseStatus = Literal[
    "clarification_provided", "change_proposed", "accepted", "needs_discussion"
]
OwnerStatus = Literal["accepted", "rejected", "needs_discussion"]
MAX_BODY = 1000


class CreateWorkspaceRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    state: WorkspaceState
    title: str = Field(default="Untitled brief", min_length=1, max_length=120)


class SaveVersionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    state: WorkspaceState
    label: str = Field(default="Saved by owner", min_length=1, max_length=120)


class CreateInvitationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    label: str = Field(default="Client", min_length=1, max_length=80)
    expires_in_days: int = Field(default=7, ge=1, le=90)
    # Optional second factor, shared by the owner outside the link. Never stored in clear.
    passcode: str | None = Field(default=None, min_length=6, max_length=64)


class ResolveResponseRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: OwnerStatus


class SubmitResponseRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    kind: ResponseKind
    target_id: str | None = Field(default=None, max_length=80)
    decision: ScopeDecision | None = None
    body: str = Field(default="", max_length=MAX_BODY)
    # The version the client was looking at. A reply to an older brief is refused (409).
    version_number: int | None = Field(default=None, ge=1)

    @model_validator(mode="after")
    def _shape(self) -> "SubmitResponseRequest":
        text = self.body.strip()
        if self.kind == "scope_decision":
            if self.decision is None or self.target_id is None:
                raise ValueError("A scope decision needs a target and a decision.")
            if self.decision != "accept" and not text:
                raise ValueError("Please explain the change or what needs discussing.")
        elif self.decision is not None:
            raise ValueError("Only scope decisions carry a decision.")
        if self.kind in ("answer", "comment") and (self.target_id is None or not text):
            raise ValueError("Answers and comments need a target and some text.")
        if self.kind == "additional" and (self.target_id is not None or not text):
            raise ValueError("Additional details need text and no target.")
        return self


class VersionInfo(BaseModel):
    number: int
    label: str
    author: str
    created_at: datetime
    summary: VersionSummary


class InvitationInfo(BaseModel):
    id: str
    label: str
    created_at: datetime
    expires_at: datetime
    revoked_at: datetime | None
    last_used_at: datetime | None
    status: Literal["active", "expired", "revoked", "locked"]
    has_passcode: bool = False


class ResponseInfo(BaseModel):
    id: str
    invitation_id: str
    version_number: int
    kind: ResponseKind
    target_id: str | None
    decision: ScopeDecision | None
    body: str
    status: ResponseStatus
    owner_status: OwnerStatus | None
    created_at: datetime
    resolved_at: datetime | None


class AuditInfo(BaseModel):
    at: datetime
    actor: str
    action: str
    detail: dict[str, str | int | None]


class WorkspaceCreated(BaseModel):
    workspace_id: str
    owner_token: str  # shown once; only its hash is stored
    version: int
    expires_at: datetime


class InvitationCreated(BaseModel):
    invitation: InvitationInfo
    token: str  # shown once; only its hash is stored


class OwnerWorkspace(BaseModel):
    workspace_id: str
    title: str
    created_at: datetime
    expires_at: datetime
    current_version: int
    result: AnalysisResponse
    versions: list[VersionInfo]
    invitations: list[InvitationInfo]
    responses: list[ResponseInfo]
    audit: list[AuditInfo]


class ClientRequirement(BaseModel):
    id: str
    item_label: str
    field_label: str
    text: str
    status: Literal["confirmed", "unclear", "exclusion"]
    quote: str | None


class ClientQuestion(BaseModel):
    id: str
    text: str


class ClientView(BaseModel):
    """Least-privilege projection: no owner notes, provenance, provider output or controls."""

    title: str
    version: int
    updated_at: datetime
    invitation_expires_at: datetime
    brief_text: str
    questions: list[ClientQuestion]
    requirements: list[ClientRequirement]
    still_to_decide: list[str]
    deliverables: list[str]
    constraints: list[str]
    responses: list[ResponseInfo]
