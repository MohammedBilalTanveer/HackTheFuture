import { lazy, Suspense, useMemo, useState } from "react";

import { Icon } from "../design-system/Icon";
import { ScrollArea } from "../design-system/ScrollArea";
import { PageHeader, Pill, Stat } from "../design-system/primitives";
import { CATEGORIES, CATEGORY_LABEL, filterRipple, FILTERS, isOpen, RESOLUTION, type DecisionFilter } from "../components/ripple/model";
import type { RotateRequest, ZoomRequest } from "../components/ripple/Ripple3D";
import { RippleMap2D } from "../components/ripple/RippleMap2D";
import { DecisionDetail, DecisionList, RippleTable } from "../components/ripple/RippleParts";
import { hasWebGL, prefersReducedMotion } from "../lib/webgl";
import type { ActivityCategory, AnalysisResponse } from "../types/api";

const Ripple3D = lazy(() => import("../components/ripple/Ripple3D"));

type ViewMode = "map" | "3d" | "table";
const RISK_TONE = { high: "red", medium: "amber", low: "slate" } as const;

/** What changed in the Ripple since the last applied change set (no extra API call). */
function BeforeAfter({ before, after }: { before: AnalysisResponse; after: AnalysisResponse }) {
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
  const [webgl] = useState(hasWebGL);
  const [reduced] = useState(prefersReducedMotion);
  const [resetKey, setResetKey] = useState(0);
  const [zoom, setZoom] = useState<ZoomRequest>({ id: 0, dir: 1 });
  const [rotate, setRotate] = useState<RotateRequest>({ id: 0, dir: 1 });
  const [contextLost, setContextLost] = useState(false);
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
      {result.risks.length > 0 && (
        <section aria-labelledby="risk-heading">
          <h2 id="risk-heading" className="section-title">Risk signals — rule-based, not predictions</h2>
          <ul className="mt-2 grid gap-2 md:grid-cols-2 xl:grid-cols-3">
            {result.risks.map((r) => (
              <li key={r.id} className="card p-3 text-sm">
                <span className="flex flex-wrap items-center gap-2"><span className="font-medium">{r.label}</span><Pill tone={RISK_TONE[r.level]} icon="alert">{r.level}</Pill></span>
                <span className="mt-1 block text-ink-600">{r.explanation}</span>
              </li>
            ))}
          </ul>
        </section>
      )}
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
              {mode === "3d" && webgl && !contextLost && (
                <div role="group" aria-label="3D camera" className="ml-auto flex flex-wrap gap-1">
                  <button type="button" className="btn-ghost" onClick={() => setRotate((r) => ({ id: r.id + 1, dir: -1 }))}><Icon name="undo" /> Rotate left</button>
                  <button type="button" className="btn-ghost" onClick={() => setRotate((r) => ({ id: r.id + 1, dir: 1 }))}><Icon name="reset" /> Rotate right</button>
                  <button type="button" className="btn-ghost" onClick={() => setZoom((z) => ({ id: z.id + 1, dir: 1 }))}><Icon name="zoomIn" /> Zoom in</button>
                  <button type="button" className="btn-ghost" onClick={() => setZoom((z) => ({ id: z.id + 1, dir: -1 }))}><Icon name="zoomOut" /> Zoom out</button>
                  <button type="button" className="btn-ghost" onClick={() => setResetKey((k) => k + 1)}><Icon name="reset" /> Reset view</button>
                </div>
              )}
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
              {mode === "3d" && contextLost && (
                <div role="status" className="surface-muted space-y-2 p-4 text-sm text-ink-700">
                  <p>The 3D view stopped because the browser released its graphics memory. The 2D map and table show the same decisions, activities and relationships.</p>
                  <button type="button" className="btn-secondary" onClick={() => setContextLost(false)}>Try the 3D view again</button>
                </div>
              )}
              {mode === "3d" && !contextLost && (webgl ? (
                <Suspense fallback={<p role="status" className="p-6 text-sm text-ink-600">Loading the 3D view…</p>}>
                  <Ripple3D view={view} selected={picked} onSelect={setPicked} resetKey={resetKey} zoom={zoom} rotate={rotate}
                    reducedMotion={reduced} label={`3D dependency view. ${summary}`} onContextLost={() => setContextLost(true)} />
                  <p className="mt-2 text-xs text-ink-600">Drag or use the Rotate buttons to turn the view; scroll or use Zoom. Pick a decision in the list (or click a sphere) to highlight what it affects. Spheres are decisions (size = impact), cubes are activities; thicker red links block work.</p>
                </Suspense>
              ) : (
                <p role="status" className="surface-muted p-4 text-sm text-ink-700">
                  The 3D view needs WebGL, which this browser does not provide. The 2D map and table show the same decisions,
                  activities and relationships.
                </p>
              ))}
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
