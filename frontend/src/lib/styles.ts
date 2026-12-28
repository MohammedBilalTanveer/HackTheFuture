import type { Status } from "../types/api";

/** Highlight classes for evidence marks in the original text (paired with underline + title). */
export const HIGHLIGHT: Record<Status, string> = {
  confirmed: "bg-emerald-100 decoration-emerald-600",
  unclear: "bg-amber-100 decoration-amber-600",
  missing: "bg-slate-100 decoration-slate-500",
  exclusion: "bg-violet-100 decoration-violet-600",
  needs_review: "bg-rose-100 decoration-rose-600",
};
