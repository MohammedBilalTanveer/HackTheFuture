# API (`/api/v1`)

Interactive schema: `http://localhost:8000/docs`. All errors use one envelope:

```json
{ "error": { "code": "provider_timeout", "message": "…safe text…", "request_id": "a1b2…" } }
```

Every response carries an `X-Request-ID` header. Request text is never echoed in errors.

## Endpoints

| Method | Path | Purpose |
|---|---|---|
| GET | `/health/live` | Process alive |
| GET | `/health/ready` | Config loaded; number of configured providers (no paid calls) |
| GET | `/api/v1/providers` | Provider names, labels, configured flag, model ID if configured, default, sample texts |
| POST | `/api/v1/analyse` | Analyse one request with one provider (rate-limited) |
| POST | `/api/v1/recalculate` | Rebuild all outputs from the current state — no AI call |
| POST | `/api/v1/compare` | Propose changes from a client reply — nothing applied (rate-limited) |
| POST | `/api/v1/compare/apply` | Apply only accepted proposals, then recalculate |

## `POST /api/v1/analyse`

```json
{ "request_text": "Hi, I need a website…", "provider": "gemini" }
```

`provider`: `gemini` | `openai` | `sample` (sample works only with the built-in sample text);
omitted → configured default. Unknown fields are rejected (so no key or model can be sent).

Response (`AnalysisResponse`): `request_id`, `mode` (`live`/`sample`), `provider`,
`original_text` (byte-for-byte), `state` (send back for recalculation), `findings`,
`not_yet_classified`, `vague_flags`, `checklist`, `brief` (`sections`, `text`), `questions`,
`answered_questions`, `readiness`, `estimate_blockers`, `rejected_candidates`.

## `POST /api/v1/recalculate`

```json
{ "state": { "original_text": "…", "findings": [ … ], "replies": [],
             "dismissed_span_ids": [], "na_fields": {"design": "reason"},
             "answered_question_ids": [], "provider": "gemini", "mode": "live" } }
```

The browser state is untrusted. Every server-created finding carries `provenance`, an opaque
HMAC token over its id, source, document (by digest), field/item, status, reason, quote,
offsets and evidence flag; send it back unchanged. On recalculation the server:

- demotes a client finding to Needs review (no offsets, `evidence_verified: false`) when its
  token is missing, forged, replayed or no longer matches any of those fields, or when its quote
  and both offsets do not match that exact document;
- re-checks edited text against the signed quote (unsupported → user-origin note);
- keeps user-origin findings Unclear at most, re-verifies their spans, drops duplicate ids and
  unknown item IDs, and re-detects conflicts before deriving outputs.

## `POST /api/v1/compare` and `/compare/apply`

```json
{ "state": { … }, "reply_text": "Please add the blog…", "provider": "gemini" }
```

Returns `reply` (`id`, `label`, `text`), `proposals[]` (`id`, `label`, `item_id`, `summary`,
`actionable`, `new_finding`, `old_finding_ids`, `old_quotes`, `alternatives`) and
`unverified_count`. Proposal ids are `chg-<reply finding id>` or `omit-<finding id>`. Apply:

```json
{ "state": { … }, "reply": { … }, "proposals": [ … ],
  "accepted_ids": ["chg-r1-1"], "choices": { "chg-r1-4": "f7" } }
```

The submitted proposals are untrusted. The server keeps only reply findings with intact
provenance for this reply, recomputes the proposals from the verified workspace and applies its
own copy of each accepted one. An accepted proposal that differs from the recomputed one returns
409 `stale_proposal` (compare again); unknown or duplicate accepted ids, a choice outside the
offered alternatives, or a reply already in the workspace return 422 `invalid_change`.

## Status codes

| Code | When | `error.code` examples |
|---|---|---|
| 400 | Empty text, provider not configured, sample with other text | `empty_input`, `provider_not_configured`, `sample_only` |
| 413 | Text over 3,000 chars or body over `MAX_BODY_BYTES` | `input_too_long`, `body_too_large` |
| 409 | Accepted change no longer matches the server's recomputation | `stale_proposal` |
| 422 | Schema/unsupported value, tampered change set | `invalid_request`, `invalid_change` |
| 429 | Per-IP rate limit | `rate_limited` |
| 503 | Provider unavailable, timeout, rate-limited/quota, bad output, daily live budget used up | `provider_unavailable`, `provider_timeout`, `provider_rate_limited`, `invalid_model_output`, `daily_budget_reached` |
| 500 | Unexpected fault (request ID only) | `internal_error` |
