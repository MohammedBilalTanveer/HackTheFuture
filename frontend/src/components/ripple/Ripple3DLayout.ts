/** Fixed 3D layout: decisions on the left, activities on the right grouped by category. */
import * as THREE from "three";

import { CATEGORIES, type View } from "./model";

/** Where the camera starts and returns to on Reset view. */
export const HOME = new THREE.Vector3(3, 2.5, 23);

export type Vec = [number, number, number];

export function positions(view: View) {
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
