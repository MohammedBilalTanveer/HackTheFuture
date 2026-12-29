import type { Ripple } from "../../types/api";
import { ACTIVITY_STATUS, EDGE_LABEL, RESOLUTION, SEVERITY_LABEL, type View } from "./model";

/** The full dependency table: the most complete accessible alternative to both maps. */
export function RippleTable({ view, ripple }: { view: View; ripple: Ripple }) {
  const decision = new Map(ripple.decisions.map((d) => [d.item_id, d]));
  const activity = new Map(ripple.activities.map((a) => [a.id, a]));
  return (
    <div className="min-w-0">
      <table className="w-full table-fixed border-collapse text-left text-sm">
        <caption className="sr-only">Decision dependencies: {view.edges.length} relationships</caption>
        <thead>
          {/* Sticky: the headings stay visible while the table scrolls inside its panel. */}
          <tr className="sticky top-0 z-[1] border-b border-slate-200 bg-white text-xs text-ink-600 uppercase shadow-[0_1px_0_var(--color-slate-200)]">
            <th scope="col" className="w-1/4 py-2 pr-2 font-semibold">Decision</th>
            <th scope="col" className="w-1/5 py-2 pr-2 font-semibold">Activity</th>
            <th scope="col" className="w-1/6 py-2 pr-2 font-semibold">Relationship</th>
            <th scope="col" className="hidden py-2 font-semibold md:table-cell">Why</th>
          </tr>
        </thead>
        <tbody>
          {view.edges.map((e) => {
            const d = decision.get(e.source);
            const a = activity.get(e.target);
            if (!d || !a) return null;
            return (
              <tr key={e.id} className="border-b border-slate-100 align-top">
                <th scope="row" className="py-2 pr-2 font-medium break-words">
                  {d.label}
                  <span className="block text-xs font-normal text-ink-600">{RESOLUTION[d.resolution].label}</span>
                </th>
                <td className="py-2 pr-2 break-words">
                  {a.label}
                  <span className="block text-xs text-ink-600">{ACTIVITY_STATUS[a.status].label}</span>
                </td>
                <td className="py-2 pr-2">
                  {e.active ? EDGE_LABEL[e.type] : "Settled"}
                  <span className="block text-xs text-ink-600">{SEVERITY_LABEL[e.severity]}</span>
                </td>
                <td className="hidden py-2 text-ink-700 md:table-cell">{e.rationale}</td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
