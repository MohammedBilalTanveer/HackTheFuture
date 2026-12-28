import { FIELD_LABEL, ITEM_LABEL, questionsText } from "../../lib/format";
import type { Question } from "../../types/api";
import { CopyButton } from "../common/CopyButton";

export function QuestionsPanel({ questions, answered, disabled, onToggleAnswered }: {
  questions: Question[];
  answered: Question[];
  disabled: boolean;
  onToggleAnswered: (id: string) => void;
}) {
  return (
    <div className="space-y-3">
      <p className="text-sm text-slate-600">
        Up to six questions from team-written templates, each linked to an open item and ordered:
        features → timeline → responsibilities → acceptance → design → deliverables. Nothing is sent
        automatically — copy them into your own reply.
      </p>
      {questions.length ? (
        <ol className="space-y-2">
          {questions.map((q) => (
            <li key={q.id} className="flex gap-3 rounded-lg border border-slate-200 bg-white p-3">
              <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-navy-900 text-xs font-bold text-white" aria-hidden="true">
                {q.priority}
              </span>
              <div className="min-w-0 flex-1">
                <p>{q.text}</p>
                <p className="mt-1 text-xs text-slate-500">
                  {FIELD_LABEL[q.field_id]} · {q.item_ids.map((i) => ITEM_LABEL[i] ?? i).join(", ")} · {q.kind}
                </p>
              </div>
              <button type="button" className="btn-ghost self-start" disabled={disabled} onClick={() => onToggleAnswered(q.id)}>
                Mark answered
              </button>
            </li>
          ))}
        </ol>
      ) : (
        <p className="rounded-lg bg-emerald-50 p-3 text-sm text-emerald-900">No open questions.</p>
      )}
      {answered.length > 0 && (
        <details className="text-sm">
          <summary className="cursor-pointer text-slate-700">Marked answered ({answered.length})</summary>
          <p className="mt-1 text-slate-600">
            Marking a question answered hides it, but the linked item stays open until the client's
            answer is added (for example through Compare reply).
          </p>
          <ul className="mt-1 space-y-1">
            {answered.map((q) => (
              <li key={q.id} className="flex items-center gap-2">
                <span className="text-slate-700 line-through">{q.text}</span>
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
