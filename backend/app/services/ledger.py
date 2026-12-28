"""Turn provider candidates into verified Evidence Ledger findings."""

from app.domain.checklist import FieldId, ItemId
from app.schemas.candidates import MAX_CANDIDATES, Candidate
from app.schemas.findings import Finding
from app.services.classify import classify
from app.services.evidence import choose_occurrence, find_occurrences, is_supported
from app.services.provenance import seal
from app.services.vague import scan, terms_in_quote


def build_findings(
    document: str, document_id: str, candidates: list[Candidate], id_prefix: str
) -> list[Finding]:
    """Verify each candidate's quote against `document` and derive its status.

    Unverifiable quotes become Needs review with no offsets: never Confirmed, never dropped.
    Every finding is sealed with its server-signed provenance.
    """
    findings: list[Finding] = []
    used: set[tuple[int, int]] = set()
    for n, cand in enumerate(candidates[:MAX_CANDIDATES], start=1):
        base = {
            "id": f"{id_prefix}{n}",
            "field_id": cand.field_id,
            "item_id": cand.item_id,
            "text": cand.text.strip()[:500] or "(empty statement)",
            "document_id": document_id,
            "polarity": cand.polarity,
            "modality": cand.modality,
        }
        spans = find_occurrences(document, cand.source_quote)
        span = choose_occurrence(document, spans, cand.text, used)
        if span is None:
            findings.append(
                seal(
                    Finding(
                        **base,
                        status="needs_review",
                        source_quote=cand.source_quote[:1000],
                        evidence_verified=False,
                        reason="The quoted words were not found in the client's text.",
                    ),
                    document,
                )
            )
            continue
        used.add(span)
        start, end = span
        quote = document[start:end]
        terms = terms_in_quote(quote, cand.vague_terms)
        verdict = classify(
            document=document,
            field_id=cand.field_id,
            item_id=cand.item_id,
            start=start,
            end=end,
            polarity=cand.polarity,
            modality=cand.modality,
            vague_terms=terms,
            supported=is_supported(cand.text, quote),
        )
        findings.append(
            seal(
                Finding(
                    **base,
                    status=verdict.status,
                    source_quote=quote,
                    start_offset=start,
                    end_offset=end,
                    evidence_verified=True,
                    reason=verdict.reason,
                    vague_terms=terms,
                ),
                document,
            )
        )
    return findings


def _phrase_around(text: str, start: int, end: int) -> tuple[int, int]:
    """Extend a vague term to include the next word ("modern website"), within the clause."""
    rest = text[end:]
    stripped = rest.lstrip(" ")
    if not stripped or not stripped[0].isalnum():
        return start, end
    skip = len(rest) - len(stripped)
    word_len = 0
    while word_len < len(stripped) and (stripped[word_len].isalnum() or stripped[word_len] in "-'"):
        word_len += 1
    return start, end + skip + word_len


def rule_findings(document: str, existing: list[Finding]) -> list[Finding]:
    """Deterministic Unclear findings for vague style/timing words the model did not cover."""
    covered: set[str] = {f.item_id for f in existing if f.status != "needs_review"}
    targets: dict[str, tuple[FieldId, ItemId]] = {
        "design": ("design", "design.style"),
        "timeline": ("timeline", "timeline.deadline"),
    }
    added: list[Finding] = []
    for flag in scan(document):
        target = targets.get(flag.category)
        if not target or target[1] in covered:
            continue
        start, end = _phrase_around(document, flag.start_offset, flag.end_offset)
        added.append(
            seal(
                Finding(
                    id=f"rule-{target[1]}",
                    field_id=target[0],
                    item_id=target[1],
                    text=f'Described as "{flag.term}" without specifics',
                    status="unclear",
                    source_quote=document[start:end],
                    start_offset=start,
                    end_offset=end,
                    evidence_verified=True,
                    vague_terms=[flag.term.casefold()],
                    modality="vague",
                    reason=f'Vague wording detected by rule: "{flag.term}".',
                ),
                document,
            )
        )
        covered.add(target[1])
    return added
