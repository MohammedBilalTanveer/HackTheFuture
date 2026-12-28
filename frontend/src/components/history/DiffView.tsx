import { Icon } from "../../design-system/Icon";
import { ITEM_LABEL, STATUS_LABEL } from "../../lib/format";
import type { DecisionChange, Status, VersionDiff, VersionSummary } from "../../types/api";
import { RESOLUTION } from "../ripple/model";

const status = (s: string | null) => (s && s in STATUS_LABEL ? STATUS_LABEL[s as Status] : s ?? "—");

function Delta({ label, a, b, better }: { label: string; a: number | null; b: number | null; better: "up" | "down" }) {
  const diff = (b ?? 0) - (a ?? 0);
  const good = diff === 0 ? null : (diff > 0) === (better === "up");
  return (
    <div className="rounded-lg border border-slate-200 bg-white p-2.5">
      <dt className="text-xs text-ink-600">{label}</dt>
      <dd className="mt-0.5 font-semibold tabular-nums">
        {a ?? "—"} <span aria-hidden="true">→</span><span className="sr-only">to</span> {b ?? "—"}
        {good !== null && <span className={`ml-1 text-xs ${good ? "text-emerald-800" : "text-rose-700"}`}>({diff > 0 ? "+" : ""}{Math.round(diff)})</span>}
      </dd>
    </div>
  );
}

function Decisions({ title, items }: { title: string; items: DecisionChange[] }) {
  if (!items.length) return null;
  return (
    <section>
      <h4 className="text-sm font-semibold">{title} ({items.length})</h4>
      <ul className="mt-1 space-y-2">
        {items.map((d) => (
          <li key={d.item_id} className="rounded-lg border border-slate-200 bg-white p-2.5 text-sm">
            <p className="font-medium">{d.label}</p>
            <div className="mt-1 grid gap-2 sm:grid-cols-2">
              <p><span className="block text-xs text-ink-600">Before — {RESOLUTION[d.before].label}</span>{d.before_reason}</p>
              <p><span className="block text-xs text-ink-600">After — {RESOLUTION[d.after].label}</span>{d.after_reason}</p>
            </div>
            {d.activities.length > 0 && <p className="mt-1 text-xs text-ink-600">Downstream: {d.activities.join(", ")}</p>}
          </li>
        ))}
      </ul>
    </section>
  );
}

function List({ title, items, icon }: { title: string; items: string[]; icon: "plus" | "x" | "lock" | "check" }) {
  if (!items.length) return null;
  return (
    <section>
      <h4 className="text-sm font-semibold">{title} ({items.length})</h4>
      <ul className="mt-1 space-y-0.5 text-sm">
        {items.map((t) => <li key={t} className="flex gap-1.5"><Icon name={icon} className="mt-0.5 h-4 w-4 text-ink-500" />{t}</li>)}
      </ul>
    </section>
  );
}

/** Before/after comparison of two versions. Both sides were re-verified by the server. */
export function DiffView({ diff, labels }: { diff: VersionDiff; labels: [string, string] }) {
  const a: VersionSummary = diff.before;
  const b: VersionSummary = diff.after;
  const nothing = !diff.findings_added.length && !diff.findings_removed.length && !diff.findings_changed.length
    && !diff.decisions_resolved.length && !diff.decisions_reopened.length && !diff.scope_added.length && !diff.scope_removed.length;
  return (
    <div className="space-y-4" aria-live="polite">
      <p className="text-sm text-ink-700"><strong>{labels[0]}</strong> compared with <strong>{labels[1]}</strong></p>
      <dl className="grid grid-cols-2 gap-2 sm:grid-cols-3">
        <Delta label="Readiness %" a={a.readiness === null ? null : Math.round(a.readiness)} b={b.readiness === null ? null : Math.round(b.readiness)} better="up" />
        <Delta label="Confirmed findings" a={a.confirmed} b={b.confirmed} better="up" />
        <Delta label="Open decisions" a={a.open_decisions} b={b.open_decisions} better="down" />
        <Delta label="Estimate blockers" a={a.blockers} b={b.blockers} better="down" />
        <Delta label="Open questions" a={a.open_questions} b={b.open_questions} better="down" />
        <Delta label="Findings" a={a.findings} b={b.findings} better="up" />
      </dl>
      {nothing && <p className="surface-muted p-3 text-sm">No requirement, decision or scope differences between these versions.</p>}
      <Decisions title="Decisions resolved" items={diff.decisions_resolved} />
      <Decisions title="Decisions reopened" items={diff.decisions_reopened} />
      <List title="Scope added" items={diff.scope_added} icon="plus" />
      <List title="Scope removed" items={diff.scope_removed} icon="x" />
      <List title="New estimate blockers" items={diff.blockers_added} icon="lock" />
      <List title="Estimate blockers cleared" items={diff.blockers_cleared} icon="check" />
      {diff.findings_changed.length > 0 && (
        <section>
          <h4 className="text-sm font-semibold">Changed requirements ({diff.findings_changed.length})</h4>
          <ul className="mt-1 space-y-1 text-sm">
            {diff.findings_changed.map((f) => (
              <li key={f.id} className="rounded-lg border border-slate-200 bg-white p-2">
                <span className="text-xs text-ink-600">{ITEM_LABEL[f.item_id] ?? f.item_id}: {status(f.previous_status)} → {status(f.status)}</span>
                {f.previous_text !== f.text && <span className="block"><del className="text-ink-600">{f.previous_text}</del> → <ins className="no-underline">{f.text}</ins></span>}
                {f.previous_text === f.text && <span className="block">{f.text}</span>}
              </li>
            ))}
          </ul>
        </section>
      )}
      <List title="Requirements added" items={diff.findings_added.map((f) => `${f.text} (${status(f.status)})`)} icon="plus" />
      <List title="Requirements removed" items={diff.findings_removed.map((f) => f.text)} icon="x" />
    </div>
  );
}
