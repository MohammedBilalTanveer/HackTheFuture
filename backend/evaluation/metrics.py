"""Score pipeline findings against gold labels.

Matching is by evidence position: a finding matches a gold requirement when its verified
quote overlaps the gold quote in the original text (same item preferred, then the largest
overlap). A quote match is evidence, not interpretation, so item mapping and status are scored
separately. Findings with no verified quote never match.
"""

import re
from collections import defaultdict
from dataclasses import dataclass, field

from app.schemas.findings import Finding
from app.services.evidence import DATE_WORDS
from app.services.text import content_words
from evaluation.gold import GoldCase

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


def _overlap(a: tuple[int, int], b: tuple[int, int]) -> int:
    return max(0, min(a[1], b[1]) - max(a[0], b[0]))


def _exact_tokens(text: str) -> set[str]:
    return {w for w in content_words(text, drop_labels=True) if w[:1].isdigit() or w in DATE_WORDS}


def score_case(case: GoldCase, findings: list[Finding]) -> CaseScore:
    s = CaseScore(case.id, case.tags, gold=len(case.requirements))
    gold_spans = {r.id: case.span(r.quote) for r in case.requirements}
    gold_by_id = {r.id: r for r in case.requirements}
    neutral = [case.span(q) for q in case.neutral_quotes]
    best: dict[str, Finding] = {}  # gold id -> first (best) matching finding
    match_of: dict[str, str] = {}  # finding id -> gold id

    outputs = [f for f in findings if f.status != "missing" and f.active]
    for f in outputs:
        candidate = f.id.startswith("f")
        if candidate:
            s.candidates += 1
            s.quotes_verified += int(f.evidence_verified)
            extra = _exact_tokens(f.text) - content_words(f.source_quote or "")
            if extra:
                s.hallucinated_exact += 1
                s.hallucinated_confirmed += int(f.status == "confirmed")
        span = (
            (f.start_offset, f.end_offset)
            if f.evidence_verified and f.start_offset is not None and f.end_offset is not None
            else None
        )
        gid = None
        if span:
            scored = [
                (f.item_id in gold_by_id[g].item_ids, _overlap(span, gs), g)
                for g, gs in gold_spans.items()
                if _overlap(span, gs) > 0
            ]
            if scored:
                gid = max(scored)[2]
        if gid is None and span and any(_overlap(span, n) > 0 for n in neutral):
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
        if f.status == "confirmed":
            s.confirmed_out += 1
            if gid is None or gold_by_id[gid].status != "confirmed":
                s.false_confirmed.append(f.text)
            for claim in case.forbidden_claims:
                if re.search(claim.pattern, f.text, re.IGNORECASE):
                    s.forbidden_confirmed.append(claim.label)
        if f.status == "exclusion":
            s.exclusions_out += 1
            s.false_exclusions += int(gid is None or gold_by_id[gid].status != "exclusion")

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
    return s
