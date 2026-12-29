import type { ReactNode } from "react";

import { Icon } from "../../design-system/Icon";
import type { Phase } from "../../features/useWorkspace";
import { MAX_CHARS } from "../../lib/format";

export function RequestPanel({ input, setInput, onAnalyse, onSample, onCancel, phase, canAnalyse,
  liveAvailable, sampleText, providerSlot, footer }: {
  input: string;
  setInput: (v: string) => void;
  onAnalyse: () => void;
  onSample: () => void;
  onCancel: () => void;
  phase: Phase;
  canAnalyse: boolean;
  /** null while the provider list is still loading (e.g. a sleeping server waking up). */
  liveAvailable: boolean | null;
  sampleText: string | null;
  providerSlot: ReactNode;
  /** Rendered below the form (outside it), e.g. project import. */
  footer?: ReactNode;
}) {
  const count = input.length;
  const over = count > MAX_CHARS;
  const empty = input.trim().length === 0;
  const busy = phase === "analysing";
  const isSample = sampleText !== null && input === sampleText;
  const pct = Math.min(100, (count / MAX_CHARS) * 100);

  return (
    <section aria-labelledby="request-heading" className="card @container overflow-hidden shadow-[var(--shadow-lift)]">
      <div className="accent-bar h-1" aria-hidden="true" />
      <form className="space-y-4 p-5 sm:p-7"
        onSubmit={(e) => { e.preventDefault(); if (canAnalyse && !empty && !over) onAnalyse(); }}>
        <div className="flex flex-wrap items-start justify-between gap-x-4 gap-y-3">
          <div className="min-w-0 flex-1 basis-56">
            <h2 id="request-heading" className="text-lg font-semibold text-ink-950 sm:text-xl">Add a client request</h2>
            <p className="mt-0.5 text-sm text-ink-600">Paste an email, message or call notes. Up to 3,000 characters.</p>
          </div>
          <button type="button" className="btn-secondary shrink-0 whitespace-nowrap" onClick={onSample} disabled={busy || !sampleText}>
            <Icon name="spark" /> Load sample request
          </button>
        </div>
        <label htmlFor="request" className="sr-only">Client request</label>
        <textarea id="request" value={input} onChange={(e) => setInput(e.target.value)} rows={8}
          maxLength={MAX_CHARS + 500} disabled={busy} aria-describedby="request-count request-privacy"
          aria-invalid={over}
          placeholder="e.g. “Hi, we need a simple website for our café with a menu and online booking, ideally live next month…”"
          className="input min-h-48 resize-y px-3.5 py-3 font-[inherit] text-[15px] leading-relaxed" />
        <div className="-mt-1 flex flex-wrap items-center gap-3 text-sm">
          <div className="h-1.5 w-14 overflow-hidden rounded-full bg-navy-100 sm:w-24" aria-hidden="true">
            <div className={`h-full ${over ? "bg-rose-600" : "accent-bar"}`} style={{ width: `${pct}%` }} />
          </div>
          <span id="request-count" className={over ? "font-semibold text-rose-700" : "text-ink-600"} aria-live="polite">
            {count.toLocaleString()} / {MAX_CHARS.toLocaleString()} characters{over && " — please shorten the request"}
          </span>
          <button type="button" className="btn-ghost ml-auto" onClick={() => setInput("")} disabled={busy || count === 0}>
            Clear
          </button>
        </div>
        {providerSlot}
        {/* One full-width strip under the provider choice: the essential sentence is always visible. */}
        <div id="request-privacy" className="flex gap-2.5 rounded-lg border border-slate-200 bg-slate-50/70 px-3.5 py-2.5 text-[13px] leading-snug text-ink-700">
          <Icon name="lock" className="mt-0.5 h-4 w-4 shrink-0 text-brand-700" />
          <div className="min-w-0">
            <p>
              <strong className="font-semibold text-ink-900">Your privacy.</strong> Your request is sent to your
              selected AI provider for analysis. BriefReady does not keep a server-side copy unless you choose to
              share your project.
            </p>
            <details className="group mt-1">
              <summary className="inline-flex cursor-pointer items-center gap-1 rounded font-medium text-brand-700 hover:text-brand-800">
                Privacy details
                <Icon name="chevron" className="h-3.5 w-3.5 transition-transform group-open:rotate-90 motion-reduce:transition-none" />
              </summary>
              <p className="mt-1">
                Avoid including confidential or personal information. Gemini or OpenAI processes the text under its
                own data terms. Nothing is sent to your client unless you create a review link.
              </p>
            </details>
          </div>
        </div>
        <div className="flex flex-wrap items-center gap-3 border-t border-slate-100 pt-4">
          {busy ? (
            <>
              <span role="status" className="inline-flex items-center gap-2 text-sm font-medium text-ink-800">
                <span className="h-4 w-4 rounded-full border-2 border-brand-600 border-t-transparent motion-safe:animate-spin" aria-hidden="true" />
                Analysing — extracting statements, verifying quotes, scoring readiness…
              </span>
              <button type="button" className="btn-secondary" onClick={onCancel}>Cancel</button>
            </>
          ) : (
            <button type="submit" className="btn-primary px-5 py-2.5" disabled={!canAnalyse || empty || over}>
              {isSample && liveAvailable === false ? "Run sample walkthrough" : "Analyse request"}
              <Icon name="arrowRight" />
            </button>
          )}
          {liveAvailable === null && !busy && (
            <span role="status" className="text-sm text-ink-600">
              Connecting to the BriefReady server… a sleeping free server can take up to a minute.
            </span>
          )}
          {liveAvailable !== null && !busy && canAnalyse && (empty || over) && (
            <span className="text-sm text-ink-600">
              {over ? "Shorten the request to analyse it." : "Paste a request, or use the sample, to analyse."}
            </span>
          )}
          {liveAvailable === false && !busy && (
            <span className="text-sm text-ink-600">
              No live AI provider is configured on this server. The labelled sample walkthrough still works.
            </span>
          )}
        </div>
      </form>
      {footer && (
        <div className="flex flex-wrap items-center gap-x-3 gap-y-1 border-t border-slate-100 bg-slate-50/60 px-5 py-2.5 text-sm text-ink-600 sm:px-7">
          <span>Have a saved project file?</span>
          {footer}
        </div>
      )}
    </section>
  );
}
