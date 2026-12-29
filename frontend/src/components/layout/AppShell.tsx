import { Suspense } from "react";

import type { ServerWake } from "../../features/useServerWake";
import { Toast } from "../../design-system/primitives";
import { WakeScreen } from "../common/WakeScreen";
import { Footer } from "./Footer";

function PageFallback() {
  return <p role="status" className="py-16 text-center text-sm text-ink-600">Loading…</p>;
}

/** Page frame: skip link, header, live region, main landmark, footer, toast and wake screen. */
export function AppShell({ header, children, announcement, toast, clearToast, wake, hero = false }: {
  wake: ServerWake;
  hero?: boolean;
  header: React.ReactNode;
  children: React.ReactNode;
  announcement: string;
  toast: string;
  clearToast: () => void;
}) {
  return (
    <div className={`flex min-h-screen flex-col ${hero ? "hero-bg" : ""}`}>
      <a href="#main" className="sr-only focus:not-sr-only focus:absolute focus:top-2 focus:left-2 focus:z-50 focus:rounded focus:bg-white focus:px-3 focus:py-2">
        Skip to content
      </a>
      {header}
      <div aria-live="polite" role="status" className="sr-only">{announcement}</div>
      <main id="main" tabIndex={-1} className="page-container flex-1 space-y-5 py-6 focus:outline-none lg:py-8">
        <Suspense fallback={<PageFallback />}>{children}</Suspense>
      </main>
      <Footer />
      <Toast message={toast} onDone={clearToast} />
      <WakeScreen wake={wake} />
    </div>
  );
}
