import { useCallback, useState } from "react";

import { ErrorBanner } from "./components/common/ErrorBanner";
import { Footer } from "./components/layout/Footer";
import { Header } from "./components/layout/Header";
import { ResultsView } from "./components/layout/ResultsView";
import { RequestPanel } from "./components/request/RequestPanel";
import { useCompare } from "./features/useCompare";
import { useProviders } from "./features/useProviders";
import { useWorkspace } from "./features/useWorkspace";
import type { AnalysisProvider } from "./types/api";

export default function App() {
  const [announcement, setAnnouncement] = useState("");
  const announce = useCallback((m: string) => setAnnouncement(m), []);
  const providers = useProviders();
  const ws = useWorkspace(announce);
  const flow = useCompare(ws.result, ws.replaceWithUndo, announce);

  const sampleRequest = providers.info?.sample_request ?? null;
  const sampleReply = providers.info?.sample_reply ?? null;
  // A live provider is used whenever one is selected; otherwise only the exact built-in sample
  // text can run, as an explicitly labelled walkthrough (never presented as AI output).
  const pick = (text: string, sample: string | null): AnalysisProvider | "" =>
    providers.selected || (sample !== null && text === sample ? "sample" : "");
  const analyseProvider = pick(ws.input, sampleRequest);
  const compareProvider = ws.result?.mode === "sample" ? pick(flow.reply, sampleReply) : providers.selected;

  return (
    <div className="flex min-h-screen flex-col">
      <a href="#main" className="sr-only focus:not-sr-only focus:absolute focus:left-2 focus:top-2 focus:z-50 focus:rounded focus:bg-white focus:px-3 focus:py-2">
        Skip to content
      </a>
      <Header providers={providers} onNew={() => { ws.reset(); flow.discard(); }}
        hasWork={Boolean(ws.result || ws.input)} mode={ws.result?.mode ?? null} />
      <div aria-live="polite" role="status" className="sr-only">{announcement}</div>
      <main id="main" className="mx-auto w-full max-w-7xl flex-1 space-y-5 px-4 py-6 sm:px-6">
        {providers.error && (
          <ErrorBanner message={`${providers.error} The server may be starting up.`} onRetry={providers.reload} />
        )}
        {ws.error && (
          <ErrorBanner message={ws.error.message} requestId={ws.error.requestId}
            onRetry={ws.result ? undefined : () => analyseProvider && ws.analyse(analyseProvider)}
            onDismiss={() => ws.setError(null)} />
        )}
        {ws.result?.mode === "sample" && (
          <div role="note" className="rounded-xl border-2 border-amber-400 bg-amber-50 p-3 text-sm text-amber-950">
            <strong>Sample walkthrough — not a live AI analysis.</strong> The candidate statements were
            written by the team for this sample text. Evidence checks, classification, readiness and
            questions below are computed for real by BriefReady's rules.
          </div>
        )}
        {ws.result ? (
          <ResultsView result={ws.result} ws={ws} flow={flow} canCompare={Boolean(compareProvider)}
            sampleReply={sampleReply} onCompare={() => compareProvider && flow.compare(compareProvider)} />
        ) : (
          <div className="mx-auto max-w-3xl space-y-5">
            <RequestPanel input={ws.input} setInput={ws.setInput} phase={ws.phase}
              onAnalyse={() => analyseProvider && ws.analyse(analyseProvider)}
              onSample={() => sampleRequest && ws.setInput(sampleRequest)} onCancel={ws.cancel}
              canAnalyse={Boolean(analyseProvider)} liveAvailable={providers.info || providers.error ? providers.anyConfigured : null} sampleText={sampleRequest} />
            <HowItWorks />
          </div>
        )}
      </main>
      <Footer />
    </div>
  );
}

function HowItWorks() {
  const steps = [
    ["Paste", "One client request, up to 3,000 characters. Its wording is kept unchanged."],
    ["Review", "Confirmed, Unclear and Missing findings, each Confirmed/Unclear item linked to the exact client phrase."],
    ["Decide", "Accept, edit or reject findings. Readiness, checklist and questions update instantly."],
    ["Copy", "Copy the confirmed-only brief, checklist and up to six client questions."],
  ];
  return (
    <ol className="grid gap-3 sm:grid-cols-2">
      {steps.map(([title, text], i) => (
        <li key={title} className="card p-4">
          <p className="text-xs font-bold text-teal-700">STEP {i + 1}</p>
          <p className="font-semibold">{title}</p>
          <p className="mt-1 text-sm text-slate-600">{text}</p>
        </li>
      ))}
    </ol>
  );
}
