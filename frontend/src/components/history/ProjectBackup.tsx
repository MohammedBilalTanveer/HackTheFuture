import { useRef } from "react";

import { Dialog } from "../../design-system/Dialog";
import { Icon } from "../../design-system/Icon";
import type { Snapshot } from "../../features/useHistory";
import { useProjectImport, type ImportedProject } from "../../features/useProjectImport";
import { buildProjectFile, download } from "../../lib/projectFile";
import type { AnalysisResponse } from "../../types/api";

/** Export the project to a file, or import one. Imports are re-verified and previewed first. */
export function ProjectBackup({ result, snapshots, onImport, compact = false }: {
  result: AnalysisResponse | null;
  snapshots: Snapshot[];
  onImport: (project: ImportedProject) => void;
  compact?: boolean;
}) {
  const input = useRef<HTMLInputElement>(null);
  const imp = useProjectImport();
  const p = imp.pending;
  const lost = p ? p.current.integrity.demoted.length : 0;
  const btn = compact ? "btn-ghost" : "btn-secondary";
  return (
    <div className="flex flex-wrap items-center gap-2">
      {result && (
        <button type="button" className={btn} onClick={() => download(buildProjectFile(result, snapshots))}>
          <Icon name="download" /> Export project
        </button>
      )}
      <button type="button" className={btn} onClick={() => input.current?.click()} disabled={imp.busy}>
        <Icon name="upload" /> {imp.busy ? "Checking file…" : "Import project"}
      </button>
      <input ref={input} type="file" accept="application/json,.json" className="sr-only" tabIndex={-1} aria-hidden="true"
        onChange={(e) => {
          const file = e.target.files?.[0];
          e.target.value = "";
          if (file) void imp.read(file);
        }} />
      {imp.busy && <span role="status" className="sr-only">Checking the project file with the server…</span>}
      {imp.error && <p role="alert" className="basis-full rounded-lg bg-rose-50 p-3 text-sm text-rose-800">{imp.error}</p>}
      <Dialog open={p !== null} title="Import this project?" onClose={imp.clear}
        footer={<button type="button" className="btn-primary" onClick={() => { if (p) onImport(p); imp.clear(); }}>Import project</button>}>
        {p && (
          <>
            <p>From <strong>{p.fileName}</strong>: {p.current.integrity.findings} findings and {p.history.length} history versions.</p>
            {lost === 0 ? (
              <p className="flex items-start gap-2 text-emerald-900">
                <Icon name="check" className="mt-0.5 h-4 w-4" />
                The server checked every quote against the original request. All {p.current.integrity.verified} evidence links are intact.
              </p>
            ) : (
              <p className="rounded-md bg-amber-50 p-2 text-amber-900">
                {lost} finding{lost === 1 ? "" : "s"} could not be verified (the file was edited, or it comes from another BriefReady
                server) and {lost === 1 ? "was" : "were"} moved to Needs review. {p.current.integrity.no_longer_confirmed} no longer
                count{p.current.integrity.no_longer_confirmed === 1 ? "s" : ""} as confirmed.
              </p>
            )}
            {p.skipped > 0 && <p>{p.skipped} damaged history version{p.skipped === 1 ? " was" : "s were"} left out.</p>}
            <p>Your current workspace is kept in the history and can be brought back with Undo.</p>
          </>
        )}
      </Dialog>
    </div>
  );
}
