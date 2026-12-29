import { lazy } from "react";

// Secondary views load on demand so the first screen ships only what it needs.
export const RipplePage = lazy(() => import("./RipplePage").then((m) => ({ default: m.RipplePage })));
export const HistoryPage = lazy(() => import("./HistoryPage").then((m) => ({ default: m.HistoryPage })));
export const SharePage = lazy(() => import("./SharePage").then((m) => ({ default: m.SharePage })));
export const ReviewPage = lazy(() => import("./ReviewPage").then((m) => ({ default: m.ReviewPage })));
