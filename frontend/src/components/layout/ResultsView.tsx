import { useRef, useState } from "react";

import { Icon } from "../../design-system/Icon";
import { ProgressRing } from "../../design-system/ProgressRing";
import * as review from "../../features/reviewActions";
import type { CompareFlow } from "../../features/useCompare";
import type { Workspace } from "../../features/useWorkspace";
import { Link } from "../common/Link";
import type { AnalysisResponse } from "../../types/api";
import { Tabs } from "../common/Tabs";
import { ComparePanel } from "../compare/ComparePanel";
import { FindingsPanel } from "../findings/FindingsPanel";
import { BriefPanel } from "../output/BriefPanel";
import { ChecklistPanel } from "../output/ChecklistPanel";
import { QuestionsPanel } from "../output/QuestionsPanel";
import { ReadinessCard } from "../readiness/ReadinessCard";
import { OriginalText } from "../request/OriginalText";

export type WorkspaceTab = "findings" | "readiness" | "brief" | "checklist" | "questions" | "changes";

function SummaryRow({ result, onTab }: { result: AnalysisResponse; onTab: (t: WorkspaceTab) => void }) {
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

/** The analysis workspace: original evidence on the left, review and outputs on the right. */
export function ResultsView({ result, ws, flow, canCompare, sampleReply, onCompare, tab, setTab, onSaveVersion, providerSlot }: {
  result: AnalysisResponse;
  ws: Workspace;
  flow: CompareFlow;
  canCompare: boolean;
  sampleReply: string | null;
  onCompare: () => void;
  tab: WorkspaceTab;
  setTab: (t: WorkspaceTab) => void;
  onSaveVersion: () => void;
  providerSlot: React.ReactNode;
}) {
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const gridRef = useRef<HTMLDivElement | null>(null);
  const busy = ws.phase !== "idle";
  /** Summary tiles open a tab; on wide screens also bring the two panels fully into view. */
  const openTab = (t: WorkspaceTab) => {
    setTab(t);
    if (window.matchMedia?.("(min-width: 64rem)").matches) {
      const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
      gridRef.current?.scrollIntoView?.({ block: "start", behavior: reduce ? "auto" : "smooth" });
    }
  };
  const spanById = (id: string) => result.not_yet_classified.find((s) => s.id === id);

  const actions = {
    onSelect: (id: string) => setSelectedId((cur) => (cur === id ? null : id)),
    onAccept: (id: string) => ws.update((s) => review.accept(s, id), "Finding accepted."),
    onReject: async (id: string) => {
      await ws.update((s) => review.reject(s, id), "Finding rejected.");
      // The rejected card moves to the collapsed "Rejected" list; keep focus inside the panel.
      if (!document.activeElement || document.activeElement === document.body) {
        document.getElementById("panel-findings")?.focus({ preventScroll: true });
      }
    },
    onRestore: (id: string) => ws.update((s) => review.restore(s, id), "Finding restored."),
    onEdit: (id: string, text: string) => ws.update((s) => review.edit(s, id, text), "Finding edited."),
    onAddNote: (item: string, text: string) => ws.update((s) => review.addNote(s, item, text), "Note added."),
  };

  const tabs = [
    { id: "findings", label: "Findings", badge: result.findings.filter((f) => f.review_state !== "rejected").length },
    { id: "brief", label: "Brief" },
    { id: "checklist", label: "Checklist", badge: result.checklist.filter((c) => c.kind === "task").length },
    { id: "questions", label: "Questions", badge: result.questions.length },
    { id: "readiness", label: "Readiness" },
    { id: "changes", label: "Compare reply" },
  ];

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <p className="section-title">{result.profile.label} · {result.mode === "live" ? `Live analysis (${result.provider})` : "Sample walkthrough"}</p>
          <h1 className="mt-1 text-2xl font-semibold">Analysis workspace</h1>
        </div>
        <div className="flex flex-wrap gap-2">
          {ws.previous && (
            <button type="button" className="btn-secondary" onClick={ws.undo} disabled={busy}>
              <Icon name="undo" /> Undo applied changes
            </button>
          )}
          <button type="button" className="btn-secondary" onClick={onSaveVersion} disabled={busy}>
            <Icon name="save" /> Save version
          </button>
          <Link to="/ripple" className="btn-secondary"><Icon name="ripple" /> Decision Ripple</Link>
        </div>
      </div>
      <SummaryRow result={result} onTab={openTab} />
      {(result.notices ?? []).length > 0 && (
        <ul aria-label="What BriefReady could not check" className="space-y-2">
          {(result.notices ?? []).map((n) => (
            <li key={n.code} className="flex gap-2.5 rounded-lg border border-amber-200 bg-amber-50 px-3.5 py-2.5 text-sm text-amber-950">
              <Icon name="alert" className="mt-0.5 h-4 w-4 text-amber-700" />
              <span><strong className="font-semibold">{n.title}.</strong> {n.message}</span>
            </li>
          ))}
        </ul>
      )}
      {/*
        From 1024 px both columns get a fixed, viewport-sized height and scroll on their own, so a
        long findings list never stretches the page. Below that they stack and scroll with the page.
      */}
      <div ref={gridRef} className="grid scroll-mt-20 gap-5 lg:h-[max(34rem,calc(100dvh-6.5rem))] lg:grid-cols-[minmax(0,5fr)_minmax(0,7fr)]">
        <OriginalText text={result.original_text} findings={result.findings} unclassified={result.not_yet_classified}
          vague={result.vague_flags} selectedId={selectedId} onSelect={actions.onSelect}
          className="scroll-area relative lg:min-h-0 lg:overflow-y-auto" />
        <section aria-label="Review" className="card @container min-w-0 p-4 sm:p-6 lg:flex lg:min-h-0 lg:flex-col lg:pb-0">
          {ws.phase === "updating" && (
            <p role="status" className="mb-2 text-sm text-ink-600">Recalculating brief, checklist, questions, readiness and ripple…</p>
          )}
          <Tabs tabs={tabs} active={tab} onChange={(id) => setTab(id as WorkspaceTab)} scrollable>
            {tab === "findings" && (
              <FindingsPanel result={result} selectedId={selectedId} disabled={busy} actions={actions}
                onAcceptAll={() => ws.update(review.acceptAllVerified, "All verified findings accepted.")}
                onAssign={(spanId, item) => {
                  const span = spanById(spanId);
                  if (span) void ws.update((s) => review.assignSpan(s, span, item), "Text assigned.");
                }}
                onDismiss={(spanId) => ws.update((s) => review.dismissSpan(s, spanId), "Text dismissed.")} />
            )}
            {tab === "readiness" && (
              <ReadinessCard readiness={result.readiness} blockers={result.estimate_blockers} risks={result.risks}
                disabled={busy}
                onSetNa={(field, reason) => ws.update((s) => review.setNotApplicable(s, field, reason), "Readiness updated.")} />
            )}
            {tab === "brief" && <BriefPanel brief={result.brief} draft={ws.briefDraft} setDraft={ws.setBriefDraft} />}
            {tab === "checklist" && <ChecklistPanel entries={result.checklist} />}
            {tab === "questions" && (
              <QuestionsPanel questions={result.questions} answered={result.answered_questions} disabled={busy}
                onToggleAnswered={(id) => ws.update((s) => review.toggleAnswered(s, id), "Questions updated.")} />
            )}
            {tab === "changes" && (
              <ComparePanel result={result} flow={flow} canCompare={canCompare} sampleReply={sampleReply}
                onCompare={onCompare} canUndo={ws.previous !== null} onUndo={ws.undo} providerSlot={providerSlot} />
            )}
          </Tabs>
        </section>
      </div>
    </div>
  );
}
