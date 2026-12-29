import { useState } from "react";

import { Icon } from "../../design-system/Icon";
import { EmptyState } from "../../design-system/primitives";
import type { ResponseInfo, ScopeDecision } from "../../types/collab";
import { CLIENT_STATUS } from "./labels";

/** One reply box on the client review page: an answer, or a decision with a comment. */
export function Reply({ id, label, mine, onSend, decisionMode }: {
  id: string;
  label: string;
  mine: ResponseInfo[];
  onSend: (body: string, decision: ScopeDecision | null) => Promise<boolean>;
  decisionMode: boolean;
}) {
  const [body, setBody] = useState("");
  const [decision, setDecision] = useState<ScopeDecision>("accept");
  const [sending, setSending] = useState(false);
  const needsText = !decisionMode || decision !== "accept";
  return (
    <div className="mt-2 space-y-2">
      {mine.map((r) => (
        <p key={r.id} className="flex flex-wrap items-center gap-2 rounded-md bg-emerald-50 px-3 py-1.5 text-sm text-emerald-900">
          <Icon name="check" className="h-4 w-4" /> Sent: {r.body || CLIENT_STATUS[r.status].label}
        </p>
      ))}
      <form className="space-y-2" onSubmit={async (e) => {
        e.preventDefault();
        setSending(true);
        if (await onSend(body.trim(), decisionMode ? decision : null)) setBody("");
        setSending(false);
      }}>
        {decisionMode && (
          <fieldset className="flex flex-wrap gap-x-4 gap-y-1 text-sm">
            <legend className="sr-only">Your decision on: {label}</legend>
            {([["accept", "Looks right"], ["request_change", "Request a change"], ["needs_discussion", "Needs discussion"]] as const).map(([v, l]) => (
              <label key={v} className="flex items-center gap-1.5">
                <input type="radio" name={`d-${id}`} value={v} checked={decision === v} onChange={() => setDecision(v)} /> {l}
              </label>
            ))}
          </fieldset>
        )}
        <label htmlFor={`r-${id}`} className="sr-only">{decisionMode ? `Comment on: ${label}` : `Your answer to: ${label}`}</label>
        <textarea id={`r-${id}`} className="input" rows={2} maxLength={1000} value={body} onChange={(e) => setBody(e.target.value)}
          placeholder={decisionMode ? (decision === "accept" ? "Optional comment" : "What should change?") : "Your answer"} />
        <button type="submit" className="btn-secondary" disabled={sending || (needsText && !body.trim())}>
          <Icon name="arrowRight" /> {sending ? "Sending…" : "Send"}
        </button>
      </form>
    </div>
  );
}

/** Asks for the passcode the owner shared separately. Kept in memory only, never stored. */
export function PasscodeForm({ wrong, onSubmit }: { wrong: boolean; onSubmit: (code: string) => void }) {
  const [code, setCode] = useState("");
  return (
    <div className="mx-auto max-w-md">
      <EmptyState page icon="lock" title="Enter your passcode">
        <p>The person who sent this link gave you a passcode separately.</p>
        <form className="mt-3 space-y-2 text-left" onSubmit={(e) => { e.preventDefault(); if (code.trim()) onSubmit(code.trim()); }}>
          <label htmlFor="review-passcode" className="text-sm font-medium">Passcode</label>
          <input id="review-passcode" className="input" type="password" autoComplete="off" maxLength={64} value={code}
            aria-invalid={wrong} aria-describedby={wrong ? "passcode-error" : undefined} onChange={(e) => setCode(e.target.value)} />
          {wrong && <p id="passcode-error" role="alert" className="text-sm text-rose-800">That passcode is not correct. Please try again.</p>}
          <button type="submit" className="btn-primary" disabled={!code.trim()}><Icon name="arrowRight" /> Open review</button>
        </form>
      </EmptyState>
    </div>
  );
}
