import { STATUS_LABEL } from "../../lib/format";
import type { Status } from "../../types/api";

/** Status shown with an icon AND text — never colour alone. */
const STYLES: Record<Status, string> = {
  confirmed: "bg-emerald-50 text-emerald-800 ring-emerald-600/30",
  unclear: "bg-amber-50 text-amber-900 ring-amber-600/30",
  missing: "bg-slate-100 text-slate-700 ring-slate-500/30",
  exclusion: "bg-violet-50 text-violet-800 ring-violet-600/30",
  needs_review: "bg-rose-50 text-rose-800 ring-rose-600/30",
};

const ICONS: Record<Status, string> = {
  confirmed: "M4 10.5l3.5 3.5L16 6",
  unclear: "M7.5 7.5a2.5 2.5 0 1 1 3.5 2.3c-.6.3-1 .8-1 1.5V12M10 15h.01",
  missing: "M5 10h10",
  exclusion: "M5.5 5.5l9 9M10 3a7 7 0 1 0 0 14a7 7 0 0 0 0-14z",
  needs_review: "M10 6v5M10 14h.01M10 2.5l8 14H2z",
};

export function StatusIcon({ status, className = "h-4 w-4" }: { status: Status; className?: string }) {
  return (
    <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round"
      strokeLinejoin="round" aria-hidden="true" className={className}>
      <path d={ICONS[status]} />
    </svg>
  );
}

export function StatusBadge({ status }: { status: Status }) {
  return (
    <span className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-xs font-semibold ring-1 ring-inset ${STYLES[status]}`}>
      <StatusIcon status={status} className="h-3.5 w-3.5" />
      {STATUS_LABEL[status]}
    </span>
  );
}
