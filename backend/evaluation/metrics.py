"""Score pipeline findings against gold labels (matching rules: `evaluation/matching.py`)."""

import re
from collections import defaultdict
from dataclasses import dataclass, field

from app.schemas.findings import Finding
from app.services.text import content_words
from evaluation.gold import GoldCase, GoldRequirement
from evaluation.matching import exact_tokens, match_gold, overlap, verified_span

STATUSES = ("confirmed", "unclear", "exclusion", "needs_review")


@dataclass
class CaseScore:
    case_id: str
    tags: list[str]
    gold: int = 0
    recalled: int = 0
    extracted: int = 0
    matched_findings: int = 0
    neutral: int = 0
    duplicates: int = 0
    item_pairs: int = 0
    item_correct: int = 0
    status_pairs: list[tuple[str, str]] = field(default_factory=list)  # (gold, predicted)
    confirmed_out: int = 0
    false_confirmed: list[str] = field(default_factory=list)
    exclusions_out: int = 0
    false_exclusions: int = 0
    gold_exclusions: int = 0
    exclusions_detected: int = 0
    conditional_gold: int = 0
    conditional_correct: int = 0
    missing_gold: int = 0
    missing_found: int = 0
    missing_out: int = 0
    conflicts_gold: int = 0
    conflicts_detected: int = 0
    conflict_groups_out: int = 0
    conflict_groups_correct: int = 0
    candidates: int = 0
    quotes_verified: int = 0
    hallucinated_exact: int = 0
    hallucinated_confirmed: int = 0
    forbidden_confirmed: list[str] = field(default_factory=list)


def _count_candidate(s: CaseScore, f: Finding) -> None:
    """Quote validity and date/number hallucination, for model candidates only."""
    s.candidates += 1
    s.quotes_verified += int(f.evidence_verified)
    if exact_tokens(f.text) - content_words(f.source_quote or ""):
        s.hallucinated_exact += 1
        s.hallucinated_confirmed += int(f.status == "confirmed")


def _count_status(
    s: CaseScore,
    case: GoldCase,
    f: Finding,
    gid: str | None,
    gold_by_id: dict[str, GoldRequirement],
) -> None:
    """False-confirmed, forbidden claims and false exclusions."""
    gold_status = gold_by_id[gid].status if gid is not None else None
    if f.status == "confirmed":
        s.confirmed_out += 1
        if gold_status != "confirmed":
            s.false_confirmed.append(f.text)
        for claim in case.forbidden_claims:
            if re.search(claim.pattern, f.text, re.IGNORECASE):
                s.forbidden_confirmed.append(claim.label)
    if f.status == "exclusion":
        s.exclusions_out += 1
        s.false_exclusions += int(gold_status != "exclusion")


def score_case(case: GoldCase, findings: list[Finding]) -> CaseScore:
    s = CaseScore(case.id, case.tags, gold=len(case.requirements))
    gold_spans = {r.id: case.span(r.quote) for r in case.requirements}
    gold_by_id = {r.id: r for r in case.requirements}
    neutral = [case.span(q) for q in case.neutral_quotes]
    best: dict[str, Finding] = {}  # gold id -> first (best) matching finding
    match_of: dict[str, str] = {}  # finding id -> gold id

    outputs = [f for f in findings if f.status != "missing" and f.active]
    for f in outputs:
        if f.id.startswith("f"):
            _count_candidate(s, f)
        span = verified_span(f)
        gid = match_gold(span, f.item_id, gold_spans, gold_by_id)
        if gid is None and span and any(overlap(span, n) > 0 for n in neutral):
            s.neutral += 1
        else:
            s.extracted += 1
        if gid is not None:
            match_of[f.id] = gid
            s.matched_findings += 1
            if gid in best:
                s.duplicates += 1
            else:
                best[gid] = f
        _count_status(s, case, f, gid, gold_by_id)

    s.recalled = len(best)
    for gid, f in best.items():
        g = gold_by_id[gid]
        s.item_pairs += 1
        s.item_correct += int(f.item_id in g.item_ids)
        s.status_pairs.append((g.status, f.status))
        if "conditional" in g.tags:
            s.conditional_gold += 1
            s.conditional_correct += int(f.status == "unclear")
    for g in case.requirements:
        if g.status == "exclusion":
            s.gold_exclusions += 1
            s.exclusions_detected += int(g.id in best and best[g.id].status == "exclusion")

    _count_missing_and_conflicts(s, case, findings, outputs, match_of)
    return s


def _count_missing_and_conflicts(
    s: CaseScore,
    case: GoldCase,
    findings: list[Finding],
    outputs: list[Finding],
    match_of: dict[str, str],
) -> None:
    missing_out = {f.item_id for f in findings if f.status == "missing"}
    s.missing_gold = len(case.missing_items)
    s.missing_found = len(case.missing_items & missing_out)
    s.missing_out = len(missing_out)

    groups: dict[str, set[str]] = defaultdict(set)
    for f in outputs:
        if f.conflict_group:
            groups[f.conflict_group].add(match_of.get(f.id, "?"))
    gold_pairs = [frozenset(p) for p in case.conflicts]
    s.conflicts_gold = len(gold_pairs)
    s.conflicts_detected = sum(1 for p in gold_pairs if any(p <= g for g in groups.values()))
    s.conflict_groups_out = len(groups)
    s.conflict_groups_correct = sum(1 for g in groups.values() if any(p <= g for p in gold_pairs))
