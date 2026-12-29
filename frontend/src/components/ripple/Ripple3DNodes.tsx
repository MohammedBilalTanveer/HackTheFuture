/** Scene parts of the 3D Ripple: layout, labelled spheres (decisions), cubes (activities) and
 * curved links. Part of the lazy 3D chunk. */
import type { ThreeEvent } from "@react-three/fiber";
import { useEffect, useMemo } from "react";
import * as THREE from "three";

import type { RippleActivity, RippleDecision, RippleEdge } from "../../types/api";
import { ACTIVITY_STATUS, RESOLUTION, SEVERITY_COLOR } from "./model";
import type { Vec } from "./Ripple3DLayout";

const TONE = { green: "#059669", blue: "#0284c7", amber: "#d97706", red: "#e11d48", slate: "#94a3b8" };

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

export function DecisionNode({ d, p, selected, dim, onSelect }: {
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

export function ActivityNode({ a, p, dim }: { a: RippleActivity; p: Vec; dim: boolean }) {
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

export function Edge({ e, from, to, hot, dim }: { e: RippleEdge; from: Vec; to: Vec; hot: boolean; dim: boolean }) {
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
