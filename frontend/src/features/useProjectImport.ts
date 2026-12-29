import { useCallback, useState } from "react";

import { api, ApiError } from "../lib/api";
import { parseProjectFile, ProjectFileError, type ImportResult } from "../lib/projectFile";
import type { AnalysisResponse } from "../types/api";

export interface ImportedProject {
  fileName: string;
  current: ImportResult;
  history: { label: string; at: string; result: AnalysisResponse }[];
  /** History versions the server refused (malformed); they are left out, never guessed. */
  skipped: number;
}

/** Read a backup file, have the server re-verify every state, then hold it for a preview. */
export function useProjectImport() {
  const [pending, setPending] = useState<ImportedProject | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const read = useCallback(async (file: File) => {
    setError(null);
    setPending(null);
    setBusy(true);
    try {
      const parsed = parseProjectFile(await file.text());
      const current = await api.importState(parsed.current.state);
      const history: ImportedProject["history"] = [];
      let skipped = 0;
      for (const h of parsed.history) {
        try {
          history.push({ label: h.label, at: h.at, result: (await api.importState(h.state)).result });
        } catch (err) {
          if (err instanceof ApiError && err.status >= 400 && err.status < 500 && err.status !== 429) skipped += 1;
          else throw err;
        }
      }
      setPending({ fileName: file.name, current, history, skipped });
    } catch (err) {
      setError(
        err instanceof ProjectFileError || err instanceof ApiError ? err.message : "The project file could not be read.",
      );
    } finally {
      setBusy(false);
    }
  }, []);

  const clear = useCallback(() => setPending(null), []);
  return { pending, error, busy, read, clear };
}
