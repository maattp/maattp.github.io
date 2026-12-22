// Road graph and everything built on it: pavement, junctions, kerbs, sidewalks, paint, ironwork, driveways and bridges.
// Pavement outlines come from data/surf.bin (tools/hanover/build_surfaces.py). pave(x, z) is the one height of the driven surface: meshes and physics both use it.
import { THREE, gz, HALF, rng, clamp, drop, resize } from './core.js';
import { height, pavedAt, coarse, klass } from './ground.js';
import { buildingsNear, inW } from './city.js';
import { waterY } from './water.js';
import { AIR, buildAirport } from './airport.js';
import { SF, RG, loadSurf, setRings, setLots, field } from './field.js';
import { chunked } from './chunks.js';
import { roadMaterial } from './roadmat.js';
import { loadGroundTex } from './gtex.js';
export const R = { nodes: [], edges: [], names: [] }; const CH = 704, NC = 32;
const ss = (a, b, v) => { const t = clamp((v - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
export async function loadRoads() {
  const [buf] = await Promise.all([gz('data/roads.json.gz'), loadSurf(), loadGroundTex()]), j = JSON.parse(new TextDecoder().decode(buf)); R.names = j.names;
  R.nodes = j.nodes.map((n, i) => ({ i, x: n[0] / 100, y: n[1] / 100, z: n[2] / 100, k: n[3], e: [], jt: SF.jt[i * 2] || SF.jt[i * 2 + 1] ? [SF.jt[i * 2] / 30000, SF.jt[i * 2 + 1] / 30000] : null }));
  R.edges = j.edges.map((e, i) => {
    const d = e[12], n = d.length / 3, P = new Float32Array(n * 3), S = new Float32Array(n); let a = 0, b = 0, c = 0;
    for (let k = 0; k < n; k++) { a += d[k * 3]; b += d[k * 3 + 1]; c += d[k * 3 + 2]; P[k * 3] = a / 100; P[k * 3 + 1] = b / 100; P[k * 3 + 2] = c / 100; if (k) S[k] = S[k - 1] + Math.hypot(P[k * 3] - P[k * 3 - 3], P[k * 3 + 2] - P[k * 3 - 1]); }
    const o = { i, a: e[0], b: e[1], c: e[2], name: e[3], w: SF.w[i] / 100, l: e[5], g: e[6], u: e[7], v: e[8], o: e[9], br: e[10], s: e[11], P, S, n, L: S[n - 1], pk: SF.pk[i] / 10, ja: SF.ja[i] / 100, jb: SF.jb[i] / 100, wa: SF.we[i * 2] / 100, wb: SF.we[i * 2 + 1] / 100 };
    const h = Math.abs(Math.sin((e[3] + 1) * 12.9898 + (e[3] ? 0 : i)) * 43758.5453) % 1; o.tone = SF.tone[i] ? clamp((SF.tone[i] - 92) / 84, 0, 1) : e[2] <= 1 ? .42 + h * .3 : .55 + h * .35;
    R.nodes[o.a].e.push(o); R.nodes[o.b].e.push(o); return o;
  });
  for (const e of R.edges) for (let k = 0; k < e.n - 1; k++) {      // segment hash, 32 m cells
    const x0 = e.P[k * 3], z0 = e.P[k * 3 + 2], x1 = e.P[k * 3 + 3], z1 = e.P[k * 3 + 5], r = e.w / 2 + 7;
    for (let gx = Math.floor((Math.min(x0, x1) - r) / 32); gx <= Math.floor((Math.max(x0, x1) + r) / 32); gx++) for (let gz2 = Math.floor((Math.min(z0, z1) - r) / 32); gz2 <= Math.floor((Math.max(z0, z1) + r) / 32); gz2++) { const q = gx * 4096 + gz2; let h = hash.get(q); if (!h) hash.set(q, h = []); h.push(e.i, k); }
  }
}
export const shapeGround = () => { setRings((x, z) => pave(x, z)?.y ?? height(x, z)); setLots(); };      // once roads and heights are both in
// lidar trees that would stand in the road or in the river
export function clearTrees(T) { let n = 0; for (let q = 0; q < T.CN * T.CN; q++) { const x0 = q % T.CN * 256 - HALF + .5, z0 = (q / T.CN | 0) * 256 - HALF + .5; for (let i = T.cells[q]; i < T.cells[q + 1]; i++) { const x = x0 + T.X[i], z = z0 + T.Z[i], w = waterY(x, z); if ((field(x, z)?.d ?? 9) < .45 || w > 0 && w - coarse(x, z) > .12) { T.H[i] = 0; T.R[i] = 0; n++; } } } return n; }
// straight frames along 10th Street downtown, the same as downtown.js: s metres along, v metres to the right
const fr2 = (x0, z0, x1, z1) => { const L = Math.hypot(x1 - x0, z1 - z0), ux = (x1 - x0) / L, uz = (z1 - z0) / L; return { x0, z0, ux, uz, at: (s, v) => [x0 + ux * s - uz * v, z0 + uz * s + ux * v] }; };
export const DT = { A: fr2(-150, 6, 300, -92.6), W: fr2(-330, 17.4, -190, 14.2) };
const hash = new Map();
// nearest road at a point: {e, k, t, d (signed offset), y, s}; pred filters edges
export function roadAt(x, z, pred, reach = 4) {
  const h = hash.get(Math.floor(x / 32) * 4096 + Math.floor(z / 32)); if (!h) return null; let bd = 1e9, be = null, bk = 0, bt = 0, bo = 0;
  for (let i = 0; i < h.length; i += 2) {
    const e = R.edges[h[i]], k = h[i + 1]; if (pred && !pred(e)) continue; const P = e.P, ax = P[k * 3], az = P[k * 3 + 2], dx = P[k * 3 + 3] - ax, dz = P[k * 3 + 5] - az, L = dx * dx + dz * dz || 1, t = clamp(((x - ax) * dx + (z - az) * dz) / L, 0, 1), ox = x - ax - dx * t, oz = z - az - dz * t, d = Math.hypot(ox, oz);
    if (d - e.w / 2 < reach && d - e.w / 2 < bd) { bd = d - e.w / 2; be = e; bk = k; bt = t; bo = d * Math.sign(dx * oz - dz * ox || 1); }
  }
  if (!be) return null; const P = be.P, k = bk, t = bt; return { e: be, k, t, d: bo, y: P[k * 3 + 1] + (P[k * 3 + 4] - P[k * 3 + 1]) * t, s: be.S[k] + (be.S[k + 1] - be.S[k]) * t };
}
// The driven surface: each road's profile plus its crown, blended across junctions by how close each road is. 2 cm above the graph at a lane's middle.
const crown = (e, d) => .02 + (e.g ? .032 : .02) * (e.w / 4 - Math.sqrt(d * d + .2)), PV = { y: 0, tone: 0, g: 0 };
export function pave(x, z, deck = false) {
  const h = hash.get(Math.floor(x / 32) * 4096 + Math.floor(z / 32)); if (!h) return null; let W = 0, Y = 0, T = 0, G = 0, nd = 1e9, ny = 0, ne = null;
  for (let i = 0; i < h.length;) { const e = R.edges[h[i]]; let bd = 1e9, by = 0; for (; i < h.length && h[i] === e.i; i += 2) { if (e.c > 3 || !e.br !== !deck) continue; const k = h[i + 1] * 3, P = e.P, ax = P[k], az = P[k + 2], dx = P[k + 3] - ax, dz = P[k + 5] - az, L = dx * dx + dz * dz || 1; let t = ((x - ax) * dx + (z - az) * dz) / L; t = t < 0 ? 0 : t > 1 ? 1 : t; const ox = x - ax - dx * t, oz = z - az - dz * t, d = ox * ox + oz * oz; if (d < bd) { bd = d; by = P[k + 1] + (P[k + 4] - P[k + 1]) * t; } }
    if (bd > 1e8) continue; const d = Math.sqrt(bd), y = by + crown(e, d), o = d - e.w / 2; if (o < nd) { nd = o; ny = y; ne = e; } if (o < 6) { const a = o > 0 ? 1 - o / 6 : 1, w = a * a; W += w; Y += w * y; T += w * e.tone; G += w * e.g; } }
  if (!ne) return null; if (W > 1e-4) { PV.y = Y / W; PV.tone = T / W; PV.g = G / W; } else { PV.y = ny; PV.tone = ne.tone; PV.g = ne.g; } PV.d = nd; return PV;
}
// height you drive or stand on: deck of a bridge, pavement with its kerb, else ground
export function surface(x, z, y = 1e9) {
  const b = roadAt(x, z, e => e.br && e.c < 7, 1.2); if (b && b.y < y + 2.5) return b.y + crown(b.e, b.d) + (Math.abs(b.d) > b.e.w / 2 ? .16 : 0);
  const f = field(x, z); if (!f || f.d > .3) return f ? f.h : height(x, z); const h = f.h, d = f.d, p = pave(x, z); if (!p) return h; const k = ss(-.02, .22, d); return p.y * (1 - k) + h * k;
}
// ---- meshes. Per vertex: rA = across, along, distance to the junction, half width; rB = kind, paint, lanes and flags, tone (bytes)
const grow = (a, n) => { return a.length > n ? a : resize(a, Math.max(1024, n * 1.7 | 0)); };
class Buf {
  constructor() { this.n = 0; this.m = 0; this.p = new Float32Array(0); this.nr = new Int8Array(0); this.a = new Float32Array(0); this.b = new Uint8Array(0); this.i = new Uint32Array(0); }
  v(x, y, z, nx, ny, nz, u, s, kind, paint = 0, tone = .6, jd = 99, lf = 0, hw = 0) { const n = this.n++, q = n * 4; this.p = grow(this.p, n * 3 + 3); this.nr = grow(this.nr, q + 4); this.a = grow(this.a, q + 4); this.b = grow(this.b, q + 4); this.p[n * 3] = x; this.p[n * 3 + 1] = y; this.p[n * 3 + 2] = z; const l = 127 / (Math.hypot(nx, ny, nz) || 1); this.nr[q] = nx * l; this.nr[q + 1] = ny * l; this.nr[q + 2] = nz * l; this.a[q] = u; this.a[q + 1] = s; this.a[q + 2] = jd; this.a[q + 3] = hw; this.b[q] = kind; this.b[q + 1] = paint; this.b[q + 2] = lf; this.b[q + 3] = clamp(tone, 0, 1) * 255; return n; }
  t(...k) { this.i = grow(this.i, this.m + k.length); for (const q of k) this.i[this.m++] = q; }
}
// 0 pavement, 1 kerbs, 2 paint and iron, 3 airfield lamps, 4 sidewalks and driveways: [chunk size, seen to]
const LY = [[704, 1e9], [256, 560], [256, 480], [2816, 6000], [512, 1500]], sets = LY.map(() => new Map()), at = (l, x, z) => { const C = LY[l][0], k = ((x + HALF) / C | 0) + 256 * ((z + HALF) / C | 0), m = sets[l]; let c = m.get(k); if (!c) m.set(k, c = new Buf()); return c; };
export const chunk = (x, z) => at(0, x, z);
// ribbon from left and right offsets: pts [{x,y,z,nx,nz,s,l,r,dy}]
export function strip(pts, kind, o = {}) {
  for (let i = 0; i < pts.length - 1; i++) { const a = pts[i], b = pts[i + 1], c = at(o.layer || 0, (a.x + b.x) / 2, (a.z + b.z) / 2), q = [];
    for (const p of [a, b]) for (const w of [p.l, p.r]) q.push(c.v(p.x + p.nx * w, p.y + (p.dy || 0), p.z + p.nz * w, 0, 1, 0, w, p.s, kind, o.paint || 0, o.tone ?? .6, 99, 0, (p.r - p.l) / 2)); c.t(q[0], q[1], q[2], q[1], q[3], q[2]); }
}
const spot = (e, s) => { let k = 0; const S = e.S; let lo = 0, hi = e.n - 2; while (lo < hi) { const m = lo + hi + 1 >> 1; if (S[m] <= s) lo = m; else hi = m - 1; } k = lo; const L = S[k + 1] - S[k] || 1, t = (s - S[k]) / L, P = e.P, dx = (P[k * 3 + 3] - P[k * 3]) / L, dz = (P[k * 3 + 5] - P[k * 3 + 2]) / L; return { x: P[k * 3] + dx * L * t, y: P[k * 3 + 1] + (P[k * 3 + 4] - P[k * 3 + 1]) * t, z: P[k * 3 + 2] + dz * L * t, s, nx: -dz, nz: dx, g: (P[k * 3 + 4] - P[k * 3 + 1]) / L, k }; };
const halfW = (e, s) => { let o = e.w; for (const [v, d] of [[e.wa, s], [e.wb, e.L - s]]) if (Math.abs(v - e.w) > .05) o += (v - e.w) * (1 - ss(0, Math.min(e.L * .45, 12 * Math.abs(v - e.w)), d)); return o / 2; };
// cross-sections between two distances, with normals shared at bends and at joints with the next edge
function sections(e, s0, s1, step = 5) {
  const S = [s0]; for (let k = 0; k < e.n; k++) if (e.S[k] > s0 + .05 && e.S[k] < s1 - .05) S.push(e.S[k]); S.push(s1); const o = [];
  for (let i = 0; i < S.length - 1; i++) { const n = Math.max(1, Math.ceil((S[i + 1] - S[i]) / step)); for (let k = 0; k < n; k++) o.push(spot(e, S[i] + (S[i + 1] - S[i]) * k / n)); } o.push(spot(e, s1));
  for (const p of o) { p.w = halfW(e, p.s); const k = p.k, near = Math.abs(p.s - e.S[k]) < 1e-3 ? k : Math.abs(p.s - e.S[k + 1]) < 1e-3 ? k + 1 : -1; if (near > 0 && near < e.n - 1) { const P = e.P, dx = P[near * 3 + 3] - P[near * 3 - 3], dz = P[near * 3 + 5] - P[near * 3 - 1], l = Math.hypot(dx, dz) || 1; p.nx = -dz / l; p.nz = dx / l; }
    const jt = p.s < 1e-3 ? R.nodes[e.a].jt : p.s > e.L - 1e-3 ? R.nodes[e.b].jt : null; if (jt) { const f = -jt[1] * p.nx + jt[0] * p.nz < 0 ? -1 : 1; p.nx = -jt[1] * f; p.nz = jt[0] * f; } }
  return o;
}
function frame(e, step) {                    // points along an edge with right-hand normals, every <= step metres
  const o = [], P = e.P; for (let k = 0; k < e.n - 1; k++) { const L = e.S[k + 1] - e.S[k], n = Math.max(1, Math.ceil(L / step)); for (let i = 0; i < n; i++) { const t = i / n; o.push({ x: P[k * 3] + (P[k * 3 + 3] - P[k * 3]) * t, y: P[k * 3 + 1] + (P[k * 3 + 4] - P[k * 3 + 1]) * t, z: P[k * 3 + 2] + (P[k * 3 + 5] - P[k * 3 + 2]) * t, s: e.S[k] + L * t }); } }
  const k = e.n - 1; o.push({ x: P[k * 3], y: P[k * 3 + 1], z: P[k * 3 + 2], s: e.L });
  for (let i = 0; i < o.length; i++) { const a = o[Math.max(0, i - 1)], b = o[Math.min(o.length - 1, i + 1)], dx = b.x - a.x, dz = b.z - a.z, l = Math.hypot(dx, dz) || 1; o[i].nx = -dz / l; o[i].nz = dx / l; } return o;
}
export { frame };
// Who stops where: signals and stop signs from the map, else the lesser road. Stop lines (sa, sb: metres from the node) are shared with traffic.
export const away = (n, e) => { const s = R.nodes[e.a] === n ? 0 : e.n - 1, t = s ? e.n - 2 : 1, dx = e.P[t * 3] - e.P[s * 3], dz = e.P[t * 3 + 2] - e.P[s * 3 + 2], l = Math.hypot(dx, dz) || 1; return [dx / l, dz / l]; };
export function controls() {
  const drivable = e => e.c < 4; for (const n of R.nodes) { n.E = n.e.filter(drivable); n.sig = 0; } for (const e of R.edges) e.stopA = e.stopB = false;
  const near = (x, z, r) => { let b = null, bd = r; for (const n of R.nodes) if (n.E.length > 2) { const d = Math.hypot(n.x - x, n.z - z); if (d < bd) { bd = d; b = n; } } return b; };
  for (const [x, z, k] of AIR.ctl) { if (k === 1) { const n = near(x, z, 32); if (n) n.sig = 1; } else if (k < 4) { const h = roadAt(x, z, drivable, 6); if (!h) continue; const e = h.e, end = h.s < e.L / 2; if (R.nodes[end ? e.a : e.b].E.length > 2) { if (end) e.stopA = true; else e.stopB = true; } } }
  for (const n of R.nodes) if (n.E.length > 2 && !n.sig) { const cls = e => e.c + (e.u ? 0 : -.1), best = Math.min(...n.E.map(cls)), st = e => R.nodes[e.a] === n ? e.stopA : e.stopB; if (n.E.some(st)) continue; const minor = n.E.filter(e => cls(e) > best); let list = minor;
    if (!minor.length) { let pr = null, pb = -2; for (const a of n.E) for (const b of n.E) if (a.i < b.i) { const A = away(n, a), B = away(n, b), s = -(A[0] * B[0] + A[1] * B[1]) + (a.name === b.name ? .5 : 0); if (s > pb) { pb = s; pr = [a, b]; } } list = n.E.filter(e => !pr?.includes(e)); } for (const e of list) if (R.nodes[e.a] === n) e.stopA = true; else e.stopB = true; }
  for (const n of R.nodes) if (n.E.length > 2) for (const e of n.E) { const A = away(n, e); let w = 0; for (const q of n.E) if (q !== e) { const B = away(n, q), c = Math.abs(A[0] * B[1] - A[1] * B[0]); if (c > .35) w = Math.max(w, q.w / 2 / c); } n.w = Math.max(n.w || 0, w); const s = Math.min((w || e.w / 2) + (n.sig ? 6.1 : e.u ? 2.6 : 2), e.L * .42); if (R.nodes[e.a] === n) e.sa = s; else e.sb = s; }
}
export function buildRoads(scene, buildings) {
  controls(); const drives = buildings?.driveways || [], rect = [], ramps = [];
  // real paving from the aerial photo wins over a guessed driveway
  for (const d of drives) { const L = Math.hypot(d.x1 - d.x0, d.z1 - d.z0); if (L < 1.5) continue; const dx = (d.x1 - d.x0) / L, dz = (d.z1 - d.z0) / L, h = d.w / 2; let on = 0; for (let k = 0; k < 12; k++) for (const o of [-.6, .6]) if (pavedAt(d.x0 + dx * L * (k + .5) / 12 - dz * h * o, d.z0 + dz * L * (k + .5) / 12 + dx * h * o) > 0) on++; d.real = d.real || on >= 15; if (d.real) continue; const c = (a, b) => [d.x0 + dx * a - dz * b, d.z0 + dz * a + dx * b]; rect.push([c(-.2, -h), c(L + 1, -h), c(L + 1, h), c(-.2, h)]); }
  // a gate into each field now and then: a gravel lane over the ditch
  const gates = []; for (const e of R.edges) { if (e.c > 3 || e.u || e.br || e.L < 90) continue; const r = rng(e.i * 71 + 5); for (const o of [-1, 1]) for (let s = 40 + r() * 160; s < e.L - 40; s += 190 + r() * 330) { const p = spot(e, s), h = e.w / 2, P = (d, a) => [p.x + p.nx * o * d - p.nz * a, p.z + p.nz * o * d + p.nx * a], [x, z] = P(h + 15, 0), k = klass(x, z); if (k < 4 || k > 8 || klass(...P(h + 30, 0)) !== k || roadAt(x, z, q => q !== e && q.c < 5, 12)) continue; const w = 2.3 + r() * .8, q = [P(h - .3, -w), P(h + 13, -w + .4), P(h + 13, w - .4), P(h - .3, w)]; rect.push(q); gates.push([e, s, o, w]); } }
  for (const d of drives) { const h = roadAt(d.x1, d.z1, e => e.c < 4, 4); if (h && !h.e.u && !h.e.br) gates.push([h.e, h.s, Math.sign(h.d) || 1, d.w / 2]); }
  setLots(rect); const cw = [];
  for (const n of R.nodes) if (n.sig) for (const e of n.E) { if (e.g) continue; const A = R.nodes[e.a] === n, s = (A ? e.sa : e.sb) - 3.2, p = spot(e, A ? s : e.L - s); cw.push([n, e, A, s]); for (const o of [-1, 1]) for (let d = e.w / 2 - .6; d < e.w / 2 + 12; d += .3) { const x = p.x + p.nx * o * d, z = p.z + p.nz * o * d, f = field(x, z); if (!f || f.d > 0) { ramps.push([x, z]); break; } } }
  const downtown = (x, z) => { const r = roadAt(x, z, e => e.c < 4, 3); return !!r?.e.pk; };
  setRings((x, z) => pave(x, z)?.y ?? height(x, z), (x, z, nx, nz, f) => {        // 1 where a kerb is lowered: lane mouths, driveways, paved frontage, crossings
    for (const r of ramps) if (Math.abs(r[0] - x) < 3 && Math.abs(r[1] - z) < 3) { const d = Math.hypot(r[0] - x, r[1] - z); if (d < 2.4) return 1 - ss(1.2, 2.2, d); }
    const q = field(x + nx * 1.6, z + nz * 1.6), a = q ? 1 - ss(-.25, .55, q.ld) : 0; if (a > .99 || downtown(x, z)) return a; const c1 = pavedAt(x + nx * 2, z + nz * 2), c2 = pavedAt(x + nx * 4.6, z + nz * 4.6), c3 = pavedAt(x + nx * 7.5, z + nz * 7.5); return Math.max(a, ss(-.1, .7, Math.min(c1, c2, c3 + .3)));
  });
  // ---- pavement
  for (const e of R.edges) { if (e.c > 3 || e.br) { if (e.br) bridge(e); continue; } if (e.ja >= e.L - .5) continue; const s0 = e.ja, s1 = e.L - e.jb, f = sections(e, s0, s1, e.L > 60 ? 6 : 4), kind = e.g ? 1 : 0, lf = Math.min(e.l, 7) | (e.u ? 8 : 0) | (e.o ? 16 : 0) | (!e.pk && (e.c <= 2 || !e.g && !e.u && e.c === 3) ? 32 : 0) | (e.pk ? 64 : 0); let prev = null;
    const fine = [f[0]]; for (let i = 1; i < f.length; i++) { const a = f[i - 1], b = f[i]; if (b.s - a.s > 2.6 && (a.s < s0 + 14 || b.s > s1 - 14 || a.s < 16 || b.s > e.L - 16)) { const m = Math.ceil((b.s - a.s) / 2); for (let k = 1; k < m; k++) { const p = spot(e, a.s + (b.s - a.s) * k / m); p.w = halfW(e, p.s); fine.push(p); } } fine.push(b); }
    for (const p of fine) { const c = at(0, p.x, p.z), nd = p.s < 26 || p.s > e.L - 26 || p.s < s0 + 16 || p.s > s1 - 16, jd = Math.min(e.ja > 0 ? p.s - (e.sa || e.ja) : 99, e.jb > 0 ? e.L - p.s - (e.sb || e.jb) : 99), row = []; const c0 = prev?.c || c;
      const make = c => [-p.w, 0, p.w].map(u => { const x = p.x + p.nx * u, z = p.z + p.nz * u, y = nd ? pave(x, z).y : p.y + crown(e, u), sl = -(e.g ? .032 : .02) * Math.sign(u); return c.v(x, y, z, -p.g * p.nz - sl * p.nx, 1, p.g * p.nx - sl * p.nz, u, p.s, kind, 0, e.tone, jd, lf, p.w); });
      if (prev) { const a = prev.r, b = make(c0); for (const k of [0, 1]) c0.t(a[k], a[k + 1], b[k], a[k + 1], b[k + 1], b[k]); prev = { c, r: c === c0 ? b : make(c) }; } else prev = { c, r: make(c) }; } }
  { const X = SF.padX, F = SF.padF, Y = new Float32Array(X.length / 2), T = new Float32Array(Y.length), G = new Float32Array(Y.length), N = new Float32Array(Y.length * 3); for (let i = 0; i < Y.length; i++) { const p = pave(X[i * 2], X[i * 2 + 1]); Y[i] = p ? p.y : height(X[i * 2], X[i * 2 + 1]); T[i] = p?.tone ?? .6; G[i] = p?.g ?? 0; }
    for (let i = 0; i < F.length; i += 3) { const [a, b, c] = [F[i], F[i + 1], F[i + 2]], ux = X[b * 2] - X[a * 2], uy = Y[b] - Y[a], uz = X[b * 2 + 1] - X[a * 2 + 1], vx = X[c * 2] - X[a * 2], vy = Y[c] - Y[a], vz = X[c * 2 + 1] - X[a * 2 + 1], nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx, s = ny < 0 ? -1 : 1; for (const k of [a, b, c]) { N[k * 3] += nx * s; N[k * 3 + 1] += ny * s; N[k * 3 + 2] += nz * s; } }
    const mp = new Map(); for (let i = 0; i < F.length; i += 3) { const a = F[i], c = at(0, X[a * 2], X[a * 2 + 1]); let m = mp.get(c); if (!m) mp.set(c, m = new Map()); const k = [0, 1, 2].map(q => { const v = F[i + q]; let id = m.get(v); if (id === undefined) m.set(v, id = c.v(X[v * 2], Y[v], X[v * 2 + 1], N[v * 3], N[v * 3 + 1], N[v * 3 + 2], 0, 0, 6, 0, T[v], -9, G[v] * 255, 99)); return id; }); c.t(...k); } }
  // ---- kerb and gutter, lowered at every mouth
  { const O = [[-.42, .010], [-.02, .004], [.0, 0], [.022, .105], [.05, .13], [.165, .135], [.17, -.2]], NR = [[0, 1], [0, 1], [-.85, .55], [-.75, .7], [-.35, 1], [.1, 1], [1, .2]];
    for (let r = 0; r < RG.start.length; r++) { const s0 = RG.start[r], s1 = r + 1 < RG.start.length ? RG.start[r + 1] : RG.n; let prev = null, s = 0; const n = s1 - s0;
      for (let q = 0; q <= n; q++) { const i = s0 + q % n, j = RG.next[i], h = s0 + (q - 1 + n) % n, kerb = RG.f[i] & 1 && !(RG.f[i] & 2), was = RG.f[h] & 1 && !(RG.f[h] & 2); if (!kerb && !was) { prev = null; continue; }
        let ax = RG.x[i] - RG.x[h], az = RG.z[i] - RG.z[h], bx = RG.x[j] - RG.x[i], bz = RG.z[j] - RG.z[i]; const la = Math.hypot(ax, az) || 1, lb = Math.hypot(bx, bz) || 1; ax /= la; az /= la; bx /= lb; bz /= lb; let tx = ax + bx, tz = az + bz; const l = Math.hypot(tx, tz) || 1; tx /= l; tz /= l; const nx = tz, nz = -tx, mt = Math.min(1.6, 1 / Math.max(.3, nx * bz - nz * bx)); s += la; const end = !kerb || !was, k = end ? 1 : RG.k[i], x = RG.x[i], z = RG.z[i], y = RG.y[i], T = pave(x, z)?.tone ?? .6;
        const row = c => O.map(([o, h], m) => { const w = o * mt, hh = o < 0 ? h : h > 0 ? h * (1 - .83 * k) + .004 * k : h - .02; return c.v(x + nx * w, y + (o === -.42 ? .02 * .4 : 0) + hh + (end && h > 0 ? -.02 : 0), z + nz * w, nx * NR[m][0], NR[m][1], nz * NR[m][0], o, s, 3, 0, T, 99, k * 255, 0); });
        const c = at(1, x, z); if (prev && was) { const a = prev.r, c0 = prev.c, b = row(c0); for (let m = 0; m < O.length - 1; m++) c0.t(a[m], b[m], a[m + 1], a[m + 1], b[m], b[m + 1]); prev = { c, r: c === c0 ? b : row(c) }; } else prev = { c, r: row(c) }; if (!kerb) prev = null; } } }
  // ---- sidewalks: a slab in the turf with its own edges
  { const X = SF.walkX; let q = 0; for (const n of SF.walkN) { const p = [], c0 = SF.walkW; let s = 0; for (let i = 0; i < n; i++) { const a = q + i, x = X[a * 2], z = X[a * 2 + 1], w = c0[a] / 100; if (i) { const b = p[p.length - 1], L = Math.hypot(x - b.x, z - b.z), m = Math.max(1, Math.round(L / 1.5)); for (let k = 1; k <= m; k++) { const t = k / m; p.push({ x: b.x + (x - b.x) * t, z: b.z + (z - b.z) * t, w: b.w + (w - b.w) * t, s: s + L * t }); } s += L; } else p.push({ x, z, w, s: 0 }); } q += n;
      const wide = Math.max(...p.map(a => a.w)) > 1.05, col = wide ? [-1, -.6, -.2, .2, .6, 1] : [-1, 1], nc = col.length;
      for (let i = 0; i < p.length; i++) { const a = p[Math.max(0, i - 1)], b = p[Math.min(p.length - 1, i + 1)], dx = b.x - a.x, dz = b.z - a.z, l = Math.hypot(dx, dz) || 1, g = p[i]; g.nx = -dz / l; g.nz = dx / l; g.y = col.map(o => height(g.x + g.nx * g.w * o, g.z + g.nz * g.w * o) + .024); }
      const keep = []; p.forEach((a, i) => { const b = p[i - 1], c = p[i + 1]; if (b && c && !b.gone && !wide && a.y.every((y, k) => Math.abs(y - (b.y[k] + c.y[k]) / 2) < .006) && Math.abs(b.nx * c.nz - b.nz * c.nx) < .004) { a.gone = true; return; } keep.push(a); });
      for (let i = 0; i < keep.length - 1; i++) { const a = keep[i], b = keep[i + 1], c = at(4, a.x, a.z), v = (g, m, dy, nx, ny) => c.v(g.x + g.nx * g.w * col[m], g.y[m] + dy, g.z + g.nz * g.w * col[m], g.nx * nx, ny, g.nz * nx, col[m] * g.w, g.s, 2, 0, .6, 99, 0, g.w), A = col.map((_, m) => v(a, m, 0, 0, 1)), B = col.map((_, m) => v(b, m, 0, 0, 1)); for (let m = 0; m < nc - 1; m++) c.t(A[m], A[m + 1], B[m], A[m + 1], B[m + 1], B[m]);
        for (const [m, o] of [[0, -1], [nc - 1, 1]]) { const k = [v(a, m, 0, o * .5, 1), v(a, m, -.12, o, .8), v(b, m, 0, o * .5, 1), v(b, m, -.12, o, .8)]; c.t(k[0], k[1], k[2], k[1], k[3], k[2]); } } } }
  // ---- paint and ironwork
  const Y = (x, z) => (pave(x, z)?.y ?? height(x, z)) + .006, quad = (P, paint, x, z, tone) => { const c = at(2, x, z), k = P.map(p => c.v(p[0], Y(p[0], p[1]), p[1], 0, 1, 0, 0, 0, 0, paint, tone, 99, 8, 99)); for (let i = 1; i < k.length - 1; i++) c.t(k[0], k[i], k[i + 1]); };
  const line = (x0, z0, x1, z1, w, paint = 1) => { const L = Math.hypot(x1 - x0, z1 - z0); if (L < .05) return; const dx = (x1 - x0) / L, dz = (z1 - z0) / L, m = Math.max(1, Math.ceil(L / 1.6)), T = pave(x0, z0)?.tone ?? .6; for (let i = 0; i < m; i++) { const a = L * i / m, b = L * (i + 1) / m, h = w / 2; quad([[x0 + dx * a - dz * h, z0 + dz * a + dx * h], [x0 + dx * a + dz * h, z0 + dz * a - dx * h], [x0 + dx * b + dz * h, z0 + dz * b - dx * h], [x0 + dx * b - dz * h, z0 + dz * b + dx * h]], paint, x0, z0, T); } };
  const across = (p, o) => { let d = 0; for (; d < 14; d += .2) { const f = field(p.x + p.nx * o * d, p.z + p.nz * o * d); if (!f || f.d > -.5) break; } return d; };
  const AR = { s: [[-.09, -1.6], [.09, -1.6], [.09, .3], [.32, .3], [0, 1.5], [-.32, .3], [-.09, .3]], l: [[.09, -1.6], [.09, .55], [-.35, .75], [-.35, 1.05], [-1, .55], [-.35, .1], [-.35, .38], [-.09, .28], [-.09, -1.6]] };
  const arrow = (p, u, dir, kind) => { const fx = -p.nz * -dir, fz = p.nx * -dir, ax = -fz, az = fx, P = AR[kind].map(([a, b]) => [p.x + p.nx * u + ax * a * 1.15 + fx * b * 1.15, p.z + p.nz * u + az * a * 1.15 + fz * b * 1.15]), c = at(2, p.x, p.z), sh = new THREE.Shape(AR[kind].map(q => new THREE.Vector2(q[0], q[1]))), I = THREE.ShapeUtils.triangulateShape(sh.getPoints(), []), k = P.map(q => c.v(q[0], Y(q[0], q[1]), q[1], 0, 1, 0, 0, 0, 0, 1, .6, 99, 8, 99)); for (const t of I) c.t(k[t[0]], k[t[1]], k[t[2]], k[t[0]], k[t[2]], k[t[1]]); };
  for (const [n, e, A, s] of cw) { const m = s => spot(e, A ? s : e.L - s); for (const o of [-1.35, 1.35]) { const p = m(Math.max(.5, s + o)), l = across(p, -1), r = across(p, 1); line(p.x - p.nx * l, p.z - p.nz * l, p.x + p.nx * r, p.z + p.nz * r, .2); } }
  for (const n of R.nodes) if (n.E.length > 2) for (const e of n.E) { const A = R.nodes[e.a] === n, st = A ? e.stopA : e.stopB; if (e.g || e.L < 14 || !(n.sig || st && (e.c <= 2 || n.E.some(q => q.c <= 2) || e.i % 5 < 2)) || e.o && (e.o > 0) === A) continue; const s = A ? e.sa : e.sb, p = spot(e, A ? s : e.L - s), o = A ? -1 : 1, w = across(p, o), c = e.l === 4 || e.l === 2 || e.l === 3 ? .15 : -w; line(p.x + p.nx * o * c, p.z + p.nz * o * c, p.x + p.nx * o * w, p.z + p.nz * o * w, n.sig ? .45 : .4);
    if (e.l === 3 && n.sig) for (const d of [7, 26]) if (e.L > s + d + 20) arrow(spot(e, A ? s + d : e.L - s - d), 0, A ? -1 : 1, 'l'); }
  for (const e of R.edges) if (e.c < 3 && !e.br && !e.g && !e.o && !e.pk) for (const A of [1, 0]) { const j = A ? e.ja : e.jb, s = (A ? e.sa : e.sb) + .35, n = R.nodes[A ? e.a : e.b]; if (!(j > s) || n.E.length < 3 || !(n.sig || (A ? e.stopA : e.stopB))) continue; const off = e.l === 3 ? [e.w / 6, -e.w / 6] : e.u && e.l < 4 ? [0] : [.11, -.11], a = spot(e, A ? s : e.L - s), b = spot(e, A ? j : e.L - j); for (const o of off) line(a.x + a.nx * o, a.z + a.nz * o, b.x + b.nx * o, b.z + b.nz * o, .11, 2); }   // centre line on across the flare to the stop bar
  for (const e of R.edges) { if (e.c > 3 || e.br || e.g || !e.u) continue; const s0 = e.ja + 3, s1 = e.L - e.jb - 3, r = rng(e.i * 91 + 7); 
    if (e.pk) for (const o of [-1, 1]) for (let s = Math.max(s0, (e.sa || 0) + 7); s < Math.min(s1, e.L - (e.sb || 0) - 7); s += 6.6) { const p = spot(e, s), u = o * (e.w / 2 - e.pk), g = spot(e, s + .01), tx = -p.nz * -1, tz = p.nx * -1, x = p.x + p.nx * u, z = p.z + p.nz * u, q = field(p.x + p.nx * o * (e.w / 2 + 1.5), p.z + p.nz * o * (e.w / 2 + 1.5)); if (q && q.ld < .5) continue; line(x - tx * .55, z - tz * .55, x + tx * .55, z + tz * .55, .11); line(x, z, x + p.nx * o * .75, z + p.nz * o * .75, .11); }
    for (let s = s0 + 8 + r() * 30; s < s1; s += 48 + r() * 30) { const p = spot(e, s), u = (r() - .5) * 1.4 + (r() < .5 ? e.w * .22 : 0), x = p.x + p.nx * u, z = p.z + p.nz * u; iron(x, z, r() < .75 ? .34 : .13, 0); if (r() < .5) iron(x + 1.2 + r(), z + 1.5 * r(), .1, 0); }
    for (let s = s0 + 4 + r() * 20; s < s1; s += 58 + r() * 22) for (const o of [-1, 1]) { const p = spot(e, s), u = o * (halfW(e, s) - .3), x = p.x + p.nx * u, z = p.z + p.nz * u, c = at(2, x, z), y = Y(x, z) - .002, k = [[-1, -1], [1, -1], [1, 1], [-1, 1]].map(([a, b]) => { const X = x + p.nx * a * .27 + p.nz * b * .3, Z = z + p.nz * a * .27 - p.nx * b * .3; return c.v(X, y, Z, 0, 1, 0, a, b, 4, 1, .3, 99, 0, .3); }); c.t(k[0], k[1], k[2], k[0], k[2], k[3]); } }
  function iron(x, z, r, type) { const c = at(2, x, z), o = c.v(x, Y(x, z), z, 0, 1, 0, 0, 0, 4, type, .3, 99, 0, r), k = []; for (let i = 0; i < 16; i++) { const a = i / 16 * 6.2832, X = x + Math.cos(a) * r * 1.22, Z = z + Math.sin(a) * r * 1.22; k.push(c.v(X, Y(X, Z), Z, 0, 1, 0, Math.cos(a) * 1.22, Math.sin(a) * 1.22, 4, type, .3, 99, 0, r)); } for (let i = 0; i < 16; i++) c.t(o, k[(i + 1) % 16], k[i]); }
  // ---- 10th Street downtown as painted (read off the aerial photo): no centre line between the lights, turn lanes at them, the paver crossing by the square
  for (const [f, L] of [[DT.A, { y: [[[333, 1.9], [378, 1.9]]], w: [[[286, 2.2], [297, 3.6]], [[360, -1.1], [376, .4]]], d: [[[0, -1], [42, -1]], [[336, -1.4], [359, -1.2]]], a: [[1, 1, -1], [15, 1, -1], [342, .3, -1], [305, 3.2, 1]] }], [DT.W, { y: [[[30, 2.1], [128, 2.1]]], w: [], d: [[[82, 3.3], [128, 4.4]]], a: [[99, 3, 1], [114, 3, 1]] }]]) {
    const P = f.at, seg = (a, b, w, p) => line(...P(...a), ...P(...b), w, p); for (const l of L.y) seg(...l, .11, 2); for (const l of L.w) seg(...l, .11, 1); for (const [a, b] of L.d) { const n = Math.floor((b[0] - a[0]) / 6), q = t => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t]; for (let i = 0; i < n; i++) seg(q(i / n), q((i + .5) / n), .11, 1); }
    for (const [s, v, dir] of L.a) { const [x, z] = P(s, v); arrow({ x, z, nx: -f.uz, nz: f.ux }, 0, dir, 'l'); } }
  { const P = DT.A.at, cell = (s0, s1, v0, v1, kind) => { const q = [[s0, v0], [s1, v0], [s1, v1], [s0, v1]].map(a => P(...a)), c = at(2, ...q[0]), k = q.map(([x, z], i) => c.v(x, Y(x, z) + .003, z, 0, 1, 0, [s0, s1, s1, s0][i], [v0, v0, v1, v1][i], kind, 0, .5, 99, 0, 9)); c.t(k[0], k[1], k[2], k[0], k[2], k[3]); }; for (let v = -8; v < 11; v += .5) { const [x, z] = P(393, v + .25); if ((field(x, z)?.d ?? 9) > -.45) continue; cell(390.9, 391.5, v, v + .5, 16); cell(391.5, 394.6, v, v + .5, 15); cell(394.6, 395.2, v, v + .5, 16); } }
  // ---- culverts under field gates and country driveways
  for (const [e, s, o, w] of gates) { const p = spot(e, s), D = (d, a) => [p.x + p.nx * o * d - p.nz * a, p.z + p.nz * o * d + p.nx * a]; let b = 1e9, bd = 0; for (let d = e.w / 2 + 1; d < e.w / 2 + 7; d += .3) { const y = Math.max(height(...D(d, w + 3.4)), height(...D(d, -w - 3.4))); if (y < b) { b = y; bd = d; } } if (height(...D(bd, 0)) - b < .3) continue; const L = w + 2.1, [cx, cz] = D(bd, 0), c = at(2, cx, cz), R0 = .24; let prev = null; for (let i = 0; i <= 12; i++) { const t = i / 12 * 6.2832, cs = Math.cos(t), sn = Math.sin(t), k = [-L, L].flatMap(a => [[a, R0], [a - Math.sign(a) * .5, R0 * .94]]).map(([a, r]) => { const [x, z] = D(bd + cs * r, a); return c.v(x, b + .2 + sn * r, z, p.nx * o * cs, sn, p.nz * o * cs, a, i, 9); }); if (prev) { for (const [m, n] of [[0, 1], [2, 3], [0, 2]]) c.t(prev[m], prev[n], k[m], prev[n], k[n], k[m]); } prev = k; }
    for (const g of [-1, 1]) { const [x, z] = D(bd, g * (L - .45)), k0 = c.v(x, b + .2, z, -p.nz * g, 0, p.nx * g, 0, 0, 13, 6), k = []; for (let i = 0; i <= 12; i++) { const t = i / 12 * 6.2832, [X, Z] = D(bd + Math.cos(t) * R0, g * (L - .45)); k.push(c.v(X, b + .2 + Math.sin(t) * R0, Z, -p.nz * g, 0, p.nx * g, 0, 0, 13, 6)); } for (let i = 0; i < 12; i++) c.t(k0, k[i], k[i + 1]); } }
  // ---- stalls in the big car parks: rows square to the longest side, wherever two car lengths and an aisle fit
  { let q = 0, seen = []; for (let l = 0; l < SF.lotN.length; l++) { const n = SF.lotN[l], p = []; for (let i = 0; i < n; i++, q++) p.push([SF.lotX[q * 2], SF.lotX[q * 2 + 1]]); if (SF.lotK[l] !== 0) continue; let A = 0, bl = 0, ux = 1, uz = 0; for (let i = 0; i < n; i++) { const a = p[i], b = p[(i + 1) % n], L = Math.hypot(b[0] - a[0], b[1] - a[1]); A += a[0] * b[1] - b[0] * a[1]; if (L > bl) { bl = L; ux = (b[0] - a[0]) / L; uz = (b[1] - a[1]) / L; } } if (Math.abs(A) / 2 < 420 || bl < 14) continue;
      const vx = -uz, vz = ux, U = p.map(a => a[0] * ux + a[1] * uz), V = p.map(a => a[0] * vx + a[1] * vz), u0 = Math.min(...U), u1 = Math.max(...U), v0 = Math.min(...V), v1 = Math.max(...V), inP = (x, z) => { let c = false; for (let i = 0, j = n - 1; i < n; j = i++) if ((p[i][1] > z) !== (p[j][1] > z) && x < (p[j][0] - p[i][0]) * (z - p[i][1]) / (p[j][1] - p[i][1]) + p[i][0]) c = !c; return c; };
      const ok = (u, v) => { const x = ux * u + vx * v, z = uz * u + vz * v; if (!inP(x, z) || (field(x, z)?.d ?? 99) < 1 || pavedAt(x, z) < .3) return false; return !buildingsNear(x, z).some(b => b.W.some(w => inW(w, x, z, -1.2))); }, pt = (u, v) => [ux * u + vx * v, uz * u + vz * v], put = (a, b, w) => line(...pt(...a), ...pt(...b), w);
      const depth = v1 - v0, rows = []; for (let v = v0 + .8, k = 0; v + 5.4 <= v1 - .4 && k < 60; k++) { rows.push([v, 1]); v += 5.4 + 6.8; if (v + 5.4 <= v1 - .4) { rows.push([v, -1]); v += 5.4; } }
      if (bl > 900) continue; for (const [v, dir] of rows) { let run = 0; for (let u = u0 + 1.2; u < u1 - 1; u += 2.7) { const g = ok(u, v + .4) && ok(u, v + 2.7) && ok(u, v + 5) && ok(u + 1.3, v + 2.7); if (g) { put([u, v], [u, v + 5.4], .1); if (run && dir < 0) put([u - 2.7, v + 5.4], [u, v + 5.4], .1); run++; } else run = 0; } } } }
  // ---- driveways the photo does not show (outside town, under trees)
  for (const d of drives) { const L = Math.hypot(d.x1 - d.x0, d.z1 - d.z0); if (L < 1.5 || d.real) continue; const dx = (d.x1 - d.x0) / L, dz = (d.z1 - d.z0) / L, n = Math.max(2, Math.ceil(L / 1.4)), h = d.w / 2; let prev = null; for (let i = 0; i <= n; i++) { const s = L * i / n, x = d.x0 + dx * s, z = d.z0 + dz * s, f = field(x, z); if (f && f.d < .1) break; const c = at(4, d.x0, d.z0), k = [-1, -.98, 0, .98, 1].map((o, m) => { const X = x - dz * h * o, Z = z + dx * h * o; return c.v(X, height(X, Z) + (m === 0 || m === 4 ? -.05 : .03), Z, 0, 1, 0, h * o, s, d.k === 4 ? 0 : d.k, 0, .4, -9, 9, h); }); if (prev) for (let m = 0; m < 4; m++) c.t(prev[m], prev[m + 1], k[m], prev[m + 1], k[m + 1], k[m]); prev = k; } }
  function bridge(e) {
    const f = frame(e, 6), h = e.w / 2 + .9, lf = Math.min(e.l, 7) | (e.u ? 8 : 0) | (e.o ? 16 : 0) | (!e.pk && (e.c <= 2 || !e.g && !e.u && e.c === 3) ? 32 : 0); if (e.c > 5) { for (const p of f) { p.l = -e.w / 2; p.r = e.w / 2; p.dy = .04; } strip(f, 8); return; }
    for (let i = 0; i < f.length - 1; i++) { const c = at(0, (f[i].x + f[i + 1].x) / 2, (f[i].z + f[i + 1].z) / 2), k = [f[i], f[i + 1]].map(p => [-e.w / 2, 0, e.w / 2].map(u => c.v(p.x + p.nx * u, p.y + crown(e, u), p.z + p.nz * u, 0, 1, 0, u, p.s, e.g ? 1 : 0, 0, e.tone, 99, lf, e.w / 2))); for (const m of [0, 1]) c.t(k[0][m], k[0][m + 1], k[1][m], k[0][m + 1], k[1][m + 1], k[1][m]); }
    strip(f.map(p => ({ ...p, l: -h, r: -e.w / 2 + .02, dy: .16 })), 8); strip(f.map(p => ({ ...p, l: e.w / 2 - .02, r: h, dy: .16 })), 8);
    const side = (o, y0, y1, k, n) => { for (let i = 0; i < f.length - 1; i++) { const a = f[i], b = f[i + 1], c = chunk((a.x + b.x) / 2, (a.z + b.z) / 2), q = []; for (const p of [a, b]) for (const y of [y0, y1]) q.push(c.v(p.x + p.nx * o, p.y + y, p.z + p.nz * o, p.nx * n, 0, p.nz * n, p.s, y, k)); c.t(q[0], q[1], q[2], q[1], q[3], q[2], q[2], q[1], q[0], q[2], q[3], q[1]); } };
    for (const s of [-1, 1]) { side(s * (e.w / 2), -.1, .16, 8, -s); side(s * h, -1.1, .16, 8, s); for (const y of [.55, .85, 1.15]) side(s * (h - .12), y - .05, y + .05, 9, -s); side(s * (h - .05), -.9, -.1, 8, s);
      for (let d = 0; d <= e.L; d += 2.4) { const p = spot(e, d), x = p.x + p.nx * s * (h - .12), z = p.z + p.nz * s * (h - .12); box(chunk(x, z), x, p.y + .65, z, .07, .6, .07, 9); } }
    const n = Math.floor(e.L / 18); for (let i = 1; i <= n; i++) { const p = spot(e, e.L * i / (n + 1)), g = height(p.x, p.z); for (let o = -h + 1; o <= h - 1; o += 2.6) box(chunk(p.x, p.z), p.x + p.nx * o, (p.y - 1 + g) / 2 - .5, p.z + p.nz * o, .45, (p.y - 1 - g) / 2 + 1, .45, 8); }
    strip(f.map(p => ({ ...p, l: h, r: -h, dy: -1.1 })), 8);
  }
  function box(c, x, y, z, a, b, d, k) { for (const [nx, ny, nz] of [[1, 0, 0], [-1, 0, 0], [0, 0, 1], [0, 0, -1], [0, 1, 0]]) { const ux = nz || ny, uz = -nx, vy = ny ? 0 : 1, vz = ny ? 1 : 0, q = []; for (const [s, t] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) q.push(c.v(x + (nx + ux * s) * a, y + (ny + vy * t) * b, z + (nz + uz * s + vz * t) * d, nx, ny, nz, s, t, k)); c.t(q[0], q[1], q[2], q[0], q[2], q[3]); if (ny) c.t(q[2], q[1], q[0], q[3], q[2], q[0]); } }
  buildAirport({ strip, chunk, at });
  const m = roadMaterial(), g = new THREE.Group(), meshes = []; g.name = 'roads'; let nv = 0;
  sets.forEach((set, l) => { const C = [...set.entries()].sort((a, b) => a[0] - b[0]).map(e => e[1]).filter(c => c.m), n = C.reduce((a, c) => a + c.n, 0), mi = C.reduce((a, c) => a + c.m, 0); if (!mi) return; const p = new Float32Array(n * 3), nr = new Int8Array(n * 4), A = new Float32Array(n * 4), B = new Uint8Array(n * 4), I = new Uint32Array(mi), P = []; let v = 0, i = 0;
    for (const c of C) { p.set(c.p.subarray(0, c.n * 3), v * 3); nr.set(c.nr.subarray(0, c.n * 4), v * 4); A.set(c.a.subarray(0, c.n * 4), v * 4); B.set(c.b.subarray(0, c.n * 4), v * 4); for (let k = 0; k < c.m; k++) I[i + k] = c.i[k] + v; const bx = new THREE.Box3().setFromArray(c.p.subarray(0, c.n * 3)); P.push([i, c.m, bx.getBoundingSphere(new THREE.Sphere()), LY[l][1]]); v += c.n; i += c.m; [c.p, c.nr, c.a, c.b, c.i].forEach(drop); }
    const o = chunked('roads' + l, { position: [p, 3], normal: [nr, 4, true], rA: [A, 4], rB: [B, 4, true] }, I, P, m); g.add(o); meshes.push(o); nv += n; set.clear(); });
  g.userData.update = cam => { for (const o of meshes) o.userData.update(cam); }; g.userData.verts = nv; g.userData.gates = gates.map(([e, s, o, w]) => { const p = spot(e, s); return [p.x, p.z, p.nx * o, p.nz * o, w]; }); scene.add(g); return g;
}
