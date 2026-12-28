import { useEffect, useId, useRef, type ReactNode } from "react";

/**
 * Modal dialog on the native <dialog> element: the browser keeps focus inside, Escape closes it,
 * and focus returns to the element that opened it.
 */
export function Dialog({ open, title, onClose, children, footer }: {
  open: boolean;
  title: string;
  onClose: () => void;
  children: ReactNode;
  footer?: ReactNode;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  const opener = useRef<HTMLElement | null>(null);
  const titleId = useId();

  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    if (open && !el.open) {
      opener.current = document.activeElement instanceof HTMLElement ? document.activeElement : null;
      if (typeof el.showModal === "function") el.showModal();
      else el.setAttribute("open", "");
    } else if (!open && el.open) {
      if (typeof el.close === "function") el.close();
      else el.removeAttribute("open");
      opener.current?.focus();
    }
  }, [open]);

  return (
    <dialog ref={ref} aria-labelledby={titleId} onCancel={(e) => { e.preventDefault(); onClose(); }}
      className="m-auto w-[min(34rem,calc(100vw-2rem))] rounded-xl border border-slate-200 bg-white p-0 text-ink-900 shadow-[var(--shadow-lift)] backdrop:bg-ink-950/40">
      {open && (
        <div className="p-5">
          <h2 id={titleId} className="text-lg font-semibold">{title}</h2>
          <div className="mt-3 space-y-3 text-sm text-ink-700">{children}</div>
          <div className="mt-5 flex flex-wrap justify-end gap-2">
            {footer}
            <button type="button" className="btn-secondary" onClick={onClose}>Close</button>
          </div>
        </div>
      )}
    </dialog>
  );
}
