import { useCallback, type MouseEvent, type ReactNode } from "react";

import { navigate, type Route } from "../../lib/router";

/** Same-app link: real <a href> (works with middle-click/copy), client-side on plain click. */
export function Link({ to, children, className, current: isCurrent }: {
  to: Route;
  children: ReactNode;
  className?: string;
  current?: boolean;
}) {
  const onClick = useCallback((e: MouseEvent<HTMLAnchorElement>) => {
    if (e.defaultPrevented || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
    e.preventDefault();
    navigate(to);
  }, [to]);
  return (
    <a href={to} onClick={onClick} className={className} aria-current={isCurrent ? "page" : undefined}>
      {children}
    </a>
  );
}
