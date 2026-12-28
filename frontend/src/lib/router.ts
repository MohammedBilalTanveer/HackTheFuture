/** Tiny History-API router: five fixed views, no dependency. Vercel rewrites every path. */

import { useEffect, useState } from "react";

export type Route = "/" | "/ripple" | "/history" | "/share" | "/review";
const ROUTES: Route[] = ["/", "/ripple", "/history", "/share", "/review"];

function current(): Route {
  const path = window.location.pathname.replace(/\/+$/, "") || "/";
  return (ROUTES as string[]).includes(path) ? (path as Route) : "/";
}

const listeners = new Set<() => void>();

export function navigate(to: Route): void {
  if (to !== current()) window.history.pushState(null, "", to);
  listeners.forEach((l) => l());
  window.scrollTo?.({ top: 0 });
}

export function useRoute(): Route {
  const [route, setRoute] = useState<Route>(current);
  useEffect(() => {
    const update = () => setRoute(current());
    listeners.add(update);
    window.addEventListener("popstate", update);
    return () => {
      listeners.delete(update);
      window.removeEventListener("popstate", update);
    };
  }, []);
  return route;
}

/** Read and immediately remove a secret from the URL fragment (never sent to any server). */
export function takeFragment(): string | null {
  const raw = window.location.hash.replace(/^#/, "");
  if (!raw) return null;
  window.history.replaceState(null, "", window.location.pathname);
  return decodeURIComponent(raw);
}
