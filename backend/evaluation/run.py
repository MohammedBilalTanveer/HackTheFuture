"""Benchmark CLI. Examples (from backend/):

    python -m evaluation.run --source rules-oracle
    python -m evaluation.run --source gemini            # needs GEMINI_API_KEY
    python -m evaluation.run --source openai            # needs OPENAI_API_KEY
    python -m evaluation.run --source stored --raw evaluation/results/<run>/raw.jsonl
    python -m evaluation.run --source api --api https://<backend> --provider gemini --delay 13

Writes a JSON + Markdown report to evaluation/reports/ and, for live runs, the raw candidate
output to evaluation/results/<run>/ (git-ignored). Never writes to a database.
"""

import argparse
import json
import statistics
from collections.abc import Iterable
from datetime import UTC, datetime
from pathlib import Path

from app.core.config import get_settings
from app.providers.prompt import SYSTEM_INSTRUCTION
from evaluation.gold import DATASETS, GoldCase, load
from evaluation.metrics import score_case
from evaluation.report import markdown
from evaluation.sources import CaseRun, run_api, run_oracle, run_provider, run_stored
from evaluation.summary import by_tag, summarise

HERE = Path(__file__).parent


def prompt_version() -> str:
    import hashlib

    return hashlib.sha256(SYSTEM_INSTRUCTION.encode()).hexdigest()[:12]


def evaluate(
    cases: list[GoldCase], runs: Iterable[CaseRun]
) -> tuple[dict[str, object], list[CaseRun]]:
    by_id = {c.id: c for c in cases}
    done = list(runs)
    ok = [r for r in done if r.error is None]
    scores = [score_case(by_id[r.case_id], r.findings) for r in ok]
    latencies = sorted(r.latency_ms for r in ok if r.latency_ms is not None)
    summary = summarise(scores)
    summary["attempted"] = len(done)
    summary["provider_failure_rate"] = round((len(done) - len(ok)) / len(done), 4) if done else None
    summary["errors"] = {r.case_id: r.error for r in done if r.error}
    if latencies:
        summary["latency_ms_median"] = round(statistics.median(latencies))
        summary["latency_ms_p95"] = round(latencies[max(0, int(len(latencies) * 0.95) - 1)])
    report: dict[str, object] = {
        "summary": summary,
        "by_tag": by_tag(scores),
        "cases": [
            {
                "id": s.case_id,
                "recall": f"{s.recalled}/{s.gold}",
                "false_confirmed": s.false_confirmed,
                "forbidden_confirmed": s.forbidden_confirmed,
                "status_mismatches": [p for p in s.status_pairs if p[0] != p[1]],
            }
            for s in scores
        ],
    }
    return report, done


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument(
        "--source", required=True, choices=["rules-oracle", "gemini", "openai", "stored", "api"]
    )
    ap.add_argument("--dataset", default=str(DATASETS / "web-v1.jsonl"))
    ap.add_argument("--raw", help="raw.jsonl from an earlier live run (--source stored)")
    ap.add_argument("--label", help="report name for --source stored (default: stored)")
    ap.add_argument("--api", help="deployed backend URL (--source api)")
    ap.add_argument("--provider", choices=["gemini", "openai"], help="provider for --source api")
    ap.add_argument("--delay", type=float, default=13.0, help="seconds between API requests")
    ap.add_argument("--limit", type=int, help="only the first N cases")
    ap.add_argument("--out", default=str(HERE / "reports"))
    args = ap.parse_args(argv)

    cases = load(args.dataset)[: args.limit]
    settings = get_settings()
    if args.source == "rules-oracle":
        runs, label, model = run_oracle(cases), "rules-oracle", "none (gold quotes)"
    elif args.source in ("gemini", "openai"):
        runs, label, model = (
            run_provider(cases, args.source),
            args.source,
            settings.model_for(args.source),
        )
    elif args.source == "stored":
        if not args.raw:
            ap.error("--raw is required for --source stored")
        label = args.label or "stored"
        runs, model = run_stored(cases, Path(args.raw)), f"replay of {Path(args.raw).parent.name}"
    else:
        if not (args.api and args.provider):
            ap.error("--api and --provider are required for --source api")
        runs = run_api(cases, args.api, args.provider, args.delay)
        label, model = f"api-{args.provider}", f"as configured at {args.api}"

    report, done = evaluate(cases, runs)
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    report["run"] = {
        "source": label,
        "model": model,
        "dataset": Path(args.dataset).name,
        "dataset_version": cases[0].dataset_version if cases else None,
        "prompt_version": prompt_version(),
        "timestamp_utc": stamp,
    }
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{label}.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n")
    (out / f"{label}.md").write_text(markdown(report))
    if any(r.raw is not None for r in done) and args.source != "rules-oracle":
        raw_dir = HERE / "results" / f"{label}-{stamp}"
        raw_dir.mkdir(parents=True, exist_ok=True)
        with (raw_dir / "raw.jsonl").open("w", encoding="utf-8") as f:
            for r in done:
                row = {
                    "case_id": r.case_id,
                    "raw": r.raw,
                    "error": r.error,
                    "latency_ms": r.latency_ms,
                }
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
    s = report["summary"]
    assert isinstance(s, dict)
    print(
        f"{label}: {s['cases']} cases scored, false-confirmed {s['false_confirmed_count']}, "
        f"precision {s['extraction_precision']}, recall {s['extraction_recall']}, "
        f"status accuracy {s['status_accuracy']} -> {out / (label + '.md')}"
    )


if __name__ == "__main__":
    main()
