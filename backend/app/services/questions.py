"""Client questions from team-written templates. The model never writes question text.

Max six; each links to open item(s) or a conflict. Ranking is deterministic:
1. Impact score (highest first) from the Decision Ripple factors of the linked item(s):
   blocks estimation, downstream activities, core scope, timeline, acceptance, conflict.
2. Ties: Features → Timeline → Responsibilities → Acceptance → Design → Deliverables,
   then conflict → Missing → Unclear, then checklist order.
Without impact data (unit tests, old callers) only the tie-break order applies.
"""

from collections.abc import Mapping

from app.domain.checklist import ITEM_BY_ID, ITEMS
from app.domain.question_templates import (
    COMBINED_MISSING,
    CONFLICT_TEMPLATE,
    MISSING_TEMPLATES,
    QUESTION_FIELD_PRIORITY,
    UNCLEAR_TEMPLATE,
    UNCLEAR_TEMPLATES,
)
from app.schemas.findings import Finding
from app.schemas.intel import RippleDecision
from app.schemas.outputs import Question, QuestionKind, Readiness

MAX_QUESTIONS = 6


def _short(quote: str | None, limit: int = 80) -> str:
    q = " ".join((quote or "").split())
    return q if len(q) <= limit else q[: limit - 1].rstrip() + "…"


def _impact(
    item_ids: list[str], impact: Mapping[str, RippleDecision] | None
) -> tuple[int, list[str]]:
    if not impact:
        return 0, []
    decisions = [impact[i] for i in item_ids if i in impact]
    if not decisions:
        return 0, []
    top = max(decisions, key=lambda d: d.impact_score)
    return top.impact_score, list(top.factors)


def _ranked(
    findings: list[Finding],
    readiness: Readiness,
    impact: Mapping[str, RippleDecision] | None = None,
) -> list[Question]:
    """Every eligible question in deterministic priority order (uncapped)."""
    open_items = {
        i.item_id: i.state
        for f in readiness.fields
        for i in f.items
        if i.state in ("missing", "open")
    }
    active = [f for f in findings if f.active and f.status != "missing"]
    candidates: list[tuple[int, int, int, int, Question]] = []
    field_rank: dict[str, int] = {fid: n for n, fid in enumerate(QUESTION_FIELD_PRIORITY)}
    item_rank: dict[str, int] = {i.id: n for n, i in enumerate(ITEMS)}

    def add(kind: QuestionKind, kind_rank: int, item_ids: list[str], text: str, qid: str) -> None:
        field_id = ITEM_BY_ID[item_ids[0]].field_id
        score, reasons = _impact(item_ids, impact)
        rank = (-score, field_rank[field_id], kind_rank, min(item_rank[i] for i in item_ids))
        question = Question(
            id=qid,
            text=text,
            field_id=field_id,
            item_ids=item_ids,
            kind=kind,
            priority=0,
            impact_score=score,
            reasons=reasons,
        )
        candidates.append((*rank, question))

    seen_groups: set[str] = set()
    for f in active:
        if f.conflict_group and f.conflict_group not in seen_groups:
            seen_groups.add(f.conflict_group)
            sides = [g for g in active if g.conflict_group == f.conflict_group]
            text = CONFLICT_TEMPLATE.format(
                a=_short(sides[0].source_quote, 60), b=_short(sides[-1].source_quote, 60)
            )
            add("conflict", 0, sorted({g.item_id for g in sides}), text, f"q-{f.conflict_group}")

    missing: set[str] = {
        i for i, s in open_items.items() if s == "missing" and i in MISSING_TEMPLATES
    }
    for pair, text in COMBINED_MISSING.items():
        if pair <= missing:
            ids = sorted(pair, key=item_rank.__getitem__)
            add("missing", 1, ids, text, "q-missing-" + "+".join(ids))
            missing -= pair
    for item_id in missing:
        add("missing", 1, [item_id], MISSING_TEMPLATES[item_id], f"q-missing-{item_id}")

    for item_id, state in open_items.items():
        unclear = [
            f
            for f in active
            if f.item_id == item_id
            and f.status == "unclear"
            and f.source_type == "client"
            and not f.conflict_group
        ]
        if state == "open" and unclear:
            item = ITEM_BY_ID[item_id]
            template = UNCLEAR_TEMPLATES.get(item_id, UNCLEAR_TEMPLATE)
            text = template.format(quote=_short(unclear[0].source_quote), label=item.label.lower())
            add("unclear", 2, [item_id], text, f"q-unclear-{item_id}")

    return [q for *_, q in sorted(candidates, key=lambda c: c[:4])]


def build_questions(
    findings: list[Finding],
    readiness: Readiness,
    answered: set[str],
    impact: Mapping[str, RippleDecision] | None = None,
) -> list[Question]:
    """Open questions: answered ones are skipped and the next eligible one moves up."""
    ranked = _ranked(findings, readiness, impact)
    open_qs = [q for q in ranked if q.id not in answered][:MAX_QUESTIONS]
    return [q.model_copy(update={"priority": n}) for n, q in enumerate(open_qs, 1)]


def answered_questions(
    findings: list[Finding],
    readiness: Readiness,
    answered: set[str],
    impact: Mapping[str, RippleDecision] | None = None,
) -> list[Question]:
    """Questions marked answered whose items are still open, so the user can reopen them."""
    return [q for q in _ranked(findings, readiness, impact) if q.id in answered]
