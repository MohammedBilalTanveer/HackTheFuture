import { useState } from "react";

import { Dialog } from "../../design-system/Dialog";
import { Icon } from "../../design-system/Icon";
import { Pill } from "../../design-system/primitives";
import { inviteLink, type Share } from "../../features/useShare";
import type { VersionDiff } from "../../types/api";
import type { InvitationInfo, OwnerWorkspace } from "../../types/collab";
import { CopyButton } from "../common/CopyButton";
import { when } from "../../lib/format";
import { DiffView } from "../history/DiffView";

const INV_TONE = { active: "green", expired: "slate", revoked: "red", locked: "red" } as const;

export function Invitations({ share, data }: { share: Share; data: OwnerWorkspace }) {
  const [label, setLabel] = useState("Client");
  const [days, setDays] = useState(7);
  const [passcode, setPasscode] = useState("");
  const [sentPasscode, setSentPasscode] = useState(false);
  const [link, setLink] = useState<string | null>(null);
  const [revoking, setRevoking] = useState<InvitationInfo | null>(null);
  return (
    <section aria-labelledby="inv-heading" className="card space-y-3 p-4 sm:p-5">
      <h2 id="inv-heading" className="text-lg font-semibold">Invite your client</h2>
      <p className="text-sm text-ink-600">Each link is a private, expiring key. Anyone holding it can read this brief and reply, but cannot edit findings or see your notes.</p>
      <form className="grid gap-3 sm:grid-cols-[1fr_auto] lg:grid-cols-[1fr_auto_1fr_auto] sm:items-end"
        onSubmit={async (e) => {
          e.preventDefault();
          const code = passcode.trim();
          const out = await share.invite(label.trim() || "Client", days, code || undefined);
          if (out) { setLink(inviteLink(out.token)); setSentPasscode(code !== ""); setPasscode(""); }
        }}>
        <label className="space-y-1 text-sm"><span className="font-medium">Who is it for?</span>
          <input className="input" value={label} maxLength={80} onChange={(e) => setLabel(e.target.value)} />
        </label>
        <label className="space-y-1 text-sm"><span className="font-medium">Expires after</span>
          <select className="input" value={days} onChange={(e) => setDays(Number(e.target.value))}>
            {[1, 3, 7, 14, 30].map((d) => <option key={d} value={d}>{d} day{d > 1 ? "s" : ""}</option>)}
          </select>
        </label>
        <label className="space-y-1 text-sm"><span className="font-medium">Passcode (optional)</span>
          <input className="input" type="text" autoComplete="off" spellCheck={false} value={passcode} maxLength={64}
            aria-describedby="passcode-help" onChange={(e) => setPasscode(e.target.value)} />
        </label>
        <button type="submit" className="btn-primary" disabled={share.busy || (passcode.trim() !== "" && passcode.trim().length < 6)}>
          <Icon name="link" /> Create link
        </button>
        <p id="passcode-help" className="text-xs text-ink-600 sm:col-span-full">
          A passcode (at least 6 characters) means the link alone is not enough. Tell it to your client another way, for example by phone. After 10 wrong tries the link locks.
        </p>
      </form>
      {data.invitations.length > 0 && (
        <ul className="divide-y divide-slate-100 text-sm">
          {data.invitations.map((i) => (
            <li key={i.id} className="flex flex-wrap items-center gap-2 py-2">
              <span className="font-medium">{i.label}</span>
              <Pill tone={INV_TONE[i.status]}>{i.status}</Pill>
              {i.has_passcode && <Pill tone="slate" icon="lock">passcode</Pill>}
              <span className="text-xs text-ink-600">expires {when(i.expires_at)}{i.last_used_at ? ` · last opened ${when(i.last_used_at)}` : " · not opened yet"}</span>
              {(i.status === "active" || i.status === "locked") && (
                <button type="button" className="btn-danger ml-auto py-1" onClick={() => setRevoking(i)} disabled={share.busy}>Revoke</button>
              )}
            </li>
          ))}
        </ul>
      )}
      <Dialog open={link !== null} title="Invitation link created" onClose={() => setLink(null)}>
        <p>Send this link to your client yourself. It is shown <strong>only once</strong> — BriefReady stores just a fingerprint of it.</p>
        <p className="rounded-md bg-navy-50 p-2 font-mono text-xs break-all">{link}</p>
        <CopyButton label="Copy link" getText={() => link ?? ""} />
        {sentPasscode && <p>Send the passcode separately — not in the same message as the link.</p>}
      </Dialog>
      <Dialog open={revoking !== null} title="Revoke this link?" onClose={() => setRevoking(null)}
        footer={<button type="button" className="btn-danger" onClick={() => { if (revoking) void share.revoke(revoking.id); setRevoking(null); }}>Revoke link</button>}>
        <p>“{revoking?.label}” will immediately lose access. Their earlier responses are kept.</p>
      </Dialog>
    </section>
  );
}

export function Versions({ share, data }: { share: Share; data: OwnerWorkspace }) {
  const [diff, setDiff] = useState<{ d: VersionDiff; labels: [string, string] } | null>(null);
  async function compare(n: number) {
    const d = await share.diff(n - 1, n);
    if (d) setDiff({ d, labels: [`Version ${n - 1}`, `Version ${n}`] });
  }
  return (
    <section aria-labelledby="sv-heading" className="card space-y-3 p-4 sm:p-5">
      <h2 id="sv-heading" className="text-lg font-semibold">Shared versions</h2>
      <p className="text-sm text-ink-600">The client always sees the newest version. Restoring copies an old version forward — history is never rewritten.</p>
      <ol className="divide-y divide-slate-100 text-sm">
        {data.versions.map((v) => (
          <li key={v.number} className="flex flex-wrap items-center gap-2 py-2">
            <span className="font-medium">v{v.number}</span>
            <span>{v.label}</span>
            <span className="text-xs text-ink-600">{when(v.created_at)} · readiness {v.summary.readiness === null ? "—" : `${Math.round(v.summary.readiness)}%`}</span>
            <span className="ml-auto flex gap-1">
              {v.number > 1 && <button type="button" className="btn-ghost" onClick={() => void compare(v.number)}>Compare with v{v.number - 1}</button>}
              {v.number !== data.current_version && <button type="button" className="btn-ghost" onClick={() => void share.restore(v.number)} disabled={share.busy}>Restore</button>}
            </span>
          </li>
        ))}
      </ol>
      {diff && <DiffView diff={diff.d} labels={diff.labels} />}
    </section>
  );
}

const ACTION = {
  workspace_created: "Workspace shared", version_saved: "Version published", version_restored: "Version restored",
  invitation_created: "Invitation created", invitation_revoked: "Invitation revoked", review_opened: "Client opened the review",
  passcode_failed: "Wrong passcode entered",
  response_submitted: "Client responded", response_resolved: "You resolved a response",
} as Record<string, string>;

export function Activity({ data }: { data: OwnerWorkspace }) {
  return (
    <section aria-labelledby="audit-heading" className="card p-4 sm:p-5">
      <h2 id="audit-heading" className="text-lg font-semibold">Activity log</h2>
      <p className="text-sm text-ink-600">Append-only. Records who did what and when — never the text itself.</p>
      <ol className="mt-2 space-y-1 text-sm">
        {data.audit.map((e, i) => (
          <li key={`${e.at}-${i}`} className="flex flex-wrap gap-2">
            <time className="text-xs text-ink-600 tabular-nums" dateTime={e.at}>{when(e.at)}</time>
            <span>{ACTION[e.action] ?? e.action}</span>
            <span className="text-xs text-ink-600">{e.actor.startsWith("client") ? "client" : "owner"}</span>
          </li>
        ))}
      </ol>
    </section>
  );
}
