import type { Brief } from "../../types/api";
import { CopyButton } from "../common/CopyButton";

/** Editable draft brief. User edits are kept until they choose to rebuild from findings. */
export function BriefPanel({ brief, draft, setDraft }: {
  brief: Brief;
  draft: string | null;
  setDraft: (value: string | null) => void;
}) {
  const value = draft ?? brief.text;
  const edited = draft !== null && draft !== brief.text;
  return (
    <div className="space-y-3">
      <p className="text-sm text-slate-600">
        Built only from findings you accepted. Unclear or missing details read
        “To be confirmed” and are never stated as facts.
      </p>
      {edited && (
        <div className="flex flex-wrap items-center gap-2 rounded-lg bg-sky-50 p-2.5 text-sm text-sky-900">
          You have edited this brief. Review changes will not overwrite your text.
          <button type="button" className="btn-ghost" onClick={() => setDraft(null)}>
            Rebuild from current findings
          </button>
        </div>
      )}
      <label htmlFor="brief-editor" className="sr-only">Draft brief</label>
      <textarea id="brief-editor" className="input min-h-96 font-mono text-[13px] leading-6" value={value}
        onChange={(e) => setDraft(e.target.value)} spellCheck />
      <CopyButton label="Copy brief" getText={() => value} />
    </div>
  );
}
