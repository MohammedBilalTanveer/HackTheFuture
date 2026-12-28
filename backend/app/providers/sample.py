"""Labelled sample walkthrough: team-written candidates for the built-in sample texts only.

This is NOT an AI result. Responses carry mode="sample" and the UI labels them clearly. The
deterministic pipeline (verification, classification, readiness, questions) still runs.
"""

from app.schemas.candidates import Candidate, CandidateExtraction

SAMPLE_REQUEST = (
    "Hi, I run a small bakery called Rosie's Bakes and I need a modern website for my local "
    "customers. It should have a menu page, a gallery of our cakes and a contact form. "
    "Customers should be able to order cakes online and collect them in store, with payment "
    "on pickup, so no online payment gateway. Maybe add a blog later if the budget allows. "
    "We also cater weddings and corporate events. I'd like it live ASAP, ideally before "
    "14 February. I can send the photos and our logo, but I'm not sure who will write the "
    "text.\n\nThanks, Rosie"
)

SAMPLE_REPLY = (
    "Thanks for the questions! Please add the blog from the start. We definitely don't want "
    "online payment. The launch date is 10 February. My sister will write the page text. "
    "We no longer need the gallery."
)


def _c(
    item: str,
    text: str,
    quote: str,
    polarity: str = "included",
    modality: str = "asserted",
    vague: tuple[str, ...] = (),
) -> Candidate:
    return Candidate.model_validate(
        {
            "field_id": item.split(".")[0],
            "item_id": item,
            "text": text,
            "source_quote": quote,
            "reason": "Team-written sample candidate.",
            "vague_terms": list(vague),
            "polarity": polarity,
            "modality": modality,
        }
    )


_REQUEST_CANDIDATES = [
    _c(
        "deliverables.product",
        "Website for Rosie's Bakes bakery",
        "I run a small bakery called Rosie's Bakes and I need a modern website",
        vague=("modern",),
    ),
    _c("deliverables.audience", "Local customers", "for my local customers"),
    _c("design.style", "Modern look", "a modern website", modality="vague", vague=("modern",)),
    _c("features.pages", "Menu page", "a menu page"),
    _c("features.pages", "Gallery of cakes", "a gallery of our cakes"),
    _c("features.pages", "Contact form", "a contact form"),
    _c("features.core", "Customers can order cakes online", "order cakes online"),
    _c(
        "features.core",
        "Collect orders in store with payment on pickup",
        "collect them in store, with payment on pickup",
    ),
    _c(
        "design.constraints",
        "No online payment gateway",
        "no online payment gateway",
        polarity="excluded",
    ),
    _c(
        "features.later",
        "Blog, maybe later if budget allows",
        "Maybe add a blog later if the budget allows",
        modality="conditional",
    ),
    _c(
        "timeline.deadline",
        "Live as soon as possible, ideally before 14 February",
        "I'd like it live ASAP, ideally before 14 February",
        modality="conditional",
        vague=("ASAP",),
    ),
    _c(
        "responsibilities.media",
        "Client supplies photos and logo",
        "I can send the photos and our logo",
    ),
    _c(
        "responsibilities.content",
        "Unclear who writes the page text",
        "I'm not sure who will write the text",
        polarity="unknown",
        modality="conditional",
    ),
]

_REPLY_CANDIDATES = [
    _c("features.later", "Blog included from the start", "Please add the blog from the start"),
    _c(
        "design.constraints",
        "No online payment",
        "We definitely don't want online payment",
        polarity="excluded",
    ),
    _c("timeline.deadline", "Launch date 10 February", "The launch date is 10 February"),
    _c(
        "responsibilities.content",
        "Client's sister writes the page text",
        "My sister will write the page text",
    ),
    _c(
        "features.pages",
        "Gallery no longer needed",
        "We no longer need the gallery",
        polarity="excluded",
    ),
]

SAMPLES: dict[str, list[Candidate]] = {
    SAMPLE_REQUEST: _REQUEST_CANDIDATES,
    SAMPLE_REPLY: _REPLY_CANDIDATES,
}


class SampleProvider:
    name = "sample"

    def extract_candidates(self, text: str) -> CandidateExtraction:
        candidates = SAMPLES.get(text)
        if candidates is None:
            raise ValueError("Sample walkthrough only supports the built-in sample text.")
        return CandidateExtraction(candidates=[c.model_copy() for c in candidates])


def is_sample_text(text: str) -> bool:
    return text in SAMPLES
