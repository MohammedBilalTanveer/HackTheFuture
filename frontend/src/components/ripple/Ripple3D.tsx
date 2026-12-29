/**
 * Optional 3D Decision Ripple (lazy-loaded; never in the main bundle). Shows exactly the nodes and
 * relationships of the 2D map. Rendering is on demand (no idle animation loop), so a still scene
 * costs nothing and reduced-motion users see no automatic movement.
 */
import { Canvas, useThree, type ThreeEvent } from "@react-three/fiber";
import { useEffect, useMemo, useRef } from "react";
import * as THREE from "three";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";

import type { RippleActivity, RippleDecision, RippleEdge } from "../../types/api";
import { ACTIVITY_STATUS, CATEGORIES, RESOLUTION, SEVERITY_COLOR, type View } from "./model";

const TONE = { green: "#059669", blue: "#0284c7", amber: "#d97706", red: "#e11d48", slate: "#94a3b8" };
const HOME = new THREE.Vector3(3, 2.5, 23);

type Vec = [number, number, number];

function positions(view: View) {
  const dec = new Map<string, Vec>();
  const n = view.decisions.length;
  view.decisions.forEach((d, i) => dec.set(d.item_id, [-5.2, (n - 1) * 0.55 - i * 1.1, 0]));
  const act = new Map<string, Vec>();
  const cats = CATEGORIES.filter((c) => view.activities.some((a) => a.category === c));
  const rows: [string, number, number][] = [];
  let y = 0;
  cats.forEach((c, ci) => {
    view.activities.filter((a) => a.category === c).forEach((a) => { rows.push([a.id, y, ci % 2 ? 0.9 : -0.9]); y += 0.95; });
    y += 0.5;
  });
  const mid = (y - 1.45) / 2;
  rows.forEach(([id, ry, z]) => act.set(id, [5.2, mid - ry, z]));
  return { dec, act };
}

function useLabel(text: string, color: string, align: "left" | "right") {
  const texture = useMemo(() => {
    const canvas = document.createElement("canvas");
    canvas.width = 512;
    canvas.height = 96;
    const ctx = canvas.getContext("2d");
    if (ctx) {
      ctx.font = "500 40px Inter, system-ui, sans-serif";
      ctx.fillStyle = color;
      ctx.textBaseline = "middle";
      ctx.textAlign = align === "left" ? "right" : "left";
      ctx.fillText(text.length > 26 ? `${text.slice(0, 25)}…` : text, align === "left" ? 504 : 8, 48);
    }
    const t = new THREE.CanvasTexture(canvas);
    t.colorSpace = THREE.SRGBColorSpace;
    t.anisotropy = 4;
    return t;
  }, [text, color, align]);
  useEffect(() => () => texture.dispose(), [texture]);
  return texture;
}

function Label({ text, position, align, dim }: { text: string; position: Vec; align: "left" | "right"; dim: boolean }) {
  const map = useLabel(text, "#121d45", align);
  const x = position[0] + (align === "right" ? 2.65 : -3.0);
  return (
    <sprite position={[x, position[1], position[2]]} scale={[4.4, 0.82, 1]}>
      <spriteMaterial map={map} transparent opacity={dim ? 0.35 : 1} depthWrite={false} />
    </sprite>
  );
}

function DecisionNode({ d, p, selected, dim, onSelect }: {
  d: RippleDecision; p: Vec; selected: boolean; dim: boolean; onSelect: (id: string) => void;
}) {
  const radius = 0.28 + Math.min(d.impact_score, 16) * 0.016;
  const pick = (e: ThreeEvent<MouseEvent>) => { e.stopPropagation(); onSelect(d.item_id); };
  return (
    <group>
      <mesh position={p} onClick={pick} onPointerOver={() => { document.body.style.cursor = "pointer"; }}
        onPointerOut={() => { document.body.style.cursor = ""; }}>
        <sphereGeometry args={[radius, 40, 40]} />
        <meshPhysicalMaterial color={TONE[RESOLUTION[d.resolution].tone]} roughness={0.32} metalness={0.05}
          clearcoat={0.7} clearcoatRoughness={0.25} transparent opacity={dim ? 0.35 : 1}
          emissive={selected ? "#4f46e5" : "#000000"} emissiveIntensity={selected ? 0.35 : 0} />
      </mesh>
      {selected && (
        <mesh position={p} rotation={[Math.PI / 2, 0, 0]}>
          <torusGeometry args={[radius + 0.16, 0.025, 12, 64]} />
          <meshStandardMaterial color="#4f46e5" />
        </mesh>
      )}
      <Label text={d.label} position={p} align="left" dim={dim} />
    </group>
  );
}

function ActivityNode({ a, p, dim }: { a: RippleActivity; p: Vec; dim: boolean }) {
  return (
    <group>
      <mesh position={p}>
        <boxGeometry args={[0.62, 0.42, 0.42]} />
        <meshPhysicalMaterial color={ACTIVITY_STATUS[a.status].color} roughness={0.4} clearcoat={0.5}
          transparent opacity={dim ? 0.3 : 0.95} />
      </mesh>
      <Label text={a.label} position={p} align="right" dim={dim} />
    </group>
  );
}

function Edge({ e, from, to, hot, dim }: { e: RippleEdge; from: Vec; to: Vec; hot: boolean; dim: boolean }) {
  const geometry = useMemo(() => {
    const a = new THREE.Vector3(...from);
    const b = new THREE.Vector3(...to);
    const mid = a.clone().lerp(b, 0.5).add(new THREE.Vector3(0, 0, 2.4));
    const curve = new THREE.QuadraticBezierCurve3(a, mid, b);
    return new THREE.TubeGeometry(curve, 32, e.type === "blocks" ? 0.04 : 0.025, 8, false);
  }, [from, to, e.type]);
  useEffect(() => () => geometry.dispose(), [geometry]);
  return (
    <mesh geometry={geometry}>
      <meshStandardMaterial color={e.active ? SEVERITY_COLOR[e.severity] : "#cbd5e1"} roughness={0.5}
        transparent opacity={dim ? 0.08 : hot ? 0.95 : e.active ? 0.55 : 0.3} />
    </mesh>
  );
}

export interface ZoomRequest { id: number; dir: 1 | -1 }
/** A button press: rotate the camera a fixed step around the vertical axis (no dragging). */
export interface RotateRequest { id: number; dir: 1 | -1 }
const ROTATE_STEP = Math.PI / 9;

function Controls({ resetKey, zoom, rotate, reducedMotion }: {
  resetKey: number; zoom: ZoomRequest; rotate: RotateRequest; reducedMotion: boolean;
}) {
  const { camera, gl, invalidate } = useThree();
  const ref = useRef<OrbitControls | null>(null);
  useEffect(() => {
    const c = new OrbitControls(camera, gl.domElement);
    c.enableDamping = false;
    c.rotateSpeed = reducedMotion ? 0.5 : 0.8;
    c.minDistance = 9;
    c.maxDistance = 40;
    const onChange = () => invalidate();
    c.addEventListener("change", onChange);
    ref.current = c;
    return () => { c.removeEventListener("change", onChange); c.dispose(); };
  }, [camera, gl, invalidate, reducedMotion]);
  useEffect(() => {
    camera.position.copy(HOME);
    ref.current?.target.set(0, 0, 0);
    ref.current?.update();
    invalidate();
  }, [resetKey, camera, invalidate]);
  useEffect(() => {
    if (zoom.id === 0) return;
    const c = ref.current;
    if (!c) return;
    const dir = camera.position.clone().sub(c.target);
    const len = THREE.MathUtils.clamp(dir.length() * (zoom.dir > 0 ? 0.85 : 1.18), c.minDistance, c.maxDistance);
    camera.position.copy(c.target.clone().add(dir.setLength(len)));
    c.update();
    invalidate();
  }, [zoom.id, zoom.dir, camera, invalidate]);
  useEffect(() => {
    if (rotate.id === 0) return;
    const c = ref.current;
    if (!c) return;
    const offset = camera.position.clone().sub(c.target);
    offset.applyAxisAngle(new THREE.Vector3(0, 1, 0), rotate.dir * ROTATE_STEP);
    camera.position.copy(c.target.clone().add(offset));
    c.update();
    invalidate();
  }, [rotate.id, rotate.dir, camera, invalidate]);
  return null;
}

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
