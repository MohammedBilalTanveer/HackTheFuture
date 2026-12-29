import { Icon } from "../../design-system/Icon";
import { Pill } from "../../design-system/primitives";
import type { Question, Ripple, RippleDecision } from "../../types/api";
import { ACTIVITY_STATUS, CATEGORY_LABEL, EDGE_LABEL, RESOLUTION, SEVERITY_LABEL, type View } from "./model";

const IMPACT_TONE = { high: "red", medium: "amber", low: "slate", none: "green" } as const;

/** Keyboard-first selection list: the primary way to explore the Ripple. */
export function DecisionList({ decisions, selected, onSelect }: {
  decisions: RippleDecision[];
  selected: string | null;
  onSelect: (id: string) => void;
}) {
  if (!decisions.length) return <p className="surface-muted p-3 text-sm text-ink-700">No decisions match this filter.</p>;
  return (
    <ul className="space-y-1.5" aria-label="Decisions">
      {decisions.map((d) => {
        const r = RESOLUTION[d.resolution];
        const on = d.item_id === selected;
        return (
          <li key={d.item_id}>
            <button type="button" aria-pressed={on} onClick={() => onSelect(d.item_id)}
              className={`w-full rounded-lg border p-2.5 text-left transition-colors motion-reduce:transition-none ${
                on ? "card-selected" : "border-slate-200 bg-white hover:border-lavender-300 hover:bg-lavender-50"}`}>
              <span className="flex items-start justify-between gap-2">
                <span className="text-sm font-medium">{d.label}</span>
                {d.impact_level !== "none" && (
                  <span className="shrink-0 text-xs text-ink-600 tabular-nums">impact {d.impact_score}</span>
                )}
              </span>
              <span className="mt-1.5 flex flex-wrap gap-1.5">
                <Pill tone={r.tone} icon={r.icon}>{r.label}</Pill>
                {d.impact_level !== "none" && <Pill tone={IMPACT_TONE[d.impact_level]}>{d.impact_level} impact</Pill>}
                {d.affected_activity_ids.length > 0 && (
                  <span className="text-xs text-ink-600">{d.affected_activity_ids.length} activities</span>
                )}
              </span>
            </button>
          </li>
        );
      })}
    </ul>
  );
}

/** Everything known about one decision: why it is open, why it matters, what it touches. */
export function DecisionDetail({ ripple, decision, questions, onAsk, onOpenQuestions }: {
  ripple: Ripple;
  decision: RippleDecision;
  questions: Question[];
  onAsk: () => void;
  onOpenQuestions: () => void;
}) {
  const r = RESOLUTION[decision.resolution];
  const edges = ripple.edges.filter((e) => e.source === decision.item_id);
  const activity = new Map(ripple.activities.map((a) => [a.id, a]));
  const question = questions.find((q) => q.id === decision.question_id);
  return (
    <section aria-labelledby="detail-heading" aria-live="polite" className="card p-4 sm:p-5">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div>
          <p className="section-title">Selected decision</p>
          <h2 id="detail-heading" className="mt-0.5 text-lg font-semibold">{decision.label}</h2>
        </div>
        <Pill tone={r.tone} icon={r.icon}>{r.label}</Pill>
      </div>
      <p className="mt-2 text-sm text-ink-700">{decision.reason}</p>
      {decision.evidence.length > 0 && (
        <ul className="mt-2 space-y-1">
          {decision.evidence.map((q) => (
            <li key={q} className="rounded-md border-l-4 border-brand-600 bg-lavender-50/70 px-3 py-1 text-sm text-ink-800 italic">“{q}”</li>
          ))}
        </ul>
      )}
      {decision.factors.length > 0 && (
        <div className="mt-3">
          <h3 className="text-sm font-semibold">Why it ranks {decision.impact_level} (impact score {decision.impact_score})</h3>
          <ul className="mt-1 space-y-0.5 text-sm text-ink-600">
            {decision.factors.map((f) => <li key={f} className="flex gap-1.5"><Icon name="chevron" className="mt-0.5 h-3.5 w-3.5" />{f}</li>)}
          </ul>
        </div>
      )}
      <h3 className="mt-4 text-sm font-semibold">
        {decision.resolution === "resolved" ? "Activities this decision now unblocks" : "Downstream activities that may be affected"} ({edges.length})
      </h3>
      <ul className="mt-2 space-y-2">
        {edges.map((e) => {
          const a = activity.get(e.target);
          if (!a) return null;
          return (
            <li key={e.id} className="rounded-lg border border-slate-200 bg-white p-2.5 text-sm">
              <span className="flex flex-wrap items-center gap-2">
                <span className="font-medium">{a.label}</span>
                <span className="text-xs text-ink-600">{CATEGORY_LABEL[a.category]}</span>
                <span className="ml-auto flex gap-1.5">
                  <Pill tone={e.active ? (e.type === "blocks" ? "red" : "amber") : "green"}>
                    {e.active ? EDGE_LABEL[e.type] : "Settled"}
                  </Pill>
                  <Pill tone="slate">{SEVERITY_LABEL[e.severity]} severity</Pill>
                </span>
              </span>
              <span className="mt-1 block text-ink-600">{e.rationale}</span>
            </li>
          );
        })}
      </ul>
      {question && (
        <div className="surface-muted mt-4 p-3 text-sm">
          <p className="font-medium text-ink-900">Question to ask (#{question.priority})</p>
          <p className="mt-0.5 text-ink-700">{question.text}</p>
          <div className="mt-2 flex flex-wrap gap-2">
            <button type="button" className="btn-secondary" onClick={onOpenQuestions}><Icon name="question" /> Open questions</button>
            <button type="button" className="btn-secondary" onClick={onAsk}><Icon name="share" /> Ask the client</button>
          </div>
        </div>
      )}
    </section>
  );
}

/** The full dependency table: the most complete accessible alternative to both maps. */
export function RippleTable({ view, ripple }: { view: View; ripple: Ripple }) {
  const decision = new Map(ripple.decisions.map((d) => [d.item_id, d]));
  const activity = new Map(ripple.activities.map((a) => [a.id, a]));
  return (
    <div className="min-w-0">
      <table className="w-full table-fixed border-collapse text-left text-sm">
        <caption className="sr-only">Decision dependencies: {view.edges.length} relationships</caption>
        <thead>
          {/* Sticky: the headings stay visible while the table scrolls inside its panel. */}
          <tr className="sticky top-0 z-[1] border-b border-slate-200 bg-white text-xs text-ink-600 uppercase shadow-[0_1px_0_var(--color-slate-200)]">
            <th scope="col" className="w-1/4 py-2 pr-2 font-semibold">Decision</th>
            <th scope="col" className="w-1/5 py-2 pr-2 font-semibold">Activity</th>
            <th scope="col" className="w-1/6 py-2 pr-2 font-semibold">Relationship</th>
            <th scope="col" className="hidden py-2 font-semibold md:table-cell">Why</th>
          </tr>
        </thead>
        <tbody>
          {view.edges.map((e) => {
            const d = decision.get(e.source);
            const a = activity.get(e.target);
            if (!d || !a) return null;
            return (
              <tr key={e.id} className="border-b border-slate-100 align-top">
                <th scope="row" className="py-2 pr-2 font-medium break-words">
                  {d.label}
                  <span className="block text-xs font-normal text-ink-600">{RESOLUTION[d.resolution].label}</span>
                </th>
                <td className="py-2 pr-2 break-words">
                  {a.label}
                  <span className="block text-xs text-ink-600">{ACTIVITY_STATUS[a.status].label}</span>
                </td>
                <td className="py-2 pr-2">
                  {e.active ? EDGE_LABEL[e.type] : "Settled"}
                  <span className="block text-xs text-ink-600">{SEVERITY_LABEL[e.severity]}</span>
                </td>
                <td className="hidden py-2 text-ink-700 md:table-cell">{e.rationale}</td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
