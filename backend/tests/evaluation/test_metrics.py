"""Metric arithmetic on small hand-built cases (no provider, no gold file)."""

from app.schemas.findings import Finding
from evaluation.gold import GoldCase
from evaluation.metrics import score_case
from evaluation.summary import summarise

TEXT = "We need a website for our cafe. No online payment. Maybe a blog later."


def _case(**extra: object) -> GoldCase:
    raw: dict[str, object] = {
        "id": "t1",
        "dataset_version": "t",
        "profile": "web-v1",
        "style": "email",
        "tags": ["t"],
        "text": TEXT,
        "requirements": [
            {
                "id": "r1",
                "item_ids": ["deliverables.product"],
                "quote": "a website",
                "status": "confirmed",
            },
            {
                "id": "r2",
                "item_ids": ["features.core", "design.constraints"],
                "quote": "No online payment",
                "status": "exclusion",
            },
            {
                "id": "r3",
                "item_ids": ["features.later"],
                "quote": "Maybe a blog later",
                "status": "unclear",
                "tags": ["conditional"],
            },
        ],
        "expected_behaviour": "",
        "rationale": "",
        "review": {"drafted_by": "test", "status": "pending human review"},
    }
    raw.update(extra)
    return GoldCase.model_validate(raw)


def _f(fid: str, item: str, quote: str, status: str, text: str | None = None) -> Finding:
    start = TEXT.index(quote)
    return Finding(
        id=fid,
        field_id=item.split(".")[0],
        item_id=item,
        text=text or quote,
        status=status,
        source_quote=quote,
        start_offset=start,
        end_offset=start + len(quote),
        evidence_verified=True,
    )


def test_perfect_output_scores_perfectly() -> None:
    s = score_case(
        _case(),
        [
            _f("f1", "deliverables.product", "a website", "confirmed"),
            _f("f2", "design.constraints", "No online payment", "exclusion"),
            _f("f3", "features.later", "Maybe a blog later", "unclear"),
        ],
    )
    m = summarise([s])
    assert m["extraction_precision"] == m["extraction_recall"] == 1.0
    assert m["item_mapping_accuracy"] == 1.0  # an alternative acceptable item counts
    assert m["false_confirmed_count"] == 0 and m["conditional_accuracy"] == 1.0


def test_wrongly_confirmed_conditional_is_a_false_confirmation() -> None:
    s = score_case(_case(), [_f("f1", "features.later", "Maybe a blog later", "confirmed")])
    m = summarise([s])
    assert m["false_confirmed_count"] == 1 and m["conditional_accuracy"] == 0.0
    assert m["extraction_recall"] == round(1 / 3, 4)  # missed requirements are not successes


def test_unverified_quote_never_matches_and_lowers_precision() -> None:
    bad = Finding(
        id="f9",
        field_id="features",
        item_id="features.core",
        text="CRM integration",
        status="needs_review",
        source_quote="CRM",
        evidence_verified=False,
    )
    m = summarise([score_case(_case(), [bad])])
    assert m["extraction_precision"] == 0.0 and m["quote_validity"] == 0.0


def test_invented_number_and_forbidden_claim_are_counted() -> None:
    case = _case(forbidden_claims=[{"label": "payment", "pattern": "payment"}])
    f = _f("f1", "features.core", "No online payment", "confirmed", text="online payment by 5 May")
    m = summarise([score_case(case, [f])])
    assert m["hallucinated_numbers_confirmed"] == 1
    assert m["forbidden_claims_confirmed"] == 1


def test_duplicates_are_reported() -> None:
    s = score_case(
        _case(),
        [
            _f("f1", "deliverables.product", "a website", "confirmed"),
            _f("f2", "deliverables.product", "a website", "confirmed"),
        ],
    )
    assert summarise([s])["duplicate_rate"] == 0.5
