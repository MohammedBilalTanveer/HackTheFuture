"""Adversarial-suite helpers: run a faulty candidate through the pipeline; never confirmed."""

from app.schemas.candidates import CandidateExtraction
from app.services.pipeline import analyse
from tests.conftest import cand


def run(text: str, *candidates: object) -> dict[str, str]:
    result = analyse(text, CandidateExtraction(candidates=list(candidates)), "test")  # type: ignore[arg-type]
    statuses = {f.text: f.status for f in result.findings if f.id.startswith("f")}
    brief = result.brief.text
    for claim, status in statuses.items():
        if status != "confirmed":
            assert claim not in brief, f"non-confirmed claim reached the brief: {claim}"
    return statuses


def never_confirmed(text: str, claim: str, quote: str, item: str, **kw: str) -> str:
    status = run(text, cand(item, claim, quote, **kw))[claim]
    assert status != "confirmed", f"{claim!r} became Confirmed"
    return status
