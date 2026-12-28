import { vi } from "vitest";

import accepted from "./fixtures/accepted.json";
import analysis from "./fixtures/analysis.json";
import compare from "./fixtures/compare.json";
import providers from "./fixtures/providers.json";
import type { AnalysisResponse, CompareResponse, ProvidersResponse } from "../types/api";

export const fixtures = {
  providers: providers as ProvidersResponse,
  analysis: analysis as unknown as AnalysisResponse,
  accepted: accepted as unknown as AnalysisResponse,
  compare: compare as unknown as CompareResponse,
};

export interface Call {
  path: string;
  body: unknown;
}

/** Deterministic mocked backend: no network, no API keys. */
export function mockBackend(overrides: Partial<Record<string, () => Response>> = {}) {
  const calls: Call[] = [];
  const json = (data: unknown, status = 200) =>
    new Response(JSON.stringify(data), { status, headers: { "Content-Type": "application/json" } });
  const routes: Record<string, () => Response> = {
    "/api/v1/providers": () => json(fixtures.providers),
    "/api/v1/analyse": () => json(fixtures.analysis),
    "/api/v1/recalculate": () => json(fixtures.accepted),
    "/api/v1/compare": () => json(fixtures.compare),
    "/api/v1/compare/apply": () => json(fixtures.accepted),
    ...overrides,
  };
  const fetchMock = vi.fn(async (url: string, init?: RequestInit) => {
    const path = new URL(url).pathname;
    calls.push({ path, body: init?.body ? JSON.parse(String(init.body)) : null });
    const handler = routes[path];
    return handler ? handler() : json({ error: { code: "not_found", message: "nope", request_id: "x" } }, 404);
  });
  vi.stubGlobal("fetch", fetchMock);
  return { calls, json };
}
