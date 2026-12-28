"""Text utilities that always keep a mapping back to original character offsets."""

import re
from dataclasses import dataclass

from app.domain.aliases import ALIASES
from app.domain.lexicon import LABEL_WORDS, STOPWORDS

_CHAR_MAP = {
    "\u2018": "'",
    "\u2019": "'",
    "\u201b": "'",
    "\u2032": "'",
    "\u201c": '"',
    "\u201d": '"',
    "\u201f": '"',
    "\u2033": '"',
    "\u2013": "-",
    "\u2014": "-",
    "\u2212": "-",
    "\u00a0": " ",
}
_WORD = re.compile(r"[a-z0-9]+(?:['-][a-z0-9]+)*")
# Clause boundaries: sentence punctuation, newlines, semicolons and contrastive joins.
_CLAUSE_BREAK = re.compile(r"[.!?;\n]+|\s+(?:but|however|although|though|whereas)\s+", re.I)


@dataclass(frozen=True)
class Normalized:
    text: str
    index: list[int]  # index[i] = original offset of normalized char i


def normalize(text: str) -> Normalized:
    """Casefold, unify quotes/dashes and collapse whitespace, keeping an offset map."""
    out: list[str] = []
    index: list[int] = []
    prev_space = True
    for i, ch in enumerate(text):
        mapped = _CHAR_MAP.get(ch, ch)
        if mapped.isspace():
            if prev_space:
                continue
            mapped, prev_space = " ", True
        else:
            prev_space = False
        for c in mapped.casefold():
            out.append(c)
            index.append(i)
    while out and out[-1] == " ":
        out.pop()
        index.pop()
    return Normalized("".join(out), index)


@dataclass(frozen=True)
class Clause:
    start: int
    end: int
    text: str


def split_clauses(text: str) -> list[Clause]:
    """Split text into clauses with original offsets (whitespace-trimmed, non-empty)."""
    clauses: list[Clause] = []
    pos = 0
    for match in [*_CLAUSE_BREAK.finditer(text), None]:
        stop = match.start() if match else len(text)
        segment = text[pos:stop]
        stripped = segment.strip()
        if stripped:
            start = pos + (len(segment) - len(segment.lstrip()))
            clauses.append(Clause(start, start + len(stripped), stripped))
        if match:
            # Keep "?" visible to the clause so question intent can be detected.
            pos = match.end()
    return clauses


def clause_containing(text: str, start: int, end: int) -> Clause:
    """The clause(s) overlapping [start, end), merged when a quote crosses a boundary."""
    stop = max(end, start + 1)
    overlapping = [c for c in split_clauses(text) if c.start < stop and c.end > start]
    if not overlapping:
        return Clause(start, end, text[start:end])
    s, e = overlapping[0].start, max(overlapping[-1].end, end)
    return Clause(s, e, text[s:e])


def is_question(text: str, clause: Clause) -> bool:
    return text[clause.end :].lstrip(" ")[:1] == "?"


def stem(word: str) -> str:
    """Very small, predictable stemmer: enough to match order/ordering, cake/cakes, 15th/15."""
    if word[:1].isdigit():
        return re.sub(r"(st|nd|rd|th)$", "", word)
    if word.endswith("ies") and len(word) > 4:
        return word[:-3] + "y"
    if word.endswith(("sses", "xes", "ches", "shes")):
        return word[:-2]
    for suffix in ("ings", "ing", "ed", "s"):
        if word.endswith(suffix) and len(word) - len(suffix) >= 3 and not word.endswith("ss"):
            return word[: -len(suffix)]
    return word


def canonical(word: str) -> str:
    w = word.casefold().replace("'", "")
    return ALIASES.get(w) or ALIASES.get(stem(w)) or stem(w)


def words(text: str) -> list[str]:
    return _WORD.findall(normalize(text).text)


def content_words(text: str, *, drop_labels: bool = False) -> set[str]:
    result: set[str] = set()
    for w in words(text):
        if w.replace("'", "") in STOPWORDS or (len(w) < 3 and not w.isdigit()):
            continue
        if drop_labels and w in LABEL_WORDS:
            continue
        result.add(canonical(w))
    return result


def word_spans(text: str) -> list[tuple[int, int, str]]:
    """Content words of `text` with original offsets (used by the coverage scan)."""
    spans = []
    for m in re.finditer(r"[A-Za-z0-9]+(?:['\u2019-][A-Za-z0-9]+)*", text):
        w = m.group().casefold()
        if re.sub("['\u2019]", "", w) not in STOPWORDS and (len(w) >= 3 or w.isdigit()):
            spans.append((m.start(), m.end(), w))
    return spans
