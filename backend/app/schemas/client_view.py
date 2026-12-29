"""What an invited client may see: a least-privilege projection of the shared workspace."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel

from app.schemas.collab import ResponseInfo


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
