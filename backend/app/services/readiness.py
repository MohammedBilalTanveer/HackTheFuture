"""Decision Readiness Map: deterministic per-item/field states, score and estimate blockers.

Score = (Explicit + 0.5 × Partial) / Applicable fields × 100. It measures brief completeness,
not AI confidence, quality, client approval or estimate accuracy.
"""

from collections.abc import Mapping

from app.domain.checklist import FIELDS, ITEM_BY_ID, items_for_field
from app.schemas.findings import Finding
from app.schemas.outputs import (
    EstimateBlocker,
    FieldReadiness,
    ItemReadiness,
    ItemState,
    OpenKind,
    Readiness,
)

_POINTS = {"explicit": 1.0, "partial": 0.5, "not_stated": 0.0}


def _open_reason(found: list[Finding]) -> tuple[OpenKind, str] | None:
    if any(f.conflict_group for f in found):
        return "conflict", "Conflicting statements need resolving."
    if any(f.status == "needs_review" for f in found):
        return "needs_review", "A finding needs review."
    if any(f.status == "unclear" for f in found if f.source_type == "client"):
        return "unclear", "Mentioned, but unclear or conditional."
    if any(f.source_type == "user" for f in found):
        return "user_added", "Added by you; needs client confirmation."
    if any(f.review_state == "unreviewed" for f in found):
        return "unreviewed", "Stated by the client; awaiting your review."
    return None


def item_state(item_id: str, findings: list[Finding], na: bool) -> ItemReadiness:
    item = ITEM_BY_ID[item_id]
    found = [f for f in findings if f.item_id == item_id and f.active and f.status != "missing"]
    state: ItemState
    kind: OpenKind | None = None
    if na:
        state, reason = "not_applicable", "Field marked not applicable."
    elif not found:
        state = "missing" if item.required else "not_applicable"
        reason = "Not stated in the request." if item.required else "Optional; not mentioned."
    elif (why := _open_reason(found)) is not None:
        state, (kind, reason) = "open", why
    else:
        state = "settled"
        reason = (
            "Explicitly excluded by the client."
            if all(f.status == "exclusion" for f in found)
            else "Confirmed by the client and reviewed."
        )
    return ItemReadiness(
        item_id=item_id,
        label=item.label,
        required=item.required,
        state=state,
        reason=reason,
        open_kind=kind,
    )


def build_readiness(findings: list[Finding], na_fields: Mapping[str, str]) -> Readiness:
    fields: list[FieldReadiness] = []
    for fdef in FIELDS:
        na_reason = na_fields.get(fdef.id) if fdef.na_allowed else None
        items = [
            item_state(i.id, findings, na_reason is not None) for i in items_for_field(fdef.id)
        ]
        counted = [i for i in items if i.state != "not_applicable"]
        if na_reason is not None:
            state, reason = "not_applicable", f"Not applicable: {na_reason}"
        elif counted and all(i.state == "settled" for i in counted):
            state, reason = "explicit", "Every required item is confirmed or excluded."
        elif all(i.state == "missing" for i in counted):
            state, reason = "not_stated", "Nothing in the request covers this field."
        else:
            gaps = [f"{i.label} ({i.state})" for i in counted if i.state != "settled"]
            state, reason = "partial", "Still open: " + "; ".join(gaps) + "."
        fields.append(
            FieldReadiness(
                field_id=fdef.id,
                label=fdef.label,
                state=state,
                points=_POINTS.get(state),
                reason=reason,
                items=items,
                na_allowed=fdef.na_allowed,
                na_reason=na_reason,
            )
        )
    applicable = [f for f in fields if f.state != "not_applicable"]
    explicit = sum(f.state == "explicit" for f in applicable)
    partial = sum(f.state == "partial" for f in applicable)
    score = round((explicit + 0.5 * partial) / len(applicable) * 100, 1) if applicable else None
    return Readiness(
        score=score,
        scoreable=bool(applicable),
        explicit=explicit,
        partial=partial,
        not_stated=sum(f.state == "not_stated" for f in applicable),
        applicable=len(applicable),
        fields=fields,
    )


def estimate_blockers(readiness: Readiness) -> list[EstimateBlocker]:
    """Required non-Design items that are not settled. Design never blocks by default."""
    blockers: list[EstimateBlocker] = []
    for field in readiness.fields:
        if field.field_id == "design" or field.state == "not_applicable":
            continue
        for item in field.items:
            if item.required and item.state in ("missing", "open"):
                blockers.append(
                    EstimateBlocker(
                        item_id=item.item_id,
                        field_id=field.field_id,
                        label=item.label,
                        reason=item.reason,
                    )
                )
    return blockers
