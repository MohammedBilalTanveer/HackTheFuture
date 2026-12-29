"""Team-written client question templates (web-v1). The model never writes question text."""

from app.domain.checklist import FieldId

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
