# Benchmark report — api-gemini

- Model: as configured at https://hackthefuture-ds6l.onrender.com
- Dataset: `web-v1.jsonl` (web-v1.2026-12-29), 2 of 2 cases scored, 12 gold requirements
- Prompt version: `b2937f2ee672` · Run (UTC): 20261229T132508Z
- Gold labels: drafted by the team's assistant, pending independent human review.

| Metric | Value |
|---|---|
| False-confirmed findings (count) | 0 |
| False-confirmed rate (÷ all Confirmed outputs) | 0.000 |
| Planted unsupported claims that became Confirmed | 0 |
| Invented dates/numbers that became Confirmed | 0 |
| Extraction precision | 1.000 |
| Extraction recall | 0.833 |
| Extraction F1 | 0.909 |
| Checklist item mapping accuracy | 1.000 |
| Status accuracy | 0.800 |
| Status macro F1 | 0.444 |
| Exact quote validity (candidate quotes found) | 1.000 |
| Missing-item recall | 1.000 |
| Missing-item precision | 0.750 |
| Exclusion detection | n/a |
| False-exclusion rate | n/a |
| Conditional requirements kept Unclear | n/a |
| Conflict recall | n/a |
| Conflict precision | n/a |
| Duplicate extraction rate | 0.231 |
| Date/number hallucination rate (candidates) | 0.000 |
| Provider failure rate | 0.000 |
| Latency median (ms) | 3945 |
| Latency p95 (ms) | 2056 |

## Status confusion (rows: gold, columns: system)

| gold \ system | confirmed | unclear | exclusion | needs_review | missing |
|---|---|---|---|---|---|
| confirmed | 8 | 0 | 0 | 2 | 0 |
| unclear | 0 | 0 | 0 | 0 | 0 |
| exclusion | 0 | 0 | 0 | 0 | 0 |
| needs_review | 0 | 0 | 0 | 0 | 0 |

## By category

| Tag | Cases | Recall | Status accuracy | False-confirmed |
|---|---|---|---|---|
| clear | 1 | 0.875 | 0.714 | 0 |
| minimal | 1 | 0.750 | 1.000 | 0 |
| missing_acceptance | 1 | 0.750 | 1.000 | 0 |
| missing_deadline | 1 | 0.750 | 1.000 | 0 |
| missing_style | 1 | 0.875 | 0.714 | 0 |
| responsibilities | 1 | 0.875 | 0.714 | 0 |

## Cases to inspect

- `web-001` recall 7/8 · status confirmed→needs_review, confirmed→needs_review

A finite benchmark cannot prove zero false confirmations in real use. Quote matches prove where a statement came from, not that it was interpreted correctly.
