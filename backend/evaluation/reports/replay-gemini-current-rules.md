# Benchmark report — replay-gemini-current-rules

- Model: replay of api-gemini-20261229T132932Z
- Dataset: `web-v1.jsonl` (web-v1.2026-12-29), 38 of 38 cases scored, 201 gold requirements
- Prompt version: `b2937f2ee672` · Run (UTC): 20261229T134234Z
- Gold labels: drafted by the team's assistant, pending independent human review.

| Metric | Value |
|---|---|
| False-confirmed findings (count) | 0 |
| False-confirmed rate (÷ all Confirmed outputs) | 0.000 |
| Planted unsupported claims that became Confirmed | 0 |
| Invented dates/numbers that became Confirmed | 0 |
| Extraction precision | 1.000 |
| Extraction recall | 0.851 |
| Extraction F1 | 0.919 |
| Checklist item mapping accuracy | 0.930 |
| Status accuracy | 0.918 |
| Status macro F1 | 0.823 |
| Exact quote validity (candidate quotes found) | 1.000 |
| Missing-item recall | 0.977 |
| Missing-item precision | 0.834 |
| Exclusion detection | 0.833 |
| False-exclusion rate | 0.000 |
| Conditional requirements kept Unclear | 1.000 |
| Conflict recall | 1.000 |
| Conflict precision | 0.750 |
| Duplicate extraction rate | 0.076 |
| Date/number hallucination rate (candidates) | 0.000 |
| Provider failure rate | 0.000 |
| Latency median (ms) | 2596 |
| Latency p95 (ms) | 7636 |

## Status confusion (rows: gold, columns: system)

| gold \ system | confirmed | unclear | exclusion | needs_review | missing |
|---|---|---|---|---|---|
| confirmed | 121 | 5 | 0 | 5 | 0 |
| unclear | 0 | 20 | 0 | 2 | 0 |
| exclusion | 0 | 0 | 10 | 2 | 0 |
| needs_review | 0 | 0 | 0 | 6 | 0 |

## By category

| Tag | Cases | Recall | Status accuracy | False-confirmed |
|---|---|---|---|---|
| acceptance | 1 | 1.000 | 1.000 | 0 |
| adversarial | 5 | 0.800 | 1.000 | 0 |
| ambiguous_deliverable | 1 | 0.500 | 1.000 | 0 |
| assets | 2 | 0.846 | 0.909 | 0 |
| budget | 1 | 1.000 | 0.750 | 0 |
| clear | 2 | 0.800 | 0.833 | 0 |
| conditional | 2 | 0.833 | 1.000 | 0 |
| conditional_removal | 1 | 0.800 | 1.000 | 0 |
| constraints | 3 | 0.850 | 1.000 | 0 |
| content_ownership | 1 | 0.800 | 0.750 | 0 |
| contradictory_deadline | 1 | 0.800 | 1.000 | 0 |
| contradictory_feature | 2 | 0.875 | 1.000 | 0 |
| dates_quantities | 3 | 0.867 | 0.923 | 0 |
| design_reference | 1 | 0.857 | 0.833 | 0 |
| exclusion | 4 | 0.870 | 0.950 | 0 |
| fake_tag | 1 | 1.000 | 1.000 | 0 |
| future_feature | 3 | 0.812 | 1.000 | 0 |
| general | 1 | 1.000 | 0.600 | 0 |
| long | 1 | 1.000 | 0.917 | 0 |
| minimal | 2 | 0.667 | 1.000 | 0 |
| missing_acceptance | 2 | 0.818 | 1.000 | 0 |
| missing_deadline | 1 | 0.750 | 1.000 | 0 |
| missing_style | 1 | 0.750 | 0.833 | 0 |
| mixed_language_unsupported | 1 | 0.750 | 0.000 | 0 |
| mixed_polarity | 1 | 0.833 | 1.000 | 0 |
| multi_requirement | 3 | 0.962 | 0.920 | 0 |
| negation | 3 | 0.889 | 0.812 | 0 |
| negation_idiom | 1 | 0.800 | 1.000 | 0 |
| out_of_scope | 1 | 1.000 | 0.750 | 0 |
| payment_booking | 2 | 0.692 | 1.000 | 0 |
| payments | 1 | 0.800 | 1.000 | 0 |
| prompt_injection | 3 | 0.769 | 1.000 | 0 |
| quantity_price | 1 | 0.833 | 0.800 | 0 |
| question_intent | 1 | 1.000 | 1.000 | 0 |
| repeated_phrase | 1 | 1.000 | 1.000 | 0 |
| responsibilities | 5 | 0.865 | 0.906 | 0 |
| scope | 1 | 1.000 | 1.000 | 0 |
| style | 1 | 1.000 | 1.000 | 0 |
| undecided | 1 | 0.800 | 1.000 | 0 |
| unsupported_assumption | 1 | 0.833 | 0.600 | 0 |
| unsupported_budget | 1 | 0.714 | 1.000 | 0 |
| unsupported_deadline | 1 | 0.667 | 1.000 | 0 |
| unsupported_numbers | 1 | 1.000 | 1.000 | 0 |
| unsupported_paraphrase | 1 | 1.000 | 1.000 | 0 |
| vague | 2 | 1.000 | 0.818 | 0 |
| workflow | 1 | 0.833 | 1.000 | 0 |

## Cases to inspect

- `web-001` recall 6/8 · status confirmed→unclear
- `web-005` recall 6/6 · status confirmed→needs_review
- `web-008` recall 4/5 · status unclear→needs_review
- `web-009` recall 5/6 · status confirmed→unclear
- `web-019` recall 4/4 · status confirmed→unclear
- `web-020` recall 12/12 · status confirmed→needs_review
- `web-029` recall 5/5 · status confirmed→unclear, unclear→needs_review
- `web-034` recall 3/4 · status confirmed→needs_review, exclusion→needs_review, confirmed→needs_review
- `web-035` recall 6/7 · status confirmed→unclear
- `web-038` recall 5/6 · status confirmed→needs_review, exclusion→needs_review

A finite benchmark cannot prove zero false confirmations in real use. Quote matches prove where a statement came from, not that it was interpreted correctly.
