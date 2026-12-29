import { Icon } from "../../design-system/Icon";

/** Shown on every sample-walkthrough view, so it is never mistaken for live AI output. */
export function SampleNotice() {
  return (
    <div role="note" className="flex gap-2 rounded-xl border border-amber-300 bg-amber-50 p-3 text-sm text-amber-950">
      <Icon name="info" className="mt-0.5 h-4 w-4" />
      <p><strong>Sample walkthrough — not a live AI analysis.</strong> The candidate statements were written by the team for
        this sample text. Evidence checks, classification, readiness, questions and the Decision Ripple are computed for real
        by BriefReady's rules.</p>
    </div>
  );
}
