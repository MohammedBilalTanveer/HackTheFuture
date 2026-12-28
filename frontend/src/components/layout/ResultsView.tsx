import { useState } from "react";

import * as review from "../../features/reviewActions";
import type { CompareFlow } from "../../features/useCompare";
import type { Workspace } from "../../features/useWorkspace";
import type { AnalysisResponse } from "../../types/api";
import { Tabs } from "../common/Tabs";
import { ComparePanel } from "../compare/ComparePanel";
import { FindingsPanel } from "../findings/FindingsPanel";
import { BriefPanel } from "../output/BriefPanel";
import { ChecklistPanel } from "../output/ChecklistPanel";
import { QuestionsPanel } from "../output/QuestionsPanel";
import { ReadinessCard } from "../readiness/ReadinessCard";
import { OriginalText } from "../request/OriginalText";

/** The analysis workspace: original text + readiness on the left, review tabs on the right. */
export function ResultsView({ result, ws, flow, canCompare, sampleReply, onCompare }: {
  result: AnalysisResponse;
  ws: Workspace;
  flow: CompareFlow;
  canCompare: boolean;
  sampleReply: string | null;
  onCompare: () => void;
}) {
  const [tab, setTab] = useState("findings");
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const busy = ws.phase !== "idle";
  const spanById = (id: string) => result.not_yet_classified.find((s) => s.id === id);

  const actions = {
    onSelect: (id: string) => setSelectedId((cur) => (cur === id ? null : id)),
    onAccept: (id: string) => ws.update((s) => review.accept(s, id), "Finding accepted."),
    onReject: (id: string) => ws.update((s) => review.reject(s, id), "Finding rejected."),
    onRestore: (id: string) => ws.update((s) => review.restore(s, id), "Finding restored."),
    onEdit: (id: string, text: string) => ws.update((s) => review.edit(s, id, text), "Finding edited."),
    onAddNote: (item: string, text: string) => ws.update((s) => review.addNote(s, item, text), "Note added."),
  };

  const tabs = [
    { id: "findings", label: "Findings", badge: result.findings.filter((f) => f.review_state !== "rejected").length },
    { id: "brief", label: "Brief" },
    { id: "checklist", label: "Checklist", badge: result.checklist.filter((c) => c.kind === "task").length },
    { id: "questions", label: "Questions", badge: result.questions.length },
    { id: "changes", label: "Compare reply" },
  ];

  return (
    <div className="grid gap-5 lg:grid-cols-[minmax(0,5fr)_minmax(0,7fr)]">
      <div className="space-y-5 lg:sticky lg:top-20 lg:self-start">
        <OriginalText text={result.original_text} findings={result.findings} unclassified={result.not_yet_classified}
          vague={result.vague_flags} selectedId={selectedId} onSelect={actions.onSelect} />
        <ReadinessCard readiness={result.readiness} blockers={result.estimate_blockers} disabled={busy}
          onSetNa={(field, reason) => ws.update((s) => review.setNotApplicable(s, field, reason), "Readiness updated.")} />
      </div>
      <section aria-label="Review" className="card min-w-0 p-4 sm:p-5">
        {ws.phase === "updating" && (
          <p role="status" className="mb-2 text-sm text-slate-600">Recalculating brief, checklist, questions and readiness…</p>
        )}
        <Tabs tabs={tabs} active={tab} onChange={setTab}>
          {tab === "findings" && (
            <FindingsPanel result={result} selectedId={selectedId} disabled={busy} actions={actions}
              onAcceptAll={() => ws.update(review.acceptAllVerified, "All verified findings accepted.")}
              onAssign={(spanId, item) => {
                const span = spanById(spanId);
                if (span) void ws.update((s) => review.assignSpan(s, span, item), "Text assigned.");
              }}
              onDismiss={(spanId) => ws.update((s) => review.dismissSpan(s, spanId), "Text dismissed.")} />
          )}
          {tab === "brief" && <BriefPanel brief={result.brief} draft={ws.briefDraft} setDraft={ws.setBriefDraft} />}
          {tab === "checklist" && <ChecklistPanel entries={result.checklist} />}
          {tab === "questions" && (
            <QuestionsPanel questions={result.questions} answered={result.answered_questions} disabled={busy}
              onToggleAnswered={(id) => ws.update((s) => review.toggleAnswered(s, id), "Questions updated.")} />
          )}
          {tab === "changes" && (
            <ComparePanel result={result} flow={flow} canCompare={canCompare} sampleReply={sampleReply}
              onCompare={onCompare} canUndo={ws.previous !== null} onUndo={ws.undo} />
          )}
        </Tabs>
      </section>
    </div>
  );
}
