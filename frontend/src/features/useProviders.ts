import { useCallback, useEffect, useRef, useState } from "react";

import { api, ApiError } from "../lib/api";
import type { AnalysisProvider, ProvidersResponse } from "../types/api";

const isUnreachable = (e: unknown) =>
  e instanceof ApiError && (e.status === 0 || [502, 503, 504].includes(e.status)) && e.code !== "cancelled";

/** Loads which providers the server has configured (names only, never keys). */
export function useProviders() {
  const [info, setInfo] = useState<ProvidersResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [selected, setSelected] = useState<AnalysisProvider | "">("");
  const alive = useRef(true);

  /**
   * Loads the list. Resolves "unreachable" when the server did not answer (asleep or booting),
   * so useServerWake keeps waiting; "ok" or "error" once it answered.
   */
  const reload = useCallback(async (): Promise<"ok" | "error" | "unreachable"> => {
    try {
      const data = await api.providers();
      if (!alive.current) return "ok";
      setError(null);
      setInfo(data);
      setSelected((current) =>
        current && data.providers.some((p) => p.name === current && p.configured)
          ? current
          : (data.default ?? ""),
      );
      return "ok";
    } catch (err) {
      if (isUnreachable(err)) return "unreachable"; // the wake screen handles this, not a banner
      if (alive.current) setError(err instanceof ApiError ? err.message : "Could not load provider status.");
      return "error";
    }
  }, []);

  // The first load is started by useServerWake once the server answers (it may be asleep).
  useEffect(() => {
    alive.current = true;
    return () => {
      alive.current = false;
    };
  }, []);

  const anyConfigured = info?.providers.some((p) => p.configured) ?? false;
  return { info, error, selected, setSelected, reload, anyConfigured };
}
