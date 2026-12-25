// The three dams of Durham. The map data carries the river down past them in one long slope; the laser shows a step at each: 349.4 to 344.2 m, 341.5 to 339.3, 337.35 to 334.95. water.js asks here twice: when the levels
// are loaded (setDams) and where a piece of the surface lies across a dam (cutDams). The concrete stands in durham-public.js.
// a to b: the crest, with the pond on the left hand; up, dn: levels; fall: how much higher the water runs at the foot than 14 m below it; reach: metres round the dam where the levels hold
import { HALF, WEST, HN, CELL } from './core.js';
export const DAMS = [
  { n: 'upper', a: [17579.5, -3080], b: [17572.6, -3041], up: 349.4, dn: 344.2, fall: 1.1, reach: 80 },
  { n: 'middle', a: [16884.5, -3008], b: [16903.6, -2982.8], up: 341.5, dn: 339.3, fall: .1, reach: 60 },
  { n: 'lower', a: [16584, -2566], b: [16618.5, -2557.2], up: 337.35, dn: 334.95, fall: 0, step: 336.25, reach: 60 }];
/* ---- the dams outside Durham (hanover-dam.js, country-dams.js). line: the crest seen from below with the pond behind it, from the right bank of the one who looks up to it to the left; up, dn: levels measured by the laser; reach: metres round it */
/* where they hold; calm, white: how far up the pond lies still and how far down the river runs white; bed: metres of water at the foot */
export const FAR = [
  { n: 'hanover', line: [[-229.6, -1040], [-231.4, -1033.4], [-232.6, -1028.6], [-235.2, -1024.2], [-239.2, -1019.4], [-244.9, -992.5], [-246.2, -986]], up: 263.55, dn: 260.1, reach: 105, calm: 70, white: 46, bed: 1.5, span: [18, 50] },
  { n: 'maple hill', line: [[-3142, 952.6], [-3133, 954.6], [-3126, 957.4], [-3120, 961.2], [-3114.4, 966.6], [-3110, 973], [-3106.6, 980.5], [-3103.8, 989], [-3101.8, 998], [-3100.2, 1008], [-3099, 1018], [-3098, 1029], [-3097.4, 1037]], up: 258.6, dn: 255.4, reach: 120, calm: 70, white: 32, bed: 1.2, span: [8, 90] },
  { n: 'ayton', line: [[8072, 11084.6], [8020, 11099.1]], up: 313.6, dn: 306.95, reach: 70, calm: 50, white: 26, bed: 1.1, span: [6, 48] },
  { n: 'rocky, upper', line: [[15938, -9086.2], [15981, -9067.7]], up: 330.7, dn: 323.7, reach: 70, calm: 60, white: 34, bed: 1, span: [13, 30] },
  { n: 'rocky, lower', line: [[13340.4, -6914.4], [13379, -6877]], up: 313.7, dn: 311.2, reach: 60, calm: 90, white: 18, bed: .9, span: [6, 48] }];
/* the water that runs down over them: p a line along the top, from right to left as above, P what the surface does below it: [metres downstream, level, how white (0 to 2)]. waterY follows it, so a boat goes over the edge and down */
export const SHEETS = [
  { n: 'hanover', p: [[-238.75, -1022.2], [-245.1, -992.5]], P: [[-.5, 263.56, 0], [.7, 263.5, 0], [1.6, 263.22, .15], [2.6, 262.9, .4], [3.6, 262.77, .3], [6, 262.7, .1], [9.5, 262.62, .1], [10.2, 262.52, .15], [10.8, 262.22, .25], [11.3, 261.75, .45], [11.75, 261.2, .8], [12.2, 260.75, 1.3], [13, 260.62, 1.7], [17.4, 260.5, 1.7], [18.4, 260.12, 1.9]] },
  /* its north end, where the big slab keeps the river off: a trickle over the two lower steps */
  { n: 'hanover, north steps', p: [[-247.6, -1037.5], [-250.75, -1023.4]], P: [[-6.6, 261.74, 0], [-3.6, 261.72, 0], [-.2, 261.7, .1], [.15, 261.6, .7], [.5, 261.05, 1.6], [1.3, 260.98, .9], [4, 260.94, .2], [6.3, 260.9, .1], [6.6, 260.78, .9], [6.95, 260.2, 1.8], [8.2, 260.13, 1.5]] },
  { n: 'hanover, side', p: [[-245.2, -1022.7], [-250.9, -1023.6]], P: [[-.4, 262.66, .1], [.1, 262.55, .4], [.45, 261.85, 1.7], [1.5, 261.74, 1.5]], thin: 1 },
  { n: 'maple hill', p: 1, t: [9, 88], P: [[-.5, 258.61, 0], [.4, 258.54, .1], [1.2, 258.2, .3], [3.6, 256.6, .6], [4.6, 255.9, 1.2], [5.4, 255.6, 1.8], [8, 255.48, 1.8]] },
  { n: 'ayton', p: 1, t: [6.5, 47], P: [[-.5, 313.61, 0], [.3, 313.56, .1], [.7, 313.2, .4], [1.1, 312.2, .9], [1.9, 310.6, 1.3], [2.6, 310.2, 1.5], [3.6, 309.3, 1.2], [5.2, 308.9, 1.0], [5.8, 308.2, 1.6], [7.6, 307.8, 1.1], [8.3, 307.15, 1.8], [10, 307, 1.6]] },
  { n: 'rocky, upper', p: 1, t: [13.5, 29.5], P: [[-.5, 330.71, 0], [.4, 330.64, .1], [1.2, 330.2, .5], [2.4, 328.9, 1], [4.5, 326.4, 1.4], [6.4, 324.7, 1.7], [8, 324, 1.9], [12, 323.8, 1.8]] },
  { n: 'rocky, lower', p: 1, t: [6, 48], P: [[-.5, 313.71, 0], [.3, 313.65, .1], [.8, 313.3, .3], [1.4, 312.5, .7], [2.1, 311.7, 1.3], [3, 311.4, 1.8], [6, 311.25, 1.7]] }];
/* Durham's three draw their own water (durham-dams.js); these are the slopes a boat goes down there */
for (const [d, P] of [[DAMS[0], [[-.5, 349.4, 0], [.1, 349.3, 0], [.6, 348.4, 0], [5.6, 347, 0], [6.6, 345.45, 0], [9, 345.3, 0]]], [DAMS[1], [[-.5, 341.5, 0], [.2, 341.3, 0], [1.3, 339.5, 0], [4.5, 339.4, 0]]], [DAMS[2], [[-.75, 337.35, 0], [.4, 337.3, 0], [1.4, 336.42, 0], [7.4, 336.2, 0], [8.4, 335.05, 0], [10.4, 334.98, 0]]]]) SHEETS.push({ n: 'durham, ' + d.n, p: [d.a, d.b], P, own: 1, deep: .55 });
for (const d of FAR) { const p = d.line, m = p.reduce((a, q) => [a[0] + q[0] / p.length, a[1] + q[1] / p.length], [0, 0]); d.m = m; d.r = Math.max(...p.map(q => Math.hypot(q[0] - m[0], q[1] - m[1]))); }
for (const s of SHEETS) { const d = FAR.find(d => d.n === s.n); if (s.p === 1) s.p = d.line; s.t = s.t || [0, length(s.p)]; s.end = s.P[s.P.length - 1]; const m = s.p[s.p.length >> 1]; s.m = m; s.r = Math.max(...s.p.map(q => Math.hypot(q[0] - m[0], q[1] - m[1]))) + 26; }
function length(p) { let l = 0; for (let i = 1; i < p.length; i++) l += Math.hypot(p[i][0] - p[i - 1][0], p[i][1] - p[i - 1][1]); return l; }
/* where a point lies by a line: t along it, q metres from it, more than 0 on the side of the pond, n the way the water runs there. The first and the last piece go on for ever */
const at0 = { t: 0, q: 0, nx: 0, nz: 0 };
export function by(p, x, z, o = at0) {
  let b = 1e18, c = 0, l = 0; for (let i = 1; i < p.length; i++) {
    const a = p[i - 1], e = p[i], ex = e[0] - a[0], ez = e[1] - a[1], L = Math.sqrt(ex * ex + ez * ez), ux = ex / L, uz = ez / L, X = x - a[0], Z = z - a[1], t = X * ux + Z * uz, q = X * uz - Z * ux, k = t < 0 && i > 1 ? 0 : t > L && i < p.length - 1 ? L : t, over = t - k, d = q * q + over * over;
    if (d < b - 1e-6 || d < b + 1e-6 && Math.abs(q) > c) { b = Math.min(b, d); c = Math.abs(q); o.t = l + k; o.q = Math.sign(q) * Math.sqrt(d); o.nx = -uz; o.nz = ux; } l += L; } return o;
}
/* the point t along a line and d metres downstream of it; the corners of the line are rounded off */
export function along(p, t, d) {
  let l = 0, i = 1; for (; i < p.length - 1; i++) { const L = Math.hypot(p[i][0] - p[i - 1][0], p[i][1] - p[i - 1][1]); if (t < l + L) break; l += L; } const N = i => { const a = p[i - 1], e = p[i], L = Math.hypot(e[0] - a[0], e[1] - a[1]); return [-(e[1] - a[1]) / L, (e[0] - a[0]) / L, L]; }, [nx, nz, L] = N(i), u = (t - l) / L; let X = nx, Z = nz;
  const j = u < .5 ? i - 1 : i + 1; if (j > 0 && j < p.length) { const [mx, mz] = N(j), w = Math.min(.5, Math.abs(u - .5)); X += (mx - nx) * w; Z += (mz - nz) * w; const h = Math.hypot(X, Z); X /= h; Z /= h; } const a = p[i - 1], e = p[i]; return [a[0] + (e[0] - a[0]) * u + X * d, a[1] + (e[1] - a[1]) * u + Z * d, X, Z];
}
const drop = (P, d) => { let i = 1; while (i < P.length - 1 && P[i][0] < d) i++; const a = P[i - 1], b = P[i]; return a[1] + (b[1] - a[1]) * Math.min(1, Math.max(0, (d - a[0]) / (b[0] - a[0]))); };
/* the level of the water on and right beside a dam, or nothing: the grid of levels knows only steps of 4 m */
export function fallY(x, z) {
  for (const s of SHEETS) { const X = x - s.m[0], Z = z - s.m[1]; if (X * X + Z * Z > s.r * s.r || s.thin) continue; const o = by(s.p, x, z); if (o.t < s.t[0] - .5 || o.t > s.t[1] + .5 || o.q > 7 || -o.q > s.end[0] + 4 || -o.q < s.P[0][0] - 7) continue; if (s.n === 'hanover, north steps' && -o.q < s.P[0][0]) continue; return drop(s.P, -o.q); }
}
/* what the current does to whatever floats or wades: its way and its speed (m/s). It draws gently above the crest and pulls hard on the slope, so nobody climbs a dam in a boat; below, it carries one clear of the foot */
const FLOW = { x: 0, z: 0, s: 0 };
export function current(x, z) {
  for (const s of SHEETS) { const X = x - s.m[0], Z = z - s.m[1]; if (X * X + Z * Z > s.r * s.r || s.thin) continue; const o = by(s.p, x, z), d = -o.q, e = s.end[0]; if (o.t < s.t[0] - 1 || o.t > s.t[1] + 1 || d < -9 || d > e + 12) continue; FLOW.x = o.nx; FLOW.z = o.nz; FLOW.s = d < 0 ? 1.5 * (1 + d / 9) : d < 1 ? 1.5 + 3.3 * d : d < e ? 4.8 : 4.8 * (1 - (d - e) / 12); return FLOW; }
  return null;
}
/* the current as the surface shows it, f: [x, z, how rough] in the grid's own units: still above the dams, white below them */
export function flowAt(x, z, f) {
  for (const d of FAR) { const X = x - d.m[0], Z = z - d.m[1], R = d.r + Math.max(d.calm, d.white * 3); if (X * X + Z * Z > R * R) continue; const o = by(d.line, x, z), q = o.q, side = Math.max(0, d.span[0] - o.t, o.t - d.span[1]);
    if (q > 0 && q < d.calm) { const k = .12 + .88 * Math.max(0, q / d.calm * 1.6 - .6); f[0] *= k; f[1] *= k; f[2] *= k; } else if (q <= 0 && -q < d.white && side < 4 - q * .25) { const u = -q / d.white, k = Math.min(1, (1 - u) * 1.7) * Math.max(0, 1 - side / (4 - q * .25)); f[0] += (o.nx * .95 - f[0]) * k; f[1] += (o.nz * .95 - f[1]) * k; f[2] = Math.max(f[2] * (1 - k * .5), Math.max(0, 1 - side / (3 - q * .12)) * (u < .40 ? 1 : u < .76 ? 1 - (u - .40) / .36 * .12 : .88 - (u - .76) / .24 * .43)); }
    if (q < 0 && -q > d.white * .76 && -q < d.white * 3) f[2] = Math.min(f[2], .45 + .43 * Math.max(0, 1 - (-q / d.white - .76) / .24, -q / d.white - 2)); return; }
}
/* levels, and the ground under and beside each dam, before anything is laid out on it. cell by cell: x, z, the height there now -> the new one */
function setFar(w, n, H, K) {
  for (const d of FAR) { const R = d.r + d.reach, i0 = (d.m[0] - R + WEST) / CELL | 0, i1 = (d.m[0] + R + WEST) / CELL | 0, j0 = Math.max(0, (d.m[1] - R + HALF) / CELL | 0), j1 = (d.m[1] + R + HALF) / CELL | 0;
    for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) { const k = j * HN + i, v = w[k] | w[k + n] << 8; if (!v) continue; const x = (i + .5) * CELL - WEST, z = (j + .5) * CELL - HALF, o = by(d.line, x, z), y = 200 + v * .01, up = o.q > 0; if (Math.hypot(x - d.m[0], z - d.m[1]) > R || up && y > d.up + .2 || !up && y < d.dn) continue; if (Math.abs(o.q) > d.reach * .8 && Math.abs(y - (up ? d.up : d.dn)) > .3) continue;
      const r = Math.round(((up ? d.up : d.dn) - 200) * 100); w[k] = r & 255; w[k + n] = r >> 8; if (o.t > d.span[0] && o.t < d.span[1] && o.q < 9 && o.q > -26) { const a = Math.round(((up ? d.up - 1.1 : d.dn - d.bed * Math.min(1, (26 + o.q) / 8)) - 200) * 100); H[k] = Math.min(H[k], a); } } }
  for (const s of SHEETS) { if (s.thin) continue; const R = s.r, i0 = (s.m[0] - R + WEST) / CELL | 0, i1 = (s.m[0] + R + WEST) / CELL | 0, j0 = (s.m[1] - R + HALF) / CELL | 0, j1 = (s.m[1] + R + HALF) / CELL | 0;
    for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) { const x = (i + .5) * CELL - WEST, z = (j + .5) * CELL - HALF, o = by(s.p, x, z); if (o.t < s.t[0] - 1 || o.t > s.t[1] + .5 || -o.q < Math.max(s.P[0][0], -2) || -o.q > s.end[0]) continue; const k = j * HN + i; H[k] = Math.min(H[k], Math.round((drop(s.P, -o.q) - (s.deep || .85) - 200) * 100)); } }
  for (const f of LANDS) f((x0, z0, x1, z1, g) => { for (let j = (z0 + HALF) / CELL | 0; j <= (z1 + HALF) / CELL; j++) for (let i = (x0 + WEST) / CELL | 0; i <= (x1 + WEST) / CELL; i++) { const k = j * HN + i, y = g((i + .5) * CELL - WEST, (j + .5) * CELL - HALF, 200 + H[k] * .01, v => { const r = v ? Math.round((v - 200) * 100) : 0; w[k] = r & 255; w[k + n] = r >> 8; if (r) K[k] = K[k] & 240 | 2; }); if (y != null) H[k] = Math.round((y - 200) * 100); } });
}
export const LANDS = [];      /* more shaping of the ground, from the files that build the concrete */
for (const d of DAMS) { const x = d.b[0] - d.a[0], z = d.b[1] - d.a[1]; d.L = Math.hypot(x, z); d.u = [x / d.L, z / d.L]; d.v = [d.u[1], -d.u[0]]; }
const loc = (d, x, z) => [(x - d.a[0]) * d.u[0] + (z - d.a[1]) * d.u[1], (x - d.a[0]) * d.v[0] + (z - d.a[1]) * d.v[1]];
const lev = (d, q, up) => up ? d.up : d.dn + d.fall * Math.max(0, Math.min(1, (q + 16) / 12));
export function setDams(w, n, H, K) {
  setFar(w, n, H, K);
  const box = (x0, z0, x1, z1, f) => { for (let j = (z0 + HALF) / CELL | 0; j <= (z1 + HALF) / CELL; j++) for (let i = (x0 + WEST) / CELL | 0; i <= (x1 + WEST) / CELL; i++) { const k = j * HN + i, v = w[k] | w[k + n] << 8; if (v) { const r = Math.round((f(200 + v * .01, (i + .5) * CELL - WEST, (j + .5) * CELL - HALF, k) - 200) * 100); w[k] = r & 255; w[k + n] = r >> 8; } } };
  // the mill pond lies level from the middle dam to the foot of the rapids; near its shores the data had it climb the banks by a metre
  box(16840, -3260, 17500, -2940, (y, x, z) => loc(DAMS[1], x, z)[1] > 0 ? Math.min(y, 341.5 + Math.max(0, x - 17240) * .0098) : y);
  for (const d of DAMS) { const [x, z] = [(d.a[0] + d.b[0]) / 2, (d.a[1] + d.b[1]) / 2], r = d.reach; box(x - r, z - r, x + r, z + r, (y, px, pz, k) => { const [t, q] = loc(d, px, pz), o = Math.max(0, Math.abs(t - d.L / 2) - d.L / 2 - (q > 0 ? 40 : 12), Math.abs(q) - r + 20); if (o > 0) return y; const s = lev(d, q, q > 0), g = q > 0 ? Math.max(y, s) : Math.min(y, s); if (q > 0 && y > s + .15) return y; if (q > -4 && q < 4 && t > 0 && t < d.L) H[k] = Math.min(H[k], Math.round((g - 200.5) * 100)); return g; }); }
}
// a square of the surface that a dam crosses: its two parts, each at its own level. put(corners [x, y, z], up)
export function cutDams(x, z, put) {
  for (const d of FAR) { const X = x - d.m[0], Z = z - d.m[1]; if (X * X + Z * Z > (d.r + 8) ** 2) continue; const C = [[x, z], [x, z + CELL], [x + CELL, z + CELL], [x + CELL, z]], S = C.map(c => by(d.line, ...c).q); if (S.every(q => q > 0) || S.every(q => q <= 0)) return false;
    for (const up of [1, 0]) { const o = [], y = up ? d.up : d.dn; for (let i = 0; i < 4; i++) { const p = C[i], c = C[(i + 1) % 4], a = S[i], b = S[(i + 1) % 4]; if (up ? a > 0 : a <= 0) o.push([p[0], y, p[1]]); if (a > 0 !== b > 0) { const m = a / (a - b); o.push([p[0] + (c[0] - p[0]) * m, y, p[1] + (c[1] - p[1]) * m]); } } if (o.length > 2) put(o, up); } return true; }
  for (const d of DAMS) { if (Math.abs(x - (d.a[0] + d.b[0]) / 2) > 40 || Math.abs(z - (d.a[1] + d.b[1]) / 2) > 40) continue; const C = [[x, z], [x, z + CELL], [x + CELL, z + CELL], [x + CELL, z]], S = C.map(c => loc(d, ...c)); if (S.every(s => s[1] > 0) || S.every(s => s[1] <= 0) || S.every(s => s[0] < -5) || S.every(s => s[0] > d.L + 5)) continue;
    for (const up of [1, 0]) { const o = []; for (let i = 0; i < 4; i++) { const p = C[i], c = C[(i + 1) % 4], a = S[i][1], b = S[(i + 1) % 4][1], on = up ? a > 0 : a <= 0; if (on) o.push([p[0], lev(d, a, up), p[1]]); if (a > 0 !== b > 0) { const m = a / (a - b); o.push([p[0] + (c[0] - p[0]) * m, lev(d, 0, up), p[1] + (c[1] - p[1]) * m]); } } if (o.length > 2) put(o, up); } return true; }
  return false;
}
