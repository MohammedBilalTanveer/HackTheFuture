"""Project checklist profiles. A profile bundles a checklist, question templates and a Ripple
map that were written and tested together. Only profiles marked `supported` are offered.

Adding a profile means adding its checklist, questions, dependency map, examples and tests;
until then the profile is not listed. Round 2 ships exactly one: `web-v1`.
"""

from dataclasses import dataclass
from typing import Literal

from app.domain.checklist import CHECKLIST_VERSION, FIELDS, ITEMS, FieldDef, ItemDef
from app.domain.ripple_web_v1 import ACTIVITIES, EDGES, RIPPLE_VERSION, Activity, Edge

ProfileId = Literal["web-v1"]
DEFAULT_PROFILE: ProfileId = "web-v1"


@dataclass(frozen=True)
class Profile:
    id: ProfileId
    label: str
    description: str
    checklist_version: str
    ripple_version: str
    fields: tuple[FieldDef, ...]
    items: tuple[ItemDef, ...]
    activities: tuple[Activity, ...]
    edges: tuple[Edge, ...]
    supported: bool


PROFILES: dict[str, Profile] = {
    "web-v1": Profile(
        id="web-v1",
        label="Website or small web app",
        description="Brochure sites, small shops, booking and portfolio sites, simple web apps.",
        checklist_version=CHECKLIST_VERSION,
        ripple_version=RIPPLE_VERSION,
        fields=FIELDS,
        items=ITEMS,
        activities=ACTIVITIES,
        edges=EDGES,
        supported=True,
    ),
}


def get_profile(profile_id: str = DEFAULT_PROFILE) -> Profile:
    profile = PROFILES.get(profile_id)
    if profile is None or not profile.supported:
        raise KeyError(profile_id)
    return profile
