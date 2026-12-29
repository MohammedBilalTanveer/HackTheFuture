import type { ReactNode } from "react";

import { Icon, type IconName } from "../design-system/Icon";

const STEPS: [IconName, string, string][] = [
  ["doc", "Paste", "One client request. Its wording is kept exactly as written."],
  ["check", "Verify", "Every Confirmed or Unclear finding links to the exact client phrase. Unsupported claims go to Needs review."],
  ["ripple", "Decide", "See which open decisions block estimates and which downstream work they may affect."],
  ["share", "Agree", "Copy the confirmed-only brief and questions, or invite the client to answer and approve changes."],
];

/**
 * What the product actually guarantees: each line is enforced by code and covered by tests.
 * Wording is deliberately exact: only Confirmed and Unclear findings carry a client quote
 * (Missing items have none), and the draft lives in this tab's sessionStorage.
 */
const POINTS = [
  "Every confirmed or unclear finding links to the client's original words.",
  "Only findings you approve enter the brief.",
  "Scope changes require your approval and can be undone.",
  "Your draft is saved only in this browser tab until you choose to share it.",
];

/**
 * First screen. Wide screens: a two-column composition (pitch left, request form right) so the
 * main action sits above the fold. Narrower screens stack the pitch above the form.
 */
export function StartPage({ form }: { form: ReactNode }) {
  return (
    <div className="pb-6 lg:pt-4">
      {/* Mobile order: pitch → form → guarantees. Wide: pitch and guarantees left, form right. */}
      <div className="grid items-start gap-x-10 gap-y-8 lg:grid-cols-[minmax(0,5fr)_minmax(0,7fr)] lg:grid-rows-[auto_1fr] xl:gap-x-16">
        {/* No top padding: the eyebrow's top edge lines up with the form card's top edge. */}
        <div className="min-w-0">
          <p className="eyebrow"><Icon name="shield" className="h-3.5 w-3.5" /> Evidence-backed project decisions</p>
          <h1 className="mt-5 max-w-[20ch] text-[clamp(2rem,1.2rem+2.3vw,3.25rem)] leading-[1.1] font-semibold tracking-tight text-balance text-ink-950">
            Turn vague client requests into briefs <span className="text-gradient">your team can trust.</span>
          </h1>
          <p className="mt-5 max-w-[58ch] text-base leading-relaxed text-ink-700 sm:text-[17px]">
            BriefReady separates what clients have confirmed from what still needs clarification. It connects
            open decisions to their potential impact on delivery, helping you create clear, evidence-backed
            project briefs.
          </p>
        </div>
        <div className="min-w-0 lg:col-start-2 lg:row-span-2 lg:row-start-1">{form}</div>
        <ul aria-label="What BriefReady guarantees" className="grid min-w-0 content-start gap-x-6 gap-y-3 text-[15px] leading-snug text-ink-800 sm:grid-cols-2 lg:-mt-1 lg:grid-cols-1">
          {POINTS.map((p) => (
            <li key={p} className="flex items-start gap-2.5">
              <span className="mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-teal-50 text-teal-800 ring-1 ring-teal-600/30">
                <Icon name="check" className="h-3 w-3" />
              </span>
              <span>{p}</span>
            </li>
          ))}
        </ul>
      </div>

      <section aria-labelledby="how-heading" className="mt-12 lg:mt-16">
        <h2 id="how-heading" className="section-title">How it works</h2>
        <ol className="mt-4 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
          {STEPS.map(([icon, title, text], i) => (
            <li key={title} className="card flex gap-4 p-4 sm:p-5">
              <span className="icon-tile"><Icon name={icon} className="h-5 w-5" /></span>
              <div className="min-w-0">
                <p className="text-xs font-semibold tracking-wider text-brand-700 uppercase">Step {i + 1}</p>
                <h3 className="font-semibold text-ink-950">{title}</h3>
                <p className="mt-1 text-sm leading-relaxed text-ink-600">{text}</p>
              </div>
            </li>
          ))}
        </ol>
      </section>
    </div>
  );
}
