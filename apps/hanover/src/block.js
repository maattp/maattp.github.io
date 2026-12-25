// A block of farmland worked out at 2 m instead of 4 from a sharper photo and the lidar (tools/hanover/block/build.py -> data/block.bin): fields with their true outlines, hedges, bush and lone trees by kind, ponds.
// It is laid over the map's own grids while loading. cellAt is what every shader asks for land class and crop; ground.js asks fineCell for the same on the CPU.
import { THREE, gz, drop, free, upload, HALF, WEST, ORG, HN, NZ, CELL } from './core.js';
import { setCell, COVER } from './ground.js';
import { GR, classGrid } from './grids.js';
import { folded } from './terrain.js';
import { Fn, vec2, ivec2, int, floor, clamp, textureLoad, select, If, sin } from 'three/tsl';
export const B = { x0: 1e9, z0: 1e9, x1: -1e9, z1: -1e9, on: false, c: 2 }; let D = null, fT = null, kT = null;
let P; export const loadBlock = () => P ||= (async () => {
  const b = await gz('data/block.bin'), n = new Uint32Array(b, 0, 1)[0], h = JSON.parse(new TextDecoder().decode(new Uint8Array(b, 4, n))), [x0, z0, x1, z1] = h.box; Object.assign(B, { x0, z0, x1, z1, on: true });
  const W = x1 - x0, H = z1 - z0; let q = 4 + n; const u8 = m => { const a = new Uint8Array(b, q, m); q += m; return a; }, u16 = m => { const a = new Uint16Array(b, q, m); q += m * 2; return a; };
  D = { land: u8(W / 2 * H / 2), field: u8(W / 8 * H / 8 * 4), water: u16(W / 4 * H / 4) }; const nh = new Uint32Array(b, q, 1)[0]; q += 4; D.hz = u16(nh); D.hx = u16(nh); D.hv = u16(nh); q += -(nh * 6 + 4) & 3; D.cnt = new Uint32Array(b, q, 80); q += 320; const t = D.cnt.reduce((a, v) => a + v, 0); D.tree = [0, 1, 2, 3, 4, 5].map(() => u8(t)); D.n = t; D.bales = h.bales || [];
})();
// once all the grids are in memory and before anything is made from them
export function applyBlock(T, H16) {
  const { x0, z0, x1, z1 } = B, W = (x1 - x0) / 2, H = (z1 - z0) / 2, L = D.land, i0 = (x0 + WEST) / CELL, j0 = (z0 + HALF) / CELL; setCell((x, z) => x > x0 && x < x1 && z > z0 && z < z1 ? L[(z - z0 >> 1) * W + (x - x0 >> 1)] : -1);
  for (let i = 0; i < D.hv.length; i++) H16[(j0 + D.hz[i]) * HN + i0 + D.hx[i]] = D.hv[i];
  const C = T.CN, CC = C * T.CZ, c0 = (x0 + WEST) / 256, r0 = (z0 + HALF) / 256, nc = (x1 - x0) / 256, nr = (z1 - z0) / 256, inn = q => { const c = q % C - c0, r = (q / C | 0) - r0; return c >= 0 && r >= 0 && c < nc && r < nr ? r * nc + c : -1; }; let n = 0; const cells = new Uint32Array(CC + 1);
  for (let q = 0; q < CC; q++) { cells[q] = n; const k = inn(q); n += k < 0 ? T.cells[q + 1] - T.cells[q] : D.cnt[k]; } cells[CC] = n; const at = [0]; D.cnt.forEach((v, i) => at.push(at[i] + v));
  ['X', 'Z', 'H', 'R', 'ty', 'sd'].forEach((k, p) => { const a = T[k], o = new Uint8Array(n); let q0 = 0; for (let r = r0; r < r0 + nr; r++) { const s = r * C + c0, e = s + nc; o.set(a.subarray(T.cells[q0], T.cells[s]), cells[q0]); for (let q = s; q < e; q++) o.set(D.tree[p].subarray(at[inn(q)], at[inn(q) + 1]), cells[q]); q0 = e; } o.set(a.subarray(T.cells[q0], T.cells[CC]), cells[q0]); T[k] = o; });
  T.cells = cells; T.n = n; D.tree = null;
}
// the coarse grid gets the same land, for whoever still reads it: a class and crop from the middle of each cell
const crops = COVER.crops; COVER.crops = (KL, crop) => { crops?.(KL, crop); blockLand(KL, crop); };
function blockLand(KL, crop) { if (!D) return; const { x0, z0, x1, z1 } = B, W = (x1 - x0) / 2, i0 = (x0 + WEST) / CELL, j0 = (z0 + HALF) / CELL; for (let j = 0; j < (z1 - z0) / 4; j++) for (let i = 0; i < (x1 - x0) / 4; i++) { const v = D.land[j * 2 * W + i * 2], k = (j0 + j) * HN + i0 + i; KL[k] = v & 15; crop[k] = v >> 4; } }
export function blockField(d, FN) { if (!D) return; const { x0, z0, x1, z1 } = B, w = (x1 - x0) / 8, h = (z1 - z0) / 8, i0 = (x0 + WEST) / 8, j0 = (z0 + HALF) / 8; for (let c = 0, q = 0; c < 4; c++) for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) d[((j0 + j) * FN + i0 + i) * 4 + c] = D.field[q++]; D.field = null; }
export function blockWater(put) { if (!D) return; const { x0, z0, x1, z1 } = B, w = (x1 - x0) / 4, i0 = (x0 + WEST) / CELL, j0 = (z0 + HALF) / CELL; D.water.forEach((v, q) => { if (v) put(i0 + q % w, j0 + (q / w | 0), v); }); D.water = null; }
// bales, x, z, angle: the map's own outside the block, the block's inside
export const blockBales = a => { const o = []; for (let i = 0; i < a.length; i += 3) if (!inside(a[i], a[i + 1])) o.push(a[i], a[i + 1], a[i + 2]); return Float32Array.from([...o, ...D.bales.flat()]); };
export const inside = (x, z) => x > B.x0 && x < B.x1 && z > B.z0 && z < B.z1;
export function blockTex(k) { kT = k; const W = (B.x1 - B.x0) / 2, H = (B.z1 - B.z0) / 2, t = new THREE.DataTexture(D ? D.land : new Uint8Array(4), D ? W : 2, D ? H : 2, THREE.RedFormat, THREE.UnsignedByteType); t.unpackAlignment = 1; t.needsUpdate = true; fT = upload(t); }
// shader side: the cell size, corner and raw value (class | crop << 4) of the grid that holds a point
export const inBlock = w => w.x.greaterThan(B.x0).and(w.x.lessThan(B.x1)).and(w.y.greaterThan(B.z0)).and(w.y.lessThan(B.z1));
const raw = (t, i) => textureLoad(t, i).x.mul(255).add(.5).toInt();
export const cellAt = (i, fine) => { const v = (GR.on ? classGrid(i).mul(255).add(.5).toInt() : raw(kT, folded(clamp(i, ivec2(0), ivec2(HN - 1, NZ - 1))))).toVar(); If(fine, () => { v.assign(raw(fT, clamp(i, ivec2(0), ivec2((B.x1 - B.x0) / 2 - 1, (B.z1 - B.z0) / 2 - 1)))); }); return v; };
// the cells are squares: the border between two of them is drawn wavy, or a slanting field edge shows stairs from the air
export const cellOf = Fn(([w]) => { const f = inBlock(w).toVar(), q = w.mul(select(f, 1, .5)).toVar(), o = vec2(sin(q.y.mul(1.31).add(sin(q.x.mul(.73)).mul(1.7))), sin(q.x.mul(1.17).add(sin(q.y.mul(.81)).mul(1.9)))).mul(.46); return cellAt(ivec2(floor(select(f, w.sub(vec2(B.x0, B.z0)).div(2), w.add(ORG).div(CELL)).add(o))), f); });
