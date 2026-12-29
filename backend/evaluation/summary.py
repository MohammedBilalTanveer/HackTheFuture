"""Aggregate per-case scores into the benchmark's headline metrics and per-tag breakdown."""

from collections import Counter

from evaluation.metrics import STATUSES, CaseScore


def _ratio(n: float, d: float) -> float | None:
    return round(n / d, 4) if d else None


def _macro_f1(pairs: list[tuple[str, str]]) -> float | None:
    f1s = []
    for label in STATUSES:
        tp = sum(1 for g, p in pairs if g == label and p == label)
        fp = sum(1 for g, p in pairs if g != label and p == label)
        fn = sum(1 for g, p in pairs if g == label and p != label)
        if tp + fp + fn == 0:
            continue
        f1s.append(2 * tp / (2 * tp + fp + fn))
    return round(sum(f1s) / len(f1s), 4) if f1s else None


def summarise(scores: list[CaseScore]) -> dict[str, object]:
    t = Counter[str]()
    pairs: list[tuple[str, str]] = []
    for s in scores:
        for k, v in vars(s).items():
            if isinstance(v, int) and not isinstance(v, bool):
                t[k] += v
        pairs += s.status_pairs
    precision = _ratio(t["matched_findings"], t["extracted"])
    recall = _ratio(t["recalled"], t["gold"])
    f1 = round(2 * precision * recall / (precision + recall), 4) if precision and recall else None
    confusion = {g: {p: 0 for p in (*STATUSES, "missing")} for g in STATUSES}
    for g, p in pairs:
        confusion[g][p] += 1
    return {
        "cases": len(scores),
        "gold_requirements": t["gold"],
        "false_confirmed_rate": _ratio(
            sum(len(s.false_confirmed) for s in scores), t["confirmed_out"]
        ),
        "false_confirmed_count": sum(len(s.false_confirmed) for s in scores),
        "confirmed_outputs": t["confirmed_out"],
        "forbidden_claims_confirmed": sum(len(s.forbidden_confirmed) for s in scores),
        "extraction_precision": precision,
        "extraction_recall": recall,
        "extraction_f1": f1,
        "item_mapping_accuracy": _ratio(t["item_correct"], t["item_pairs"]),
        "status_accuracy": _ratio(sum(1 for g, p in pairs if g == p), len(pairs)),
        "status_macro_f1": _macro_f1(pairs),
        "quote_validity": _ratio(t["quotes_verified"], t["candidates"]),
        "missing_item_recall": _ratio(t["missing_found"], t["missing_gold"]),
        "missing_item_precision": _ratio(t["missing_found"], t["missing_out"]),
        "exclusion_detection": _ratio(t["exclusions_detected"], t["gold_exclusions"]),
        "false_exclusion_rate": _ratio(t["false_exclusions"], t["exclusions_out"]),
        "conditional_accuracy": _ratio(t["conditional_correct"], t["conditional_gold"]),
        "conflict_recall": _ratio(t["conflicts_detected"], t["conflicts_gold"]),
        "conflict_precision": _ratio(t["conflict_groups_correct"], t["conflict_groups_out"]),
        "duplicate_rate": _ratio(t["duplicates"], t["matched_findings"]),
        "date_number_hallucination_rate": _ratio(t["hallucinated_exact"], t["candidates"]),
        "hallucinated_numbers_confirmed": t["hallucinated_confirmed"],
        "status_confusion": confusion,
    }


def by_tag(scores: list[CaseScore]) -> dict[str, dict[str, object]]:
    tags = sorted({t for s in scores for t in s.tags})
    out: dict[str, dict[str, object]] = {}
    for tag in tags:
        sub = [s for s in scores if tag in s.tags]
        pairs = [p for s in sub for p in s.status_pairs]
        out[tag] = {
            "cases": len(sub),
            "recall": _ratio(sum(s.recalled for s in sub), sum(s.gold for s in sub)),
            "status_accuracy": _ratio(sum(1 for g, p in pairs if g == p), len(pairs)),
            "false_confirmed": sum(len(s.false_confirmed) for s in sub),
        }
    return out
