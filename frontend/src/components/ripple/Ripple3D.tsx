/**
 * Optional 3D Decision Ripple (lazy-loaded; never in the main bundle). Shows exactly the nodes and
 * relationships of the 2D map. Rendering is on demand (no idle animation loop), so a still scene
 * costs nothing and reduced-motion users see no automatic movement.
 */
import { Canvas } from "@react-three/fiber";
import { useMemo } from "react";

import type { View } from "./model";
import { Controls, type RotateRequest, type ZoomRequest } from "./Ripple3DControls";
import { HOME, positions } from "./Ripple3DLayout";
import { ActivityNode, DecisionNode, Edge } from "./Ripple3DNodes";

export type { RotateRequest, ZoomRequest };

export default function Ripple3D({ view, selected, onSelect, resetKey, zoom, rotate, reducedMotion, label, onContextLost }: {
  view: View;
  selected: string | null;
  onSelect: (id: string) => void;
  resetKey: number;
  zoom: ZoomRequest;
  rotate: RotateRequest;
  reducedMotion: boolean;
  label: string;
  /** The GPU dropped the WebGL context (low memory, driver reset): show the fallback. */
  onContextLost: () => void;
}) {
  const { dec, act } = useMemo(() => positions(view), [view]);
  const focus = selected !== null && dec.has(selected);
  const linked = new Set(view.edges.filter((e) => e.source === selected).map((e) => e.target));
  const height = Math.max(420, Math.min(640, Math.max(view.decisions.length, view.activities.length) * 34));
  return (
    <div role="img" aria-label={label} className="overflow-hidden rounded-xl border border-slate-200 bg-gradient-to-b from-lavender-50 via-white to-sky-50" style={{ height }}>
      <Canvas frameloop="demand" dpr={[1, 1.75]} camera={{ position: HOME.toArray(), fov: 38 }}
        gl={{ antialias: true, alpha: true }}
        onCreated={({ gl }) => gl.domElement.addEventListener("webglcontextlost", (e) => { e.preventDefault(); onContextLost(); }, { once: true })}>
        <hemisphereLight args={["#ffffff", "#c7d2fe", 0.95]} />
        <directionalLight position={[6, 9, 8]} intensity={1.5} />
        <directionalLight position={[-8, -2, 4]} intensity={0.35} color="#a5f3fc" />
        {view.edges.map((e) => {
          const from = dec.get(e.source);
          const to = act.get(e.target);
          if (!from || !to) return null;
          const hot = focus && e.source === selected;
          return <Edge key={e.id} e={e} from={from} to={to} hot={hot} dim={focus && !hot} />;
        })}
        {view.decisions.map((d) => (
          <DecisionNode key={d.item_id} d={d} p={dec.get(d.item_id)!} selected={d.item_id === selected}
            dim={focus && d.item_id !== selected} onSelect={onSelect} />
        ))}
        {view.activities.map((a) => (
          <ActivityNode key={a.id} a={a} p={act.get(a.id)!} dim={focus && !linked.has(a.id)} />
        ))}
        <Controls resetKey={resetKey} zoom={zoom} rotate={rotate} reducedMotion={reducedMotion} />
      </Canvas>
    </div>
  );
}
