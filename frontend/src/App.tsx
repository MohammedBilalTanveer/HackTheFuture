import { useCallback, useEffect, useState } from "react";

import { ErrorBanner } from "./components/common/ErrorBanner";
import { ProviderSelect } from "./components/common/ProviderSelect";
import { AppShell } from "./components/layout/AppShell";
import { SampleNotice } from "./components/common/SampleNotice";
import { Header } from "./components/layout/Header";
import type { WorkspaceTab } from "./components/layout/ResultsView";
import { RequestPanel } from "./components/request/RequestPanel";
import { Icon } from "./design-system/Icon";
import { EmptyState } from "./design-system/primitives";
import { useCompare } from "./features/useCompare";
import { useHistory } from "./features/useHistory";
import { useProviders } from "./features/useProviders";
import { useServerWake } from "./features/useServerWake";
import { parseOwnerFragment, useShare } from "./features/useShare";
import { useWorkspace } from "./features/useWorkspace";
import { navigate, takeFragment, useRoute } from "./lib/router";
import { onServerReady } from "./lib/serverWake";
import { Link } from "./components/common/Link";
import { StartPage } from "./pages/StartPage";
import { ProjectBackup } from "./components/history/ProjectBackup";
import { useProjectActions } from "./features/useProjectActions";
import type { AnalysisProvider, AnalysisResponse } from "./types/api";
import { HistoryPage, ResultsView, ReviewPage, RipplePage, SharePage, prefetchWorkspace } from "./pages/lazyPages";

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
    prefetchWorkspace();
    const data = await ws.analyse(analyseProvider);
    if (data) {
      history.record("Initial analysis", data);
      setTab("findings");
      window.scrollTo?.({ top: 0 });
      document.getElementById("main")?.focus({ preventScroll: true });
    }
  };
  const { importProject, saveVersion, restoreSnapshot } = useProjectActions(ws, history, announce);
  const openTab = (t: WorkspaceTab) => { setTab(t); navigate("/"); };

  if (route === "/review") {
    return (
      <AppShell announcement={announcement} toast={toast} clearToast={clearToast} wake={wake}
        header={<Header route={route} showNav={false} mode={null} hasWork={false} onNew={() => navigate("/")} minimal />}>
        <ReviewPage announce={announce} />
      </AppShell>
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
      <EmptyState page icon="doc" title="Start with a client request"
        action={<Link to="/" className="btn-primary"><Icon name="arrowRight" /> Go to the workspace</Link>}>
        {route === "/share" && share.access ? "Analyse or restore the workspace first, then manage your shared review here."
          : "This view is built from an analysed request. Nothing is shown until there is real evidence to work from."}
      </EmptyState>
    );
  } else if (route === "/ripple") {
    page = <RipplePage result={result} previous={ws.previous} onOpenQuestions={() => openTab("questions")} onAsk={() => navigate("/share")} />;
  } else if (route === "/history") {
    page = <HistoryPage history={history} result={result} onSave={saveVersion} onImport={importProject} busy={ws.phase !== "idle"}
      onRestore={restoreSnapshot} />;
  } else if (route === "/share") {
    page = <SharePage share={share} result={result} onBring={(text) => { flow.setReply(text); openTab("changes"); announce("Client words copied into Compare reply."); }} />;
  } else {
    page = <ResultsView result={result} ws={ws} flow={flow} canCompare={Boolean(compareProvider)} sampleReply={sampleReply}
      providerSlot={<ProviderSelect providers={providers} compact />}
      onCompare={() => compareProvider && flow.compare(compareProvider)} tab={tab} setTab={setTab} onSaveVersion={saveVersion} />;
  }

  return (
    <AppShell announcement={announcement} toast={toast} clearToast={clearToast} wake={wake} hero={!result && route === "/"}
      header={<Header route={route} showNav={Boolean(result)} mode={result?.mode ?? null} hasWork={Boolean(result || ws.input)}
        onNew={() => { ws.reset(); flow.discard(); setTab("findings"); navigate("/"); }} />}>
      {providers.error && (
        <ErrorBanner message={providers.error} onRetry={() => void providers.reload()} />
      )}
      {ws.error && (
        <ErrorBanner message={ws.error.message} requestId={ws.error.requestId}
          onRetry={ws.result ? undefined : () => void runAnalysis()} onDismiss={() => ws.setError(null)} />
      )}
      {result?.mode === "sample" && route !== "/share" && <SampleNotice />}
      {page}
    </AppShell>
  );
}
