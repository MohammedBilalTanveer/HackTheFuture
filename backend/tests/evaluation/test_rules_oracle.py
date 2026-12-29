"""Offline regression gate: the deterministic rules on the gold dataset (no provider, no keys).

The oracle feeds the gold quotes as candidates with modality "asserted", so conditional and
vague handling comes from the rules alone. Thresholds are the measured baseline; a rule change
that confirms an unsupported statement fails here.
"""

from evaluation.gold import load
from evaluation.run import evaluate
from evaluation.sources import run_oracle


def test_rules_never_confirm_what_the_gold_says_is_not_confirmed() -> None:
    cases = load()
    report, _ = evaluate(cases, run_oracle(cases))
    s = report["summary"]
    assert isinstance(s, dict)
    assert s["false_confirmed_count"] == 0
    assert s["forbidden_claims_confirmed"] == 0
    assert s["hallucinated_numbers_confirmed"] == 0
    assert s["conditional_accuracy"] == 1.0
    assert s["false_exclusion_rate"] == 0.0
    assert s["missing_item_recall"] == 1.0
    # 0.96, not higher: the Hinglish case (web-034) is labelled as a bilingual reader would,
    # but the English-only rules deliberately send that wording to Needs review.
    assert s["status_accuracy"] >= 0.96
