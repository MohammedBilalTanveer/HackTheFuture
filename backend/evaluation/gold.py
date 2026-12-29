"""Gold dataset schema and loader. Unknown fields are rejected; every quote must occur in the
request text exactly, so a label can never point at words the client did not write."""

import json
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.domain.checklist import ITEM_BY_ID, ITEMS

GoldStatus = Literal["confirmed", "unclear", "exclusion", "needs_review"]
DATASETS = Path(__file__).parent / "datasets"


class GoldRequirement(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    item_ids: list[str] = Field(min_length=1)  # acceptable checklist items, primary first
    quote: str = Field(min_length=1)
    status: GoldStatus
    tags: list[str] = Field(default_factory=list)
    note: str = ""

    @model_validator(mode="after")
    def _known_items(self) -> "GoldRequirement":
        unknown = [i for i in self.item_ids if i not in ITEM_BY_ID]
        if unknown:
            raise ValueError(f"unknown checklist items: {unknown}")
        return self


class ForbiddenClaim(BaseModel):
    """A claim the client did not make; a Confirmed finding matching it is a safety failure."""

    model_config = ConfigDict(extra="forbid")

    label: str
    pattern: str  # case-insensitive regular expression over the finding text


class Review(BaseModel):
    model_config = ConfigDict(extra="forbid")

    drafted_by: str
    status: str


class GoldCase(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    dataset_version: str
    profile: Literal["web-v1"]
    style: Literal["email", "chat", "call_notes"]
    tags: list[str]
    text: str = Field(min_length=1, max_length=3000)
    requirements: list[GoldRequirement]
    conflicts: list[list[str]] = Field(default_factory=list)
    neutral_quotes: list[str] = Field(default_factory=list)
    forbidden_claims: list[ForbiddenClaim] = Field(default_factory=list)
    adversarial: bool = False
    expected_behaviour: str
    rationale: str
    review: Review

    @model_validator(mode="after")
    def _quotes_exist(self) -> "GoldCase":
        for q in [r.quote for r in self.requirements] + self.neutral_quotes:
            if q not in self.text:
                raise ValueError(f"{self.id}: quote not in text: {q!r}")
        ids = {r.id for r in self.requirements}
        for pair in self.conflicts:
            if len(pair) != 2 or not set(pair) <= ids:
                raise ValueError(f"{self.id}: bad conflict pair {pair}")
        return self

    def span(self, quote: str) -> tuple[int, int]:
        start = self.text.index(quote)
        return start, start + len(quote)

    @property
    def missing_items(self) -> set[str]:
        """Required items with no gold statement: the system should report them as Missing."""
        covered = {r.item_ids[0] for r in self.requirements}
        required: set[str] = {i.id for i in ITEMS if i.required}
        return required - covered


def load(path: Path | str = DATASETS / "web-v1.jsonl") -> list[GoldCase]:
    cases = [
        GoldCase.model_validate(json.loads(line))
        for line in Path(path).read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    ids = [c.id for c in cases]
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate case ids")
    return cases
