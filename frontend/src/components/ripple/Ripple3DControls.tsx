/** Camera controls for the 3D Ripple: drag/scroll plus button-driven rotate and zoom steps, so
 * no function depends on dragging. Part of the lazy 3D chunk. */
import { useThree } from "@react-three/fiber";
import { useEffect, useRef } from "react";
import * as THREE from "three";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";

import { HOME } from "./Ripple3DLayout";


export interface ZoomRequest { id: number; dir: 1 | -1 }
/** A button press: rotate the camera a fixed step around the vertical axis (no dragging). */
export interface RotateRequest { id: number; dir: 1 | -1 }
const ROTATE_STEP = Math.PI / 9;

export function Controls({ resetKey, zoom, rotate, reducedMotion }: {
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
