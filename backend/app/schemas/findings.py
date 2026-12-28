"""Evidence Ledger records and the client-held workspace state."""

import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.core.config import MAX_FINDINGS, MAX_REPLIES, MAX_REQUEST_CHARS
from app.domain.checklist import FieldId, ItemId
from app.domain.profiles import DEFAULT_PROFILE, ProfileId
from app.schemas.candidates import Modality, Polarity

Status = Literal["confirmed", "unclear", "missing", "exclusion", "needs_review"]
SourceType = Literal["client", "user"]
ReviewState = Literal["unreviewed", "accepted", "edited", "rejected"]

ORIGINAL_DOC = "original"
REPLY_ID = re.compile(r"reply-[1-9][0-9]{0,2}")


class Finding(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=1, max_length=64)
    field_id: FieldId
    item_id: ItemId
    text: str = Field(max_length=500)
    status: Status
    source_type: SourceType = "client"
    document_id: str = Field(default=ORIGINAL_DOC, max_length=32)
    source_quote: str | None = Field(default=None, max_length=1000)
    start_offset: int | None = Field(default=None, ge=0)
    end_offset: int | None = Field(default=None, ge=0)
    evidence_verified: bool = False
    review_state: ReviewState = "unreviewed"
    reason: str = Field(default="", max_length=500)
    vague_terms: list[str] = Field(default_factory=list, max_length=20)
    polarity: Polarity = "unknown"
    modality: Modality = "asserted"
    conflict_group: str | None = Field(default=None, max_length=64)
    pre_conflict_status: Status | None = None
    note: str | None = Field(default=None, max_length=300)
    # Opaque server signature over immutable evidence provenance (see services/provenance.py).
    provenance: str | None = Field(default=None, max_length=128)

    @property
    def active(self) -> bool:
        return self.review_state != "rejected"


class Document(BaseModel):
    """A client-authored text. The original request has id "original"; replies "reply-N"."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=1, max_length=32)
    label: str = Field(max_length=80)
    text: str = Field(max_length=MAX_REQUEST_CHARS)


class WorkspaceState(BaseModel):
    """Everything needed to rebuild derived outputs deterministically, without an AI call."""

    model_config = ConfigDict(extra="forbid")

    original_text: str = Field(min_length=1, max_length=MAX_REQUEST_CHARS)
    replies: list[Document] = Field(default_factory=list, max_length=MAX_REPLIES)
    findings: list[Finding] = Field(default_factory=list, max_length=MAX_FINDINGS)
    dismissed_span_ids: list[str] = Field(default_factory=list, max_length=200)
    na_fields: dict[FieldId, str] = Field(default_factory=dict)
    answered_question_ids: list[str] = Field(default_factory=list, max_length=50)
    provider: str | None = Field(default=None, max_length=16)
    mode: Literal["live", "sample"] = "live"
    profile_id: ProfileId = DEFAULT_PROFILE

    @field_validator("replies")
    @classmethod
    def _reply_ids(cls, replies: list[Document]) -> list[Document]:
        ids = [d.id for d in replies]
        if len(set(ids)) != len(ids) or not all(REPLY_ID.fullmatch(i) for i in ids):
            raise ValueError("Reply ids must be unique and look like reply-N.")
        return replies

    def document_text(self, document_id: str) -> str | None:
        if document_id == ORIGINAL_DOC:
            return self.original_text
        return next((d.text for d in self.replies if d.id == document_id), None)
