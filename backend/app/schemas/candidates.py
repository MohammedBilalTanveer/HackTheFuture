"""Schema the AI provider must return: candidate statements and exact quotes only.

The model never decides final status, Missing items, readiness or questions.
"""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.domain.checklist import FieldId, ItemId

Polarity = Literal["included", "excluded", "unknown"]
Modality = Literal["asserted", "conditional", "vague"]

MAX_CANDIDATES = 40


class Candidate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    field_id: FieldId = Field(description="Checklist field the statement belongs to.")
    item_id: ItemId = Field(description="Checklist item within that field.")
    text: str = Field(description="Concise restatement of the requirement, no inference.")
    source_quote: str = Field(description="Exact substring copied from the request.")
    reason: str = Field(description="Short reason tied to the words in the quote.")
    vague_terms: list[str] = Field(description="Vague words that appear in the quote.")
    polarity: Polarity = Field(description="excluded when the client says it is not wanted.")
    modality: Modality = Field(description="conditional for maybe/if; vague for unclear wording.")


class CandidateExtraction(BaseModel):
    model_config = ConfigDict(extra="forbid")

    candidates: list[Candidate]
