import type { ReactNode } from "react";

import { Icon } from "../../design-system/Icon";
import type { Phase } from "../../features/useWorkspace";
import { MAX_CHARS } from "../../lib/format";

export function RequestPanel({ input, setInput, onAnalyse, onSample, onCancel, phase, canAnalyse,
  liveAvailable, sampleText, providerSlot }: {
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
}) {
  const count = input.length;
  const over = count > MAX_CHARS;
  const empty = input.trim().length === 0;
  const busy = phase === "analysing";
  const isSample = sampleText !== null && input === sampleText;
  const pct = Math.min(100, (count / MAX_CHARS) * 100);

  return (
    <section aria-labelledby="request-heading" className="card overflow-hidden">
      <div className="accent-bar h-1" aria-hidden="true" />
      <form className="space-y-4 p-5 sm:p-6"
        onSubmit={(e) => { e.preventDefault(); if (canAnalyse && !empty && !over) onAnalyse(); }}>
        <div className="flex flex-wrap items-end justify-between gap-3">
          <div>
            <h2 id="request-heading" className="text-lg font-semibold">Paste one client request</h2>
            <p className="text-sm text-ink-600">An email, chat message or call notes — up to 3,000 characters.</p>
          </div>
          <button type="button" className="btn-secondary" onClick={onSample} disabled={busy || !sampleText}>
            <Icon name="spark" /> Use sample request
          </button>
        </div>
        <label htmlFor="request" className="sr-only">Client request</label>
        <textarea id="request" value={input} onChange={(e) => setInput(e.target.value)} rows={9}
          maxLength={MAX_CHARS + 500} disabled={busy} aria-describedby="request-count request-privacy"
          aria-invalid={over}
          placeholder="e.g. “Hi, we need a simple website for our café with a menu and online booking, ideally live next month…”"
          className="input min-h-52 resize-y font-[inherit] text-[15px] leading-relaxed" />
        <div className="flex flex-wrap items-center gap-3 text-sm">
          <div className="h-1 w-24 overflow-hidden rounded-full bg-navy-100" aria-hidden="true">
            <div className={`h-full ${over ? "bg-rose-600" : "accent-bar"}`} style={{ width: `${pct}%` }} />
          </div>
          <span id="request-count" className={over ? "font-semibold text-rose-700" : "text-ink-600"} aria-live="polite">
            {count.toLocaleString()} / {MAX_CHARS.toLocaleString()} characters{over && " — please shorten the request"}
          </span>
          <button type="button" className="btn-ghost ml-auto" onClick={() => setInput("")} disabled={busy || count === 0}>
            Clear
          </button>
        </div>
        <div className="grid gap-4 sm:grid-cols-[minmax(0,14rem)_minmax(0,1fr)] sm:items-start">
          {providerSlot}
          <p id="request-privacy" className="surface-muted flex gap-2 p-3 text-sm text-ink-700">
            <Icon name="lock" className="mt-0.5 h-4 w-4 text-brand-700" />
            <span>
              <strong className="text-ink-900">Privacy:</strong> your text is sent to the AI provider you select
              (Gemini or OpenAI) for analysis. Remove confidential or personal details first. BriefReady keeps no
              server-side copy unless you choose to share it with your client.
            </span>
          </p>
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
          {liveAvailable === false && !busy && (
            <span className="text-sm text-ink-600">
              No live AI provider is configured on this server. The labelled sample walkthrough still works.
            </span>
          )}
        </div>
      </form>
    </section>
  );
}
