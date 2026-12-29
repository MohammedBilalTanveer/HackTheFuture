"""Derived outputs: readiness, questions, checklist, brief and coverage."""

from typing import Literal

from pydantic import BaseModel

from app.domain.checklist import FieldId

ItemState = Literal["settled", "open", "missing", "not_applicable"]
# Why an item is open: owner review is enough for needs_review/unreviewed; the rest need the client.
OpenKind = Literal["conflict", "needs_review", "unclear", "user_added", "unreviewed"]
FieldState = Literal["explicit", "partial", "not_stated", "not_applicable"]
QuestionKind = Literal["missing", "unclear", "conflict"]


class ItemReadiness(BaseModel):
    item_id: str
    label: str
    required: bool
    state: ItemState
    reason: str
    open_kind: OpenKind | None = None


class FieldReadiness(BaseModel):
    field_id: FieldId
    label: str
    state: FieldState
    points: float | None
    reason: str
    items: list[ItemReadiness]
    na_allowed: bool
    na_reason: str | None = None


class Readiness(BaseModel):
    score: float | None
    scoreable: bool
    explicit: int
    partial: int
    not_stated: int
    applicable: int
    fields: list[FieldReadiness]
    note: str = (
        "Brief completeness only — not AI confidence, quality, client approval or an estimate."
    )


class EstimateBlocker(BaseModel):
    item_id: str
    field_id: FieldId
    label: str
    reason: str


class Question(BaseModel):
    id: str
    text: str
    field_id: FieldId
    item_ids: list[str]
    kind: QuestionKind
    priority: int
    # Deterministic impact (Decision Ripple factors) and the reasons it ranks where it does.
    impact_score: int = 0
    reasons: list[str] = []


class ChecklistEntry(BaseModel):
    id: str
    kind: Literal["task", "constraint", "pending"]
    text: str
    item_id: str
    source_type: Literal["client", "user"] | None = None


class BriefSection(BaseModel):
    id: str
    title: str
    lines: list[str]


class Brief(BaseModel):
    sections: list[BriefSection]
    text: str


class Span(BaseModel):
    id: str
    start_offset: int
    end_offset: int
    text: str


class VagueFlag(BaseModel):
    term: str
    category: str
    start_offset: int
    end_offset: int


class Notice(BaseModel):
    """A plain warning about what the rules could not check (heuristic; never a finding)."""

    code: Literal["profile_mobile", "profile_shop", "language"]
    title: str
    message: str
