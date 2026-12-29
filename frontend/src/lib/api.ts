/** The single API client. Sends text, state and capability tokens only — never provider keys. */

import type {
  AnalysisProvider,
  AnalysisResponse,
  ApiErrorBody,
  ChangeProposal,
  ClientDocument,
  CompareResponse,
  ProvidersResponse,
  VersionDiff,
  WorkspaceState,
} from "../types/api";
import type {
  ClientView,
  InvitationInfo,
  OwnerStatus,
  OwnerWorkspace,
  ResponseInfo,
  SubmitResponse,
  VersionInfo,
  WorkspaceCreated,
} from "../types/collab";
import { FORMAT_VERSION, PROJECT_FORMAT, type ImportResult } from "./projectFile";
import { reportUnreachable, WAKE } from "./serverWake";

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

interface Options {
  method?: "GET" | "POST";
  body?: unknown;
  token?: string;
  /** Optional review-link passcode (a second factor; never put in a URL). */
  passcode?: string;
  signal?: AbortSignal;
  timeoutMs?: number;
  /** Do not report "unreachable" (the wake screen's own pings). */
  quiet?: boolean;
}

async function request<T>(
  path: string,
  { method = "GET", body, token, passcode, signal, timeoutMs = TIMEOUT_MS, quiet = false }: Options = {},
): Promise<T> {
  const timeout = AbortSignal.timeout(timeoutMs);
  const combined = signal ? AbortSignal.any([signal, timeout]) : timeout;
  // Content-Type only with a body: a GET without it is a "simple" request, so the browser skips
  // the CORS preflight (half the requests for the wake pings and the provider list).
  const headers: Record<string, string> = body === undefined ? {} : { "Content-Type": "application/json" };
  if (token) headers.Authorization = `Bearer ${token}`;
  if (passcode) headers["X-Review-Passcode"] = passcode;
  let response: Response;
  try {
    response = await fetch(`${BASE_URL}${path}`, {
      method,
      signal: combined,
      headers,
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    if (signal?.aborted) throw new ApiError("cancelled", "Analysis cancelled.", 0);
    if (!quiet) reportUnreachable(); // likely a sleeping free server: show the wake screen
    if (timeout.aborted) {
      throw new ApiError("timeout", "The server took too long. Your text is kept; retry.", 0);
    }
    throw new ApiError(
      "network_error",
      "Cannot reach the BriefReady server. It may be waking up — wait a few seconds and retry.",
      0,
    );
  }
  const data: unknown = await response.json().catch(() => null);
  if (!response.ok) {
    const err = (data as ApiErrorBody | null)?.error;
    // 502/503/504 without our JSON error body come from the hosting proxy while the app boots.
    if (!err && !quiet && [502, 503, 504].includes(response.status)) reportUnreachable();
    throw new ApiError(
      err?.code ?? "http_error",
      err?.message ?? `Request failed (${response.status}).`,
      response.status,
      err?.request_id,
    );
  }
  return data as T;
}

const post = <T>(path: string, body: unknown, extra: Omit<Options, "method" | "body"> = {}) =>
  request<T>(path, { ...extra, method: "POST", body });

export const api = {
  /** Cheap liveness ping used by the wake screen. */
  live: () => request<{ status: string }>("/health/live", { timeoutMs: WAKE.pingTimeoutMs, quiet: true }),
  providers: () => request<ProvidersResponse>("/api/v1/providers"),
  analyse: (text: string, provider: AnalysisProvider, signal?: AbortSignal) =>
    post<AnalysisResponse>("/api/v1/analyse", { request_text: text, provider }, { signal }),
  recalculate: (state: WorkspaceState) => post<AnalysisResponse>("/api/v1/recalculate", { state }),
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
  versionsDiff: (before: WorkspaceState, after: WorkspaceState) =>
    post<VersionDiff>("/api/v1/versions/diff", { before, after }),
  /** Re-verify one state from a backup file; the server reports which evidence it rejected. */
  importState: (state: WorkspaceState) =>
    post<ImportResult>("/api/v1/projects/import", { format: PROJECT_FORMAT, format_version: FORMAT_VERSION, state }),
};

/** Owner endpoints (owner capability token). */
export const owner = {
  create: (state: WorkspaceState, title: string) =>
    post<WorkspaceCreated>("/api/v1/workspaces", { state, title }),
  get: (id: string, token: string) => request<OwnerWorkspace>(`/api/v1/workspaces/${id}`, { token }),
  saveVersion: (id: string, token: string, state: WorkspaceState, label: string) =>
    post<VersionInfo>(`/api/v1/workspaces/${id}/versions`, { state, label }, { token }),
  restore: (id: string, token: string, number: number) =>
    post<VersionInfo>(`/api/v1/workspaces/${id}/versions/${number}/restore`, {}, { token }),
  diff: (id: string, token: string, base: number, target: number) =>
    request<VersionDiff>(`/api/v1/workspaces/${id}/diff?base=${base}&target=${target}`, { token }),
  invite: (id: string, token: string, label: string, days: number, passcode?: string) =>
    post<{ invitation: InvitationInfo; token: string }>(
      `/api/v1/workspaces/${id}/invitations`,
      passcode ? { label, expires_in_days: days, passcode } : { label, expires_in_days: days },
      { token },
    ),
  revoke: (id: string, token: string, invitationId: string) =>
    post<{ status: string }>(`/api/v1/workspaces/${id}/invitations/${invitationId}/revoke`, {}, { token }),
  resolve: (id: string, token: string, responseId: string, status: OwnerStatus) =>
    post<ResponseInfo>(`/api/v1/workspaces/${id}/responses/${responseId}/resolve`, { status }, { token }),
  remove: (id: string, token: string) =>
    post<{ status: string }>(`/api/v1/workspaces/${id}/delete`, {}, { token }),
};

/** Invited-client endpoints (invitation capability token). */
export const review = {
  view: (token: string, passcode?: string) => request<ClientView>("/api/v1/review", { token, passcode }),
  respond: (token: string, body: SubmitResponse, passcode?: string) =>
    post<ResponseInfo>("/api/v1/review/responses", body, { token, passcode }),
};
