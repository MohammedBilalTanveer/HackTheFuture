import { useEffect, useId, useRef } from "react";

import { Icon } from "../../design-system/Icon";
import type { ServerWake, WakeStep } from "../../features/useServerWake";

const STEPS: { id: WakeStep; label: string }[] = [
  { id: "waking", label: "Waking the server" },
  { id: "loading", label: "Loading AI providers" },
  { id: "ready", label: "Ready" },
];
/** Typical free-tier wake time, used only to pace the progress bar (never shown as a promise). */
const TYPICAL_S = 50;

/**
 * Shown while the free Render API wakes from sleep instead of an error. A modal dialog (focus
 * stays inside, Escape minimises) that can shrink to a small corner pill so people can read the
 * page meanwhile. It closes by itself once the server answers.
 */
export function WakeScreen({ wake }: { wake: ServerWake }) {
  const ref = useRef<HTMLDialogElement>(null);
  const titleId = useId();
  const descId = useId();
  const showDialog = wake.visible && !wake.minimized;

  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    if (showDialog && !el.open) {
      if (typeof el.showModal === "function") el.showModal();
      else el.setAttribute("open", "");
    } else if (!showDialog && el.open) {
      if (typeof el.close === "function") el.close();
      else el.removeAttribute("open");
    }
  }, [showDialog]);

  const current = STEPS.findIndex((s) => s.id === wake.step);
  // Eases towards 90 % over the typical wake time; jumps on later steps. Decorative only.
  const pct = wake.step === "ready" ? 100
    : wake.step === "loading" ? 94
    : Math.round(90 * (1 - Math.exp(-wake.elapsed / (TYPICAL_S / 2))));
  const timer = wake.elapsed < 60 ? `${wake.elapsed} s` : `${Math.floor(wake.elapsed / 60)} min ${wake.elapsed % 60} s`;

  return (
    <>
      <dialog ref={ref} aria-labelledby={titleId} aria-describedby={descId}
        onCancel={(e) => { e.preventDefault(); if (!wake.failed) wake.minimize(); }}
        className="m-auto w-[min(30rem,calc(100vw-2rem))] overflow-hidden rounded-[var(--radius-card)] border border-slate-200 bg-white p-0 text-ink-900 shadow-[var(--shadow-lift)] backdrop:bg-ink-950/30 backdrop:backdrop-blur-sm">
        {showDialog && (
          <div className="px-6 pt-7 pb-5 text-center sm:px-8">
            <div className="relative mx-auto grid h-20 w-20 place-items-center" aria-hidden="true">
              {!wake.failed && wake.step !== "ready" && (
                <>
                  <span className="wake-ring absolute inset-0 rounded-full border border-brand-200" />
                  <span className="wake-ring absolute inset-0 rounded-full border border-brand-200 [animation-delay:1.2s]" />
                </>
              )}
              <span className={`grid h-14 w-14 place-items-center rounded-2xl text-white shadow-sm ${wake.failed ? "bg-rose-600" : wake.step === "ready" ? "bg-emerald-600" : "bg-gradient-to-br from-brand-600 to-indigo-600"}`}>
                <Icon name={wake.failed ? "alert" : wake.step === "ready" ? "check" : "clock"} className="h-7 w-7" />
              </span>
            </div>
            <p className="mt-4 text-xs font-semibold tracking-[0.18em] text-brand-700 uppercase">BriefReady</p>
            <h2 id={titleId} className="mt-1 text-xl font-semibold text-balance">
              {wake.failed ? "The server is still not answering" : wake.step === "ready" ? "Ready — thanks for waiting" : "Please wait — the server is waking up"}
            </h2>
            <p id={descId} className="mx-auto mt-2 max-w-sm text-sm text-pretty text-ink-600">
              {wake.failed
                ? "It may be restarting or temporarily down. Your text stays in this browser tab. Try again in a minute."
                : "BriefReady runs on a free server that sleeps when nobody is using it. Waking it usually takes 30–60 seconds. This page continues by itself — no need to refresh."}
            </p>

            {!wake.failed && (
              <>
                <div className="mt-5 h-1.5 overflow-hidden rounded-full bg-slate-100" aria-hidden="true">
                  {/* scaleX, not width: animating a transform needs no layout work per frame. */}
                  <div className="h-full origin-left rounded-full bg-gradient-to-r from-brand-600 to-indigo-500 transition-transform duration-1000 ease-out motion-reduce:transition-none"
                    style={{ transform: `scaleX(${Math.max(pct, 4) / 100})` }} />
                </div>
                <p className="mt-2 text-sm font-medium text-brand-700 tabular-nums">
                  {wake.step === "ready" ? "Connected" : <>Waiting <span className="sr-only">for</span> {timer}</>}
                </p>
                <ol className="mx-auto mt-4 w-fit space-y-2.5 text-left text-sm">
                  {STEPS.map((s, i) => {
                    const state = i < current || wake.step === "ready" ? "done" : i === current ? "active" : "todo";
                    return (
                      <li key={s.id} className="flex items-center gap-3" aria-current={state === "active" ? "step" : undefined}>
                        <span aria-hidden="true" className={`grid h-6 w-6 shrink-0 place-items-center rounded-full border ${
                          state === "done" ? "border-emerald-600 bg-emerald-600 text-white"
                          : state === "active" ? "border-brand-600 text-brand-600" : "border-slate-300 text-slate-400"}`}>
                          {state === "done" ? <Icon name="check" className="h-3.5 w-3.5" />
                            : state === "active" ? <span className="h-3.5 w-3.5 animate-spin rounded-full border-2 border-current border-t-transparent motion-reduce:animate-none" />
                            : <span className="h-1.5 w-1.5 rounded-full bg-current" />}
                        </span>
                        <span className={state === "todo" ? "text-ink-500" : "font-medium text-ink-900"}>
                          {s.label}<span className="sr-only">{state === "done" ? " (done)" : state === "active" ? " (in progress)" : " (waiting)"}</span>
                        </span>
                      </li>
                    );
                  })}
                </ol>
              </>
            )}

            <div className="mt-6 flex justify-center">
              {wake.failed
                ? <button type="button" className="btn-primary" onClick={wake.retry}>Try again</button>
                : wake.step !== "ready" && (
                  <button type="button" className="btn-ghost" onClick={wake.minimize}>
                    <Icon name="layout" className="h-4 w-4" /> Browse while it wakes up
                  </button>
                )}
            </div>
          </div>
        )}
      </dialog>

      {wake.visible && wake.minimized && (
        <button type="button" onClick={wake.expand}
          className="fixed right-4 bottom-4 z-40 flex items-center gap-2 rounded-full border border-brand-200 bg-white py-2 pr-4 pl-3 text-sm font-medium text-ink-900 shadow-[var(--shadow-lift)] hover:border-brand-400 focus-visible:ring-2 focus-visible:ring-brand-600/50 focus-visible:outline-hidden">
          <span aria-hidden="true" className="h-3.5 w-3.5 animate-spin rounded-full border-2 border-brand-600 border-t-transparent motion-reduce:animate-none" />
          <span>Server waking up <span className="text-ink-600 tabular-nums">· {timer}</span></span>
          <span className="sr-only">— show details</span>
        </button>
      )}
    </>
  );
}
