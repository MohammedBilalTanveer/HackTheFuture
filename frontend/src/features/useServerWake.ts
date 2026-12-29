import { useCallback, useEffect, useRef, useState } from "react";

import { api, ApiError } from "../lib/api";
import { onUnreachable, reportReady, WAKE } from "../lib/serverWake";

export type WakeStep = "waking" | "loading" | "ready";

export interface ServerWake {
  /** The wake screen should be shown (the server did not answer within WAKE.showAfterMs). */
  visible: boolean;
  minimized: boolean;
  step: WakeStep;
  /** Whole seconds since waking started. */
  elapsed: number;
  /** The server still did not answer after WAKE.giveUpMs. */
  failed: boolean;
  minimize: () => void;
  expand: () => void;
  retry: () => void;
}

const sleep = (ms: number) => new Promise((r) => setTimeout(r, ms));

/**
 * Wakes a sleeping free-tier API: runs `onAwake` (load the provider list); while that gets no
 * answer, pings /health/live until the server is up and runs it again, shows "Ready" briefly
 * and closes. Starts on page load and again
 * whenever an API call reports the server unreachable. Nothing is shown when the server is warm.
 */
export function useServerWake(onAwake: () => Promise<"ok" | "error" | "unreachable">, announce: (m: string) => void): ServerWake {
  const [visible, setVisible] = useState(false);
  const [minimized, setMinimized] = useState(false);
  const [step, setStep] = useState<WakeStep>("waking");
  const [failed, setFailed] = useState(false);
  const [startedAt, setStartedAt] = useState<number | null>(null);
  const [now, setNow] = useState(() => Date.now());
  const running = useRef(false);
  const mounted = useRef(true);
  const awake = useRef(onAwake);
  const say = useRef(announce);
  useEffect(() => { awake.current = onAwake; say.current = announce; }, [onAwake, announce]);

  const start = useCallback(async () => {
    if (running.current) return;
    running.current = true;
    const began = Date.now();
    let shown = false;
    const reveal = setTimeout(() => {
      if (!mounted.current || !running.current) return;
      shown = true;
      setStartedAt(began);
      setNow(Date.now());
      setStep("waking");
      setFailed(false);
      setVisible(true);
      say.current("The BriefReady server is waking up. This usually takes 30 to 60 seconds.");
    }, WAKE.showAfterMs);

    // First try the real request (no extra round trip when the server is already awake).
    // If it gets no answer, ping the cheap /health/live until the server is up, then retry.
    let result = await awake.current();
    while (result === "unreachable") {
      if (!mounted.current) return;
      if (Date.now() - began > WAKE.giveUpMs) {
        clearTimeout(reveal);
        running.current = false;
        setStartedAt((s) => s ?? began);
        setFailed(true);
        setVisible(true);
        setMinimized(false);
        say.current("The server is still not answering. You can try again.");
        return;
      }
      await sleep(WAKE.retryMs);
      if (!mounted.current) return;
      // Any real answer means the app is up; no answer or a proxy 502/503/504 means still booting.
      const up = await api.live().then(
        () => true,
        (e: unknown) => e instanceof ApiError && e.status > 0 && ![502, 503, 504].includes(e.status),
      );
      if (!mounted.current) return;
      if (!up) continue;
      if (shown) setStep("loading");
      result = await awake.current();
    }
    clearTimeout(reveal);
    if (!mounted.current) return;
    if (shown) {
      setStep("ready");
      say.current("The server is ready.");
    }
    // After our own message, so a view's follow-up ("Press Analyse again") is the one announced.
    reportReady();
    if (shown) {
      await sleep(WAKE.readyHoldMs);
      if (!mounted.current) return;
    }
    setVisible(false);
    setMinimized(false);
    setStartedAt(null);
    running.current = false;
  }, []);

  useEffect(() => {
    mounted.current = true;
    // Start on the next tick (all state updates in start() are asynchronous anyway).
    const first = setTimeout(() => void start(), 0);
    const off = onUnreachable(() => void start());
    return () => { clearTimeout(first); mounted.current = false; running.current = false; off(); };
  }, [start]);

  // Tick the elapsed timer once a second, only while the screen is up.
  useEffect(() => {
    if (!visible || failed || step === "ready") return;
    const t = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(t);
  }, [visible, failed, step]);

  return {
    visible,
    minimized,
    step,
    elapsed: startedAt === null ? 0 : Math.max(0, Math.floor((now - startedAt) / 1000)),
    failed,
    minimize: () => setMinimized(true),
    expand: () => setMinimized(false),
    retry: () => { void start(); },
  };
}
