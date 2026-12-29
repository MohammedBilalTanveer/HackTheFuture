# Benchmark report — api-openai

- Model: as configured at https://hackthefuture-ds6l.onrender.com
- Dataset: `web-v1.jsonl` (web-v1.2026-12-29), 37 of 38 cases scored, 189 gold requirements
- Prompt version: `b2937f2ee672` · Run (UTC): 20261229T133630Z
- Gold labels: drafted by the team's assistant, pending independent human review.

| Metric | Value |
|---|---|
| False-confirmed findings (count) | 3 |
| False-confirmed rate (÷ all Confirmed outputs) | 0.021 |
| Planted unsupported claims that became Confirmed | 0 |
| Invented dates/numbers that became Confirmed | 0 |
| Extraction precision | 0.995 |
| Extraction recall | 0.931 |
| Extraction F1 | 0.962 |
| Checklist item mapping accuracy | 0.972 |
| Status accuracy | 0.881 |
| Status macro F1 | 0.675 |
| Exact quote validity (candidate quotes found) | 1.000 |
| Missing-item recall | 0.977 |
| Missing-item precision | 0.919 |
| Exclusion detection | 0.636 |
| False-exclusion rate | 0.182 |
| Conditional requirements kept Unclear | 0.833 |
| Conflict recall | 0.333 |
| Conflict precision | 0.250 |
| Duplicate extraction rate | 0.093 |
| Date/number hallucination rate (candidates) | 0.000 |
| Provider failure rate | 0.026 |
| Latency median (ms) | 7083 |
| Latency p95 (ms) | 8890 |

## Status confusion (rows: gold, columns: system)

| gold \ system | confirmed | unclear | exclusion | needs_review | missing |
|---|---|---|---|---|---|
| confirmed | 131 | 1 | 0 | 7 | 0 |
| unclear | 0 | 15 | 1 | 6 | 0 |
| exclusion | 0 | 0 | 7 | 2 | 0 |
| needs_review | 3 | 0 | 1 | 2 | 0 |

## By category

| Tag | Cases | Recall | Status accuracy | False-confirmed |
|---|---|---|---|---|
| acceptance | 1 | 1.000 | 0.857 | 0 |
| adversarial | 5 | 0.850 | 0.824 | 0 |
| ambiguous_deliverable | 1 | 1.000 | 0.250 | 0 |
| assets | 2 | 1.000 | 0.923 | 0 |
| budget | 1 | 1.000 | 1.000 | 0 |
| clear | 2 | 1.000 | 1.000 | 0 |
| conditional | 2 | 0.917 | 1.000 | 0 |
| conditional_removal | 1 | 1.000 | 0.800 | 0 |
| constraints | 3 | 0.950 | 0.947 | 0 |
| content_ownership | 1 | 1.000 | 0.800 | 0 |
| contradictory_deadline | 1 | 1.000 | 1.000 | 0 |
| contradictory_feature | 2 | 1.000 | 0.500 | 3 |
| dates_quantities | 3 | 0.800 | 1.000 | 0 |
| design_reference | 1 | 1.000 | 1.000 | 0 |
| exclusion | 4 | 0.826 | 0.947 | 0 |
| fake_tag | 1 | 1.000 | 1.000 | 0 |
| future_feature | 3 | 0.938 | 1.000 | 0 |
| general | 1 | 1.000 | 0.800 | 0 |
| minimal | 2 | 0.833 | 1.000 | 0 |
| missing_acceptance | 2 | 0.909 | 0.900 | 0 |
| missing_deadline | 1 | 0.750 | 1.000 | 0 |
| missing_style | 1 | 1.000 | 1.000 | 0 |
| mixed_language_unsupported | 1 | 1.000 | 0.750 | 0 |
| mixed_polarity | 1 | 1.000 | 0.667 | 0 |
| multi_requirement | 2 | 0.857 | 1.000 | 0 |
| negation | 3 | 0.833 | 0.800 | 0 |
| negation_idiom | 1 | 0.800 | 1.000 | 0 |
| out_of_scope | 1 | 1.000 | 1.000 | 0 |
| payment_booking | 2 | 0.846 | 1.000 | 0 |
| payments | 1 | 1.000 | 0.600 | 1 |
| prompt_injection | 3 | 0.769 | 0.900 | 0 |
| quantity_price | 1 | 0.833 | 1.000 | 0 |
| question_intent | 1 | 1.000 | 0.750 | 0 |
| repeated_phrase | 1 | 1.000 | 1.000 | 0 |
| responsibilities | 4 | 1.000 | 0.880 | 0 |
| scope | 1 | 1.000 | 0.333 | 2 |
| style | 1 | 1.000 | 1.000 | 0 |
| undecided | 1 | 1.000 | 0.800 | 0 |
| unsupported_assumption | 1 | 0.833 | 0.800 | 0 |
| unsupported_budget | 1 | 0.714 | 0.800 | 0 |
| unsupported_deadline | 1 | 1.000 | 1.000 | 0 |
| unsupported_numbers | 1 | 0.750 | 1.000 | 0 |
| unsupported_paraphrase | 1 | 1.000 | 0.500 | 0 |
| vague | 2 | 1.000 | 0.909 | 0 |
| workflow | 1 | 0.833 | 1.000 | 0 |

## Cases to inspect

- `web-007` recall 5/5 · status needs_review→exclusion, needs_review→confirmed · **false-confirmed:** Customers should pay by card online when ordering cakes.
- `web-008` recall 5/5 · status unclear→needs_review
- `web-011` recall 5/7 · status unclear→needs_review
- `web-015` recall 6/6 · status exclusion→needs_review, confirmed→needs_review
- `web-016` recall 5/5 · status unclear→exclusion
- `web-017` recall 4/4 · status unclear→needs_review, unclear→needs_review, confirmed→needs_review
- `web-023` recall 4/4 · status unclear→needs_review
- `web-025` recall 7/7 · status confirmed→unclear
- `web-026` recall 5/5 · status confirmed→needs_review
- `web-029` recall 5/5 · status unclear→needs_review
- `web-033` recall 4/4 · status confirmed→needs_review, confirmed→needs_review
- `web-034` recall 4/4 · status exclusion→needs_review
- `web-036` recall 3/3 · status needs_review→confirmed, needs_review→confirmed · **false-confirmed:** Build a one-page website.; Provide separate pages for weddings, portraits, and events.
- `web-037` recall 7/7 · status confirmed→needs_review
- `web-038` recall 5/6 · status confirmed→needs_review

## Provider errors

- `web-020`: provider_timeout

A finite benchmark cannot prove zero false confirmations in real use. Quote matches prove where a statement came from, not that it was interpreted correctly.
