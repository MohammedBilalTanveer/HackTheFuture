import { lazy, Suspense, useCallback, useEffect, useState } from "react";

import { ErrorBanner } from "./components/common/ErrorBanner";
import { WakeScreen } from "./components/common/WakeScreen";
import { ProviderSelect } from "./components/common/ProviderSelect";
import { Footer } from "./components/layout/Footer";
import { Header } from "./components/layout/Header";
import { ResultsView, type WorkspaceTab } from "./components/layout/ResultsView";
import { RequestPanel } from "./components/request/RequestPanel";
import { Icon } from "./design-system/Icon";
import { EmptyState, Toast } from "./design-system/primitives";
import { useCompare } from "./features/useCompare";
import { useHistory } from "./features/useHistory";
import { useProviders } from "./features/useProviders";
import { type ServerWake, useServerWake } from "./features/useServerWake";
import { parseOwnerFragment, useShare } from "./features/useShare";
import { useWorkspace } from "./features/useWorkspace";
import { navigate, takeFragment, useRoute } from "./lib/router";
import { onServerReady } from "./lib/serverWake";
import { Link } from "./components/common/Link";
import { StartPage } from "./pages/StartPage";
import { ProjectBackup } from "./components/history/ProjectBackup";
import type { ImportedProject } from "./features/useProjectImport";
import type { AnalysisProvider, AnalysisResponse } from "./types/api";

// Secondary views load on demand so the first screen ships only what it needs.
const RipplePage = lazy(() => import("./pages/RipplePage").then((m) => ({ default: m.RipplePage })));
const HistoryPage = lazy(() => import("./pages/HistoryPage").then((m) => ({ default: m.HistoryPage })));
const SharePage = lazy(() => import("./pages/SharePage").then((m) => ({ default: m.SharePage })));
const ReviewPage = lazy(() => import("./pages/ReviewPage").then((m) => ({ default: m.ReviewPage })));

function PageFallback() {
  return <p role="status" className="py-16 text-center text-sm text-ink-600">Loading…</p>;
}

const TITLES = { "/": "Workspace", "/ripple": "Decision Ripple", "/history": "Version history", "/share": "Client review", "/review": "Project review" };

export default function App() {
  const route = useRoute();
  const [announcement, setAnnouncement] = useState("");
  const [toast, setToast] = useState("");
  const announce = useCallback((m: string) => { setAnnouncement(m); setToast(m); }, []);
  const clearToast = useCallback(() => setToast(""), []);
  const [tab, setTab] = useState<WorkspaceTab>("findings");
  const providers = useProviders();
  const ws = useWorkspace(announce);
  const history = useHistory();
  const share = useShare(announce);
  const onApplied = useCallback((next: AnalysisResponse) => {
    ws.replaceWithUndo(next);
    history.record("Accepted client reply changes", next);
  }, [ws, history]);
  const flow = useCompare(ws.result, onApplied, announce);
  // A sleeping free-tier server gets a "waking up" screen, not an error; it loads the provider
  // list once awake. A failed analysis is not re-run automatically (it may cost an AI call).
  // Only "could not connect" is cleared: a timeout may be a slow AI provider, not a sleeping server.
  const wake = useServerWake(providers.reload, announce);
  const { error: wsError, setError: setWsError } = ws;
  useEffect(() => onServerReady(() => {
    if (wsError?.code === "network_error") {
      setWsError(null);
      announce("The server is ready. Press Analyse again to continue.");
    }
  }), [wsError, setWsError, announce]);

  useEffect(() => { document.title = `${TITLES[route]} · BriefReady`; }, [route]);
  useEffect(() => {
    if (route !== "/share" || !window.location.hash.startsWith("#owner=")) return;
    const access = parseOwnerFragment(takeFragment());
    if (access) share.adopt(access);
  }, [route, share]);

  const sampleRequest = providers.info?.sample_request ?? null;
  const sampleReply = providers.info?.sample_reply ?? null;
  // A live provider is used whenever one is selected; otherwise only the exact built-in sample
  // text can run, as an explicitly labelled walkthrough (never presented as AI output).
  const pick = (text: string, sample: string | null): AnalysisProvider | "" =>
    providers.selected || (sample !== null && text === sample ? "sample" : "");
  const analyseProvider = pick(ws.input, sampleRequest);
  const compareProvider = ws.result?.mode === "sample" ? pick(flow.reply, sampleReply) : providers.selected;
  const runAnalysis = async () => {
    if (!analyseProvider) return;
    const data = await ws.analyse(analyseProvider);
    if (data) {
      history.record("Initial analysis", data);
      setTab("findings");
      window.scrollTo?.({ top: 0 });
      document.getElementById("main")?.focus({ preventScroll: true });
    }
  };
  /** Import a verified backup: older versions join the history, the file's current state
   *  becomes the workspace and the one it replaces stays undoable. */
  const importProject = (p: ImportedProject) => {
    if (ws.result) history.record("Before import", ws.result);
    for (const h of [...p.history].reverse()) history.record(`Imported: ${h.label}`, h.result, h.at);
    ws.replaceWithUndo(p.current.result);
    history.record("Imported project", p.current.result);
    const lost = p.current.integrity.demoted.length;
    announce(lost ? `Project imported. ${lost} findings could not be verified and need review.` : "Project imported and verified.");
    navigate("/");
  };

  const saveVersion = () => {
    if (!ws.result) return;
    history.record(`Saved ${new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}`, ws.result);
    announce("Version saved to history.");
  };
  const openTab = (t: WorkspaceTab) => { setTab(t); navigate("/"); };

  if (route === "/review") {
    return (
      <Shell route={route} announcement={announcement} toast={toast} clearToast={clearToast} wake={wake}
        header={<Header route={route} showNav={false} mode={null} hasWork={false} onNew={() => navigate("/")} minimal />}>
        <ReviewPage announce={announce} />
      </Shell>
    );
  }

  const result = ws.result;
  let page;
  if (!result) {
    page = route === "/" ? (
      <StartPage form={
        <RequestPanel input={ws.input} setInput={ws.setInput} phase={ws.phase} onAnalyse={() => void runAnalysis()}
          onSample={() => sampleRequest && ws.setInput(sampleRequest)} onCancel={ws.cancel}
          canAnalyse={Boolean(analyseProvider)} liveAvailable={providers.info || providers.error ? providers.anyConfigured : null}
          sampleText={sampleRequest} providerSlot={<ProviderSelect providers={providers} />}
          footer={<ProjectBackup result={null} snapshots={[]} onImport={importProject} compact />} />
      } />
    ) : (
      <EmptyState icon="doc" title="Start with a client request"
        action={<Link to="/" className="btn-primary"><Icon name="arrowRight" /> Go to the workspace</Link>}>
        {route === "/share" && share.access ? "Analyse or restore the workspace first, then manage your shared review here."
          : "This view is built from an analysed request. Nothing is shown until there is real evidence to work from."}
      </EmptyState>
    );
  } else if (route === "/ripple") {
    page = <RipplePage result={result} previous={ws.previous} onOpenQuestions={() => openTab("questions")} onAsk={() => navigate("/share")} />;
  } else if (route === "/history") {
    page = <HistoryPage history={history} result={result} onSave={saveVersion} onImport={importProject} busy={ws.phase !== "idle"}
      onRestore={async (s) => {
        history.record("Before restore", result);
        const data = await ws.restore(s.state, `Restored “${s.label}”.`);
        if (data) history.record(`Restored “${s.label}”`, data);
      }} />;
  } else if (route === "/share") {
    page = <SharePage share={share} result={result} onBring={(text) => { flow.setReply(text); openTab("changes"); announce("Client words copied into Compare reply."); }} />;
  } else {
    page = <ResultsView result={result} ws={ws} flow={flow} canCompare={Boolean(compareProvider)} sampleReply={sampleReply}
      providerSlot={<ProviderSelect providers={providers} compact />}
      onCompare={() => compareProvider && flow.compare(compareProvider)} tab={tab} setTab={setTab} onSaveVersion={saveVersion} />;
  }

  return (
    <Shell route={route} announcement={announcement} toast={toast} clearToast={clearToast} wake={wake} hero={!result && route === "/"}
      header={<Header route={route} showNav={Boolean(result)} mode={result?.mode ?? null} hasWork={Boolean(result || ws.input)}
        onNew={() => { ws.reset(); flow.discard(); setTab("findings"); navigate("/"); }} />}>
      {providers.error && (
        <ErrorBanner message={providers.error} onRetry={() => void providers.reload()} />
      )}
      {ws.error && (
        <ErrorBanner message={ws.error.message} requestId={ws.error.requestId}
          onRetry={ws.result ? undefined : () => void runAnalysis()} onDismiss={() => ws.setError(null)} />
      )}
      {result?.mode === "sample" && route !== "/share" && (
        <div role="note" className="flex gap-2 rounded-xl border border-amber-300 bg-amber-50 p-3 text-sm text-amber-950">
          <Icon name="info" className="mt-0.5 h-4 w-4" />
          <p><strong>Sample walkthrough — not a live AI analysis.</strong> The candidate statements were written by the team for
            this sample text. Evidence checks, classification, readiness, questions and the Decision Ripple are computed for real
            by BriefReady's rules.</p>
        </div>
      )}
      {page}
    </Shell>
  );
}

function Shell({ header, children, announcement, toast, clearToast, wake, hero = false }: {
  route: string;
  wake: ServerWake;
  hero?: boolean;
  header: React.ReactNode;
  children: React.ReactNode;
  announcement: string;
  toast: string;
  clearToast: () => void;
}) {
  return (
    <div className={`flex min-h-screen flex-col ${hero ? "hero-bg" : ""}`}>
      <a href="#main" className="sr-only focus:not-sr-only focus:absolute focus:top-2 focus:left-2 focus:z-50 focus:rounded focus:bg-white focus:px-3 focus:py-2">
        Skip to content
      </a>
      {header}
      <div aria-live="polite" role="status" className="sr-only">{announcement}</div>
      <main id="main" tabIndex={-1} className="page-container flex-1 space-y-5 py-6 focus:outline-none lg:py-8">
        <Suspense fallback={<PageFallback />}>{children}</Suspense>
      </main>
      <Footer />
      <Toast message={toast} onDone={clearToast} />
      <WakeScreen wake={wake} />
    </div>
  );
}
