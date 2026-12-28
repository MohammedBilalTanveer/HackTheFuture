import { useEffect, useMemo, useRef } from "react";

import { STATUS_LABEL } from "../../lib/format";
import type { Finding, Span, VagueFlag } from "../../types/api";
import { HIGHLIGHT } from "../../lib/styles";

interface Segment {
  start: number;
  end: number;
  findings: Finding[];
  unclassified: boolean;
}

/** Split the text at every highlight boundary so overlapping spans render correctly. */
function segments(text: string, findings: Finding[], spans: Span[]): Segment[] {
  const cuts = new Set([0, text.length]);
  findings.forEach((f) => { cuts.add(f.start_offset!); cuts.add(f.end_offset!); });
  spans.forEach((s) => { cuts.add(s.start_offset); cuts.add(s.end_offset); });
  const points = [...cuts].filter((p) => p >= 0 && p <= text.length).sort((a, b) => a - b);
  const out: Segment[] = [];
  for (let i = 0; i < points.length - 1; i++) {
    const start = points[i]!;
    const end = points[i + 1]!;
    out.push({
      start, end,
      findings: findings.filter((f) => f.start_offset! <= start && end <= f.end_offset!),
      unclassified: spans.some((s) => s.start_offset <= start && end <= s.end_offset),
    });
  }
  return out;
}

/** The unchanged original request, with verified evidence highlighted. */
export function OriginalText({ text, findings, unclassified, vague, selectedId, onSelect }: {
  text: string;
  findings: Finding[];
  unclassified: Span[];
  vague: VagueFlag[];
  selectedId: string | null;
  onSelect: (id: string) => void;
}) {
  const located = useMemo(() => findings.filter((f) => f.document_id === "original"
    && f.review_state !== "rejected" && f.start_offset !== null && f.end_offset !== null), [findings]);
  const segs = useMemo(() => segments(text, located, unclassified), [text, located, unclassified]);
  const selectedRef = useRef<HTMLElement | null>(null);

  useEffect(() => {
    selectedRef.current?.scrollIntoView?.({ block: "nearest", behavior: "smooth" });
  }, [selectedId]);

  const firstSelected = segs.findIndex((s) => s.findings.some((f) => f.id === selectedId));
  return (
    <section aria-labelledby="original-heading" className="card p-4 sm:p-5">
      <div className="flex items-baseline justify-between gap-2">
        <h2 id="original-heading" className="section-title">Original request (unchanged)</h2>
        <span className="text-xs text-slate-500">{text.length.toLocaleString()} chars</span>
      </div>
      {vague.length > 0 && (
        <p className="mt-2 text-sm text-slate-700">
          <span className="font-medium">Vague wording:</span>{" "}
          {[...new Set(vague.map((v) => v.term.toLowerCase()))].map((t) => (
            <span key={t} className="mr-1 inline-block rounded bg-amber-50 px-1.5 py-0.5 text-xs font-medium text-amber-900 ring-1 ring-amber-600/30">“{t}”</span>
          ))}
        </p>
      )}
      <div className="mt-3 max-h-[50vh] overflow-y-auto whitespace-pre-wrap break-words rounded-lg bg-slate-50 p-3 text-[15px] leading-7 lg:max-h-[60vh]">
        {segs.map((seg, index) => {
          const piece = text.slice(seg.start, seg.end);
          const selected = seg.findings.find((f) => f.id === selectedId);
          const top = selected ?? seg.findings[0];
          if (!top) {
            return seg.unclassified ? (
              <span key={seg.start} className="underline decoration-slate-400 decoration-dashed decoration-2 underline-offset-4" title="Not yet classified">{piece}</span>
            ) : <span key={seg.start}>{piece}</span>;
          }
          const isFirst = index === firstSelected;
          return (
            <mark key={seg.start} ref={isFirst ? (el) => { selectedRef.current = el; } : undefined}
              onClick={() => onSelect(top.id)}
              title={`${STATUS_LABEL[top.status]}: ${top.text}`}
              className={`cursor-pointer rounded-sm underline decoration-2 underline-offset-4 ${HIGHLIGHT[top.status]} ${
                selected ? "outline-2 outline-offset-1 outline-navy-900" : ""}`}>
              {piece}
            </mark>
          );
        })}
      </div>
      <p className="mt-2 text-xs text-slate-500">
        Highlights show verified source phrases. Dashed underline = not yet classified. Select a
        finding to locate its quote.
      </p>
    </section>
  );
}
