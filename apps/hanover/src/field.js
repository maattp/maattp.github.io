// The metre-scale ground along roads: kerbs, boulevards, shoulders, ditches, driveway mouths and the edges of paved lots.
// The 4 m heightfield cannot hold these, so they are worked out from the pavement outlines (data/surf.bin): exactly for any point on the CPU,
// and as 1 m tiles around the camera, which the terrain shader and the physics both read, so what is drawn is what is driven.
import { THREE, gz, HALF, WEST, SIZE, SIZEZ, clamp, free } from './core.js';
import { coarse, setFine, COVER, pavedAt } from './ground.js';
import { hasLane, laneIn, laneCut, lift, Z, addYard, OFF } from './farmlanes.js';
import { Fn, vec2, vec4, ivec2, dot, ivec4, float, int, textureLoad, floor, select, If, mix, max, min } from 'three/tsl';
export const SF = {};                      // decoded surf.bin arrays
export const TS = 32, NT = SIZE / 32, NR = SIZEZ / 32, SL = 32, W1 = TS + 1, REACH = 12, LREACH = 4;
const pip = (P, x, z) => { let c = false; for (let i = 0, j = P.length - 1; i < P.length; j = i++) if (P[i][1] > z !== P[j][1] > z && x < (P[j][0] - P[i][0]) * (z - P[i][1]) / (P[j][1] - P[i][1]) + P[i][0]) c = !c; return c; };
export async function loadSurf() {
  const b = await gz('data/surf.bin'), n = new Uint32Array(b, 0, 1)[0], h = JSON.parse(new TextDecoder().decode(new Uint8Array(b, 4, n))), T = { u8: Uint8Array, u16: Uint16Array, u32: Uint32Array, i16: Int16Array, i32: Int32Array };
  for (const k in h) { const [t, o, c] = h[k]; SF[k] = new T[t](b, 4 + n + o, c); }
  for (const k of ['padX', 'ringX', 'walkX', 'lotX']) { const a = SF[k], m = a.length / 2, o = new Float32Array(m * 2); let x = 0, z = 0; for (let i = 0; i < m; i++) { x += a[i]; z += a[i + m]; o[i * 2] = x / 100; o[i * 2 + 1] = z / 100; } SF[k] = o; }
  // the survey wrote every outline of a lot clockwise, but only a hole in a lot may run that way: put the outer ones right, and note which ring belongs to which lot. Beyond Hanover there is no map of the paving, so whole lots go to countryLots()
  { const X = [], N = [], G = [], K = [], T = []; let q = 0, o = null, g = -1; SF.country = []; SF.lotN.forEach((n, k) => { const p = []; for (let i = 0; i < n; i++, q++) p.push([SF.lotX[q * 2], SF.lotX[q * 2 + 1]]); const hole = o && o.k === SF.lotK[k] && pip(o.p, ...p[0]); if (!hole) { p.reverse(); g++; o = { k: SF.lotK[k], p }; if (o.k < 2 && (Math.abs(p[0][0]) > 2570 || Math.abs(p[0][1]) > 2570)) { SF.country.push(o); o.out = 1; } } if (o.out) return; for (const v of p) X.push(...v); N.push(n); G.push(g); K.push(SF.lotK[k]); T.push(!hole); }); SF.lotX = Float32Array.from(X); SF.lotN = N; SF.lotG = G; SF.lotK = K; SF.lotT = T; }
  const f = SF.padF, g = new Uint32Array(f.length); let q = 0; for (let i = 0; i < f.length; i++) g[i] = q += f[i]; SF.padF = g;
}
// ---- outlines: x, z, y, flags, drop (1 = kerb lowered), next point. Flags: 1 kerbed, 2 bridge, 4 gravel road, 8 lane mouth, 16 minor road
export const RG = { n: 0 }; let start, list, lstart, llist, LX, LN, LR, lots = [];
const grow = (o, k, T, n) => { const a = o[k]; if (a.length > n) return; const b = new T(Math.max(1024, n * 1.6 | 0)); b.set(a); o[k] = b; };
export function setRings(paveY, dropAt) {
  const X = SF.ringX, N = SF.ringN, F = SF.ringF, o = { x: [], z: [], y: [], f: [], k: [], nx: [], start: [] }; let q = 0;
  for (let r = 0; r < N.length; r++) { const n = N[r], s0 = o.x.length; o.start.push(s0); let area = 0;
    for (let i = 0; i < n; i++) { const a = q + i, b = q + (i + 1) % n, ax = X[a * 2], az = X[a * 2 + 1], bx = X[b * 2], bz = X[b * 2 + 1], L = Math.hypot(bx - ax, bz - az), f = F[a]; area += ax * bz - bx * az;
      const put = (x, z, k) => { o.x.push(x); o.z.push(z); o.y.push(paveY(x, z)); o.f.push(f); o.k.push(k); };
      if (!dropAt || !(f & 1) || f & 2 || L < .01) { put(ax, az, 0); continue; }
      const nx = (bz - az) / L, nz = -(bx - ax) / L, m = Math.max(1, Math.ceil(L / .8)); let last = null; const S = []; for (let k = 0; k <= m; k++) { const x = ax + (bx - ax) * k / m, z = az + (bz - az) * k / m; S.push([x, z, dropAt(x, z, nx, nz, f)]); }
      for (let k = 0; k < m; k++) if (!k || Math.abs(S[k][2] - S[k - 1][2]) > .02 || Math.abs(S[k][2] - S[k + 1][2]) > .02) put(...S[k]); }
    for (let i = s0; i < o.x.length; i++) o.nx.push(i + 1 < o.x.length ? i + 1 : s0); q += n; }
  RG.n = o.x.length; RG.x = Float32Array.from(o.x); RG.z = Float32Array.from(o.z); RG.y = Float32Array.from(o.y); RG.f = Uint8Array.from(o.f); RG.k = Float32Array.from(o.k); RG.next = Int32Array.from(o.nx); RG.start = o.start; RG.end = new Uint8Array(RG.n); for (let i = 0; i < RG.n; i++) { const j = RG.next[i]; if ((RG.f[i] ^ RG.f[j]) & 2) RG.end[RG.f[i] & 2 ? j : i] = 1; }
  [start, list] = bin(RG.n, i => { const j = RG.next[i]; return RG.f[i] & 2 || RG.f[j] & 2 ? null : [RG.x[i], RG.z[i], RG.x[j], RG.z[j]]; }, REACH); ids.fill(-1); RAW = true;
}
// lawns and planted islands inside a parking lot: [x, z, ux, uz, s0, s1, v0, v1], s along (ux, uz). They cut holes in the lots.
export const GREEN = []; let gbin = new Map();
const greens = () => { gbin = new Map(); for (const g of GREEN) { const [ox, oz, ux, uz, a, b, c, d] = g, X = [], Z = []; for (const s of [a - 1, b + 1]) for (const v of [c - 1, d + 1]) { X.push(ox + ux * s - uz * v); Z.push(oz + uz * s + ux * v); } const t = (v, n = NT) => clamp((v + (n === NT ? WEST : HALF)) / TS | 0, 0, n - 1); for (let z = t(Math.min(...Z), NR); z <= t(Math.max(...Z), NR); z++) for (let x = t(Math.min(...X)); x <= t(Math.max(...X)); x++) { const k = z * NT + x; if (!gbin.has(k)) gbin.set(k, []); gbin.get(k).push(g); } } };
export function setLots(extra = []) { greens();      // extra: rectangles [[x, z] x 4], wound like the lots
  const P = [], N = [], R = []; let q = 0, r = 0; const ring = (p, g) => { const s = P.length / 2, n = p.length; for (let i = 0; i < n; i++) { P.push(p[i][0], p[i][1]); N.push(s + (i + 1) % n); R.push(g); } r = g + 1; };
  SF.lotN.forEach((n, k) => { const p = []; for (let i = 0; i < n; i++, q++) p.push([SF.lotX[q * 2], SF.lotX[q * 2 + 1]]); ring(p, SF.lotG[k]); }); for (const p of extra) { let A = 0; p.forEach((a, i) => { const b = p[(i + 1) % p.length]; A += a[0] * b[1] - b[0] * a[1]; }); ring(A < 0 ? p.slice().reverse() : p, r); }
  LX = Float32Array.from(P); LN = Int32Array.from(N); LR = Int32Array.from(R); [lstart, llist] = bin(LN.length, i => { const j = LN[i]; return [LX[i * 2], LX[i * 2 + 1], LX[j * 2], LX[j * 2 + 1]]; }, LREACH); ids.fill(-1); RAW = true;
}
function bin(n, seg, reach) {               // which outline pieces matter to each 32 m tile
  const c = new Uint32Array(NT * NR + 1), each = fn => { for (let i = 0; i < n; i++) { const s = seg(i); if (!s) continue; const g = (v, n = NT) => clamp((v + (n === NT ? WEST : HALF)) / TS | 0, 0, n - 1), x0 = g(Math.min(s[0], s[2]) - reach), x1 = g(Math.max(s[0], s[2]) + reach), z0 = g(Math.min(s[1], s[3]) - reach, NR), z1 = g(Math.max(s[1], s[3]) + reach, NR); for (let z = z0; z <= z1; z++) for (let x = x0; x <= x1; x++) fn(z * NT + x, i); } };
  each(t => c[t + 1]++); for (let i = 0; i < NT * NR; i++) c[i + 1] += c[i]; const l = new Uint32Array(c[NT * NR]), w = c.slice(); each((t, i) => { l[w[t]++] = i; }); return [c, l];
}
// lots of the other towns and of country stores: laid like farmyards, where nobody made the ground by hand
export const countryLots = () => { for (const { p, k } of SF.country) { let X = 0, Z = 0; for (const [x, z] of p) { X += x / p.length; Z += z / p.length; } if (OFF.some(f => f(X, Z))) continue; addYard(p, k ? 0 : 1).lot = 1; } };
const ss = (a, b, v) => { let t = (v - a) / (b - a); t = t < 0 ? 0 : t > 1 ? 1 : t; return t * t * (3 - 2 * t); };
const Q = { h: 0, d: 0, ld: 0, k: 0, drop: 0, ye: 0 }, best = new Float32Array(4096), sgn = new Float32Array(4096);
// fill() asks for a whole tile: for each 8 x 8 m of it only the segments that can be the nearest to some point there. Same answers, a fraction of the work, which counts where Chrome has no JavaScript compiler
const CUT = { a: new Int32Array(4096), n: 0, b: new Int32Array(4096), m: 0, la: new Int32Array(4096), ya: new Int32Array(4096), ln: [0, 0] }, D2 = new Float64Array(4096);
const toSeg = (x, z, ax, az, bx, bz) => { const dx = bx - ax, dz = bz - az, px = x - ax, pz = z - az; let u = (px * dx + pz * dz) / (dx * dx + dz * dz || 1e-9); u = u < 0 ? 0 : u > 1 ? 1 : u; return Math.sqrt((px - dx * u) ** 2 + (pz - dz * u) ** 2); };
function cut(t, cx, cz, r) {
  let lo = 1e9; const E = start[t + 1], s = start[t]; if (E - s > 4096 || lstart && lstart[t + 1] - lstart[t] > 4096) return false; CUT.n = CUT.m = 0;
  for (let e = s; e < E; e++) { const i = list[e], j = RG.next[i], d = D2[e - s] = toSeg(cx, cz, RG.x[i], RG.z[i], RG.x[j], RG.z[j]); if (d < lo) lo = d; } lo += 2 * r + .01; for (let e = s; e < E; e++) if (D2[e - s] <= lo) CUT.a[CUT.n++] = list[e];
  if (lstart) for (let e = lstart[t], L = lstart[t + 1]; e < L;) { const q = LR[llist[e]], e0 = e; let l = 1e9; for (; e < L && LR[llist[e]] === q; e++) { const i = llist[e], j = LN[i], d = D2[e - e0] = toSeg(cx, cz, LX[i * 2], LX[i * 2 + 1], LX[j * 2], LX[j * 2 + 1]); if (d < l) l = d; } l += 2 * r + .01; for (let k = e0; k < e; k++) if (D2[k - e0] <= l) CUT.b[CUT.m++] = llist[k]; }
  return !hasLane(t) || laneCut(t, cx, cz, r, CUT.la, CUT.ya, CUT.ln);
}
function near(t, x, z, C = null) {          // signed distance to the pavement and to the lots; false when neither is near
  let bd = 1e9, bi = -1, bt = 0, bs = 1, bq = 0; const li = C ? C.a : list, ll = C ? C.b : llist; for (let e = C ? 0 : start[t], E = C ? C.n : start[t + 1]; e < E; e++) { const i = li[e], j = RG.next[i], ax = RG.x[i], az = RG.z[i], dx = RG.x[j] - ax, dz = RG.z[j] - az, px = x - ax, pz = z - az, L = dx * dx + dz * dz || 1e-9; let u = (px * dx + pz * dz) / L; u = u < 0 ? 0 : u > 1 ? 1 : u; const ox = px - dx * u, oz = pz - dz * u, d = ox * ox + oz * oz; if (d < bd + 1e-7) { const c = dx * pz - dz * px, q = c * c / L; if (d < bd - 1e-7) { bd = d; bi = i; bt = u; bs = c; bq = q; } else if (q > bq) { bs = c; bq = q; } } }      // at a corner both sides are equally near: the one seen more squarely tells inside from outside
  if (bi >= 0) { const d = Math.sqrt(bd), j = RG.next[bi]; Q.d = bs > 0 ? -d : d; Q.ye = RG.y[bi] + (RG.y[j] - RG.y[bi]) * bt; Q.k = RG.f[bi]; Q.drop = RG.k[bi] + (RG.k[j] - RG.k[bi]) * bt; } else Q.d = 1e3;
  Q.ld = 99; if (lstart) { const e0 = C ? 0 : lstart[t], E = C ? C.m : lstart[t + 1]; if (E > e0) { let r = -1, d0 = 1e9, s0 = 0, q0 = 0; for (let e = e0; e <= E; e++) { const i = e < E ? ll[e] : -1, rr = i < 0 ? -2 : LR[i]; if (rr !== r) { if (r >= 0) { const d = s0 > 0 ? -Math.sqrt(d0) : Math.sqrt(d0); if (d < Q.ld) Q.ld = d; } r = rr; d0 = 1e9; if (i < 0) break; }
      const j = LN[i], ax = LX[i * 2], az = LX[i * 2 + 1], dx = LX[j * 2] - ax, dz = LX[j * 2 + 1] - az, px = x - ax, pz = z - az, L = dx * dx + dz * dz || 1e-9; let u = (px * dx + pz * dz) / L; u = u < 0 ? 0 : u > 1 ? 1 : u; const ox = px - dx * u, oz = pz - dz * u, d = ox * ox + oz * oz; if (d < d0 + 1e-7) { const c = dx * pz - dz * px, k = c * c / L; if (d < d0 - 1e-7) { d0 = d; s0 = c; q0 = k; } else if (k > q0) { s0 = c; q0 = k; } } } } }
  if (Q.ld < 1 && gbin.size) { const G = gbin.get(t); if (G) for (const [ox, oz, ux, uz, a, b, c, e] of G) { const p = x - ox, q = z - oz, s = p * ux + q * uz, v = q * ux - p * uz, i = Math.min(s - a, b - s, v - c, e - v); if (i > -.5 && i > Q.ld) Q.ld = i; } }
  // away from Hanover the cover map ends and a lot is only gravel by the road, so a paved yard laid over one is what counts there, with the islands cut out of it
  Z.e = 99; Z.l = null; if (hasLane(t)) { laneIn(t, x, z, C); const far = Z.y && Z.e < 0 && (Math.abs(x) > 2560 || Math.abs(z) > 2560), G = far && gbin.get(t); if (G) for (const [ox, oz, ux, uz, a, b, c, e] of G) { const p = x - ox, q = z - oz, s = p * ux + q * uz, v = q * ux - p * uz; Z.e = Math.max(Z.e, Math.min(s - a, b - s, v - c, e - v)); } if (far || Z.e < Q.ld) Q.ld = Z.e; else Z.e = 99; }
  // the outline is cut where a bridge begins. Past the cut there is no pavement on the ground: the land falls away under the deck as it does past any other edge
  if (bi >= 0 && Q.d < 0 && (bt === 0 || bt === 1) && RG.end[bt ? RG.next[bi] : bi]) { Q.d = 1.5 - Q.d; Q.ye -= .3; Q.k = 4; Q.drop = 0; }
  return bi >= 0;
}
const shape = (on, x, z) => { const b = coarse(x, z), h = on ? profile(x, z, b) : b; return Z.e < 0 && !(on && Q.d < 0) ? h + lift(Z) * (on ? ss(0, 1.6, Q.d) : 1) : h; };
// cross-section of the land beside the pavement. d metres out from its edge, ye the edge height, b the natural ground. No ditch across a lot, a driveway, or paving that only the aerial photo shows
function profile(x, z, b) {
  const { d, ye, k, ld, drop } = Q; if (d > REACH) return b; const kerb = k & 1, top = ye + (kerb ? .118 - .098 * drop * ss(1.9, .1, d) : -.015);
  if (d < 0) { const g = top - (kerb ? .5 : .35) * ss(-.7, -1.5, d); return d > -4 ? g : g + Math.min(0, b - .25 - g) * ss(-4, -5.2, d); }      // the middle of a wide junction on a slope: the nearest kerb may lie higher than the road there
  if (kerb) { const y = top + Math.min(d, 3.4) * .02; return y + (b - y) * ss(3.6, REACH - .5, d); }
  const sw = k & 4 ? .7 : k & 16 ? 1.3 : 1.9, v = .5 + .5 * Math.sin(x * .023 + 1.7 * Math.sin(z * .017)), D = (k & 4 ? .42 : .6) * (.65 + .5 * v), y = top - (k & 4 ? .05 : .045) * Math.min(d, sw); if (d <= sw) return y;
  const fore = y - (d - sw) * .34, w = D / .34, back = y - D + Math.max(0, d - sw - w - .7) * .34; let g = Math.max(fore, Math.min(b, Math.max(y - D, back))); g += (b - g) * ss(REACH - 3.5, REACH - .5, d);
  const fill = y + (b - y) * ss(sw, REACH - 2, d), c = Math.max(ss(3.2, .4, ld), ss(-.1, .9, pavedAt(x, z))); return g + (fill - g) * c;
}
const tileOf = (x, z) => { const i = (x + WEST) / TS | 0, j = (z + HALF) / TS | 0; return i < 0 || j < 0 || i >= NT || j >= NR ? -1 : j * NT + i; };
const some = t => t >= 0 && start && (start[t + 1] > start[t] || lstart && lstart[t + 1] > lstart[t] || hasLane(t));
// ---- tiles near the camera. A tile is looked up in a page of 32 x 32 entries by the low five bits of its column and row; the tiles themselves lie in SA x SA places, a few more than are ever wanted at once (553).
// ids: the tile an entry stands for, spot: its place (-1 none), held: the tile that lies there, which may be out of date (ids -1)
// a page entry, four bytes: high bits of the column (6) and the row (5), in use (1), place (12, the low eight in the third byte), which eighths have a lane
const SA = 24, ids = new Int32Array(SL * SL).fill(-1), spot = new Int32Array(SL * SL).fill(-1), held = new Int32Array(SL * SL).fill(-1), spare = Array.from({ length: SA * SA }, (_, i) => SA * SA - 1 - i), data = new Uint8Array(SA * SA * W1 * W1 * 4), AT = SA * W1, lane = new Uint8Array(W1 * W1 * 4); let RAW = false;
const pageD = new Uint8Array(SL * SL * 4), mk = (d, n) => { const t = new THREE.DataTexture(d, n, n, THREE.RGBAFormat, THREE.UnsignedByteType); t.needsUpdate = true; return t; };
export const pageT = mk(pageD, SL), tileT = free(mk(new Uint8Array(AT * AT * 4), AT), true), laneT = free(mk(new Uint8Array(AT * AT * 4), AT), true);
export const fresh = () => { ids.fill(-1); RAW = true; };
let hand = 0;
// a place for tile t, whose entry is s: its own, a free one, or that of a tile too far from (cx, cz) to be wanted
function claim(t, s, cx, cz) {
  if (spot[s] < 0) { if (spare.length) spot[s] = spare.pop(); else for (; ; hand = (hand + 1) % (SL * SL)) { const h = held[hand]; if (spot[hand] < 0 || Math.hypot(h % NT - cx, (h / NT | 0) - cz) <= RAD + .3) continue; spot[s] = spot[hand]; spot[hand] = ids[hand] = held[hand] = -1; pageD.fill(0, hand * 4, hand * 4 + 4); break; } } held[s] = t; return spot[s];
}
// a tile is worked out block by block, and may be left half done for the next picture (JOB); true when it is finished. Its page entry belongs to nobody meanwhile
const JOB = { t: -1, b: 0, here: 0 };
function fill(t, e, s, until) {
  if (JOB.t !== t) { JOB.t = t; JOB.b = JOB.here = 0; ids[e] = -1; }
  const tx = t % NT, tz = t / NT | 0, x0 = tx * TS - WEST, z0 = tz * TS - HALF; let o = 0, here = JOB.here;
  for (; JOB.b < 25; JOB.b++) { if (JOB.b && performance.now() > until) { JOB.here = here; return false; } const bj = (JOB.b / 5 | 0) * 8, bi = JOB.b % 5 * 8, ei = Math.min(bi + 8, W1), ej = Math.min(bj + 8, W1), C = cut(t, x0 + (bi + ei - 1) / 2, z0 + (bj + ej - 1) / 2, Math.hypot(ei - 1 - bi, ej - 1 - bj) / 2) ? CUT : null;
  for (let j = bj; j < ej; j++) for (let i = bi; i < ei; i++) { o = (s * W1 * W1 + j * W1 + i) * 4; const x = x0 + i, z = z0 + j, on = near(t, x, z, C), h = clamp(Math.round((shape(on, x, z) - 200) * 200), 0, 65535);
    data[o] = h & 255; data[o + 1] = h >> 8; data[o + 2] = on ? clamp(Math.round((Q.d + 4) * 16), 0, 255) : 255; data[o + 3] = clamp(Math.round(Q.ld * 8 + 32), 0, 63) | (on ? Q.k & 1 ? 0 : Q.k & 4 ? 2 : Q.k & 16 ? 3 : 1 : 0) << 6;
    const q = o - s * W1 * W1 * 4, m = Z.e < REACH; lane[q] = m ? clamp(Math.round(Z.a * 16 + 128), 0, 255) : 255; lane[q + 1] = m ? clamp(Math.round((Z.e + 4) * 28), 0, 255) : 255; lane[q + 2] = m ? Z.m + 1 | (Z.y || Z.l?.t !== 1 ? 0 : 8) : 0; lane[q + 3] = m && Z.l ? (Z.l.i * 37 & 248) | (Z.y ? 0 : Math.round(7 * clamp(Math.min(Z.n / 4, on ? (Q.d - 1.5) / 7 : 1), 0, 1))) : 128; if (m) for (let c = 0; c < 8; c++) if (i >= (c & 3) * 8 && i <= (c & 3) * 8 + 8 && j >= (c >> 2) * 16 && j <= (c >> 2) * 16 + 16) here |= 1 << c; } }
  ids[e] = t; const p = e * 4, k = tx >> 5 | tz >> 5 << 6; pageD[p] = k & 255; pageD[p + 1] = k >> 8 | 8 | s >> 8 << 4; pageD[p + 2] = s & 255; pageD[p + 3] = here;      // which eighths of the tile (8 x 16 m) have a lane or yard near
  JOB.t = -1; return true;
}
const slot = t => ((t / NT | 0) % SL) * SL + t % NT % SL;
const P = { h: 0, d: 0, ld: 0, k: 0 };
// everything about a point: h ground, d metres outside the pavement (negative inside), ld metres outside a lot or driveway, k verge kind
export function field(x, z) {
  const t = tileOf(x, z); if (!some(t)) return null; const e = slot(t), s = spot[e];
  if (ids[e] !== t) { const on = near(t, x, z); P.h = shape(on, x, z); P.d = Q.d; P.ld = Q.ld; P.k = Q.k; return P; }
  const u = x + WEST - (t % NT) * TS, v = z + HALF - (t / NT | 0) * TS, i = Math.min(u | 0, TS - 1), j = Math.min(v | 0, TS - 1), a = u - i, b = v - j, o = (s * W1 * W1 + j * W1 + i) * 4, o2 = o + W1 * 4, w0 = (1 - a) * (1 - b), w1 = a * (1 - b), w2 = (1 - a) * b, w3 = a * b;      /* written out: small functions in here were made anew for every call, thousands a picture */
  P.h = 200 + .005 * (data[o] * w0 + data[o + 4] * w1 + data[o2] * w2 + data[o2 + 4] * w3 + 256 * (data[o + 1] * w0 + data[o + 5] * w1 + data[o2 + 1] * w2 + data[o2 + 5] * w3)); P.d = (data[o + 2] * w0 + data[o + 6] * w1 + data[o2 + 2] * w2 + data[o2 + 6] * w3) / 16 - 4; if (P.d > 11.8) P.d = 1e3; P.ld = ((data[o + 3] & 63) * w0 + (data[o + 7] & 63) * w1 + (data[o2 + 3] & 63) * w2 + (data[o2 + 7] & 63) * w3 - 32) / 8; P.k = data[o + 3] >> 6; return P;
}
setFine((x, z) => { const t = tileOf(x, z); return some(t) ? field(x, z).h : null; });
const RAD = 13, ring = []; for (let z = -RAD; z <= RAD; z++) for (let x = -RAD; x <= RAD; x++) { const d = Math.hypot(x, z); if (d <= RAD + .3) ring.push([d, x, z]); } ring.sort((a, b) => a[0] - b[0]);
let up = null, lastT = -2, idle = false, was = 0;
// only the tile's own bytes are handed over: Safari copies all it is given to its graphics process, and the whole array for every tile was over a gigabyte in one go after a jump
export function updateField(renderer, cam) {
  if (!start) return; const t0 = performance.now(), gap = t0 - was; was = t0; const dv = renderer.backend.device; if (!up) { renderer.initTexture(pageT); renderer.initTexture(tileT); renderer.initTexture(laneT); up = [pageT, tileT, laneT].map(t => renderer.backend.get(t).texture); }
  const cx = clamp((cam.x + WEST) / TS | 0, 0, NT - 1), cz = clamp((cam.z + HALF) / TS | 0, 0, NR - 1), c = cz * NT + cx; if (c === lastT && idle && !RAW) return; const far = lastT < 0 || Math.hypot(cx - lastT % NT, cz - (lastT / NT | 0)) > 3 || RAW; lastT = c; if (RAW || far) JOB.t = -1; RAW = false;
  const cap = far ? 900 : Math.max(1.2, Math.min(60, gap) * .1); let done = 0; idle = true;      /* a tenth of a slow picture, or a slow computer would fall behind */
  if (JOB.t >= 0 && Math.hypot(JOB.t % NT - cx, (JOB.t / NT | 0) - cz) > RAD + .3) JOB.t = -1;
  for (const [d, x, z] of ring) { const i = cx + x, j = cz + z; if (i < 0 || j < 0 || i >= NT || j >= NR) continue; const t = j * NT + i; if (!some(t)) continue; const e = slot(t); if (ids[e] === t) continue; if (JOB.t >= 0 && JOB.t !== t && d >= 10) { idle = false; continue; } if (done && performance.now() - t0 > cap) { idle = false; break; } const s = claim(t, e, cx, cz); if (!fill(t, e, s, d < 10 || far ? 1e99 : t0 + cap)) { idle = false; break; } done++; dv.queue.writeTexture({ texture: up[1], origin: [(s % SA) * W1, (s / SA | 0) * W1] }, data.subarray(s * W1 * W1 * 4, (s + 1) * W1 * W1 * 4), { bytesPerRow: W1 * 4 }, [W1, W1]); dv.queue.writeTexture({ texture: up[2], origin: [(s % SA) * W1, (s / SA | 0) * W1] }, lane, { bytesPerRow: W1 * 4 }, [W1, W1]); }
  if (done) dv.queue.writeTexture({ texture: up[0] }, pageD, { bytesPerRow: SL * 4 }, [SL, SL]);
}
const ORG_T = ivec2(WEST / TS, HALF / TS);      // the north-west corner in tiles
// the page entry of a tile, whether it is that tile's, and the corner of a place in the big textures
const entry = t => ivec4(textureLoad(pageT, t.bitAnd(ivec2(SL - 1))).mul(255).add(.5)), mine = (g, t) => g.x.bitOr(g.y.bitAnd(int(15)).shiftLeft(int(8))).equal(t.x.shiftRight(int(5)).bitOr(t.y.shiftRight(int(5)).shiftLeft(int(6))).bitOr(int(2048))), placeOf = g => g.z.bitOr(g.y.shiftRight(int(4)).shiftLeft(int(8))), corner = k => ivec2(k.mod(int(SA)), k.div(int(SA))).mul(int(W1));
// tile (a variable) gets 0 where there is no tile, else 1.5 + which eighths of it have a lane near + 256 times its place
// shader side: (height, metres outside the pavement, metres outside a lot, verge kind). y >= 90 means no tile here
export const fineAt = Fn(([w, tile]) => {
  const c = floor(w.div(TS)).toVar(), t = ivec2(c).add(ORG_T).toVar(), g = entry(t).toVar(), r = vec4(0, 99, 4, 0).toVar();
  If(mine(g, t), () => {
    const k0 = placeOf(g).toVar(); if (tile) tile.assign(k0.mul(int(256)).add(g.w).toFloat().add(1.5)); const q = w.sub(c.mul(TS)), i = floor(q).toVar(), f = q.sub(i).toVar(), b = corner(k0).add(ivec2(i)).toVar(), rd = (x, y) => textureLoad(tileT, b.add(ivec2(x, y))).mul(255).add(.25), a00 = rd(0, 0).toVar(), a10 = rd(1, 0).toVar(), a01 = rd(0, 1).toVar(), a11 = rd(1, 1).toVar(), L = a => { const v = floor(a.w), k = floor(v.div(64)); return vec4(a.x.sub(.25).add(a.y.sub(.25).mul(256)), a.z.sub(.25), v.sub(k.mul(64)), k); };
    const m = mix(mix(L(a00), L(a10), f.x), mix(L(a01), L(a11), f.x), f.y).toVar(); r.assign(vec4(m.x.mul(.005).add(200), m.y.div(16).sub(4), m.z.sub(32).div(8), floor(a00.w.div(64)))); If(m.y.greaterThan(254.5), () => { r.y.assign(50); });
  }); return r;
});

// only the height, for normals and the shape of the mesh: -1 where there is no tile
export const fineH = Fn(([w]) => {
  const c = floor(w.div(TS)).toVar(), t = ivec2(c).add(ORG_T).toVar(), g = entry(t).toVar(), r = float(-1).toVar();
  If(mine(g, t), () => {
    const q = w.sub(c.mul(TS)), i = floor(q).toVar(), f = q.sub(i).toVar(), b = corner(placeOf(g)).add(ivec2(i)).toVar(), H = (x, y) => dot(textureLoad(tileT, b.add(ivec2(x, y))).xy, vec2(255, 65280)); r.assign(mix(mix(H(0, 0), H(1, 0), f.x), mix(H(0, 1), H(1, 1), f.x), f.y).mul(.005).add(200)); });
  return r;
});
// the farm lane at a point, for the ground shader and the plants: e metres outside its edge (5 = none), a metres right of its centre line (over 7.9 = a yard), k share of each material (gravel, asphalt, concrete, two-track), h a number for each lane (.5 near its ends), o 1 out on the lane and 0 near the road, a yard or another lane, on = there is a tile here
export function laneFine(w, tile = null) {      // tile: what fineAt found, for the ground shader, which asks at every pixel and wants k only as "a lane near" when it is over 2 m from one
  const c = floor(w.div(TS)).toVar(), t = ivec2(c).add(ORG_T).toVar(), s = int(0).toVar(), e = float(5).toVar(), a = float(7.95).toVar(), k = vec4(0).toVar(), h = float(.5).toVar(), on = float(0).toVar(), o = float(0).toVar(), q = w.sub(c.mul(TS)).toVar(), u8 = floor(q.div(vec2(8, 16))).toVar();
  const has = m => m.shiftRight(u8.x.add(u8.y.mul(4)).toInt()).bitAnd(int(1)).equal(int(1)), read = () => {
    const i = floor(q).toVar(), f = q.sub(i).toVar(), b = corner(s).add(ivec2(i)).toVar(), rd = (x, y) => textureLoad(laneT, b.add(ivec2(x, y))).mul(255).toVar(), c = [rd(0, 0), rd(1, 0), rd(0, 1), rd(1, 1)], g = f.oneMinus(), W = [g.x.mul(g.y), f.x.mul(g.y), g.x.mul(f.y), f.x.mul(f.y)].map(v => v.toVar()), sum = z => c.map((v, n) => z(v).mul(W[n])).reduce((u, v) => u.add(v));
    e.assign(sum(v => v.y).div(28).sub(4));
    const all = () => {
      const lo = c.map(v => v.x).reduce((u, v) => min(u, v)), hi = c.map(v => v.x).reduce((u, v) => max(u, v)); a.assign(sum(v => v.x).sub(128).div(16));
      If(hi.sub(lo).greaterThan(40), () => { const m = f.x.greaterThan(.5), n = f.y.greaterThan(.5); a.assign(select(n, select(m, c[3].x, c[2].x), select(m, c[1].x, c[0].x)).sub(128).div(16)); });       // two lanes meet here: take the nearest
      for (let n = 0; n < 4; n++) { const m = c[n].z.add(.5).toInt().bitAnd(int(7)).toVar(); k.addAssign(vec4(m.equal(int(1)), m.equal(int(2)), m.equal(int(3)), m.equal(int(4))).mul(W[n])); }
      const mk7 = v => { const u = v.w.add(.25); return u.sub(floor(u.div(8)).mul(8)).sub(.25).div(7); }; o.assign(sum(mk7)); h.assign(mix(.5, floor(c[0].w.add(.25).div(8)).div(31), o)); };
    if (tile) If(e.lessThan(2.01), all).Else(() => { k.x.assign(sum(v => min(v.z, 1))); }); else all(); };
  if (tile) If(tile.greaterThan(.5), () => { on.assign(1); const v = tile.sub(1).toInt().toVar(); s.assign(v.shiftRight(int(8))); If(has(v.bitAnd(int(255))), read); });
  else { const g = entry(t).toVar(); If(mine(g, t), () => { on.assign(1); s.assign(placeOf(g)); If(has(g.w), read); }); }
  return { e, a, k, h, on, o };
}
