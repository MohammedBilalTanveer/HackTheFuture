/** The single API client. Sends text, state and capability tokens only — never provider keys. */

import type {
  AnalysisProvider,
  AnalysisResponse,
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
import { post, request } from "./http";
import { WAKE } from "./serverWake";

export { ApiError } from "./http";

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

/** Ids come from stored links; encode them so one can never change which path is called. */
const seg = encodeURIComponent;

/** Owner endpoints (owner capability token). */
export const owner = {
  create: (state: WorkspaceState, title: string) =>
    post<WorkspaceCreated>("/api/v1/workspaces", { state, title }),
  get: (id: string, token: string) => request<OwnerWorkspace>(`/api/v1/workspaces/${seg(id)}`, { token }),
  saveVersion: (id: string, token: string, state: WorkspaceState, label: string) =>
    post<VersionInfo>(`/api/v1/workspaces/${seg(id)}/versions`, { state, label }, { token }),
  restore: (id: string, token: string, number: number) =>
    post<VersionInfo>(`/api/v1/workspaces/${seg(id)}/versions/${number}/restore`, {}, { token }),
  diff: (id: string, token: string, base: number, target: number) =>
    request<VersionDiff>(`/api/v1/workspaces/${seg(id)}/diff?base=${base}&target=${target}`, { token }),
  invite: (id: string, token: string, label: string, days: number, passcode?: string) =>
    post<{ invitation: InvitationInfo; token: string }>(
      `/api/v1/workspaces/${seg(id)}/invitations`,
      passcode ? { label, expires_in_days: days, passcode } : { label, expires_in_days: days },
      { token },
    ),
  revoke: (id: string, token: string, invitationId: string) =>
    post<{ status: string }>(`/api/v1/workspaces/${seg(id)}/invitations/${seg(invitationId)}/revoke`, {}, { token }),
  resolve: (id: string, token: string, responseId: string, status: OwnerStatus) =>
    post<ResponseInfo>(`/api/v1/workspaces/${seg(id)}/responses/${seg(responseId)}/resolve`, { status }, { token }),
  remove: (id: string, token: string) =>
    post<{ status: string }>(`/api/v1/workspaces/${seg(id)}/delete`, {}, { token }),
};

/** Invited-client endpoints (invitation capability token). */
export const review = {
  view: (token: string, passcode?: string) => request<ClientView>("/api/v1/review", { token, passcode }),
  respond: (token: string, body: SubmitResponse, passcode?: string) =>
    post<ResponseInfo>("/api/v1/review/responses", body, { token, passcode }),
};
