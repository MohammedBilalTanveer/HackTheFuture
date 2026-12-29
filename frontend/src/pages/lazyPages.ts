import { lazy } from "react";

// Secondary views load on demand so the first screen ships only what it needs.
export const RipplePage = lazy(() => import("./RipplePage").then((m) => ({ default: m.RipplePage })));
export const HistoryPage = lazy(() => import("./HistoryPage").then((m) => ({ default: m.HistoryPage })));
export const SharePage = lazy(() => import("./SharePage").then((m) => ({ default: m.SharePage })));
export const ReviewPage = lazy(() => import("./ReviewPage").then((m) => ({ default: m.ReviewPage })));

// The analysis workspace is not needed on the start screen. It is fetched as soon as an
// analysis starts (during the AI call), so it is normally ready when the result arrives.
const loadWorkspace = () => import("../components/layout/ResultsView");
export const ResultsView = lazy(() => loadWorkspace().then((m) => ({ default: m.ResultsView })));
export function prefetchWorkspace(): void {
  loadWorkspace().catch(() => undefined); // a failed prefetch is retried when the view renders
}
