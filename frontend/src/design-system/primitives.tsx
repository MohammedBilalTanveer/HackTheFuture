import { useEffect, type ReactNode } from "react";

import { Icon, type IconName } from "./Icon";

/** `page`: the state is the whole page (no page header above it), so its title is the page's h1. */
export function EmptyState({ icon, title, children, action, page = false }: {
  icon: IconName;
  title: string;
  children: ReactNode;
  action?: ReactNode;
  page?: boolean;
}) {
  const Heading = page ? "h1" : "h2";
  return (
    <div className="card flex flex-col items-center px-6 py-12 text-center">
      <span className="flex h-12 w-12 items-center justify-center rounded-full bg-lavender-100 text-brand-700">
        <Icon name={icon} className="h-6 w-6" />
      </span>
      <Heading className="mt-4 text-lg font-semibold">{title}</Heading>
      <div className="mt-1 max-w-md text-sm text-ink-600">{children}</div>
      {action && <div className="mt-5">{action}</div>}
    </div>
  );
}

/** Summary tile: a real count with a plain-language label (no decorative numbers). */
export function Stat({ icon, label, value, hint, tone = "default" }: {
  icon: IconName;
  label: string;
  value: ReactNode;
  hint?: string;
  tone?: "default" | "warn" | "good";
}) {
  const iconTone = {
    default: "bg-lavender-100 text-brand-700",
    warn: "bg-amber-100 text-amber-800",
    good: "bg-emerald-100 text-emerald-800",
  }[tone];
  return (
    <div className="card flex items-start gap-3 p-3.5">
      <span className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-lg ${iconTone}`}>
        <Icon name={icon} className="h-5 w-5" />
      </span>
      <div className="min-w-0">
        <p className="text-2xl leading-tight font-semibold tabular-nums">{value}</p>
        <p className="text-sm font-medium text-ink-700">{label}</p>
        {hint && <p className="text-xs text-ink-600">{hint}</p>}
      </div>
    </div>
  );
}

/**
 * Visible confirmation of the last action. Screen readers get the same message from the single
 * polite live region in App, so this copy is hidden from them to avoid double announcements.
 */
export function Toast({ message, onDone }: { message: string; onDone: () => void }) {
  useEffect(() => {
    if (!message) return;
    const t = window.setTimeout(onDone, 4000);
    return () => window.clearTimeout(t);
  }, [message, onDone]);
  if (!message) return null;
  return (
    <div aria-hidden="true" className="pointer-events-none fixed inset-x-0 bottom-4 z-50 flex justify-center px-4">
      <p className="flex items-center gap-2 rounded-lg bg-ink-950 px-4 py-2.5 text-sm text-white shadow-[var(--shadow-lift)]">
        <Icon name="check" className="h-4 w-4 text-teal-300" /> {message}
      </p>
    </div>
  );
}

/** Section heading row with an optional description and actions. */
export function PageHeader({ eyebrow, title, children, actions }: {
  eyebrow?: string;
  title: string;
  children?: ReactNode;
  actions?: ReactNode;
}) {
  return (
    <div className="flex flex-wrap items-end justify-between gap-4">
      <div className="min-w-0 max-w-3xl">
        {eyebrow && <p className="section-title">{eyebrow}</p>}
        <h1 className="mt-1 text-2xl font-semibold sm:text-3xl">{title}</h1>
        {children && <div className="mt-2 text-sm text-ink-600 sm:text-base">{children}</div>}
      </div>
      {actions && <div className="flex flex-wrap gap-2">{actions}</div>}
    </div>
  );
}

/** Tone-aware pill: icon + text, never colour alone. */
export function Pill({ tone, icon, children }: {
  tone: "red" | "amber" | "green" | "slate" | "violet" | "blue";
  icon?: IconName;
  children: ReactNode;
}) {
  const cls = {
    red: "bg-rose-50 text-rose-800 ring-rose-600/30",
    amber: "bg-amber-50 text-amber-900 ring-amber-600/30",
    green: "bg-emerald-50 text-emerald-800 ring-emerald-600/30",
    slate: "bg-slate-100 text-slate-700 ring-slate-500/30",
    violet: "bg-violet-50 text-violet-800 ring-violet-600/30",
    blue: "bg-sky-50 text-sky-900 ring-sky-600/30",
  }[tone];
  return (
    <span className={`pill ${cls}`}>
      {icon && <Icon name={icon} className="h-3.5 w-3.5" />}
      {children}
    </span>
  );
}
