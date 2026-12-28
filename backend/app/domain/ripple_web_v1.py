"""Curated Decision Ripple map for the `web-v1` profile (team-written; never model-generated).

Each edge says how an unresolved checklist decision may affect a downstream delivery activity.
Wording is deliberately hedged: "blocks" means the activity cannot reliably start; every other
type describes a possible effect, not a certainty.
"""

from dataclasses import dataclass
from typing import Literal

RIPPLE_VERSION = "ripple-web-v1"

ActivityCategory = Literal["planning", "design", "build", "content", "quality", "delivery"]
EdgeType = Literal[
    "blocks", "may_delay", "requires_clarification", "potentially_affects", "informational"
]
Severity = Literal["high", "medium", "low"]


@dataclass(frozen=True)
class Activity:
    id: str
    label: str
    category: ActivityCategory


@dataclass(frozen=True)
class Edge:
    source: str  # checklist item id
    target: str  # activity id
    type: EdgeType
    severity: Severity
    rationale: str


ACTIVITIES: tuple[Activity, ...] = (
    Activity("plan.estimate", "Effort estimate and quote", "planning"),
    Activity("plan.milestones", "Milestone plan", "planning"),
    Activity("plan.resources", "Resource allocation", "planning"),
    Activity("design.ia", "Sitemap and information architecture", "design"),
    Activity("design.visual", "Visual design direction", "design"),
    Activity("build.pages", "Page build", "build"),
    Activity("build.features", "Feature development", "build"),
    Activity("build.setup", "Technical setup and integrations", "build"),
    Activity("content.population", "Content population", "content"),
    Activity("content.assets", "Asset collection and optimisation", "content"),
    Activity("content.data", "Product and price data entry", "content"),
    Activity("qa.testplan", "Test planning", "quality"),
    Activity("qa.visual", "Visual QA", "quality"),
    Activity("delivery.launch", "Launch readiness", "delivery"),
    Activity("delivery.signoff", "Client sign-off", "delivery"),
)

_E = Edge
EDGES: tuple[Edge, ...] = (
    _E("deliverables.product", "plan.estimate", "blocks", "high",
       "Effort cannot be estimated until what is being built is settled."),
    _E("deliverables.product", "design.ia", "blocks", "high",
       "The site structure depends on the type of product being built."),
    _E("deliverables.product", "build.features", "may_delay", "medium",
       "Development cannot be scoped precisely while the product type is open."),
    _E("deliverables.audience", "design.visual", "potentially_affects", "medium",
       "The audience shapes tone, layout and accessibility choices."),
    _E("deliverables.audience", "content.population", "potentially_affects", "low",
       "Copy is written differently for customers, staff or partners."),
    _E("features.core", "plan.estimate", "blocks", "high",
       "Core features drive most of the development effort."),
    _E("features.core", "build.features", "blocks", "high",
       "Developers need agreed features before building them."),
    _E("features.core", "qa.testplan", "requires_clarification", "medium",
       "Tests are written against agreed features."),
    _E("features.core", "plan.resources", "may_delay", "medium",
       "Skills and people needed depend on the features in scope."),
    _E("features.pages", "design.ia", "blocks", "high",
       "The sitemap is built from the agreed list of pages."),
    _E("features.pages", "build.pages", "blocks", "high",
       "Pages cannot be built until they are named."),
    _E("features.pages", "content.population", "may_delay", "medium",
       "Content is mapped page by page."),
    _E("features.pages", "plan.estimate", "may_delay", "medium",
       "Page count is a main input to the estimate."),
    _E("features.later", "plan.milestones", "informational", "low",
       "Deferred items affect later phases, not the first launch."),
    _E("features.later", "plan.estimate", "potentially_affects", "low",
       "Whether optional items are in the first version changes the quote."),
    _E("design.style", "design.visual", "requires_clarification", "high",
       "Visual direction needs a concrete style or reference."),
    _E("design.style", "qa.visual", "potentially_affects", "medium",
       "Visual QA checks the build against the agreed style."),
    _E("design.style", "build.pages", "may_delay", "low",
       "Page build may wait for approved designs."),
    _E("design.constraints", "build.setup", "potentially_affects", "medium",
       "Stated limits (platforms, payments, exclusions) decide what is set up."),
    _E("design.constraints", "plan.estimate", "potentially_affects", "low",
       "Exclusions and limits can add or remove work."),
    _E("timeline.deadline", "plan.milestones", "blocks", "high",
       "Milestones are planned backwards from the launch date."),
    _E("timeline.deadline", "plan.resources", "may_delay", "high",
       "Staffing depends on how much time is available."),
    _E("timeline.deadline", "delivery.launch", "blocks", "high",
       "Launch readiness needs a target date."),
    _E("timeline.deadline", "qa.testplan", "may_delay", "medium",
       "Testing time is scheduled against the deadline."),
    _E("responsibilities.content", "content.population", "blocks", "high",
       "Pages cannot be filled until someone owns the text."),
    _E("responsibilities.content", "delivery.launch", "may_delay", "medium",
       "Late copy is a common cause of launch slips."),
    _E("responsibilities.content", "plan.milestones", "potentially_affects", "low",
       "Copywriting and review rounds need time in the plan."),
    _E("responsibilities.media", "content.assets", "blocks", "high",
       "Photos and logo must be supplied before they can be prepared."),
    _E("responsibilities.media", "qa.visual", "may_delay", "medium",
       "Visual QA needs final images in place."),
    _E("responsibilities.media", "build.pages", "may_delay", "low",
       "Pages may be built with placeholders until assets arrive."),
    _E("responsibilities.data", "content.data", "blocks", "medium",
       "Prices and product data must come from someone."),
    _E("responsibilities.data", "build.features", "potentially_affects", "low",
       "Data format can change how catalogue features are built."),
    _E("acceptance.criteria", "qa.testplan", "blocks", "high",
       "Without completion criteria there is nothing to test against."),
    _E("acceptance.criteria", "delivery.signoff", "blocks", "high",
       "Sign-off needs an agreed definition of done."),
    _E("acceptance.criteria", "plan.estimate", "may_delay", "medium",
       "Undefined acceptance lets scope grow during sign-off."),
)  # fmt: skip

ACTIVITY_BY_ID: dict[str, Activity] = {a.id: a for a in ACTIVITIES}
