"""Derived outputs: readiness, questions, checklist, brief and coverage."""

from typing import Literal

from pydantic import BaseModel

from app.domain.checklist import FieldId

ItemState = Literal["settled", "open", "missing", "not_applicable"]
FieldState = Literal["explicit", "partial", "not_stated", "not_applicable"]
QuestionKind = Literal["missing", "unclear", "conflict"]


class ItemReadiness(BaseModel):
    item_id: str
    label: str
    required: bool
    state: ItemState
    reason: str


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
