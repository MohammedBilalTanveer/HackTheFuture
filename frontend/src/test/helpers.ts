import { vi } from "vitest";

import accepted from "./fixtures/accepted.json";
import analysis from "./fixtures/analysis.json";
import compare from "./fixtures/compare.json";
import diff from "./fixtures/diff.json";
import providers from "./fixtures/providers.json";
import type { AnalysisResponse, CompareResponse, ProvidersResponse, VersionDiff } from "../types/api";

export const fixtures = {
  providers: providers as ProvidersResponse,
  analysis: analysis as unknown as AnalysisResponse,
  accepted: accepted as unknown as AnalysisResponse,
  compare: compare as unknown as CompareResponse,
  diff: diff as unknown as VersionDiff,
};

export interface Call {
  path: string;
  method: string;
  body: unknown;
  auth: string | null;
  contentType: string | null;
}

/** Deterministic mocked backend: no network, no API keys. */
export function mockBackend(overrides: Partial<Record<string, () => Response>> = {}) {
  const calls: Call[] = [];
  const json = (data: unknown, status = 200) =>
    new Response(JSON.stringify(data), { status, headers: { "Content-Type": "application/json" } });
  const routes: Record<string, () => Response> = {
    "/health/live": () => json({ status: "ok" }),
    "/api/v1/providers": () => json(fixtures.providers),
    "/api/v1/analyse": () => json(fixtures.analysis),
    "/api/v1/recalculate": () => json(fixtures.accepted),
    "/api/v1/compare": () => json(fixtures.compare),
    "/api/v1/compare/apply": () => json(fixtures.accepted),
    "/api/v1/versions/diff": () => json(fixtures.diff),
    ...overrides,
  };
  const fetchMock = vi.fn(async (url: string, init?: RequestInit) => {
    const path = new URL(url).pathname;
    const headers = (init?.headers ?? {}) as Record<string, string>;
    calls.push({
      path,
      method: init?.method ?? "GET",
      body: init?.body ? JSON.parse(String(init.body)) : null,
      auth: headers.Authorization ?? null,
      contentType: headers["Content-Type"] ?? null,
    });
    const handler = routes[path];
    return handler ? handler() : json({ error: { code: "not_found", message: "nope", request_id: "x" } }, 404);
  });
  vi.stubGlobal("fetch", fetchMock);
  return { calls, json };
}
