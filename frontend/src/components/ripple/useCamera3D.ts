import { useState } from "react";

import { hasWebGL, prefersReducedMotion } from "../../lib/webgl";
import type { RotateRequest, ZoomRequest } from "./Ripple3DControls";

/** State for the optional 3D view: WebGL support, reduced motion, button-driven camera steps and
 * whether the GPU dropped the context (then the page offers the 2D map and table instead). */
export function useCamera3D() {
  const [webgl] = useState(hasWebGL);
  const [reducedMotion] = useState(prefersReducedMotion);
  const [resetKey, setResetKey] = useState(0);
  const [zoom, setZoom] = useState<ZoomRequest>({ id: 0, dir: 1 });
  const [rotate, setRotate] = useState<RotateRequest>({ id: 0, dir: 1 });
  const [contextLost, setContextLost] = useState(false);
  return {
    webgl, reducedMotion, resetKey, zoom, rotate, contextLost, setContextLost,
    available: webgl && !contextLost,
    rotateBy: (dir: 1 | -1) => setRotate((r) => ({ id: r.id + 1, dir })),
    zoomBy: (dir: 1 | -1) => setZoom((z) => ({ id: z.id + 1, dir })),
    reset: () => setResetKey((k) => k + 1),
  };
}

export type Camera3D = ReturnType<typeof useCamera3D>;
