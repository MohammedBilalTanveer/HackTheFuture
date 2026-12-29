import { Icon, type IconName } from "../../design-system/Icon";
import type { Route } from "../../lib/router";
import { Link } from "../common/Link";

const NAV: { to: Route; label: string; short: string; icon: IconName }[] = [
  { to: "/", label: "Workspace", short: "Workspace", icon: "layout" },
  { to: "/ripple", label: "Decision Ripple", short: "Ripple", icon: "ripple" },
  { to: "/history", label: "Version history", short: "History", icon: "history" },
  { to: "/share", label: "Client review", short: "Share", icon: "share" },
];

/** App bar: brand, primary navigation (once there is a workspace) and global actions. */
export function Header({ route, showNav, mode, hasWork, onNew, minimal = false }: {
  route: Route;
  showNav: boolean;
  mode: "live" | "sample" | null;
  hasWork: boolean;
  onNew: () => void;
  /** Invited-client view: brand only, no owner actions. */
  minimal?: boolean;
}) {
  return (
    <header className="sticky top-0 z-30 border-b border-slate-200/80 bg-white/85 backdrop-blur supports-[backdrop-filter]:bg-white/75">
      <div className="accent-bar h-0.5" aria-hidden="true" />
      <div className="page-container flex min-h-15 flex-wrap items-center gap-x-6 gap-y-2 py-2.5">
        <Link to="/" className="flex items-center gap-2 rounded-md font-semibold">
          <img src="/favicon.svg" alt="" className="h-7 w-7" />
          <span className="text-lg text-ink-950">BriefReady</span>
          <span className="sr-only">— home</span>
        </Link>
        {showNav && (
          <nav aria-label="Primary" className="order-3 w-full lg:order-none lg:w-auto">
            <ul className="grid grid-cols-4 gap-1 lg:flex">
              {NAV.map((n) => {
                const active = route === n.to;
                return (
                  <li key={n.to}>
                    <Link to={n.to} current={active}
                      className={`flex min-h-10 flex-col items-center justify-center gap-0.5 rounded-lg px-1.5 py-1 text-xs font-medium sm:flex-row sm:gap-1.5 sm:text-sm lg:min-h-9 lg:px-2.5 transition-colors motion-reduce:transition-none ${
                        active ? "bg-ink-900 text-white" : "text-ink-700 hover:bg-lavender-50 hover:text-ink-950"}`}>
                      <Icon name={n.icon} />
                      <span className="max-lg:sr-only">{n.label}</span>
                      <span className="lg:hidden" aria-hidden="true">{n.short}</span>
                    </Link>
                  </li>
                );
              })}
            </ul>
          </nav>
        )}
        {!minimal && <div className="ml-auto flex flex-wrap items-center gap-2">
          {mode === "sample" && (
            <span className="pill hidden bg-amber-100 text-amber-950 ring-amber-600/40 sm:inline-flex">Sample walkthrough</span>
          )}
          <button type="button" onClick={onNew} disabled={!hasWork} className="btn-secondary">
            <Icon name="plus" /> New analysis
          </button>
        </div>}
      </div>
    </header>
  );
}
