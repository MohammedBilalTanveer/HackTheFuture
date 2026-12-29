/** Low-level fetch wrapper: timeouts, cancellation, error envelope, wake-screen reporting. */

import type { ApiErrorBody } from "../types/api";
import { reportUnreachable } from "./serverWake";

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

export async function request<T>(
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

export const post = <T>(path: string, body: unknown, extra: Omit<Options, "method" | "body"> = {}) =>
  request<T>(path, { ...extra, method: "POST", body });
