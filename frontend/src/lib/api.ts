/** The single API client. Sends provider choice and text only — never credentials. */

import type {
  AnalysisProvider,
  AnalysisResponse,
  ApiErrorBody,
  ChangeProposal,
  ClientDocument,
  CompareResponse,
  ProvidersResponse,
  WorkspaceState,
} from "../types/api";

const BASE_URL = (import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000").replace(/\/$/, "");
const TIMEOUT_MS = 60_000;

export class ApiError extends Error {
  constructor(
    public readonly code: string,
    message: string,
    public readonly status: number,
    public readonly requestId?: string,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

async function request<T>(path: string, init: RequestInit = {}, signal?: AbortSignal): Promise<T> {
  const timeout = AbortSignal.timeout(TIMEOUT_MS);
  const combined = signal ? AbortSignal.any([signal, timeout]) : timeout;
  let response: Response;
  try {
    response = await fetch(`${BASE_URL}${path}`, {
      ...init,
      signal: combined,
      headers: { "Content-Type": "application/json", ...init.headers },
    });
  } catch {
    if (signal?.aborted) throw new ApiError("cancelled", "Analysis cancelled.", 0);
    if (timeout.aborted) {
      throw new ApiError("timeout", "The server took too long. Your text is kept; retry.", 0);
    }
    throw new ApiError(
      "network_error",
      "Cannot reach the BriefReady server. It may be waking up — wait a few seconds and retry.",
      0,
    );
  }
  const body: unknown = await response.json().catch(() => null);
  if (!response.ok) {
    const err = (body as ApiErrorBody | null)?.error;
    throw new ApiError(
      err?.code ?? "http_error",
      err?.message ?? `Request failed (${response.status}).`,
      response.status,
      err?.request_id,
    );
  }
  return body as T;
}

const post = <T>(path: string, payload: unknown, signal?: AbortSignal) =>
  request<T>(path, { method: "POST", body: JSON.stringify(payload) }, signal);

export const api = {
  providers: () => request<ProvidersResponse>("/api/v1/providers"),
  analyse: (text: string, provider: AnalysisProvider, signal?: AbortSignal) =>
    post<AnalysisResponse>("/api/v1/analyse", { request_text: text, provider }, signal),
  recalculate: (state: WorkspaceState) =>
    post<AnalysisResponse>("/api/v1/recalculate", { state }),
  compare: (state: WorkspaceState, replyText: string, provider: AnalysisProvider) =>
    post<CompareResponse>("/api/v1/compare", { state, reply_text: replyText, provider }),
  applyChanges: (
    state: WorkspaceState,
    reply: ClientDocument,
    proposals: ChangeProposal[],
    acceptedIds: string[],
    choices: Record<string, string | null>,
  ) =>
    post<AnalysisResponse>("/api/v1/compare/apply", {
      state,
      reply,
      proposals,
      accepted_ids: acceptedIds,
      choices,
    }),
};
