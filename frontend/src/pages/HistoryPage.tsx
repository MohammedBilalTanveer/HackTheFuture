import { useState } from "react";

import { DiffView } from "../components/history/DiffView";
import { ProjectBackup } from "../components/history/ProjectBackup";
import { Dialog } from "../design-system/Dialog";
import { Icon } from "../design-system/Icon";
import { EmptyState, PageHeader } from "../design-system/primitives";
import { MAX_SNAPSHOTS, type History, type Snapshot } from "../features/useHistory";
import type { ImportedProject } from "../features/useProjectImport";
import { api, ApiError } from "../lib/api";
import type { AnalysisResponse, VersionDiff } from "../types/api";

const when = (iso: string) => new Date(iso).toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" });

/** Browser-held version history: compare any two versions, restore one (undoable). */
export function HistoryPage({ history, result, onSave, onRestore, onImport, busy }: {
  history: History;
  result: AnalysisResponse;
  onSave: () => void;
  onRestore: (s: Snapshot) => void;
  onImport: (p: ImportedProject) => void;
  busy: boolean;
}) {
  const snaps = history.snapshots;
  const [base, setBase] = useState<string>(snaps[1]?.id ?? "");
  const [target, setTarget] = useState<string>(snaps[0]?.id ?? "");
  const [diff, setDiff] = useState<{ d: VersionDiff; labels: [string, string] } | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [confirm, setConfirm] = useState<Snapshot | null>(null);
  const byId = (id: string) => snaps.find((s) => s.id === id);

  async function compare() {
    const a = byId(base);
    const b = byId(target);
    if (!a || !b) return;
    setLoading(true);
    setError(null);
    try {
      setDiff({ d: await api.versionsDiff(a.state, b.state), labels: [a.label, b.label] });
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Comparison failed.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="space-y-6">
      <PageHeader eyebrow="Traceability" title="Version history"
        actions={
          <div className="flex flex-wrap gap-2">
            <ProjectBackup result={result} snapshots={snaps} onImport={onImport} />
            <button type="button" className="btn-primary" onClick={onSave} disabled={busy}><Icon name="save" /> Save current version</button>
          </div>
        }>
        <p>Versions are saved at the first analysis, after every applied client change set and whenever you choose.
          Older versions are never edited. They stay in this browser tab (up to {MAX_SNAPSHOTS}); share the workspace to keep a
          server-side history the client can see. Export the project to keep a copy as a file.</p>
      </PageHeader>
      {snaps.length === 0 ? (
        <EmptyState icon="history" title="No versions yet">Save a version to start the history.</EmptyState>
      ) : (
        <div className="grid items-start gap-5 lg:grid-cols-[minmax(0,5fr)_minmax(0,7fr)]">
          <section aria-labelledby="versions-heading" className="space-y-2">
            <h2 id="versions-heading" className="section-title">Versions ({snaps.length}) — newest first</h2>
            <ol className="space-y-2">
              {snaps.map((s, i) => (
                <li key={s.id} className="card p-3">
                  <div className="flex flex-wrap items-start justify-between gap-2">
                    <div>
                      <p className="font-medium">{s.label}{i === 0 && <span className="ml-2 text-xs font-normal text-ink-600">latest</span>}</p>
                      <p className="text-xs text-ink-600"><time dateTime={s.at}>{when(s.at)}</time></p>
                    </div>
                    <button type="button" className="btn-ghost" onClick={() => setConfirm(s)} disabled={busy}><Icon name="undo" /> Restore</button>
                  </div>
                  <p className="mt-1.5 text-xs text-ink-700">
                    Readiness {s.summary.readiness === null ? "—" : `${Math.round(s.summary.readiness)}%`} · {s.summary.confirmed} confirmed ·{" "}
                    {s.summary.open_decisions} open decisions · {s.summary.blockers} blockers
                  </p>
                </li>
              ))}
            </ol>
          </section>
          <section aria-labelledby="compare-heading" className="card space-y-4 p-4 sm:p-5">
            <h2 id="compare-heading" className="text-lg font-semibold">Compare two versions</h2>
            <form className="grid gap-3 sm:grid-cols-[1fr_1fr_auto] sm:items-end" onSubmit={(e) => { e.preventDefault(); void compare(); }}>
              <label className="space-y-1 text-sm"><span className="font-medium">From</span>
                <select className="input" value={base} onChange={(e) => setBase(e.target.value)}>
                  <option value="">Choose…</option>
                  {snaps.map((s) => <option key={s.id} value={s.id}>{s.label} — {when(s.at)}</option>)}
                </select>
              </label>
              <label className="space-y-1 text-sm"><span className="font-medium">To</span>
                <select className="input" value={target} onChange={(e) => setTarget(e.target.value)}>
                  <option value="">Choose…</option>
                  {snaps.map((s) => <option key={s.id} value={s.id}>{s.label} — {when(s.at)}</option>)}
                </select>
              </label>
              <button type="submit" className="btn-primary" disabled={!base || !target || base === target || loading}>
                <Icon name="compare" /> {loading ? "Comparing…" : "Compare"}
              </button>
            </form>
            {error && <p role="alert" className="rounded-lg bg-rose-50 p-3 text-sm text-rose-800">{error}</p>}
            {diff ? <DiffView diff={diff.d} labels={diff.labels} />
              : <p className="text-sm text-ink-600">Pick two versions to see resolved decisions, new blockers and scope changes.</p>}
          </section>
        </div>
      )}
      <Dialog open={confirm !== null} title="Restore this version?" onClose={() => setConfirm(null)}
        footer={<button type="button" className="btn-primary" onClick={() => { if (confirm) onRestore(confirm); setConfirm(null); }}>Restore version</button>}>
        <p>“{confirm?.label}” becomes the current workspace. It is re-verified by the server first. The version you have now
          stays in the history and can be brought back with Undo.</p>
      </Dialog>
    </div>
  );
}
