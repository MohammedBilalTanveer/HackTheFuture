import { Icon } from "../../design-system/Icon";
import { ProgressRing } from "../../design-system/ProgressRing";
import type { AnalysisResponse, Notice } from "../../types/api";

export type WorkspaceTab = "findings" | "readiness" | "brief" | "checklist" | "questions" | "changes";

/** Readiness and three counts; each tile opens the tab that explains it. */
export function SummaryRow({ result, onTab }: { result: AnalysisResponse; onTab: (t: WorkspaceTab) => void }) {
  const r = result.readiness;
  const score = r.scoreable && r.score !== null ? Math.round(r.score) : null;
  const toReview = result.findings.filter((f) => f.status !== "missing" && f.review_state === "unreviewed").length;
  const tiles = [
    { label: "Findings to review", value: toReview, tab: "findings" as const, icon: "check" as const },
    { label: "Open decisions", value: result.ripple.summary.open_decisions, tab: "questions" as const, icon: "question" as const },
    { label: "Estimate blockers", value: result.estimate_blockers.length, tab: "readiness" as const, icon: "lock" as const },
  ];
  return (
    <section aria-label="Workspace summary" className="grid grid-cols-2 gap-3 xl:grid-cols-4">
      <button type="button" onClick={() => onTab("readiness")} className="card col-span-2 flex items-center gap-3 p-3 text-left hover:shadow-[var(--shadow-lift)] sm:col-span-1">
        <ProgressRing value={score} size={52} stroke={6} label={`Decision readiness ${score === null ? "not scoreable" : `${score}%`}`}>
          <span className="text-xs font-semibold tabular-nums">{score === null ? "—" : `${score}%`}</span>
        </ProgressRing>
        <span>
          <span className="block font-semibold">Decision readiness</span>
          <span className="block text-xs text-ink-600">{r.explicit} explicit · {r.partial} partial · {r.not_stated} not stated</span>
        </span>
      </button>
      {tiles.map((t) => (
        <button key={t.label} type="button" onClick={() => onTab(t.tab)}
          className="card flex min-w-0 items-center gap-3 p-3 text-left hover:shadow-[var(--shadow-lift)] max-sm:last:col-span-2">
          <span className="hidden h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-lavender-100 text-brand-700 sm:flex">
            <Icon name={t.icon} className="h-5 w-5" />
          </span>
          <span>
            <span className="block text-2xl leading-tight font-semibold tabular-nums">{t.value}</span>
            <span className="block text-sm leading-snug text-ink-700">{t.label}</span>
          </span>
        </button>
      ))}
    </section>
  );
}

/** Plain warnings about what the rules could not check in this request. */
export function Notices({ notices }: { notices: Notice[] }) {
  if (!notices.length) return null;
  return (
    <ul aria-label="What BriefReady could not check" className="space-y-2">
      {notices.map((n) => (
        <li key={n.code} className="flex gap-2.5 rounded-lg border border-amber-200 bg-amber-50 px-3.5 py-2.5 text-sm text-amber-950">
          <Icon name="alert" className="mt-0.5 h-4 w-4 text-amber-700" />
          <span><strong className="font-semibold">{n.title}.</strong> {n.message}</span>
        </li>
      ))}
    </ul>
  );
}
