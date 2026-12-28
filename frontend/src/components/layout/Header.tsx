import type { useProviders } from "../../features/useProviders";
import type { AnalysisProvider } from "../../types/api";

type Providers = ReturnType<typeof useProviders>;

export function Header({ providers, onNew, hasWork, mode }: {
  providers: Providers;
  onNew: () => void;
  hasWork: boolean;
  mode: "live" | "sample" | null;
}) {
  const { info, selected, setSelected, error } = providers;
  return (
    <header className="sticky top-0 z-20 border-b border-navy-800 bg-navy-900 text-white">
      <div className="mx-auto flex max-w-7xl flex-wrap items-center gap-3 px-4 py-2.5 sm:px-6">
        <a href="/" className="flex items-center gap-2 font-semibold tracking-tight" aria-label="BriefReady home">
          <img src="/favicon.svg" alt="" className="h-7 w-7" />
          <span className="text-lg">BriefReady</span>
        </a>
        <span className="hidden text-sm text-navy-100 md:inline">Evidence-linked project brief review</span>
        <div className="ml-auto flex flex-wrap items-center gap-2">
          <label htmlFor="provider" className="text-sm text-navy-100">AI provider</label>
          <select id="provider" value={selected} onChange={(e) => setSelected(e.target.value as AnalysisProvider)}
            className="rounded-md border border-navy-700 bg-navy-800 px-2 py-1.5 text-sm text-white focus:outline-none focus:ring-2 focus:ring-teal-400"
            aria-describedby="provider-status">
            {!info && <option value="">{error ? "Server unavailable" : "Loading…"}</option>}
            {info?.providers.map((p) => (
              <option key={p.name} value={p.name} disabled={!p.configured}>
                {p.label}{p.configured ? "" : " — not configured"}
              </option>
            ))}
            {info && !info.providers.some((p) => p.configured) && <option value="">No live provider configured</option>}
          </select>
          <span id="provider-status" className="sr-only">
            {info ? `${info.providers.filter((p) => p.configured).length} providers configured` : "Provider status unknown"}
          </span>
          {mode === "sample" && (
            <span className="rounded-full bg-amber-300 px-2 py-0.5 text-xs font-bold text-navy-950">SAMPLE</span>
          )}
          <button type="button" onClick={onNew} disabled={!hasWork}
            className="rounded-md bg-teal-500 px-3 py-1.5 text-sm font-semibold text-navy-950 hover:bg-teal-400 disabled:opacity-50">
            New analysis
          </button>
        </div>
      </div>
    </header>
  );
}
