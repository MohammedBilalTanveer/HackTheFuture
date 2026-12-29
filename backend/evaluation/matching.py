"""How a finding is matched to a gold requirement.

Matching is by evidence position: a finding matches a gold requirement when its verified
quote overlaps the gold quote in the original text (same item preferred, then the largest
overlap). A quote match is evidence, not interpretation, so item mapping and status are scored
separately. Findings with no verified quote never match.
"""

from app.schemas.findings import Finding
from app.services.evidence import DATE_WORDS
from app.services.text import content_words
from evaluation.gold import GoldRequirement


def overlap(a: tuple[int, int], b: tuple[int, int]) -> int:
    return max(0, min(a[1], b[1]) - max(a[0], b[0]))


def exact_tokens(text: str) -> set[str]:
    return {w for w in content_words(text, drop_labels=True) if w[:1].isdigit() or w in DATE_WORDS}


def verified_span(f: Finding) -> tuple[int, int] | None:
    if f.evidence_verified and f.start_offset is not None and f.end_offset is not None:
        return (f.start_offset, f.end_offset)
    return None


def match_gold(
    span: tuple[int, int] | None,
    item_id: str,
    gold_spans: dict[str, tuple[int, int]],
    gold_by_id: dict[str, GoldRequirement],
) -> str | None:
    """Gold requirement a verified quote overlaps most (the right checklist item preferred)."""
    if span is None:
        return None
    scored = [
        (item_id in gold_by_id[g].item_ids, overlap(span, gs), g)
        for g, gs in gold_spans.items()
        if overlap(span, gs) > 0
    ]
    return max(scored)[2] if scored else None
