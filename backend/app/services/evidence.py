"""Evidence Ledger verification: exact quote location, occurrence choice and support check.

A matching quote proves provenance, not interpretation; support is checked separately and
human review stays mandatory.
"""

from app.services.text import clause_containing, content_words, normalize

_TRIM = " \t\n\"'.,;:!?()[]"
# Date words must appear in the quote itself, like numbers ("1 March" is not "1 June").
# Abbreviations that are also ordinary words (may, sun, sat, wed) are left out.
# fmt: off
_DATE_WORDS = frozenset({
    "january", "february", "march", "april", "june", "july", "august", "september",
    "october", "november", "december", "jan", "feb", "mar", "apr", "jun", "jul", "aug",
    "sep", "sept", "oct", "nov", "dec", "monday", "tuesday", "wednesday", "thursday",
    "friday", "saturday", "sunday", "mon", "tue", "tues", "thu", "thur", "thurs", "fri",
})
# fmt: on


def find_occurrences(document: str, quote: str) -> list[tuple[int, int]]:
    """All (start, end) original offsets where `quote` occurs after normalization."""
    doc = normalize(document)
    needle = normalize(quote.strip(_TRIM)).text
    if not needle:
        return []
    spans: list[tuple[int, int]] = []
    pos = doc.text.find(needle)
    while pos != -1:
        start = doc.index[pos]
        end = doc.index[pos + len(needle) - 1] + 1
        spans.append((start, end))
        pos = doc.text.find(needle, pos + 1)
    return spans


def choose_occurrence(
    document: str,
    spans: list[tuple[int, int]],
    candidate_text: str,
    used: set[tuple[int, int]],
) -> tuple[int, int] | None:
    """Pick the occurrence whose clause best matches the candidate, preferring unused ones.

    Repeated phrases therefore map to the right occurrence instead of always the first.
    """
    if not spans:
        return None
    wanted = content_words(candidate_text)

    def score(span: tuple[int, int]) -> int:
        clause = clause_containing(document, *span)
        return len(wanted & content_words(clause.text))

    unused = [s for s in spans if s not in used] or spans
    return max(unused, key=lambda s: (score(s), -s[0]))


def support_ratio(candidate_text: str, quote: str) -> float:
    """Share of the candidate's meaningful words that the quote supports (with aliases)."""
    claimed = content_words(candidate_text, drop_labels=True)
    if not claimed:
        return 1.0
    quoted = content_words(quote)
    return len(claimed & quoted) / len(claimed)


def is_supported(candidate_text: str, quote: str, threshold: float = 0.5) -> bool:
    claimed = content_words(candidate_text, drop_labels=True)
    exact = {w for w in claimed if w[:1].isdigit() or w in _DATE_WORDS}
    if exact - content_words(quote):
        return False  # a date, day, price or quantity the client did not write is unsupported
    if not claimed:
        # Nothing but label words (e.g. "Website"): require the label to appear verbatim.
        return bool(content_words(candidate_text) & content_words(quote))
    ratio = support_ratio(candidate_text, quote)
    # Exactly half is enough only when a single claimed word is unsupported ("We may add a
    # blog" vs "maybe a blog"). Two or more unsupported words at 50% ("CRM integration for
    # the contact form" vs "a contact form") may be an invention.
    unsupported = len(claimed - content_words(quote))
    return ratio > threshold or (ratio == threshold and unsupported <= 1)


def span_matches(document: str, quote: str | None, start: int | None, end: int | None) -> bool:
    """Re-verify stored offsets against the document (client state is untrusted)."""
    if quote is None or start is None or end is None or not 0 <= start < end <= len(document):
        return False
    return normalize(document[start:end]).text == normalize(quote.strip(_TRIM)).text
