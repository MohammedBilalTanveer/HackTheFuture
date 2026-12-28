import { MAX_CHARS } from "../../lib/format";
import type { Phase } from "../../features/useWorkspace";

export function RequestPanel({ input, setInput, onAnalyse, onSample, onCancel, phase, canAnalyse,
  liveAvailable, sampleText }: {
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
}) {
  const count = input.length;
  const over = count > MAX_CHARS;
  const empty = input.trim().length === 0;
  const busy = phase === "analysing";
  const isSample = sampleText !== null && input === sampleText;

  return (
    <section aria-labelledby="request-heading" className="card p-5 sm:p-6">
      <h2 id="request-heading" className="text-xl font-semibold">Paste one client request</h2>
      <p className="mt-1 text-sm text-slate-600">
        BriefReady separates what the client actually said from what still needs their answer.
        Nothing is sent to the client.
      </p>
      <form className="mt-4 space-y-3" onSubmit={(e) => { e.preventDefault(); if (canAnalyse && !empty && !over) onAnalyse(); }}>
        <label htmlFor="request" className="sr-only">Client request</label>
        <textarea id="request" value={input} onChange={(e) => setInput(e.target.value)} rows={10}
          maxLength={MAX_CHARS + 500} disabled={busy} aria-describedby="request-count request-privacy"
          aria-invalid={over} placeholder="e.g. “Hi, we need a simple website for our café with a menu and online booking, ideally live next month…”"
          className="input min-h-48 resize-y font-[inherit] leading-relaxed" />
        <div className="flex flex-wrap items-center justify-between gap-2 text-sm">
          <span id="request-count" className={over ? "font-semibold text-rose-700" : "text-slate-600"} aria-live="polite">
            {count.toLocaleString()} / {MAX_CHARS.toLocaleString()} characters{over && " — please shorten the request"}
          </span>
          <div className="flex gap-2">
            <button type="button" className="btn-ghost" onClick={onSample} disabled={busy || !sampleText}>
              Use sample request
            </button>
            <button type="button" className="btn-ghost" onClick={() => setInput("")} disabled={busy || count === 0}>
              Clear
            </button>
          </div>
        </div>
        <p id="request-privacy" className="rounded-lg bg-navy-50 p-3 text-sm text-navy-800">
          <strong>Privacy:</strong> your text is sent to the AI provider you select (Gemini or OpenAI)
          for analysis. Remove confidential or personal details first. BriefReady keeps no server-side
          copy; your draft stays in this browser tab only.
        </p>
        <div className="flex flex-wrap items-center gap-3">
          {busy ? (
            <>
              <span role="status" className="inline-flex items-center gap-2 text-sm font-medium text-navy-800">
                <span className="h-4 w-4 rounded-full border-2 border-teal-600 border-t-transparent motion-safe:animate-spin" aria-hidden="true" />
                Analysing — extracting statements, verifying quotes, scoring readiness…
              </span>
              <button type="button" className="btn-secondary" onClick={onCancel}>Cancel</button>
            </>
          ) : (
            <button type="submit" className="btn-primary" disabled={!canAnalyse || empty || over}>
              {isSample && liveAvailable === false ? "Run sample walkthrough" : "Analyse request"}
            </button>
          )}
          {liveAvailable === null && !busy && (
            <span role="status" className="text-sm text-slate-600">
              Connecting to the BriefReady server… a sleeping free server can take up to a minute.
            </span>
          )}
          {liveAvailable === false && !busy && (
            <span className="text-sm text-slate-600">
              No live AI provider is configured on this server. The labelled sample walkthrough still works.
            </span>
          )}
        </div>
      </form>
    </section>
  );
}
