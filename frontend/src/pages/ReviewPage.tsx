import { useCallback, useEffect, useState } from "react";

import { PasscodeForm, Reply } from "../components/share/ReviewParts";
import { EmptyState, PageHeader, Pill } from "../design-system/primitives";
import { ApiError, review } from "../lib/api";
import { when } from "../lib/format";
import { takeFragment } from "../lib/router";
import { onServerReady } from "../lib/serverWake";
import type { ClientRequirement, ClientView, SubmitResponse } from "../types/collab";

const KEY = "briefready.invite.v1";
const REQ_STATUS = {
  confirmed: { label: "Confirmed from your message", tone: "green", icon: "check" },
  unclear: { label: "Needs your clarification", tone: "amber", icon: "question" },
  exclusion: { label: "Not included", tone: "violet", icon: "x" },
} as const;

/** Read the invitation key from the link fragment once, then keep it for this tab only. */
function useInviteToken(): string | null {
  const [token] = useState(() => {
    const fromUrl = takeFragment();
    if (fromUrl?.startsWith("bri_")) {
      try { sessionStorage.setItem(KEY, fromUrl); } catch { /* ignore */ }
      return fromUrl;
    }
    try { return sessionStorage.getItem(KEY); } catch { return null; }
  });
  return token;
}

const PASSCODE_CODES = ["passcode_required", "passcode_incorrect"];

/** The invited client's view: read the brief, answer questions, review each requirement. */
export function ReviewPage({ announce }: { announce: (m: string) => void }) {
  const token = useInviteToken();
  const [view, setView] = useState<ClientView | null>(null);
  const [error, setError] = useState<ApiError | null>(null);
  const [sendError, setSendError] = useState<string | null>(null);
  const [passcode, setPasscode] = useState<string | undefined>(undefined);

  const load = useCallback(async (code: string | undefined = passcode) => {
    if (!token) return;
    try {
      setView(await review.view(token, code));
      setError(null);
    } catch (err) {
      setError(err instanceof ApiError ? err : new ApiError("unknown", "Could not open the review.", 0));
    }
  }, [token, passcode]);
  useEffect(() => {
    if (!token) return;
    let alive = true;
    review.view(token).then(
      (v) => { if (alive) setView(v); },
      (err: unknown) => {
        if (alive) setError(err instanceof ApiError ? err : new ApiError("unknown", "Could not open the review.", 0));
      },
    );
    return () => { alive = false; };
  }, [token]);
  // If the server was asleep, open the review by itself once it has woken up.
  const unreachable = error?.status === 0;
  useEffect(() => (unreachable ? onServerReady(() => void load()) : undefined), [unreachable, load]);

  const send = useCallback(async (body: SubmitResponse) => {
    if (!token || !view) return false;
    setSendError(null);
    try {
      await review.respond(token, { ...body, version_number: view.version }, passcode);
      announce("Thank you — your response was sent.");
      // Refresh the list; if that fails (e.g. a busy server) keep the page — the response is saved.
      try { setView(await review.view(token, passcode)); } catch { /* keep the current view */ }
      return true;
    } catch (err) {
      if (err instanceof ApiError && err.code === "stale_version") {
        // The owner published a newer brief: show it, keep the typed text, ask to check again.
        try { setView(await review.view(token, passcode)); } catch { /* keep the current view */ }
        setSendError("The project team updated the brief while you were reading. Please check the latest version, then send again — your text is kept.");
        return false;
      }
      setSendError(err instanceof ApiError ? err.message : "Sending failed. Your text is kept.");
      return false;
    }
  }, [token, view, passcode, announce]);

  // Only 401/404/410 mean the link itself is bad; anything else (offline, 429, 503, 500) is
  // temporary and must not tell the client their link is invalid.
  if (error && PASSCODE_CODES.includes(error.code)) {
    return <PasscodeForm wrong={error.code === "passcode_incorrect"}
      onSubmit={(code) => { setPasscode(code); void load(code); }} />;
  }
  const linkProblem = error !== null && [401, 404, 410, 423].includes(error.status);
  if (error && !linkProblem) {
    return (
      <EmptyState icon="alert" title={error.status === 0 ? "Cannot reach the server right now" : "The review could not be opened just now"}
        action={<button type="button" className="btn-secondary" onClick={() => void load()}>Try again</button>}>
        {error.message}
      </EmptyState>
    );
  }
  if (!token || error) {
    const title = error?.code === "invitation_revoked" ? "This review link has been withdrawn"
      : error?.code === "invitation_expired" ? "This review link has expired"
      : error?.code === "passcode_locked" ? "This review link is locked after too many wrong passcodes"
      : "This review link is not valid";
    return <EmptyState icon="lock" title={title}>Ask the person who sent it for a new link.</EmptyState>;
  }
  if (!view) return <p role="status" className="text-sm text-ink-600">Opening your review…</p>;

  const mine = (target: string) => view.responses.filter((r) => r.target_id === target);
  const req = (r: ClientRequirement) => REQ_STATUS[r.status];
  return (
    <div className="mx-auto max-w-4xl space-y-6">
      <PageHeader eyebrow="Project review" title={view.title}>
        <p>Please check what we understood from your message, answer the open questions and tell us anything that should change.
          Your replies go to the project team; nothing changes without their confirmation.</p>
        <p className="mt-1 text-xs text-ink-600">Version {view.version} · updated {when(view.updated_at)} · this link expires {when(view.invitation_expires_at)}</p>
      </PageHeader>
      {sendError && <p role="alert" className="rounded-lg bg-rose-50 p-3 text-sm text-rose-800">{sendError}</p>}
      {view.questions.length > 0 && (
        <section aria-labelledby="q-heading" className="card p-4 sm:p-5">
          <h2 id="q-heading" className="text-lg font-semibold">Questions for you ({view.questions.length})</h2>
          <ol className="mt-3 space-y-4">
            {view.questions.map((q, i) => (
              <li key={q.id}>
                <p className="font-medium">{i + 1}. {q.text}</p>
                <Reply id={q.id} label={q.text} mine={mine(q.id)} decisionMode={false}
                  onSend={(body) => send({ kind: "answer", target_id: q.id, decision: null, body })} />
              </li>
            ))}
          </ol>
        </section>
      )}
      <section aria-labelledby="req-heading" className="card p-4 sm:p-5">
        <h2 id="req-heading" className="text-lg font-semibold">What we understood ({view.requirements.length})</h2>
        <ul className="mt-3 space-y-4">
          {view.requirements.map((r) => (
            <li key={r.id} className="rounded-xl border border-slate-200 p-3.5">
              <div className="flex flex-wrap items-center gap-2">
                <Pill tone={req(r).tone} icon={req(r).icon}>{req(r).label}</Pill>
                <span className="text-xs text-ink-600">{r.field_label} · {r.item_label}</span>
              </div>
              <p className="mt-1.5 font-medium">{r.text}</p>
              {r.quote && <p className="mt-1 border-l-4 border-brand-600 pl-3 text-sm text-ink-700 italic">Your words: “{r.quote}”</p>}
              <Reply id={r.id} label={r.text} mine={mine(r.id)} decisionMode
                onSend={(body, decision) => send({ kind: "scope_decision", target_id: r.id, decision, body })} />
            </li>
          ))}
        </ul>
      </section>
      {view.still_to_decide.length > 0 && (
        <section aria-labelledby="todo-heading" className="card p-4 sm:p-5">
          <h2 id="todo-heading" className="text-lg font-semibold">Still to decide</h2>
          <ul className="mt-2 list-disc space-y-0.5 pl-5 text-sm">{view.still_to_decide.map((t) => <li key={t}>{t}</li>)}</ul>
        </section>
      )}
      <section aria-labelledby="brief-heading" className="card p-4 sm:p-5">
        <h2 id="brief-heading" className="text-lg font-semibold">Current brief</h2>
        <pre className="mt-2 font-sans text-sm leading-6 whitespace-pre-wrap text-ink-800">{view.brief_text}</pre>
      </section>
      <section aria-labelledby="more-heading" className="card p-4 sm:p-5">
        <h2 id="more-heading" className="text-lg font-semibold">Anything else we should know?</h2>
        <Reply id="additional" label="Additional details" mine={view.responses.filter((r) => r.kind === "additional")} decisionMode={false}
          onSend={(body) => send({ kind: "additional", target_id: null, decision: null, body })} />
      </section>
    </div>
  );
}
