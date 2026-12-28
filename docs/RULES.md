# Rules: evidence, classification, readiness, questions, scope delta

## Checklist `web-v1` (`backend/app/domain/checklist.py`)

| Field | Items (required unless marked optional) | N/A allowed |
|---|---|---|
| Deliverables | `deliverables.product`, `deliverables.audience` | No |
| Features | `features.core`, `features.pages`, `features.later` (optional) | No |
| Design & constraints | `design.style`, `design.constraints` (optional) | Yes, with reason |
| Timeline | `timeline.deadline` | No |
| Responsibilities | `responsibilities.content`, `.media`, `.data` (optional) | Yes, with reason |
| Acceptance | `acceptance.criteria` | No |

Unknown item IDs, or an item that does not belong to the stated field, are rejected/flagged.
Budget and revision rounds are commercial terms and are outside scoring.

## Evidence Ledger

Each finding keeps: `id`, `field_id`, `item_id`, `text`, `status`, `source_type` (client/user),
`document_id` (original or reply-N), exact `source_quote`, `start_offset`/`end_offset`,
`evidence_verified`, `review_state`, `reason`, `vague_terms`, `polarity`, `modality`, and
`provenance` (a server HMAC over the immutable fields and the document's digest).

- Quotes are matched after normalisation (case, curly quotes, dashes, whitespace) with a map
  back to original offsets. Fuzzy matching is never used to verify.
- Repeated phrases: the occurrence whose clause best matches the candidate is chosen, and
  already-used occurrences are skipped.
- Support check: the candidate's meaningful words (minus field-label words) must be at least 50%
  present in the quote, using a small alias/stem map. A quote proves provenance, not meaning.
- Numbers, month names and weekday names in a finding must appear in its quote ("1 June" is
  not supported by "1 March").
- Unverified quote → **Needs review** with no offsets. Never Confirmed, never dropped.
- Evidence is all-or-nothing on every recalculation: a client finding needs a valid
  provenance token plus a quote and both offsets matching that exact document; otherwise it
  becomes Needs review. Edited text must still be supported by the signed quote, or the
  finding becomes the user's own note. User-origin notes are at most Unclear and never enter
  the brief as client facts.

## Status rules (`services/classify.py`)

Order of checks for a verified candidate:

1. Not supported → Needs review.
2. Model says *excluded*: negation (or explicit removal wording) in the clause → **Exclusion**;
   otherwise Needs review.
3. Negation near an *included* candidate → Needs review (possible exclusion).
4. Question intent (`…?`) → **Unclear**.
5. Conditional cue (maybe, if, ideally, for now, not sure, could you…) → **Unclear**.
6. Vague term relevant to the field → **Unclear**. Design words only affect design; timing
   words only timeline; deliverables are never downgraded by adjectives
   ("a modern website": website Confirmed, style Unclear).
7. Otherwise **Confirmed**.

Deadline idioms (`no later than`, `no more than`) are removed before negation checks.
Coordinated lists inherit negation ("No gateway, login or blog").

**Conflicts** (`services/integrity.py`): two different statements for a single-valued item
(deadline, product, audience, style), or an exclusion vs an included statement about the same
thing ("no online payment" vs "pay by card online") → both Needs review with a shared
`conflict_group`. "Payment on pickup" adds distinguishing detail, so it does not conflict.
Rejecting one side restores the other.

**Missing**: one per required item with no active statement. No quote, ever.

**Coverage**: a clause where at least half of its meaningful words are not covered by any
finding is shown as **Not yet classified**. Greetings/sign-offs are ignored by a narrow rule.

## Review actions

Accept keeps the label (an accepted Unclear stays open). Edit re-runs the support check; if the
new text is no longer supported by the quote it becomes **from you**. Reject reopens the item.
Assigned spans and notes are **from you**, count at most Partial and cannot clear a blocker.

## Decision Readiness Map (`services/readiness.py`)

- Item **settled** = all active statements are client-sourced, verified, accepted/edited and
  Confirmed or Exclusion. **Open** = any Unclear, Needs review, unreviewed or user-origin.
- Field **Explicit** (1) = every required item and every mentioned optional item settled;
  **Not stated** (0) = nothing in the field; otherwise **Partial** (0.5). N/A excluded.
- `Score = (Explicit + 0.5 × Partial) / applicable fields × 100`; no applicable fields →
  Not scoreable.
- **Estimate blockers**: required items outside Design that are missing or open.

## Questions (`services/questions.py`)

Team-written templates only. Priority: Features → Timeline → Responsibilities → Acceptance →
Design → Deliverables; within a field conflict → Missing → Unclear; then checklist order.
Related Missing pairs are combined (text + images; product + audience). Max six. "Mark
answered" hides a question (the next one moves up) without settling its item.

## Consent-Gated Scope Delta (`services/scope_delta.py`, `scope_apply.py`)

Reply candidates go through the same verification, then are matched against active findings:

| Label | Rule |
|---|---|
| `explicit_removal` | Removal wording (remove, cancel, drop, no longer need…) + one clear match |
| `possible_conflict` | Exclusion vs included statement about the same thing (either way) |
| `explicit_exclusion` | New exclusion with nothing to contradict |
| `modified` | Same single-valued item with a new value, or a strong match with changes |
| `unchanged` | Same key words and status |
| `added` | No match |
| `ambiguous_mapping` | Several equally good matches, or a Needs-review reply statement |
| `omitted` | Existing client statement not mentioned — **kept**, not actionable |

Nothing changes until the user accepts individual proposals. On apply the server keeps only reply
findings with intact provenance, recomputes the proposals itself, refuses any accepted proposal
that differs from its own, and re-checks removal wording; modified/conflict proposals retire the old finding
(kept in "Rejected or replaced"); the browser keeps the previous version for **Undo**.
