// Where a combine has been: a bit for every quarter metre, in pages of 64 m that are made as a field is worked. One storage buffer (0.4 MB): first a table that finds a page from its place, then the pages.
// Shaders ask cutAt (crops.js), everything else reads it through ground.js crop(): what is cut counts as stubble.
import { THREE } from './core.js';
import { cropRaw, setCut } from './ground.js';
import { uniform } from './fast.js';
import { Fn, If, storage, ivec2, vec2, float, int, uint, floor, fract, mix } from 'three/tsl';
const PM = 64, CN = 256, C = .25, W = CN * CN / 32, PAGES = 48, TAB = 1024, D = new Uint32Array(TAB + PAGES * W), buf = new THREE.StorageBufferAttribute(D, 1), el = storage(buf, 'uint', D.length).toReadOnly();
export const cutOn = uniform(0); const page = Array(PAGES).fill(null), dirty = new Map(); let tab = false, last = -1;
const slot = (a, b) => (a & 31) | (b & 31) << 5, tag = (a, b) => (((a >> 5) + 32) << 24 | ((b >> 5) + 32) << 16) >>> 0;
const find = (a, b) => { if (last >= 0) { const q = page[last]; if (q && q.a === a && q.b === b) return last; } const e = D[slot(a, b)]; if (!e || ((e & 0xffff0000) >>> 0) !== tag(a, b)) return -1; return last = (e & 65535) - 1; };
function make(a, b) {      // a new page; when all are in use the one farthest from here goes, and its crop stands again
  let k = page.indexOf(null); const old = D[slot(a, b)]; if (old) k = (old & 65535) - 1; else if (k < 0) { let far = -1; page.forEach((q, i) => { const d = (q.a - a) ** 2 + (q.b - b) ** 2; if (d > far) { far = d; k = i; } }); }
  if (page[k]) { D[slot(page[k].a, page[k].b)] = 0; D.fill(0, TAB + k * W, TAB + k * W + W); dirty.set(k, [0, CN - 1]); } page[k] = { a, b }; D[slot(a, b)] = tag(a, b) | (k + 1); tab = true; return last = k;
}
export function isCut(x, z) { if (!cutOn.value) return false; const i = Math.floor(x / C), j = Math.floor(z / C), k = find(i >> 8, j >> 8); return k >= 0 && (D[TAB + k * W + (j & 255) * 8 + ((i & 255) >> 5)] >>> (i & 31) & 1) === 1; }
setCut((x, z, c) => c < 4 && isCut(x, z) ? 4 : c);
// cuts the triangles of one step of the head, from the line a-b to the line c-d (x, z each): got[crop] grows by the square metres that still stood
// hay(x, z): for the pickup of a baler (baler.js), which takes windrows instead: got[0] is then their area
export function mow(ax, az, bx, bz, cx, cz, dx, dz, got, hay) {
  tri(ax, az, bx, bz, dx, dz, got, hay); tri(ax, az, dx, dz, cx, cz, got, hay);
}
function tri(x0, z0, x1, z1, x2, z2, got, hay) {
  const s = (x1 - x0) * (z2 - z0) - (z1 - z0) * (x2 - x0); if (Math.abs(s) < 1e-6) return; const g = s < 0 ? -1 : 1, e = -1e-3 * Math.max(1, Math.abs(s)), i0 = Math.floor(Math.min(x0, x1, x2) / C), i1 = Math.floor(Math.max(x0, x1, x2) / C), j0 = Math.floor(Math.min(z0, z1, z2) / C), j1 = Math.floor(Math.max(z0, z1, z2) / C);
  for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) {
    const x = (i + .5) * C, z = (j + .5) * C; if (g * ((x1 - x0) * (z - z0) - (z1 - z0) * (x - x0)) < e || g * ((x2 - x1) * (z - z1) - (z2 - z1) * (x - x1)) < e || g * ((x0 - x2) * (z - z2) - (z0 - z2) * (x - x2)) < e) continue;
    const c = hay ? hay(x, z) ? 0 : 9 : cropRaw(x, z) || 9; if (c > 3) continue; let k = find(i >> 8, j >> 8); if (k < 0) k = make(i >> 8, j >> 8); const o = TAB + k * W + (j & 255) * 8 + ((i & 255) >> 5), m = 1 << (i & 31); if (D[o] & m) continue; D[o] |= m; got[c] += C * C;
    const r = dirty.get(k), v = j & 255; if (!r) dirty.set(k, [v, v]); else { if (v < r[0]) r[0] = v; if (v > r[1]) r[1] = v; }
  }
}
export function sendCuts() { if (!dirty.size && !tab) return; cutOn.value = 1; buf.clearUpdateRanges(); if (tab) buf.addUpdateRange(0, TAB); for (const [k, r] of dirty) buf.addUpdateRange(TAB + k * W + r[0] * 8, (r[1] - r[0] + 1) * 8); buf.needsUpdate = true; dirty.clear(); tab = false; }
export function regrow() { D.fill(0); page.fill(null); last = -1; for (let k = 0; k < PAGES; k++) dirty.set(k, [0, CN - 1]); tab = true; sendCuts(); cutOn.value = 0; }
// ---- the same in a shader
const bit = Fn(([c]) => { const g = ivec2(floor(vec2(c).div(CN))).toVar(), l = c.sub(g.mul(CN)), e = el.element(g.x.bitAnd(31).bitOr(g.y.bitAnd(31).shiftLeft(5)).toUint()).toVar(), o = float(0).toVar(), t = g.div(32).toVar();
  t.assign(ivec2(floor(vec2(g).div(32))).add(32)); If(e.notEqual(uint(0)).and(e.shiftRight(uint(16)).equal(t.x.shiftLeft(8).bitOr(t.y).toUint())), () => { const w = el.element(uint(TAB).add(e.bitAnd(uint(65535)).sub(uint(1)).mul(uint(W))).add(l.y.mul(8).add(l.x.shiftRight(5)).toUint())); o.assign(w.shiftRight(l.x.bitAnd(31).toUint()).bitAnd(uint(1)).toFloat()); }); return o; });
export const cutAt = Fn(([p]) => { const o = float(0).toVar(); If(cutOn.greaterThan(.5), () => { o.assign(bit(ivec2(floor(p.div(C))))); }); return o; });
// how much of the ground round a point is cut, with a soft border: for the colour of the ground
export const cutSoft = Fn(([p]) => { const o = float(0).toVar(); If(cutOn.greaterThan(.5), () => { const q = p.div(C).sub(.5).toVar(), i = ivec2(floor(q)).toVar(), f = fract(q); o.assign(mix(mix(bit(i), bit(i.add(ivec2(1, 0))), f.x), mix(bit(i.add(ivec2(0, 1))), bit(i.add(ivec2(1, 1))), f.x), f.y)); }); return o; });
export const cutPages = () => page.filter(Boolean).length;
