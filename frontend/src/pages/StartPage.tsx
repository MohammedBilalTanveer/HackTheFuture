import type { ReactNode } from "react";

import { Icon, type IconName } from "../design-system/Icon";

const STEPS: [IconName, string, string][] = [
  ["doc", "Paste", "One client request. Its wording is kept exactly as written."],
  ["check", "Verify", "Every Confirmed or Unclear finding links to the exact client phrase. Unsupported claims go to Needs review."],
  ["ripple", "Decide", "See which open decisions block estimates and which downstream work they may affect."],
  ["share", "Agree", "Copy the confirmed-only brief and questions, or invite the client to answer and approve changes."],
];

/** First screen: what BriefReady does, and the request form. */
export function StartPage({ form }: { form: ReactNode }) {
  return (
    <div className="pt-4 pb-8 sm:pt-8">
      <div className="mx-auto max-w-3xl">
        <p className="eyebrow"><Icon name="shield" className="h-3.5 w-3.5" /> Evidence-backed project decisions</p>
        <h1 className="mt-4 text-3xl leading-tight font-semibold text-ink-950 sm:text-5xl">
          Turn a vague client request into a brief <span className="text-gradient">you can stand behind</span>
        </h1>
        <p className="mt-4 max-w-2xl text-base text-ink-700 sm:text-lg">
          BriefReady separates what the client actually said from what is unclear or missing, shows how each
          open decision ripples into delivery, and keeps every scope change consent-gated.
        </p>
        <div className="mt-8">{form}</div>
        <h2 className="sr-only">How it works</h2>
        <ol className="mt-8 grid gap-3 sm:grid-cols-2">
          {STEPS.map(([icon, title, text], i) => (
            <li key={title} className="card flex gap-3 p-4">
              <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-lavender-100 text-brand-700">
                <Icon name={icon} className="h-5 w-5" />
              </span>
              <div>
                <p className="text-xs font-semibold text-brand-700">STEP {i + 1}</p>
                <p className="font-semibold">{title}</p>
                <p className="mt-0.5 text-sm text-ink-600">{text}</p>
              </div>
            </li>
          ))}
        </ol>
      </div>
    </div>
  );
}
