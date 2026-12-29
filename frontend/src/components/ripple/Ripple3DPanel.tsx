import { lazy, Suspense } from "react";

import { Icon } from "../../design-system/Icon";
import type { View } from "./model";
import type { Camera3D } from "./useCamera3D";

const Ripple3D = lazy(() => import("./Ripple3D"));

/** Rotate, zoom and reset by buttons: no 3D function needs dragging. */
export function CameraButtons({ camera }: { camera: Camera3D }) {
  return (
    <div role="group" aria-label="3D camera" className="ml-auto flex flex-wrap gap-1">
      <button type="button" className="btn-ghost" onClick={() => camera.rotateBy(-1)}><Icon name="undo" /> Rotate left</button>
      <button type="button" className="btn-ghost" onClick={() => camera.rotateBy(1)}><Icon name="reset" /> Rotate right</button>
      <button type="button" className="btn-ghost" onClick={() => camera.zoomBy(1)}><Icon name="zoomIn" /> Zoom in</button>
      <button type="button" className="btn-ghost" onClick={() => camera.zoomBy(-1)}><Icon name="zoomOut" /> Zoom out</button>
      <button type="button" className="btn-ghost" onClick={() => camera.reset()}><Icon name="reset" /> Reset view</button>
    </div>
  );
}

/** The lazy 3D view with its fallbacks (no WebGL, or the GPU released the context). */
export function Ripple3DView({ camera, view, selected, onSelect, summary }: {
  camera: Camera3D; view: View; selected: string | null; onSelect: (id: string) => void; summary: string;
}) {
  return (
    <>
      {camera.contextLost && (
        <div role="status" className="surface-muted space-y-2 p-4 text-sm text-ink-700">
          <p>The 3D view stopped because the browser released its graphics memory. The 2D map and table show the same decisions, activities and relationships.</p>
          <button type="button" className="btn-secondary" onClick={() => camera.setContextLost(false)}>Try the 3D view again</button>
        </div>
      )}
      {!camera.contextLost && (camera.webgl ? (
        <Suspense fallback={<p role="status" className="p-6 text-sm text-ink-600">Loading the 3D view…</p>}>
          <Ripple3D view={view} selected={selected} onSelect={onSelect} resetKey={camera.resetKey} zoom={camera.zoom} rotate={camera.rotate}
            reducedMotion={camera.reducedMotion} label={`3D dependency view. ${summary}`} onContextLost={() => camera.setContextLost(true)} />
          <p className="mt-2 text-xs text-ink-600">Drag or use the Rotate buttons to turn the view; scroll or use Zoom. Pick a decision in the list (or click a sphere) to highlight what it affects. Spheres are decisions (size = impact), cubes are activities; thicker red links block work.</p>
        </Suspense>
      ) : (
        <p role="status" className="surface-muted p-4 text-sm text-ink-700">
          The 3D view needs WebGL, which this browser does not provide. The 2D map and table show the same decisions,
          activities and relationships.
        </p>
      ))}
    </>
  );
}
