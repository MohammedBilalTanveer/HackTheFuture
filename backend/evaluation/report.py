"""Human-readable Markdown for a benchmark report (the JSON next to it is the full record)."""

from typing import Any

_ROWS = [
    ("false_confirmed_count", "False-confirmed findings (count)"),
    ("false_confirmed_rate", "False-confirmed rate (÷ all Confirmed outputs)"),
    ("forbidden_claims_confirmed", "Planted unsupported claims that became Confirmed"),
    ("hallucinated_numbers_confirmed", "Invented dates/numbers that became Confirmed"),
    ("extraction_precision", "Extraction precision"),
    ("extraction_recall", "Extraction recall"),
    ("extraction_f1", "Extraction F1"),
    ("item_mapping_accuracy", "Checklist item mapping accuracy"),
    ("status_accuracy", "Status accuracy"),
    ("status_macro_f1", "Status macro F1"),
    ("quote_validity", "Exact quote validity (candidate quotes found)"),
    ("missing_item_recall", "Missing-item recall"),
    ("missing_item_precision", "Missing-item precision"),
    ("exclusion_detection", "Exclusion detection"),
    ("false_exclusion_rate", "False-exclusion rate"),
    ("conditional_accuracy", "Conditional requirements kept Unclear"),
    ("conflict_recall", "Conflict recall"),
    ("conflict_precision", "Conflict precision"),
    ("duplicate_rate", "Duplicate extraction rate"),
    ("date_number_hallucination_rate", "Date/number hallucination rate (candidates)"),
    ("provider_failure_rate", "Provider failure rate"),
    ("latency_ms_median", "Latency median (ms)"),
    ("latency_ms_p95", "Latency p95 (ms)"),
]


def _fmt(v: Any) -> str:
    if v is None:
        return "n/a"
    if isinstance(v, float):
        return f"{v:.3f}"
    return str(v)


def markdown(report: dict[str, Any]) -> str:
    run, s = report["run"], report["summary"]
    lines = [
        f"# Benchmark report — {run['source']}",
        "",
        f"- Model: {run['model']}",
        f"- Dataset: `{run['dataset']}` ({run['dataset_version']}), "
        f"{s['cases']} of {s['attempted']} cases scored, "
        f"{s['gold_requirements']} gold requirements",
        f"- Prompt version: `{run['prompt_version']}` · Run (UTC): {run['timestamp_utc']}",
        "- Gold labels: drafted by the team's assistant, pending independent human review.",
        "",
        "| Metric | Value |",
        "|---|---|",
    ]
    lines += [f"| {label} | {_fmt(s.get(key))} |" for key, label in _ROWS]
    lines += ["", "## Status confusion (rows: gold, columns: system)", ""]
    cols = ["confirmed", "unclear", "exclusion", "needs_review", "missing"]
    lines += ["| gold \\ system | " + " | ".join(cols) + " |", "|---" * (len(cols) + 1) + "|"]
    for g, row in s["status_confusion"].items():
        lines.append(f"| {g} | " + " | ".join(str(row[c]) for c in cols) + " |")
    lines += [
        "",
        "## By category",
        "",
        "| Tag | Cases | Recall | Status accuracy | False-confirmed |",
        "|---|---|---|---|---|",
    ]
    for tag, t in report["by_tag"].items():
        lines.append(
            f"| {tag} | {t['cases']} | {_fmt(t['recall'])} | {_fmt(t['status_accuracy'])} | "
            f"{t['false_confirmed']} |"
        )
    problems = [c for c in report["cases"] if c["false_confirmed"] or c["status_mismatches"]]
    if problems:
        lines += ["", "## Cases to inspect", ""]
        for c in problems:
            mism = ", ".join(f"{g}→{p}" for g, p in c["status_mismatches"])
            fc = "; ".join(c["false_confirmed"])
            lines.append(
                f"- `{c['id']}` recall {c['recall']}"
                + (f" · status {mism}" if mism else "")
                + (f" · **false-confirmed:** {fc}" if fc else "")
            )
    if s.get("errors"):
        lines += ["", "## Provider errors", ""]
        lines += [f"- `{k}`: {v}" for k, v in s["errors"].items()]
    lines += [
        "",
        "A finite benchmark cannot prove zero false confirmations in real use. Quote matches "
        "prove where a statement came from, not that it was interpreted correctly.",
        "",
    ]
    return "\n".join(lines)
