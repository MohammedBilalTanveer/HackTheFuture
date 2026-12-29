/**
 * The API runs on a free Render instance that sleeps when idle; the first request after a
 * quiet spell can take 30–60 s or fail while it boots. The API client reports "unreachable"
 * here, and the wake screen (useServerWake) listens, pings until the server answers, then
 * reports "ready" so open views can retry by themselves.
 */

type Listener = () => void;
const unreachable = new Set<Listener>();
const ready = new Set<Listener>();

/** Timings in ms. Exported so tests can shorten them. */
export const WAKE = {
  /** Only show the wake screen if the server has not answered by then (no flash when warm). */
  showAfterMs: 1500,
  retryMs: 3000,
  pingTimeoutMs: 8000,
  /** Free instances usually wake in under a minute; after this, offer "Try again". */
  giveUpMs: 150_000,
  /** How long "Ready" stays on screen before the card closes. */
  readyHoldMs: 900,
};

export function reportUnreachable() {
  unreachable.forEach((l) => l());
}
export function onUnreachable(l: Listener) {
  unreachable.add(l);
  return () => { unreachable.delete(l); };
}
export function reportReady() {
  ready.forEach((l) => l());
}
export function onServerReady(l: Listener) {
  ready.add(l);
  return () => { ready.delete(l); };
}
