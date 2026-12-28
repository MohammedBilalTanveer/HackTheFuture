import { useEffect, useState } from "react";

import { copyText } from "../../lib/clipboard";

type CopyState = "idle" | "copied" | "failed";

/** Copy action with visible and screen-reader feedback. */
export function CopyButton({ label, getText }: { label: string; getText: () => string }) {
  const [state, setState] = useState<CopyState>("idle");

  useEffect(() => {
    if (state === "idle") return;
    const timer = setTimeout(() => setState("idle"), 2500);
    return () => clearTimeout(timer);
  }, [state]);

  async function onClick() {
    try {
      await copyText(getText());
      setState("copied");
    } catch {
      setState("failed");
    }
  }

  return (
    <span className="inline-flex items-center gap-2">
      <button type="button" onClick={onClick} className="btn-secondary">
        <svg viewBox="0 0 20 20" className="h-4 w-4" fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden="true">
          <rect x="7" y="7" width="10" height="10" rx="2" />
          <path d="M13 7V5a2 2 0 0 0-2-2H5a2 2 0 0 0-2 2v6a2 2 0 0 0 2 2h2" />
        </svg>
        {label}
      </button>
      <span role="status" aria-live="polite" className="text-sm">
        {state === "copied" && <span className="text-emerald-700">Copied</span>}
        {state === "failed" && <span className="text-rose-700">Copy failed — select the text manually</span>}
      </span>
    </span>
  );
}
