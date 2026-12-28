import { Icon } from "../../design-system/Icon";
import { FIELD_LABEL, ITEM_LABEL, questionsText } from "../../lib/format";
import type { Question } from "../../types/api";
import { CopyButton } from "../common/CopyButton";

const KIND_LABEL: Record<Question["kind"], string> = {
  missing: "Not stated",
  unclear: "Unclear",
  conflict: "Conflicting statements",
};

/** Up to six client questions, ranked by explained impact on the rest of the project. */
export function QuestionsPanel({ questions, answered, disabled, onToggleAnswered }: {
  questions: Question[];
  answered: Question[];
  disabled: boolean;
  onToggleAnswered: (id: string) => void;
}) {
  return (
    <div className="space-y-3">
      <p className="text-sm text-ink-600">
        Up to six questions from team-written templates, ranked by impact: whether the answer blocks the
        estimate, how much downstream work it affects, and whether it touches core scope, the timeline or
        sign-off. Nothing is sent automatically — copy them into your reply or invite the client to answer.
      </p>
      {questions.length ? (
        <ol className="space-y-2">
          {questions.map((q) => (
            <li key={q.id} className="rounded-xl border border-slate-200 bg-white p-3.5">
              <div className="flex gap-3">
                <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-ink-900 text-xs font-bold text-white" aria-hidden="true">
                  {q.priority}
                </span>
                <div className="min-w-0 flex-1">
                  <p className="font-medium">{q.text}</p>
                  <p className="mt-1 text-xs text-ink-600">
                    {FIELD_LABEL[q.field_id]} · {q.item_ids.map((i) => ITEM_LABEL[i] ?? i).join(", ")} · {KIND_LABEL[q.kind]}
                  </p>
                </div>
                <button type="button" className="btn-ghost self-start" disabled={disabled} onClick={() => onToggleAnswered(q.id)}>
                  Mark answered
                </button>
              </div>
              {q.reasons.length > 0 && (
                <details className="mt-2 ml-10 text-sm">
                  <summary className="cursor-pointer text-ink-700">
                    Why this is #{q.priority} <span className="text-ink-600">· impact score {q.impact_score}</span>
                  </summary>
                  <ul className="mt-1 space-y-0.5 text-ink-600">
                    {q.reasons.map((r) => (
                      <li key={r} className="flex gap-1.5"><Icon name="chevron" className="mt-0.5 h-3.5 w-3.5" />{r}</li>
                    ))}
                  </ul>
                </details>
              )}
            </li>
          ))}
        </ol>
      ) : (
        <p className="rounded-lg bg-emerald-50 p-3 text-sm text-emerald-900">No open questions.</p>
      )}
      {answered.length > 0 && (
        <details className="text-sm">
          <summary className="cursor-pointer text-ink-700">Marked answered ({answered.length})</summary>
          <p className="mt-1 text-ink-600">
            Marking a question answered hides it, but the linked item stays open until the client's
            answer is added (for example through Compare reply).
          </p>
          <ul className="mt-1 space-y-1">
            {answered.map((q) => (
              <li key={q.id} className="flex items-center gap-2">
                <span className="text-ink-700 line-through">{q.text}</span>
                <button type="button" className="btn-ghost" disabled={disabled} onClick={() => onToggleAnswered(q.id)}>Reopen</button>
              </li>
            ))}
          </ul>
        </details>
      )}
      <CopyButton label="Copy questions" getText={() => questionsText(questions)} />
    </div>
  );
}
