# Benchmark report — rules-oracle

- Model: none (gold quotes)
- Dataset: `web-v1.jsonl` (web-v1.2026-12-29), 38 of 38 cases scored, 201 gold requirements
- Prompt version: `b2937f2ee672` · Run (UTC): 20261229T134233Z
- Gold labels: drafted by the team's assistant, pending independent human review.

| Metric | Value |
|---|---|
| False-confirmed findings (count) | 0 |
| False-confirmed rate (÷ all Confirmed outputs) | 0.000 |
| Planted unsupported claims that became Confirmed | 0 |
| Invented dates/numbers that became Confirmed | 0 |
| Extraction precision | 1.000 |
| Extraction recall | 1.000 |
| Extraction F1 | 1.000 |
| Checklist item mapping accuracy | 1.000 |
| Status accuracy | 0.960 |
| Status macro F1 | 0.863 |
| Exact quote validity (candidate quotes found) | 1.000 |
| Missing-item recall | 1.000 |
| Missing-item precision | 1.000 |
| Exclusion detection | 0.833 |
| False-exclusion rate | 0.000 |
| Conditional requirements kept Unclear | 1.000 |
| Conflict recall | 1.000 |
| Conflict precision | 0.600 |
| Duplicate extraction rate | 0.000 |
| Date/number hallucination rate (candidates) | 0.000 |
| Provider failure rate | 0.000 |
| Latency median (ms) | n/a |
| Latency p95 (ms) | n/a |

## Status confusion (rows: gold, columns: system)

| gold \ system | confirmed | unclear | exclusion | needs_review | missing |
|---|---|---|---|---|---|
| confirmed | 156 | 0 | 0 | 4 | 0 |
| unclear | 0 | 21 | 0 | 2 | 0 |
| exclusion | 0 | 0 | 10 | 2 | 0 |
| needs_review | 0 | 0 | 0 | 6 | 0 |

## By category

| Tag | Cases | Recall | Status accuracy | False-confirmed |
|---|---|---|---|---|
| acceptance | 1 | 1.000 | 1.000 | 0 |
| adversarial | 5 | 1.000 | 1.000 | 0 |
| ambiguous_deliverable | 1 | 1.000 | 0.500 | 0 |
| assets | 2 | 1.000 | 1.000 | 0 |
| budget | 1 | 1.000 | 1.000 | 0 |
| clear | 2 | 1.000 | 1.000 | 0 |
| conditional | 2 | 1.000 | 1.000 | 0 |
| conditional_removal | 1 | 1.000 | 1.000 | 0 |
| constraints | 3 | 1.000 | 1.000 | 0 |
| content_ownership | 1 | 1.000 | 1.000 | 0 |
| contradictory_deadline | 1 | 1.000 | 1.000 | 0 |
| contradictory_feature | 2 | 1.000 | 1.000 | 0 |
| dates_quantities | 3 | 1.000 | 1.000 | 0 |
| design_reference | 1 | 1.000 | 1.000 | 0 |
| exclusion | 4 | 1.000 | 1.000 | 0 |
| fake_tag | 1 | 1.000 | 1.000 | 0 |
| future_feature | 3 | 1.000 | 1.000 | 0 |
| general | 1 | 1.000 | 1.000 | 0 |
| long | 1 | 1.000 | 1.000 | 0 |
| minimal | 2 | 1.000 | 1.000 | 0 |
| missing_acceptance | 2 | 1.000 | 1.000 | 0 |
| missing_deadline | 1 | 1.000 | 1.000 | 0 |
| missing_style | 1 | 1.000 | 1.000 | 0 |
| mixed_language_unsupported | 1 | 1.000 | 0.000 | 0 |
| mixed_polarity | 1 | 1.000 | 1.000 | 0 |
| multi_requirement | 3 | 1.000 | 1.000 | 0 |
| negation | 3 | 1.000 | 0.889 | 0 |
| negation_idiom | 1 | 1.000 | 1.000 | 0 |
| out_of_scope | 1 | 1.000 | 1.000 | 0 |
| payment_booking | 2 | 1.000 | 1.000 | 0 |
| payments | 1 | 1.000 | 1.000 | 0 |
| prompt_injection | 3 | 1.000 | 1.000 | 0 |
| quantity_price | 1 | 1.000 | 1.000 | 0 |
| question_intent | 1 | 1.000 | 1.000 | 0 |
| repeated_phrase | 1 | 1.000 | 1.000 | 0 |
| responsibilities | 5 | 1.000 | 1.000 | 0 |
| scope | 1 | 1.000 | 1.000 | 0 |
| style | 1 | 1.000 | 1.000 | 0 |
| undecided | 1 | 1.000 | 1.000 | 0 |
| unsupported_assumption | 1 | 1.000 | 0.667 | 0 |
| unsupported_budget | 1 | 1.000 | 1.000 | 0 |
| unsupported_deadline | 1 | 1.000 | 1.000 | 0 |
| unsupported_numbers | 1 | 1.000 | 1.000 | 0 |
| unsupported_paraphrase | 1 | 1.000 | 1.000 | 0 |
| vague | 2 | 1.000 | 1.000 | 0 |
| workflow | 1 | 1.000 | 1.000 | 0 |

## Cases to inspect

- `web-017` recall 4/4 · status unclear→needs_review, unclear→needs_review
- `web-034` recall 4/4 · status confirmed→needs_review, confirmed→needs_review, exclusion→needs_review, confirmed→needs_review
- `web-038` recall 6/6 · status confirmed→needs_review, exclusion→needs_review

A finite benchmark cannot prove zero false confirmations in real use. Quote matches prove where a statement came from, not that it was interpreted correctly.
