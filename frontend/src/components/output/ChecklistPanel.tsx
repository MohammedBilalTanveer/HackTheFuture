import { checklistText } from "../../lib/format";
import type { ChecklistEntry } from "../../types/api";
import { CopyButton } from "../common/CopyButton";

const GROUPS: { kind: ChecklistEntry["kind"]; title: string; help: string; empty: string }[] = [
  { kind: "task", title: "Tasks", help: "Confirmed, accepted deliverables and features.", empty: "No confirmed tasks yet — accept findings first." },
  { kind: "constraint", title: "Constraints and exclusions", help: "Boundaries and limits, not work items.", empty: "None stated." },
  { kind: "pending", title: "Pending decisions", help: "Open items — never turned into tasks.", empty: "None." },
];

export function ChecklistPanel({ entries }: { entries: ChecklistEntry[] }) {
  return (
    <div className="space-y-4">
      {GROUPS.map((g) => {
        const items = entries.filter((e) => e.kind === g.kind);
        return (
          <section key={g.kind} aria-labelledby={`cl-${g.kind}`}>
            <h3 id={`cl-${g.kind}`} className="font-semibold">{g.title} <span className="text-slate-500">({items.length})</span></h3>
            <p className="text-sm text-slate-600">{g.help}</p>
            {items.length ? (
              <ul className="mt-2 space-y-1">
                {items.map((e) => (
                  <li key={e.id} className="flex items-start gap-2 text-sm">
                    <span aria-hidden="true" className="mt-0.5 text-slate-500">{g.kind === "task" ? "☐" : g.kind === "constraint" ? "⊘" : "?"}</span>
                    <span>{e.text}</span>
                  </li>
                ))}
              </ul>
            ) : <p className="mt-1 text-sm italic text-slate-500">{g.empty}</p>}
          </section>
        );
      })}
      <CopyButton label="Copy checklist" getText={() => checklistText(entries)} />
    </div>
  );
}
