import type { useProviders } from "../../features/useProviders";
import type { AnalysisProvider } from "../../types/api";

type Providers = ReturnType<typeof useProviders>;

/** The AI provider choice (names only; keys never leave the server). One instance per page. */
export function ProviderSelect({ providers, compact = false }: { providers: Providers; compact?: boolean }) {
  const { info, selected, setSelected, error } = providers;
  const configured = info?.providers.filter((p) => p.configured).length ?? 0;
  return (
    <div className={compact ? "flex min-w-0 max-w-full items-center gap-2" : "space-y-1"}>
      <label htmlFor="provider" className={compact ? "shrink-0 text-sm text-ink-600" : "text-sm font-medium text-ink-800"}>
        AI provider
      </label>
      <select id="provider" value={selected} onChange={(e) => setSelected(e.target.value as AnalysisProvider)}
        aria-describedby="provider-status"
        className={`rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-sm text-ink-900 focus:border-brand-600 focus:ring-2 focus:ring-brand-600/25 focus:outline-hidden ${compact ? "min-w-0 max-w-full flex-1" : "w-full"}`}>
        {!info && <option value="">{error ? "Server unavailable" : "Loading…"}</option>}
        {info?.providers.map((p) => (
          <option key={p.name} value={p.name} disabled={!p.configured}>
            {p.label}{p.configured ? "" : " — not configured"}
          </option>
        ))}
        {info && configured === 0 && <option value="">No live provider configured</option>}
      </select>
      <span id="provider-status" className="sr-only">
        {info ? `${configured} providers configured` : "Provider status unknown"}
      </span>
    </div>
  );
}
