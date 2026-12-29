import { useCallback, useEffect, useRef, useState, type HTMLAttributes, type ReactNode } from "react";

import { Icon } from "./Icon";

/**
 * A panel that scrolls on its own once its height is capped (the workspace caps it from 1024 px;
 * below that it grows with the page and none of the scroll UI shows). Adds fade edges that say
 * "more above / below", a styled scrollbar and a Back to top button. Every extra prop goes to
 * the scrolling element, so a tabpanel role and tabIndex make it keyboard scrollable.
 */
export function ScrollArea({ children, className = "", resetKey, fadeTopClassName = "", ...rest }: HTMLAttributes<HTMLDivElement> & {
  children: ReactNode;
  /** Scroll back to the top whenever this changes (e.g. the active tab). */
  resetKey?: string;
  /** Moves the top fade below a sticky header (e.g. "top-9") so it never washes the header out. */
  fadeTopClassName?: string;
}) {
  const ref = useRef<HTMLDivElement | null>(null);
  const [edges, setEdges] = useState({ above: false, below: false, far: false });

  const measure = useCallback(() => {
    const el = ref.current;
    if (!el) return;
    const scrollable = el.scrollHeight > el.clientHeight + 1;
    const next = {
      above: scrollable && el.scrollTop > 4,
      below: scrollable && el.scrollTop + el.clientHeight < el.scrollHeight - 4,
      far: scrollable && el.scrollTop > el.clientHeight * 0.75,
    };
    setEdges((cur) => (cur.above === next.above && cur.below === next.below && cur.far === next.far ? cur : next));
  }, []);

  useEffect(() => {
    const el = ref.current;
    if (!el || typeof ResizeObserver === "undefined") return;
    const ro = new ResizeObserver(measure);
    ro.observe(el);
    if (el.firstElementChild) ro.observe(el.firstElementChild);
    measure();
    return () => ro.disconnect();
  }, [measure]);

  useEffect(() => {
    ref.current?.scrollTo?.({ top: 0 });
    measure();
  }, [resetKey, measure]);

  const toTop = () => {
    const reduce = window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
    ref.current?.scrollTo?.({ top: 0, behavior: reduce ? "auto" : "smooth" });
    ref.current?.focus({ preventScroll: true });
  };

  return (
    <div className="relative flex min-h-0 flex-1 flex-col">
      <div ref={ref} onScroll={measure} {...rest} className={`scroll-area relative min-h-0 flex-1 ${className}`}>
        <div>{children}</div>
      </div>
      <div aria-hidden="true" className={`scroll-fade-top ${fadeTopClassName} ${edges.above ? "opacity-100" : "opacity-0"}`} />
      <div aria-hidden="true" className={`scroll-fade-bottom ${edges.below ? "opacity-100" : "opacity-0"}`} />
      {edges.far && (
        <button type="button" onClick={toTop}
          className="absolute right-4 bottom-4 z-10 inline-flex min-h-9 items-center gap-1.5 rounded-full border border-slate-200 bg-white/95 px-3 py-1.5 text-sm font-medium text-ink-800 shadow-[var(--shadow-lift)] backdrop-blur hover:border-lavender-300 hover:bg-lavender-50">
          <Icon name="arrowRight" className="h-4 w-4 -rotate-90" /> Back to top
        </button>
      )}
    </div>
  );
}
