import { useRef, type KeyboardEvent, type ReactNode } from "react";

export interface TabDef {
  id: string;
  label: string;
  badge?: number | string;
}

/** WAI-ARIA tabs with roving focus (Arrow keys, Home, End). */
export function Tabs({ tabs, active, onChange, children, label = "Review sections" }: {
  tabs: TabDef[];
  active: string;
  onChange: (id: string) => void;
  children: ReactNode;
  label?: string;
}) {
  const refs = useRef<(HTMLButtonElement | null)[]>([]);

  function onKeyDown(e: KeyboardEvent, index: number) {
    const last = tabs.length - 1;
    const next = { ArrowRight: index === last ? 0 : index + 1, ArrowLeft: index === 0 ? last : index - 1,
      Home: 0, End: last }[e.key];
    if (next === undefined) return;
    e.preventDefault();
    const tab = tabs[next];
    if (!tab) return;
    onChange(tab.id);
    refs.current[next]?.focus();
  }

  return (
    <div>
      <div role="tablist" aria-label={label} className="grid grid-cols-3 gap-1 rounded-xl bg-navy-50 p-1 sm:flex sm:flex-wrap sm:gap-x-1 sm:rounded-none sm:border-b sm:border-slate-200 sm:bg-transparent sm:p-0">
        {tabs.map((t, i) => (
          <button key={t.id} ref={(el) => { refs.current[i] = el; }} role="tab" type="button"
            id={`tab-${t.id}`} aria-selected={active === t.id} aria-controls={`panel-${t.id}`}
            tabIndex={active === t.id ? 0 : -1} onClick={() => onChange(t.id)} onKeyDown={(e) => onKeyDown(e, i)}
            className={`flex min-h-10 min-w-0 shrink-0 items-center justify-center gap-1.5 rounded-lg px-2 py-2 text-[13px] font-medium transition-colors motion-reduce:transition-none sm:-mb-px sm:justify-start sm:rounded-none sm:border-b-2 sm:px-3 sm:py-2.5 sm:text-sm ${
              active === t.id
                ? "bg-white font-semibold text-ink-950 shadow-[var(--shadow-soft)] sm:border-brand-600 sm:bg-transparent sm:shadow-none"
                : "text-ink-700 hover:bg-white/70 hover:text-ink-950 sm:border-transparent sm:hover:border-lavender-300 sm:hover:bg-transparent"}`}>
            {t.label}
            {t.badge !== undefined && (
              <span className={`rounded-full px-1.5 text-xs tabular-nums ${active === t.id ? "bg-ink-900 text-white" : "bg-lavender-100 text-ink-800"}`}>{t.badge}</span>
            )}
          </button>
        ))}
      </div>
      <div role="tabpanel" id={`panel-${active}`} aria-labelledby={`tab-${active}`} tabIndex={0} className="pt-4 focus:outline-none">
        {children}
      </div>
    </div>
  );
}
