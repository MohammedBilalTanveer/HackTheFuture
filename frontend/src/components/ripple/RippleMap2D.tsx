import { memo } from "react";

import { ACTIVITY_STATUS, CATEGORY_LABEL, EDGE_LABEL, EDGE_STROKE, layout, RESOLUTION, SEVERITY_COLOR, type View } from "./model";

const TONE_FILL = { green: "#047857", blue: "#0369a1", amber: "#b45309", red: "#be123c", slate: "#64748b" };
const NODE_W = 250;

/**
 * 2D dependency map. Mouse users can click nodes; keyboard and screen-reader users get the same
 * selection and information from the decision list, the detail panel and the table.
 */
export const RippleMap2D = memo(function RippleMap2D({ view, selected, onSelect, summary }: {
  view: View;
  selected: string | null;
  onSelect: (id: string) => void;
  summary: string;
}) {
  const L = layout(view);
  const linked = new Set(view.edges.filter((e) => e.source === selected).map((e) => e.target));
  const focus = selected !== null && view.decisions.some((d) => d.item_id === selected);
  return (
    <figure className="m-0">
      <svg viewBox={`-8 0 ${L.width + 16} ${L.height}`} className="h-auto w-full" role="img"
        aria-labelledby="map-title map-desc">
        <title id="map-title">Decision Ripple map</title>
        <desc id="map-desc">{summary}</desc>
        <text x={0} y={12} className="fill-ink-600 text-[11px] font-semibold tracking-wider uppercase">Open and resolved decisions</text>
        <text x={460} y={12} className="fill-ink-600 text-[11px] font-semibold tracking-wider uppercase">Downstream activities</text>
        {view.edges.map((e) => {
          const a = L.decisions.get(e.source);
          const b = L.activities.get(e.target);
          if (!a || !b) return null;
          const hot = focus && e.source === selected;
          const dim = focus && !hot;
          const x1 = a.x + NODE_W, y1 = a.y + 13, x2 = b.x, y2 = b.y + 13;
          const s = EDGE_STROKE[e.type];
          return (
            <path key={e.id} d={`M${x1},${y1} C${x1 + 90},${y1} ${x2 - 90},${y2} ${x2},${y2}`}
              fill="none" stroke={e.active ? SEVERITY_COLOR[e.severity] : "#cbd5e1"}
              strokeWidth={hot ? s.width + 1 : s.width} strokeDasharray={s.dash}
              opacity={dim ? 0.12 : e.active ? 0.85 : 0.5}>
              <title>{`${EDGE_LABEL[e.type]}: ${e.rationale}`}</title>
            </path>
          );
        })}
        {view.decisions.map((d) => {
          const p = L.decisions.get(d.item_id)!;
          const r = RESOLUTION[d.resolution];
          const isSel = d.item_id === selected;
          return (
            <g key={d.item_id} transform={`translate(${p.x},${p.y})`} onClick={() => onSelect(d.item_id)}
              className="cursor-pointer" opacity={focus && !isSel ? 0.55 : 1}>
              <rect width={NODE_W} height={26} rx={7} fill={isSel ? "#121d45" : "#ffffff"}
                stroke={isSel ? "#121d45" : "#d4d9ea"} />
              <circle cx={14} cy={13} r={5} fill={TONE_FILL[r.tone]} />
              <text x={26} y={17} className={`text-[12.5px] font-medium ${isSel ? "fill-white" : "fill-ink-900"}`}>
                {d.label.length > 28 ? `${d.label.slice(0, 27)}…` : d.label}
              </text>
              {d.impact_score > 0 && (
                <text x={NODE_W - 10} y={17} textAnchor="end" className={`text-[11px] tabular-nums ${isSel ? "fill-lavender-200" : "fill-ink-600"}`}>
                  {d.impact_score}
                </text>
              )}
            </g>
          );
        })}
        {L.headers.map((h) => (
          <text key={h.category} x={460} y={h.y + 14} className="fill-brand-700 text-[11px] font-semibold uppercase">
            {CATEGORY_LABEL[h.category]}
          </text>
        ))}
        {view.activities.map((a) => {
          const p = L.activities.get(a.id)!;
          const st = ACTIVITY_STATUS[a.status];
          const lit = !focus || linked.has(a.id);
          return (
            <g key={a.id} transform={`translate(${p.x},${p.y})`} opacity={lit ? 1 : 0.4}>
              <rect width={300} height={26} rx={13} fill="#ffffff" stroke={lit && focus ? st.color : "#d4d9ea"} strokeWidth={lit && focus ? 1.6 : 1} />
              <rect x={6} y={8} width={10} height={10} rx={a.status === "clear" ? 5 : 2} fill={st.color} />
              <text x={24} y={17} className="fill-ink-900 text-[12.5px]">{a.label}</text>
              <text x={292} y={17} textAnchor="end" className="fill-ink-600 text-[11px]">{st.label}</text>
            </g>
          );
        })}
      </svg>
    </figure>
  );
});
