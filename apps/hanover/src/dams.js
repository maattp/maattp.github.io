// The three dams of Durham. The map data carries the river down past them in one long slope; the laser shows a step at each: 349.4 to 344.2 m, 341.5 to 339.3, 337.35 to 334.95. water.js asks here twice: when the levels
// are loaded (setDams) and where a piece of the surface lies across a dam (cutDams). The concrete stands in durham-public.js.
// a to b: the crest, with the pond on the left hand; up, dn: levels; fall: how much higher the water runs at the foot than 14 m below it; reach: metres round the dam where the levels hold
import { HALF, WEST, HN, CELL } from './core.js';
export const DAMS = [
  { n: 'upper', a: [17579.5, -3080], b: [17572.6, -3041], up: 349.4, dn: 344.2, fall: 1.1, reach: 80 },
  { n: 'middle', a: [16884.5, -3008], b: [16903.6, -2982.8], up: 341.5, dn: 339.3, fall: .1, reach: 60 },
  { n: 'lower', a: [16584, -2566], b: [16618.5, -2557.2], up: 337.35, dn: 334.95, fall: 0, step: 336.25, reach: 60 }];
for (const d of DAMS) { const x = d.b[0] - d.a[0], z = d.b[1] - d.a[1]; d.L = Math.hypot(x, z); d.u = [x / d.L, z / d.L]; d.v = [d.u[1], -d.u[0]]; }
const loc = (d, x, z) => [(x - d.a[0]) * d.u[0] + (z - d.a[1]) * d.u[1], (x - d.a[0]) * d.v[0] + (z - d.a[1]) * d.v[1]];
const lev = (d, q, up) => up ? d.up : d.dn + d.fall * Math.max(0, Math.min(1, (q + 16) / 12));
export function setDams(w, n, H) {
  const box = (x0, z0, x1, z1, f) => { for (let j = (z0 + HALF) / CELL | 0; j <= (z1 + HALF) / CELL; j++) for (let i = (x0 + WEST) / CELL | 0; i <= (x1 + WEST) / CELL; i++) { const k = j * HN + i, v = w[k] | w[k + n] << 8; if (v) { const r = Math.round((f(200 + v * .01, (i + .5) * CELL - WEST, (j + .5) * CELL - HALF, k) - 200) * 100); w[k] = r & 255; w[k + n] = r >> 8; } } };
  // the mill pond lies level from the middle dam to the foot of the rapids; near its shores the data had it climb the banks by a metre
  box(16840, -3260, 17500, -2940, (y, x, z) => loc(DAMS[1], x, z)[1] > 0 ? Math.min(y, 341.5 + Math.max(0, x - 17240) * .0098) : y);
  for (const d of DAMS) { const [x, z] = [(d.a[0] + d.b[0]) / 2, (d.a[1] + d.b[1]) / 2], r = d.reach; box(x - r, z - r, x + r, z + r, (y, px, pz, k) => { const [t, q] = loc(d, px, pz), o = Math.max(0, Math.abs(t - d.L / 2) - d.L / 2 - (q > 0 ? 40 : 12), Math.abs(q) - r + 20); if (o > 0) return y; const s = lev(d, q, q > 0), g = q > 0 ? Math.max(y, s) : Math.min(y, s); if (q > 0 && y > s + .15) return y; if (q > -4 && q < 4 && t > 0 && t < d.L) H[k] = Math.min(H[k], Math.round((g - 200.5) * 100)); return g; }); }
}
// a square of the surface that a dam crosses: its two parts, each at its own level. put(corners [x, y, z], up)
export function cutDams(x, z, put) {
  for (const d of DAMS) { if (Math.abs(x - (d.a[0] + d.b[0]) / 2) > 40 || Math.abs(z - (d.a[1] + d.b[1]) / 2) > 40) continue; const C = [[x, z], [x, z + CELL], [x + CELL, z + CELL], [x + CELL, z]], S = C.map(c => loc(d, ...c)); if (S.every(s => s[1] > 0) || S.every(s => s[1] <= 0) || S.every(s => s[0] < -5) || S.every(s => s[0] > d.L + 5)) continue;
    for (const up of [1, 0]) { const o = []; for (let i = 0; i < 4; i++) { const p = C[i], c = C[(i + 1) % 4], a = S[i][1], b = S[(i + 1) % 4][1], on = up ? a > 0 : a <= 0; if (on) o.push([p[0], lev(d, a, up), p[1]]); if (a > 0 !== b > 0) { const m = a / (a - b); o.push([p[0] + (c[0] - p[0]) * m, lev(d, 0, up), p[1] + (c[1] - p[1]) * m]); } } if (o.length > 2) put(o, up); } return true; }
  return false;
}
