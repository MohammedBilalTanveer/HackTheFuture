import { useMemo, useState } from "react";

import { Icon } from "../design-system/Icon";
import { ScrollArea } from "../design-system/ScrollArea";
import { PageHeader, Stat } from "../design-system/primitives";
import { CATEGORIES, CATEGORY_LABEL, filterRipple, FILTERS, isOpen, RESOLUTION, type DecisionFilter } from "../components/ripple/model";
import { CameraButtons, Ripple3DView } from "../components/ripple/Ripple3DPanel";
import { BeforeAfter, RiskSignals } from "../components/ripple/RippleInsights";
import { useCamera3D } from "../components/ripple/useCamera3D";
import { RippleMap2D } from "../components/ripple/RippleMap2D";
import { DecisionDetail, DecisionList } from "../components/ripple/RippleParts";
import { RippleTable } from "../components/ripple/RippleTable";
import type { ActivityCategory, AnalysisResponse } from "../types/api";

type ViewMode = "map" | "3d" | "table";


export function RipplePage({ result, previous, onOpenQuestions, onAsk }: {
  result: AnalysisResponse;
  previous: AnalysisResponse | null;
  onOpenQuestions: () => void;
  onAsk: () => void;
}) {
  const ripple = result.ripple;
  const [filter, setFilter] = useState<DecisionFilter>("all");
  const [category, setCategory] = useState<ActivityCategory | "all">("all");
  const [mode, setMode] = useState<ViewMode>(() => (window.innerWidth < 640 ? "table" : "map"));
  const camera = useCamera3D();
  const top = [...ripple.decisions].filter(isOpen).sort((a, b) => b.impact_score - a.impact_score)[0];
  const [picked, setPicked] = useState<string | null>(top?.item_id ?? ripple.decisions[0]?.item_id ?? null);
  const view = useMemo(() => filterRipple(ripple, filter, category), [ripple, filter, category]);
  const selected = ripple.decisions.find((d) => d.item_id === picked) ?? null;
  const s = ripple.summary;
  const summary = `${s.headline} ${s.blocked_activities} activities are blocked. ${selected ? `Selected: ${selected.label}, ${RESOLUTION[selected.resolution].label}, affecting ${selected.affected_activity_ids.length} activities.` : ""}`;
  const modes: [ViewMode, string, "graph" | "cube" | "table"][] = [["map", "2D map", "graph"], ["3d", "3D view", "cube"], ["table", "Table", "table"]];

  return (
    <div className="space-y-6">
      <PageHeader eyebrow="Decision intelligence" title="Decision Ripple">
        <p>{s.headline}</p>
        <p className="mt-1 text-sm text-ink-600">{ripple.note}</p>
      </PageHeader>
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
        <Stat icon="question" label="Open decisions" value={s.open_decisions} tone={s.open_decisions ? "warn" : "good"} />
        <Stat icon="alert" label="High impact" value={s.high_impact_decisions} tone={s.high_impact_decisions ? "warn" : "good"} />
        <Stat icon="layout" label="Activities affected" value={s.affected_activities} hint={`of ${ripple.activities.length} mapped`} />
        <Stat icon="lock" label="Activities blocked" value={s.blocked_activities} tone={s.blocked_activities ? "warn" : "good"} />
        <Stat icon="check" label="Resolved decisions" value={s.resolved_decisions} tone="good" />
      </div>
      {previous && <BeforeAfter before={previous} after={result} />}
      <RiskSignals risks={result.risks} />
      <div className="flex flex-col gap-3 lg:flex-row lg:items-center">
        <div role="group" aria-label="Filter decisions" className="flex flex-wrap gap-1.5">
          {FILTERS.map(([id, label]) => (
            <button key={id} type="button" className="chip" aria-pressed={filter === id} onClick={() => setFilter(id)}>{label}</button>
          ))}
        </div>
        <label className="flex items-center gap-2 text-sm lg:ml-auto">
          <span className="text-ink-700">Activity type</span>
          <select className="input w-auto py-1.5" value={category} onChange={(e) => setCategory(e.target.value as ActivityCategory | "all")}>
            <option value="all">All categories</option>
            {CATEGORIES.map((c) => <option key={c} value={c}>{CATEGORY_LABEL[c]}</option>)}
          </select>
        </label>
      </div>
      <div className="grid items-start gap-5 lg:grid-cols-[minmax(0,4fr)_minmax(0,8fr)]">
        <section aria-labelledby="decisions-heading" className="space-y-2">
          <h2 id="decisions-heading" className="section-title">Decisions ({view.decisions.length}) — highest impact first</h2>
          <DecisionList decisions={view.decisions} selected={picked} onSelect={setPicked} />
        </section>
        <div className="min-w-0 space-y-5">
          <section aria-label="Dependency views" className="card p-3 sm:p-4">
            <div className="flex flex-wrap items-center gap-2">
              <div role="group" aria-label="View" className="flex gap-1 rounded-lg bg-navy-50 p-1">
                {modes.map(([id, label, icon]) => (
                  <button key={id} type="button" aria-pressed={mode === id} onClick={() => setMode(id)}
                    className={`inline-flex items-center gap-1.5 rounded-md px-2.5 py-1 text-sm font-medium ${mode === id ? "bg-white text-ink-950 shadow-[var(--shadow-soft)]" : "text-ink-700 hover:text-ink-950"}`}>
                    <Icon name={icon} /> {label}
                  </button>
                ))}
              </div>
              {mode === "3d" && camera.available && <CameraButtons camera={camera} />}
            </div>
            <div className="mt-3">
              {mode === "map" && <RippleMap2D view={view} selected={picked} onSelect={setPicked} summary={summary} />}
              {mode === "table" && (
                // From 1024 px the table scrolls inside a capped panel (like the workspace), so a
                // long list of relationships never stretches the page. Below that it grows with
                // the page. Focusable and labelled so the arrow keys scroll it.
                <div className="flex flex-col lg:h-[clamp(22rem,calc(100dvh-16rem),40rem)]">
                  <ScrollArea tabIndex={0} role="region" aria-label="Dependency table" resetKey={`${filter}-${category}`}
                    fadeTopClassName="top-9" className="lg:overflow-y-auto">
                    <RippleTable view={view} ripple={ripple} />
                  </ScrollArea>
                </div>
              )}
              {mode === "3d" && <Ripple3DView camera={camera} view={view} selected={picked} onSelect={setPicked} summary={summary} />}
            </div>
            {mode === "map" && (
              <ul className="mt-3 flex flex-wrap gap-x-4 gap-y-1 text-xs text-ink-600" aria-label="Map legend">
                <li>Solid thick line: blocks</li><li>Dashed: may delay</li><li>Dotted: requires clarification</li>
                <li>Thin: potentially affects</li><li>Red / amber / grey: high / medium / low severity · pale: settled</li>
              </ul>
            )}
          </section>
          {selected && <DecisionDetail ripple={ripple} decision={selected} questions={result.questions} onAsk={onAsk} onOpenQuestions={onOpenQuestions} />}
        </div>
      </div>
    </div>
  );
}
