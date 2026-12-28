import { useEffect, useState } from "react";

import { api, ApiError } from "../lib/api";
import type { AnalysisProvider, ProvidersResponse } from "../types/api";

/** Loads which providers the server has configured (names only, never keys). */
export function useProviders() {
  const [info, setInfo] = useState<ProvidersResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [selected, setSelected] = useState<AnalysisProvider | "">("");
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    let alive = true;
    api.providers().then(
      (data) => {
        if (!alive) return;
        setError(null);
        setInfo(data);
        setSelected((current) =>
          current && data.providers.some((p) => p.name === current && p.configured)
            ? current
            : (data.default ?? ""),
        );
      },
      (err: unknown) => {
        if (alive) setError(err instanceof ApiError ? err.message : "Could not load provider status.");
      },
    );
    return () => {
      alive = false;
    };
  }, [attempt]);

  const anyConfigured = info?.providers.some((p) => p.configured) ?? false;
  const reload = () => setAttempt((n) => n + 1);
  return { info, error, selected, setSelected, reload, anyConfigured };
}
