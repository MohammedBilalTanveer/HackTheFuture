"""Deterministic status rules. Python, not the model, decides every final status."""

from dataclasses import dataclass

from app.domain.checklist import is_known_item
from app.domain.lexicon import (
    CONDITIONAL_CUES,
    INSTRUCTION_CUES,
    NEGATION_CUES,
    NEGATION_IDIOMS,
    REMOVAL_CUES,
    TIME_CUES,
)
from app.schemas.findings import Status
from app.services.request_check import non_english
from app.services.text import Clause, clause_containing, is_question
from app.services.vague import relevant_terms


@dataclass(frozen=True)
class Verdict:
    status: Status
    reason: str


def has_negation(document: str, clause: Clause, quote_end: int) -> bool:
    """Negation cue between the clause start and the end of the quote.

    Deadline/limit idioms ("no later than Friday") are removed first, so they never count.
    Coordinated lists inherit the negation: "No gateway, login or blog".
    """
    window = document[clause.start : quote_end]
    window = NEGATION_IDIOMS.sub(" ", window)
    return bool(NEGATION_CUES.search(window))


def is_conditional(clause_text: str) -> bool:
    return bool(CONDITIONAL_CUES.search(clause_text))


def classify(
    *,
    document: str,
    field_id: str,
    item_id: str,
    start: int,
    end: int,
    polarity: str,
    modality: str,
    vague_terms: list[str],
    supported: bool,
) -> Verdict:
    """Status for a candidate whose quote was verified at [start, end)."""
    if not is_known_item(field_id, item_id):
        return Verdict("needs_review", "Checklist item does not belong to the stated field.")
    if not supported:
        return Verdict("needs_review", "The quote does not clearly support this statement.")
    clause = clause_containing(document, start, end)
    if INSTRUCTION_CUES.search(clause.text):
        return Verdict(
            "needs_review",
            "This sentence reads like an instruction to the AI, not a project requirement.",
        )
    if non_english(clause.text):
        return Verdict(
            "needs_review",
            "This wording is not in English; BriefReady's rules check English only.",
        )
    if item_id == "timeline.deadline" and not TIME_CUES.search(document[start:end]):
        return Verdict("needs_review", "The quote does not mention a date or time frame.")
    negated = has_negation(document, clause, end)
    if polarity == "excluded":
        # Explicit removal wording ("remove the payment") also counts as a client boundary.
        if negated or REMOVAL_CUES.search(document[clause.start : end]):
            return Verdict("exclusion", "The client explicitly says this is not wanted.")
        return Verdict("needs_review", "Marked as excluded, but no negative wording was found.")
    if negated:
        return Verdict(
            "needs_review",
            "Negative wording appears near this quote; check whether it is an exclusion.",
        )
    if is_question(document, clause):
        return Verdict("unclear", "Phrased as a question, not a clear commitment.")
    if modality == "conditional" or is_conditional(clause.text):
        return Verdict("unclear", "Conditional or tentative wording (e.g. maybe, if, ideally).")
    vague = relevant_terms(field_id, vague_terms)
    if vague:
        return Verdict("unclear", "Vague wording: " + ", ".join(f'"{t}"' for t in vague) + ".")
    if modality == "vague":
        return Verdict("unclear", "The statement is incomplete or ambiguous.")
    if polarity == "unknown":
        return Verdict("unclear", "It is not clear whether this is required.")
    return Verdict("confirmed", "Explicitly stated by the client.")
