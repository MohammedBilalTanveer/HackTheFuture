"""Coverage check: meaningful original text not covered by any finding is surfaced as
"Not yet classified" — never silently dropped."""

from app.domain.lexicon import GREETING
from app.schemas.findings import ORIGINAL_DOC, Finding
from app.schemas.outputs import Span
from app.services.text import split_clauses, word_spans

MIN_UNCOVERED_WORDS = 2


def uncovered_spans(text: str, findings: list[Finding], dismissed: set[str]) -> list[Span]:
    covered = [
        (f.start_offset, f.end_offset)
        for f in findings
        if f.document_id == ORIGINAL_DOC and f.start_offset is not None and f.end_offset is not None
    ]
    spans: list[Span] = []
    for clause in split_clauses(text):
        if GREETING.match(clause.text):
            continue
        words = word_spans(clause.text)
        uncovered = [
            w
            for w in words
            if not any(s <= clause.start + w[0] and clause.start + w[1] <= e for s, e in covered)
        ]
        # Report a clause when at least half of its meaningful words are unexplained.
        if len(uncovered) < MIN_UNCOVERED_WORDS or len(uncovered) * 2 < len(words):
            continue
        span_id = f"span-{clause.start}-{clause.end}"
        if span_id not in dismissed:
            spans.append(
                Span(id=span_id, start_offset=clause.start, end_offset=clause.end, text=clause.text)
            )
    return spans
