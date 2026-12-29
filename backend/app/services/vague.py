"""Vague-wording detection and field relevance."""

import re

from app.domain.vague_terms import VAGUE_CATEGORY_FIELDS, VAGUE_TERMS
from app.schemas.outputs import VagueFlag


def _pattern(term: str) -> re.Pattern[str]:
    return re.compile(r"(?<![\w-])" + re.escape(term).replace(r"\ ", r"\s+") + r"(?![\w-])", re.I)


_PATTERNS: list[tuple[str, str, re.Pattern[str]]] = [
    (category, term, _pattern(term))
    for category, terms in VAGUE_TERMS.items()
    for term in sorted(terms, key=len, reverse=True)
]


def scan(text: str) -> list[VagueFlag]:
    """Every lexicon vague term in `text`, with offsets; overlapping matches keep the longest."""
    flags: list[VagueFlag] = []
    taken: list[tuple[int, int]] = []
    for category, _term, pattern in _PATTERNS:
        for m in pattern.finditer(text):
            if any(m.start() < e and m.end() > s for s, e in taken):
                continue
            taken.append((m.start(), m.end()))
            flags.append(
                VagueFlag(
                    term=m.group(), category=category, start_offset=m.start(), end_offset=m.end()
                )
            )
    return sorted(flags, key=lambda f: f.start_offset)


def category_of(term: str) -> str | None:
    lowered = " ".join(term.casefold().split())
    for category, terms in VAGUE_TERMS.items():
        if lowered in terms:
            return category
    return None


def terms_in_quote(quote: str, model_terms: list[str]) -> list[str]:
    """Model-reported terms that really occur in the quote, plus lexicon terms found there."""
    found = {f.term.casefold() for f in scan(quote)}
    for term in model_terms:
        t = term.strip()
        if t and _pattern(t).search(quote):
            found.add(t.casefold())
    return sorted(found)


def relevant_terms(field_id: str, terms: list[str]) -> list[str]:
    """Only terms whose category describes this field may downgrade the finding.

    Model-reported terms outside the lexicon count for every field except deliverables.
    """
    relevant = []
    for term in terms:
        category = category_of(term)
        allowed = VAGUE_CATEGORY_FIELDS.get(category or "", None)
        if allowed is None:
            if field_id != "deliverables":
                relevant.append(term)
        elif field_id in allowed:
            relevant.append(term)
    return relevant
