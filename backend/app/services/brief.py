"""Confirmed-only draft brief and deliverables checklist.

Only reviewed (accepted/edited) client statements become facts. Unclear and Missing items are
never stated as facts: unresolved fields read "To be confirmed".
"""

from app.domain.checklist import ITEM_BY_ID
from app.schemas.findings import Finding
from app.schemas.outputs import Brief, BriefSection, ChecklistEntry, Readiness

TBC = "To be confirmed"

_SECTIONS: tuple[tuple[str, str, tuple[str, ...]], ...] = (
    ("project", "Project and deliverable", ("deliverables.product", "deliverables.audience")),
    ("features", "Confirmed scope and features", ("features.core", "features.pages")),
    ("later", "Optional or later items", ("features.later",)),
    ("design", "Design", ("design.style",)),
    ("timeline", "Timeline", ("timeline.deadline",)),
    (
        "responsibilities",
        "Responsibilities",
        ("responsibilities.content", "responsibilities.media", "responsibilities.data"),
    ),
    ("acceptance", "Acceptance criteria", ("acceptance.criteria",)),
)
_TASK_ITEMS = ("deliverables.product", "features.core", "features.pages", "features.later")


def is_fact(f: Finding) -> bool:
    return (
        f.active
        and f.source_type == "client"
        and f.status == "confirmed"
        and f.review_state in ("accepted", "edited")
        and f.evidence_verified
    )


def is_boundary(f: Finding) -> bool:
    return (
        f.active
        and f.source_type == "client"
        and f.status == "exclusion"
        and f.review_state in ("accepted", "edited")
        and f.evidence_verified
    )


def build_brief(findings: list[Finding], readiness: Readiness) -> Brief:
    facts = [f for f in findings if is_fact(f)]
    sections: list[BriefSection] = []
    for sid, title, item_ids in _SECTIONS:
        lines = [f.text for f in facts if f.item_id in item_ids]
        if not lines and any(ITEM_BY_ID[i].required for i in item_ids):
            lines = [TBC]
        if lines:
            sections.append(BriefSection(id=sid, title=title, lines=lines))
    boundaries = [f"Not included: {f.text}" for f in findings if is_boundary(f)]
    boundaries += [f.text for f in facts if f.item_id == "design.constraints"]
    sections.append(
        BriefSection(
            id="constraints",
            title="Constraints and exclusions",
            lines=boundaries or ["None stated"],
        )
    )
    # Items merely awaiting the user's review stay "To be confirmed" in their section but are
    # not listed as client decisions.
    pending = [
        f"{TBC}: {i.label} — {i.reason}"
        for fld in readiness.fields
        for i in fld.items
        if i.state == "missing" or (i.state == "open" and "awaiting" not in i.reason)
    ]
    sections.append(
        BriefSection(id="open", title="Unresolved decisions", lines=pending or ["None"])
    )
    notes = [f.text for f in findings if f.active and f.source_type == "user"]
    if notes:
        sections.append(
            BriefSection(id="notes", title="Notes added by you (not client-confirmed)", lines=notes)
        )
    return Brief(sections=sections, text=render(sections))


def render(sections: list[BriefSection]) -> str:
    parts = ["PROJECT BRIEF (draft)"]
    for s in sections:
        parts.append(f"\n{s.title}\n" + "\n".join(f"- {line}" for line in s.lines))
    return "\n".join(parts).strip() + "\n"


def build_checklist(findings: list[Finding], readiness: Readiness) -> list[ChecklistEntry]:
    """Tasks, constraints and pending decisions are kept separate; pending is never a task."""
    entries: list[ChecklistEntry] = []
    for f in findings:
        if is_fact(f) and f.item_id in _TASK_ITEMS:
            entries.append(
                ChecklistEntry(
                    id=f"task-{f.id}",
                    kind="task",
                    text=f.text,
                    item_id=f.item_id,
                    source_type="client",
                )
            )
        elif is_fact(f) and f.item_id == "acceptance.criteria":
            entries.append(
                ChecklistEntry(
                    id=f"task-{f.id}",
                    kind="task",
                    text=f"Verify: {f.text}",
                    item_id=f.item_id,
                    source_type="client",
                )
            )
        elif is_boundary(f) or (
            is_fact(f) and f.item_id in ("design.constraints", "timeline.deadline")
        ):
            prefix = "Not included: " if f.status == "exclusion" else ""
            entries.append(
                ChecklistEntry(
                    id=f"constraint-{f.id}",
                    kind="constraint",
                    text=prefix + f.text,
                    item_id=f.item_id,
                    source_type="client",
                )
            )
    for fld in readiness.fields:
        for i in fld.items:
            if i.state in ("missing", "open"):
                entries.append(
                    ChecklistEntry(
                        id=f"pending-{i.item_id}",
                        kind="pending",
                        text=f"{i.label}: {i.reason}",
                        item_id=i.item_id,
                    )
                )
    return entries
