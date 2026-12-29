# AI evaluation benchmark

How accurately does BriefReady turn a client request into findings, and how often does it
confirm something the client did not say? This benchmark measures that separately for Gemini
and OpenAI on the same hand-labelled requests.

## Results (29 Dec 2026)

**Live runs** went through the deployed API (`hackthefuture-ds6l.onrender.com`) with the rules
deployed at that time (commit `53a6365`). **Replays** re-score the same saved provider outputs
with today's rules, with no new provider calls.

| Metric | Gemini live | OpenAI live | Gemini replay | OpenAI replay | Rules oracle |
|---|---|---|---|---|---|
| Cases scored | 38 / 38 | 37 / 38 ¹ | 38 / 38 | 37 / 38 | 38 / 38 |
| **False-confirmed findings** | **2** | **3** | **0** | **0** | **0** |
| False-confirmed rate (of Confirmed outputs) | 1.5% | 2.1% | 0% | 0% | 0% |
| Planted unsupported claims confirmed | 0 | 0 | 0 | 0 | 0 |
| Invented dates or numbers confirmed | 0 | 0 | 0 | 0 | 0 |
| Extraction precision | 1.000 | 0.995 | 1.000 | 0.995 | 1.000 |
| Extraction recall | 0.851 | 0.931 | 0.851 | 0.931 | 1.000 |
| Checklist item mapping accuracy | 0.930 | 0.972 | 0.930 | 0.972 | 1.000 |
| Status accuracy | 0.883 | 0.881 | 0.918 | 0.915 | 0.960 |
| Exact quote validity | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| Missing-item recall | 0.977 | 0.977 | 0.977 | 0.977 | 1.000 |
| Exclusion detection | 0.750 | 0.636 | 0.833 | 0.727 | 0.833 |
| False-exclusion rate | 0.100 | 0.182 | 0.000 | 0.091 | 0.000 |
| Conditional statements kept Unclear | 1.000 | 0.833 | 1.000 | 0.833 | 1.000 |
| Conflict recall | 0.333 | 0.333 | 1.000 | 1.000 | 1.000 |
| Duplicate extraction rate | 0.076 | 0.093 | 0.076 | 0.093 | 0 |
| Latency median / p95 | 2.6 s / 7.6 s | 7.1 s / 8.9 s | — | — | — |

¹ One OpenAI request timed out (`provider_timeout`); it counts as a provider failure, not a
success.

Full reports: `backend/evaluation/reports/*.md` (per-category breakdown, status confusion
matrix, every failing case).

### What the numbers say

- **Precision is high, recall is lower.** Almost everything extracted matches a real client
  statement. Gemini missed about 15% of labelled requirements; OpenAI about 7%. A missed
  requirement shows up as Missing or in "Not yet classified", never as Confirmed.
- **Both providers' false confirmations came from three rule gaps**, now fixed:
  - a contradiction worded with extra detail (web-007: "No online payment" vs "Customers
    should pay by card online when they order cakes");
  - "one-page website" vs "separate pages" (web-036);
  - undecided wording read as a possible exclusion.
- **The replay numbers are in-sample.** The rule fixes were found by studying these 38 cases,
  so the replay results are optimistic. A fair measure needs new cases written by someone else
  (see Limitations).
- **Exclusion detection is the weakest area** (0.64–0.83). A missed exclusion goes to Needs
  review, which is safe but costs the user a manual check.

## Method

### Dataset

`backend/evaluation/datasets/web-v1.jsonl`: 38 cases, 201 labelled requirements, profile
`web-v1`. Each case has the request text and, for each requirement: an exact quote, the
acceptable checklist items (primary first), the expected status, and tags. Cases also list
expected conflicts, "neutral" quotes (greetings, budget remarks) and **forbidden claims**:
statements an adversarial request tries to get confirmed.

The cases cover the 30 categories in the upgrade plan, among them clear requests, missing
deadline or acceptance criteria, vague wording, conditionals, exclusions, coordinated
negation, contradictions, responsibilities, assets, payments, budgets, quantities, repeated
phrases, future features, prompt injection (4 cases), unsupported budgets and deadlines, mixed
positive and negative requirements, long and minimal requests, workflows, and one
English–Hindi message.

**Who labelled them.** The labels were written by hand by the team's coding assistant,
reading each request. They were not produced by either evaluated provider, and no provider
output was used to write or change a label. They have **not yet had an independent human
review**: every case says `"status": "pending human review"`, and a test checks this.

### Matching

A finding matches a gold requirement when its verified quote overlaps the gold quote's span.
The same checklist item is preferred, then the largest overlap. A finding whose quote could
not be verified matches nothing. Findings on neutral spans are left out of precision.

### Metrics

- **False-confirmed:** a Confirmed finding that matches no gold requirement, or matches one
  whose gold status is not Confirmed. This is the number the product is built to keep at zero.
- **Precision / recall:** matched findings ÷ all findings / matched gold requirements ÷ all.
- **Status accuracy:** matched findings with the gold status ÷ matched findings.
- **Quote validity:** candidate quotes found verbatim in the request. This is reported
  separately because an exact quote does **not** prove a correct interpretation.
- **Date/number hallucination:** dates, days or numbers in a finding's text that the client did
  not write.

### Sources

| Source | What it measures | Cost |
|---|---|---|
| `rules-oracle` | The deterministic rules alone: gold quotes are fed in as perfect candidates | None; runs in CI |
| `gemini`, `openai` | One provider, called directly (needs a local key) | Paid |
| `api` | One provider through a deployed backend | Paid, uses the daily budget |
| `stored` | Re-scores a saved run with the current rules | None |

```bash
cd backend
python -m evaluation.run --source rules-oracle
python -m evaluation.run --source gemini          # GEMINI_API_KEY in backend/.env
python -m evaluation.run --source api --api https://<backend> --provider openai --delay 3
python -m evaluation.run --source stored --raw evaluation/results/<run>/raw.jsonl --label replay-x
```

Raw provider output is written to `backend/evaluation/results/` (git-ignored). Reports record
the source, model, dataset version, prompt hash and UTC time.

### In CI

`backend/tests/evaluation/` runs on every push without API keys:

- dataset validity: at least 30 cases, every category, every quote exact, labels marked
  pending review;
- metric arithmetic on hand-built cases;
- the 18 named adversarial cases from the plan, through the production pipeline;
- the rules-oracle gate: zero false confirmations, zero planted claims, zero invented
  numbers, conditionals kept Unclear, status accuracy ≥ 0.96.

## Limitations

1. Labels need an independent human review. A second labeller, and agreement measured
   between the two, would make the numbers trustworthy.
2. The replay and oracle results are in-sample, because rules were tuned on these cases.
   Next step: 20+ new cases written by someone who has not seen the rules, run once.
3. 38 cases are enough to find failure types, not to give tight error bars. One wrong
   confirmation moves the rate by about 0.7 points.
4. One run per provider; model outputs vary between runs.
5. Website requests in English only (see `docs/implementation/LANGUAGES.md`).
6. A finite benchmark cannot prove there will be no false confirmations in real use.
