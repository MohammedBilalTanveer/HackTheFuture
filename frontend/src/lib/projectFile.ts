/**
 * Project backup files. Format "briefready.project", version 1 — documented in
 * docs/implementation/EXPORT_IMPORT.md. A file is only a carrier: on import every state is sent
 * to the server, which re-checks each quote and provenance token before anything is used.
 */
import type { Snapshot } from "../features/useHistory";
import type { AnalysisResponse, WorkspaceState } from "../types/api";

export const PROJECT_FORMAT = "briefready.project";
export const FORMAT_VERSION = 1;
export const MAX_FILE_BYTES = 3_000_000;
export const MAX_HISTORY = 15;

export interface ProjectFile {
  format: typeof PROJECT_FORMAT;
  format_version: typeof FORMAT_VERSION;
  exported_at: string;
  current: { label: string; state: WorkspaceState };
  history: { label: string; at: string; state: WorkspaceState }[];
}

export interface ImportIntegrity {
  findings: number;
  claimed_verified: number;
  verified: number;
  demoted: string[];
  no_longer_confirmed: number;
}

export interface ImportResult {
  result: AnalysisResponse;
  integrity: ImportIntegrity;
}

export function buildProjectFile(result: AnalysisResponse, snapshots: Snapshot[], now = new Date()): ProjectFile {
  return {
    format: PROJECT_FORMAT,
    format_version: FORMAT_VERSION,
    exported_at: now.toISOString(),
    current: { label: "Current workspace", state: result.state },
    history: snapshots.slice(0, MAX_HISTORY).map((s) => ({ label: s.label, at: s.at, state: s.state })),
  };
}

export function projectFileName(now = new Date()): string {
  return `briefready-project-${now.toISOString().slice(0, 10)}.json`;
}

export class ProjectFileError extends Error {}

const isObject = (v: unknown): v is Record<string, unknown> => typeof v === "object" && v !== null && !Array.isArray(v);
const isState = (v: unknown): v is WorkspaceState =>
  isObject(v) && typeof v.original_text === "string" && Array.isArray(v.findings);

/** Check the envelope only. The server validates and re-verifies every state in it. */
export function parseProjectFile(text: string): ProjectFile {
  if (text.length > MAX_FILE_BYTES) throw new ProjectFileError("This file is too large to be a BriefReady project.");
  let data: unknown;
  try {
    data = JSON.parse(text);
  } catch {
    throw new ProjectFileError("This file is not valid JSON.");
  }
  if (!isObject(data) || data.format !== PROJECT_FORMAT) {
    throw new ProjectFileError("This is not a BriefReady project file.");
  }
  if (data.format_version !== FORMAT_VERSION) {
    throw new ProjectFileError(`This project file uses format version ${String(data.format_version)}; this app reads version ${FORMAT_VERSION}.`);
  }
  const current = data.current;
  if (!isObject(current) || !isState(current.state)) throw new ProjectFileError("The project file has no current workspace.");
  const history = Array.isArray(data.history) ? data.history : [];
  if (history.length > MAX_HISTORY) throw new ProjectFileError(`A project file can hold at most ${MAX_HISTORY} history versions.`);
  const entries = history.map((h) => {
    if (!isObject(h) || !isState(h.state) || typeof h.label !== "string") {
      throw new ProjectFileError("A history version in the file is damaged.");
    }
    return { label: h.label.slice(0, 120), at: typeof h.at === "string" ? h.at : "", state: h.state };
  });
  return {
    format: PROJECT_FORMAT,
    format_version: FORMAT_VERSION,
    exported_at: typeof data.exported_at === "string" ? data.exported_at : "",
    current: { label: "Current workspace", state: current.state },
    history: entries,
  };
}

export function download(file: ProjectFile, name = projectFileName()): void {
  const url = URL.createObjectURL(new Blob([JSON.stringify(file, null, 2)], { type: "application/json" }));
  const a = document.createElement("a");
  a.href = url;
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 0);
}
