import { Icon } from "../../design-system/Icon";
import { Pill } from "../../design-system/primitives";
import type { AnalysisResponse } from "../../types/api";
import { RESOLUTION } from "./model";

const RISK_TONE = { high: "red", medium: "amber", low: "slate" } as const;

/** What changed in the Ripple since the last applied change set (no extra API call). */
export function BeforeAfter({ before, after }: { before: AnalysisResponse; after: AnalysisResponse }) {
  const prev = new Map(before.ripple.decisions.map((d) => [d.item_id, d]));
  const changed = after.ripple.decisions.filter((d) => prev.get(d.item_id) && prev.get(d.item_id)!.resolution !== d.resolution);
  if (!changed.length) return null;
  const blockedBefore = before.ripple.summary.blocked_activities;
  const blockedAfter = after.ripple.summary.blocked_activities;
  return (
    <section aria-labelledby="ba-heading" className="card p-4">
      <h2 id="ba-heading" className="font-semibold">Since the last applied change set</h2>
      <p className="mt-1 text-sm text-ink-600">
        Blocked activities: {blockedBefore} → {blockedAfter}. Open decisions: {before.ripple.summary.open_decisions} → {after.ripple.summary.open_decisions}.
      </p>
      <ul className="mt-2 space-y-2">
        {changed.map((d) => {
          const b = prev.get(d.item_id)!;
          return (
            <li key={d.item_id} className="grid gap-2 rounded-lg border border-slate-200 p-2.5 text-sm sm:grid-cols-[1fr_auto_1fr] sm:items-center">
              <span><span className="block text-xs text-ink-600">Before</span><span className="font-medium">{d.label}</span>: {RESOLUTION[b.resolution].label}<span className="block text-xs text-ink-600">{b.reason}</span></span>
              <Icon name="arrowRight" className="hidden h-4 w-4 text-ink-500 sm:block" />
              <span><span className="block text-xs text-ink-600">After</span>{RESOLUTION[d.resolution].label}<span className="block text-xs text-ink-600">{d.reason}</span></span>
            </li>
          );
        })}
      </ul>
    </section>
  );
}

/** Rule-based risk signals: each states its reason; none is a prediction. */
export function RiskSignals({ risks }: { risks: AnalysisResponse["risks"] }) {
  if (!risks.length) return null;
  return (
    <section aria-labelledby="risk-heading">
      <h2 id="risk-heading" className="section-title">Risk signals — rule-based, not predictions</h2>
      <ul className="mt-2 grid gap-2 md:grid-cols-2 xl:grid-cols-3">
        {risks.map((r) => (
          <li key={r.id} className="card p-3 text-sm">
            <span className="flex flex-wrap items-center gap-2"><span className="font-medium">{r.label}</span><Pill tone={RISK_TONE[r.level]} icon="alert">{r.level}</Pill></span>
            <span className="mt-1 block text-ink-600">{r.explanation}</span>
          </li>
        ))}
      </ul>
    </section>
  );
}
