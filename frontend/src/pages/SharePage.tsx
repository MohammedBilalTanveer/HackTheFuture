import { useState } from "react";

import { CopyButton } from "../components/common/CopyButton";
import { ErrorBanner } from "../components/common/ErrorBanner";
import { ResponsesList } from "../components/share/ResponsesList";
import { Activity, Invitations, Versions } from "../components/share/SharePanels";
import { Dialog } from "../design-system/Dialog";
import { Icon } from "../design-system/Icon";
import { EmptyState, PageHeader } from "../design-system/primitives";
import { when } from "../lib/format";
import { ownerLink, parseOwnerFragment, type Share } from "../features/useShare";
import type { AnalysisResponse } from "../types/api";

const PROMISES = [
  ["lock", "Private, expiring links", "Each invitation is a random key. Only its fingerprint is stored; you can revoke it at any time."],
  ["shield", "Your evidence stays intact", "Clients answer, comment and approve. They can never edit findings, statuses or the client's original words."],
  ["compare", "Changes stay consent-gated", "Client replies come back to you. Nothing enters the brief until you accept it in Compare."],
  ["clock", "Kept for 30 days", "Shared workspaces, versions and responses are deleted automatically after 30 days, or now if you delete them."],
] as const;

/** Owner side of client collaboration. */
export function SharePage({ share, result, onBring }: {
  share: Share;
  result: AnalysisResponse;
  onBring: (text: string) => void;
}) {
  const [title, setTitle] = useState("Project brief");
  const [reopen, setReopen] = useState("");
  const [confirmDelete, setConfirmDelete] = useState(false);
  const { data, access, error } = share;
  const unavailable = error?.code === "collaboration_unavailable";

  if (!access) {
    return (
      <div className="space-y-6">
        <PageHeader eyebrow="Client collaboration" title="Review the brief with your client">
          <p>Share a read-only review of the current brief. Your client can answer open questions, clarify unclear items,
            comment on requirements and accept or ask to change proposed scope.</p>
        </PageHeader>
        {unavailable ? (
          <EmptyState icon="lock" title="Client sharing is not enabled on this server">
            Sharing needs a database, and this deployment does not have one configured. Everything else in BriefReady works
            normally. Copy the brief and questions from the workspace instead.
          </EmptyState>
        ) : (
          <div className="grid items-start gap-5 lg:grid-cols-[minmax(0,7fr)_minmax(0,5fr)]">
            <section aria-labelledby="create-heading" className="card space-y-4 p-5">
              <h2 id="create-heading" className="text-lg font-semibold">Create a shared review</h2>
              {error && <ErrorBanner message={error.message} requestId={error.requestId} onDismiss={() => share.setError(null)} />}
              <form className="flex flex-col gap-3 sm:flex-row sm:items-end"
                onSubmit={(e) => { e.preventDefault(); void share.create(result.state, title.trim() || "Project brief"); }}>
                <label className="flex-1 space-y-1 text-sm"><span className="font-medium">Title the client will see</span>
                  <input className="input" value={title} maxLength={120} onChange={(e) => setTitle(e.target.value)} />
                </label>
                <button type="submit" className="btn-primary" disabled={share.busy}><Icon name="share" /> {share.busy ? "Creating…" : "Create shared review"}</button>
              </form>
              <p className="text-xs text-ink-600">This stores the current workspace (request text, findings and brief) on the BriefReady server so the client can read it.</p>
              <details className="text-sm">
                <summary className="cursor-pointer text-ink-700">Reopen a workspace you already shared</summary>
                <form className="mt-2 flex flex-col gap-2 sm:flex-row"
                  onSubmit={(e) => { e.preventDefault(); const a = parseOwnerFragment(reopen.split("#")[1] ?? reopen); if (a) share.adopt(a); }}>
                  <label className="flex-1"><span className="sr-only">Owner link</span>
                    <input className="input" placeholder="Paste your owner link" value={reopen} autoComplete="off" spellCheck={false}
                      onChange={(e) => setReopen(e.target.value)} />
                  </label>
                  <button type="submit" className="btn-secondary" disabled={!parseOwnerFragment(reopen.split("#")[1] ?? reopen)}>Open</button>
                </form>
              </details>
            </section>
            <ul className="grid gap-3">
              {PROMISES.map(([icon, t, d]) => (
                <li key={t} className="card flex gap-3 p-3.5 text-sm">
                  <Icon name={icon} className="mt-0.5 h-5 w-5 text-brand-700" />
                  <span><span className="block font-medium">{t}</span><span className="text-ink-600">{d}</span></span>
                </li>
              ))}
            </ul>
          </div>
        )}
      </div>
    );
  }

  if (!data) {
    return error ? (
      <EmptyState page icon="alert" title="This shared workspace could not be opened"
        action={<button type="button" className="btn-secondary" onClick={share.forget}>Forget it on this tab</button>}>
        {error.message}
      </EmptyState>
    ) : <p role="status" className="text-sm text-ink-600">Loading the shared workspace…</p>;
  }

  const open = data.responses.filter((r) => !r.owner_status).length;
  return (
    <div className="space-y-6">
      <PageHeader eyebrow="Client collaboration" title={data.title}
        actions={<>
          <button type="button" className="btn-primary" disabled={share.busy}
            onClick={() => void share.publish(result.state, "Updated by owner")}><Icon name="save" /> Publish current workspace</button>
          <button type="button" className="btn-danger" onClick={() => setConfirmDelete(true)}><Icon name="trash" /> Delete</button>
        </>}>
        <p>Version {data.current_version} is live for your client · {open} response{open === 1 ? "" : "s"} waiting · deleted automatically {when(data.expires_at)}</p>
      </PageHeader>
      {error && <ErrorBanner message={error.message} requestId={error.requestId} onDismiss={() => share.setError(null)} />}
      <section aria-labelledby="owner-key" className="surface-muted flex flex-wrap items-center gap-3 p-3 text-sm">
        <Icon name="lock" className="h-5 w-5 text-brand-700" />
        <p id="owner-key" className="min-w-0 flex-1">Your <strong>owner link</strong> reopens this workspace from another tab or device. Keep it private — it is not shown again after you leave.</p>
        {access && <CopyButton label="Copy owner link" getText={() => ownerLink(access)} />}
        <button type="button" className="btn-ghost" onClick={share.forget}>Forget on this tab</button>
      </section>
      <div className="grid items-start gap-5 lg:grid-cols-[minmax(0,7fr)_minmax(0,5fr)]">
        <section aria-labelledby="resp-heading" className="card space-y-3 p-4 sm:p-5">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 id="resp-heading" className="text-lg font-semibold">Client responses ({data.responses.length})</h2>
            <button type="button" className="btn-ghost" onClick={() => void share.refresh()} disabled={share.busy}><Icon name="reset" /> Refresh</button>
          </div>
          <p className="text-sm text-ink-600">Accepting records your decision. To change the brief, bring the client's words into Compare and accept the specific changes there.</p>
          <ResponsesList responses={data.responses} result={data.result} busy={share.busy}
            onResolve={(id, s) => void share.resolve(id, s)} onBring={onBring} />
        </section>
        <div className="space-y-5">
          <Invitations share={share} data={data} />
          <Versions share={share} data={data} />
          <Activity data={data} />
        </div>
      </div>
      <Dialog open={confirmDelete} title="Delete the shared workspace?" onClose={() => setConfirmDelete(false)}
        footer={<button type="button" className="btn-danger" onClick={() => { void share.remove(); setConfirmDelete(false); }}>Delete permanently</button>}>
        <p>All shared versions, invitations, client responses and the activity log are deleted from the server. This cannot be undone.
          Your workspace in this tab is not affected.</p>
      </Dialog>
    </div>
  );
}
