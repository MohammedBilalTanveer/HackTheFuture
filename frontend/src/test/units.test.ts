import { describe, expect, it } from "vitest";

import * as review from "../features/reviewActions";
import { checklistText, questionsText } from "../lib/format";
import { fixtures } from "./helpers";

const state = fixtures.analysis.state;

describe("review actions", () => {
  it("accept/reject/restore/edit change only the target finding", () => {
    const id = state.findings[0]!.id;
    expect(review.accept(state, id).findings[0]!.review_state).toBe("accepted");
    expect(review.reject(state, id).findings[0]!.review_state).toBe("rejected");
    expect(review.restore(review.reject(state, id), id).findings[0]!.review_state).toBe("unreviewed");
    const edited = review.edit(state, id, "  New text  ");
    expect(edited.findings[0]).toMatchObject({ text: "New text", review_state: "edited" });
    expect(edited.findings.slice(1)).toEqual(state.findings.slice(1));
  });

  it("accept-all touches only verified client confirmed/exclusion findings", () => {
    const next = review.acceptAllVerified(state);
    for (const f of next.findings) {
      const shouldAccept = f.evidence_verified && f.source_type === "client"
        && (f.status === "confirmed" || f.status === "exclusion");
      expect(f.review_state === "accepted").toBe(shouldAccept);
    }
  });

  it("assigned spans and notes are labelled as user-origin", () => {
    const span = fixtures.analysis.not_yet_classified[0]!;
    const assigned = review.assignSpan(state, span, "deliverables.audience");
    const added = assigned.findings.at(-1)!;
    expect(added).toMatchObject({ source_type: "user", status: "unclear", start_offset: span.start_offset });
    const noted = review.addNote(state, "acceptance.criteria", "Works on phones");
    expect(noted.findings.at(-1)).toMatchObject({ source_type: "user", source_quote: null });
  });

  it("N/A and answered toggles are reversible", () => {
    const na = review.setNotApplicable(state, "design", "Client supplies design");
    expect(na.na_fields.design).toBe("Client supplies design");
    expect(review.setNotApplicable(na, "design", null).na_fields.design).toBeUndefined();
    const answered = review.toggleAnswered(state, "q-1");
    expect(review.toggleAnswered(answered, "q-1").answered_question_ids).toEqual([]);
  });
});

describe("copy formats", () => {
  it("separates tasks, constraints and pending decisions", () => {
    const text = checklistText(fixtures.accepted.checklist);
    expect(text).toContain("[ ] Menu page");
    expect(text.indexOf("Tasks")).toBeLessThan(text.indexOf("[ ] Menu page"));
    expect(text).toContain("Not included: No online payment gateway");
    expect(text.indexOf("Pending decisions")).toBeGreaterThan(text.indexOf("Constraints"));
  });

  it("numbers questions", () => {
    expect(questionsText(fixtures.analysis.questions).split("\n")[0]).toMatch(/^1\. /);
    expect(questionsText([])).toBe("No open questions.\n");
  });
});
