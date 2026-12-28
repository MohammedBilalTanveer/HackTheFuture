"""Fixed, versioned web/software checklist. Item IDs are stable; unknown IDs are rejected."""

from dataclasses import dataclass
from typing import Literal

CHECKLIST_VERSION = "web-v1"

FieldId = Literal[
    "deliverables", "features", "design", "timeline", "responsibilities", "acceptance"
]
ItemId = Literal[
    "deliverables.product",
    "deliverables.audience",
    "features.core",
    "features.pages",
    "features.later",
    "design.style",
    "design.constraints",
    "timeline.deadline",
    "responsibilities.content",
    "responsibilities.media",
    "responsibilities.data",
    "acceptance.criteria",
]


@dataclass(frozen=True)
class FieldDef:
    id: FieldId
    label: str
    description: str
    na_allowed: bool


@dataclass(frozen=True)
class ItemDef:
    id: ItemId
    field_id: FieldId
    label: str
    hint: str
    required: bool


FIELDS: tuple[FieldDef, ...] = (
    FieldDef("deliverables", "Deliverables", "What is being built and for whom", False),
    FieldDef("features", "Features", "Core features, pages and optional later items", False),
    FieldDef("design", "Design & constraints", "Visual style and stated limits", True),
    FieldDef("timeline", "Timeline", "Launch date or deadline", False),
    FieldDef("responsibilities", "Responsibilities", "Who supplies text, images, data", True),
    FieldDef("acceptance", "Acceptance", "What must work to count as finished", False),
)

ITEMS: tuple[ItemDef, ...] = (
    ItemDef(
        "deliverables.product",
        "deliverables",
        "What is being built",
        "the product or website type",
        True,
    ),
    ItemDef(
        "deliverables.audience",
        "deliverables",
        "Who it is for",
        "the business or end users it serves",
        True,
    ),
    ItemDef("features.core", "features", "Core features", "what users must be able to do", True),
    ItemDef(
        "features.pages", "features", "Pages or screens", "named pages, sections or screens", True
    ),
    ItemDef(
        "features.later",
        "features",
        "Optional or later items",
        "nice-to-have or future additions",
        False,
    ),
    ItemDef(
        "design.style",
        "design",
        "Visual style or reference",
        "look and feel, examples, branding",
        True,
    ),
    ItemDef(
        "design.constraints",
        "design",
        "Stated limits and exclusions",
        "technical limits, platforms, things not wanted",
        False,
    ),
    ItemDef(
        "timeline.deadline", "timeline", "Launch date or deadline", "a date or time frame", True
    ),
    ItemDef(
        "responsibilities.content",
        "responsibilities",
        "Who supplies page text",
        "copywriting ownership",
        True,
    ),
    ItemDef(
        "responsibilities.media",
        "responsibilities",
        "Who supplies images and logo",
        "photos, logo, graphics",
        True,
    ),
    ItemDef(
        "responsibilities.data",
        "responsibilities",
        "Who supplies prices or data",
        "menus, prices, product data",
        False,
    ),
    ItemDef(
        "acceptance.criteria",
        "acceptance",
        "Completion criteria",
        "what must work for the result to count as finished",
        True,
    ),
)

FIELD_BY_ID: dict[str, FieldDef] = {f.id: f for f in FIELDS}
ITEM_BY_ID: dict[str, ItemDef] = {i.id: i for i in ITEMS}
ITEM_IDS: tuple[str, ...] = tuple(i.id for i in ITEMS)

# Question priority order (docs/08): Features → Timeline → Responsibilities →
# Acceptance → Design → Deliverables.
QUESTION_FIELD_PRIORITY: tuple[FieldId, ...] = (
    "features",
    "timeline",
    "responsibilities",
    "acceptance",
    "design",
    "deliverables",
)

# Items that hold one value; two different client statements are a conflict.
SINGLE_VALUED_ITEMS: frozenset[str] = frozenset(
    {"timeline.deadline", "deliverables.product", "deliverables.audience", "design.style"}
)


def items_for_field(field_id: str) -> list[ItemDef]:
    return [i for i in ITEMS if i.field_id == field_id]


def is_known_item(field_id: str, item_id: str) -> bool:
    item = ITEM_BY_ID.get(item_id)
    return item is not None and item.field_id == field_id
