"""Client questions from team-written templates. The model never writes question text.

Max six; each links to open item(s) or a conflict; deterministic priority:
Features → Timeline → Responsibilities → Acceptance → Design → Deliverables,
then conflict → Missing → Unclear within a field.
"""

from app.domain.checklist import ITEM_BY_ID, ITEMS, QUESTION_FIELD_PRIORITY
from app.schemas.findings import Finding
from app.schemas.outputs import Question, QuestionKind, Readiness

MAX_QUESTIONS = 6

MISSING_TEMPLATES: dict[str, str] = {
    "features.pages": "Which pages or screens should the first version include?",
    "features.core": "What should visitors be able to do on the site "
    "(for example browse, order, book or contact you)?",
    "timeline.deadline": "Is there a launch date or deadline we should plan around?",
    "responsibilities.content": "Who will write and provide the page text?",
    "responsibilities.media": "Who will provide the images and logo?",
    "acceptance.criteria": "What must work for you to consider the project finished?",
    "design.style": "Do you have a preferred style, or one or two example sites you like?",
    "deliverables.product": "What exactly should be built (for example a website, "
    "online shop or app)?",
    "deliverables.audience": "Who is the site for — your business, your customers, or both?",
}
# Related pairs asked as one question (docs/08).
COMBINED_MISSING: dict[frozenset[str], str] = {
    frozenset(
        {"responsibilities.content", "responsibilities.media"}
    ): "Who will provide the page text, images and logo?",
    frozenset(
        {"deliverables.product", "deliverables.audience"}
    ): "What exactly should be built, and who is it for?",
}
UNCLEAR_TEMPLATE = 'You mentioned "{quote}". Could you clarify this ({label})?'
UNCLEAR_TEMPLATES: dict[str, str] = {
    "responsibilities.content": 'You mentioned "{quote}". Who will write and provide the '
    "page text?",
    "responsibilities.media": 'You mentioned "{quote}". Who will provide the images and logo?',
    "features.later": 'You mentioned "{quote}". Should this be in the first version, or later?',
    "timeline.deadline": 'You mentioned "{quote}". What date should the site be live by?',
    "design.style": 'You described the look as "{quote}". Could you share an example site '
    "that matches what you mean?",
}
CONFLICT_TEMPLATE = 'Your request mentions both "{a}" and "{b}". Which one is correct?'


def _short(quote: str | None, limit: int = 80) -> str:
    q = " ".join((quote or "").split())
    return q if len(q) <= limit else q[: limit - 1].rstrip() + "…"


def _ranked(findings: list[Finding], readiness: Readiness) -> list[Question]:
    """Every eligible question in deterministic priority order (uncapped)."""
    open_items = {
        i.item_id: i.state
        for f in readiness.fields
        for i in f.items
        if i.state in ("missing", "open")
    }
    active = [f for f in findings if f.active and f.status != "missing"]
    candidates: list[tuple[int, int, int, Question]] = []
    field_rank: dict[str, int] = {fid: n for n, fid in enumerate(QUESTION_FIELD_PRIORITY)}
    item_rank: dict[str, int] = {i.id: n for n, i in enumerate(ITEMS)}

    def add(kind: QuestionKind, kind_rank: int, item_ids: list[str], text: str, qid: str) -> None:
        field_id = ITEM_BY_ID[item_ids[0]].field_id
        rank = (field_rank[field_id], kind_rank, min(item_rank[i] for i in item_ids))
        candidates.append(
            (
                *rank,
                Question(
                    id=qid, text=text, field_id=field_id, item_ids=item_ids, kind=kind, priority=0
                ),
            )
        )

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

    return [q for *_, q in sorted(candidates, key=lambda c: c[:3])]


def build_questions(
    findings: list[Finding], readiness: Readiness, answered: set[str]
) -> list[Question]:
    """Open questions: answered ones are skipped and the next eligible one moves up."""
    open_qs = [q for q in _ranked(findings, readiness) if q.id not in answered][:MAX_QUESTIONS]
    return [q.model_copy(update={"priority": n}) for n, q in enumerate(open_qs, 1)]


def answered_questions(
    findings: list[Finding], readiness: Readiness, answered: set[str]
) -> list[Question]:
    """Questions marked answered whose items are still open, so the user can reopen them."""
    return [q for q in _ranked(findings, readiness) if q.id in answered]
