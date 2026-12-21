// Road graph plus its surfaces: pavement, gravel, kerbs, sidewalks, junction pads, driveways and bridges.
import { THREE, gz, U, HALF, rng, clamp } from './core.js';
import { height } from './ground.js';
import { buildAirport } from './airport.js';
import { scan, scanN } from './terrain.js';
import { Fn, vec2, vec3, vec4, float, int, attribute, positionWorld, normalWorld, mix, smoothstep, abs, fract, step, max, min, select, length, cameraViewMatrix, normalize, fwidth, mx_noise_float, If, dot, floor, sin } from 'three/tsl';
export const R = { nodes: [], edges: [], names: [] }; const CH = 1408, NC = 16;
export async function loadRoads() {
  const j = JSON.parse(new TextDecoder().decode(await gz('data/roads.json.gz'))); R.names = j.names;
  R.nodes = j.nodes.map(n => ({ x: n[0] / 100, y: n[1] / 100, z: n[2] / 100, k: n[3], e: [] }));
  R.edges = j.edges.map((e, i) => {
    const d = e[12], n = d.length / 3, P = new Float32Array(n * 3), S = new Float32Array(n); let a = 0, b = 0, c = 0;
    for (let k = 0; k < n; k++) { a += d[k * 3]; b += d[k * 3 + 1]; c += d[k * 3 + 2]; P[k * 3] = a / 100; P[k * 3 + 1] = b / 100; P[k * 3 + 2] = c / 100; if (k) S[k] = S[k - 1] + Math.hypot(P[k * 3] - P[k * 3 - 3], P[k * 3 + 2] - P[k * 3 - 1]); }
    const o = { i, a: e[0], b: e[1], c: e[2], name: e[3], w: e[4] / 100, l: e[5], g: e[6], u: e[7], v: e[8], o: e[9], br: e[10], s: e[11], P, S, n, L: S[n - 1] }; R.nodes[o.a].e.push(o); R.nodes[o.b].e.push(o); return o;
  });
  for (const e of R.edges) for (let k = 0; k < e.n - 1; k++) {      // segment hash, 32 m cells
    const x0 = e.P[k * 3], z0 = e.P[k * 3 + 2], x1 = e.P[k * 3 + 3], z1 = e.P[k * 3 + 5], r = e.w / 2 + 4;
    for (let gx = Math.floor((Math.min(x0, x1) - r) / 32); gx <= Math.floor((Math.max(x0, x1) + r) / 32); gx++) for (let gz2 = Math.floor((Math.min(z0, z1) - r) / 32); gz2 <= Math.floor((Math.max(z0, z1) + r) / 32); gz2++) { const q = gx * 4096 + gz2; let h = hash.get(q); if (!h) hash.set(q, h = []); h.push(e.i, k); }
  }
}
const hash = new Map();
// nearest road at a point: {e, k, t, d (signed offset), y, s}; pred filters edges
export function roadAt(x, z, pred, reach = 4) {
  const h = hash.get(Math.floor(x / 32) * 4096 + Math.floor(z / 32)); let best = null, bd = 1e9; if (!h) return null;
  for (let i = 0; i < h.length; i += 2) {
    const e = R.edges[h[i]], k = h[i + 1]; if (pred && !pred(e)) continue; const P = e.P, ax = P[k * 3], az = P[k * 3 + 2], dx = P[k * 3 + 3] - ax, dz = P[k * 3 + 5] - az, L = dx * dx + dz * dz || 1, t = clamp(((x - ax) * dx + (z - az) * dz) / L, 0, 1), ox = x - ax - dx * t, oz = z - az - dz * t, d = Math.hypot(ox, oz);
    if (d - e.w / 2 < reach && d - e.w / 2 < bd) { bd = d - e.w / 2; best = { e, k, t, d: d * Math.sign(dx * oz - dz * ox || 1), y: P[k * 3 + 1] + (P[k * 3 + 4] - P[k * 3 + 1]) * t, s: e.S[k] + (e.S[k + 1] - e.S[k]) * t }; }
  } return best;
}
// height you drive or stand on: deck of a bridge, road surface, else ground
export function surface(x, z, y = 1e9) {
  const g = height(x, z), r = roadAt(x, z, e => e.c < 6, 2.2); if (!r) return g; const ed = Math.abs(r.d) - r.e.w / 2;
  if (r.e.br) return ed < 1.2 && r.y < y + 2.5 ? r.y + .02 : g; if (ed <= 0) return r.y + .02; const k = clamp(ed / 2.2, 0, 1); return Math.max(g, r.y * (1 - k) + g * k);
}
class Buf { constructor() { this.p = []; this.n = []; this.a = []; this.b = []; this.i = []; } v(x, y, z, nx, ny, nz, u, v, k, w, q0, q1, q2, q3) { this.p.push(x, y, z); this.n.push(nx, ny, nz); this.a.push(u, v, k, w); this.b.push(q0, q1, q2, q3); return this.p.length / 3 - 1; } }
const chunks = new Map(), chunk = (x, z) => { const k = clamp((x + HALF) / CH | 0, 0, NC - 1) + NC * clamp((z + HALF) / CH | 0, 0, NC - 1); let c = chunks.get(k); if (!c) chunks.set(k, c = new Buf()); return c; };
// surface kinds: 0 asphalt road 1 gravel road 2 concrete walk 3 kerb 4 driveway asphalt 5 driveway concrete 6 junction 7 path 8 bridge concrete 9 steel rail
export function strip(pts, kind, w, B, ex) {  // pts: [{x,y,z,nx,nz,s,l,r}] lateral offsets l<r
  for (let i = 0; i < pts.length - 1; i++) { const a = pts[i], b = pts[i + 1], c = B || chunk((a.x + b.x) / 2, (a.z + b.z) / 2), q = [];
    for (const p of [a, b]) for (const o of [p.l, p.r]) q.push(c.v(p.x + p.nx * o, p.y + (p.dy || 0), p.z + p.nz * o, 0, 1, 0, o, p.s, kind, w, ...(p.q || ex || [0, 0, 0, 0]))); c.i.push(q[0], q[1], q[2], q[1], q[3], q[2]); }
}
function frame(e, step) {                    // points along an edge with right-hand normals, every <= step metres
  const o = [], P = e.P; for (let k = 0; k < e.n - 1; k++) { const L = e.S[k + 1] - e.S[k], n = Math.max(1, Math.ceil(L / step)); for (let i = 0; i < n; i++) { const t = i / n; o.push({ x: P[k * 3] + (P[k * 3 + 3] - P[k * 3]) * t, y: P[k * 3 + 1] + (P[k * 3 + 4] - P[k * 3 + 1]) * t, z: P[k * 3 + 2] + (P[k * 3 + 5] - P[k * 3 + 2]) * t, s: e.S[k] + L * t }); } }
  const k = e.n - 1; o.push({ x: P[k * 3], y: P[k * 3 + 1], z: P[k * 3 + 2], s: e.L });
  for (let i = 0; i < o.length; i++) { const a = o[Math.max(0, i - 1)], b = o[Math.min(o.length - 1, i + 1)], dx = b.x - a.x, dz = b.z - a.z, l = Math.hypot(dx, dz) || 1; o[i].nx = -dz / l; o[i].nz = dx / l; } return o;
}
export { frame };
export function buildRoads(scene, buildings) {
  const deg = R.nodes.map(n => n.e.filter(e => e.c < 5).length);
  const wide = R.nodes.map(n => Math.max(0, ...n.e.filter(e => e.c < 5).map(e => e.w)));
  for (const e of R.edges) {
    const f = frame(e, 6), h = e.w / 2, kind = e.c === 6 ? 7 : e.g ? 1 : e.c === 4 || e.c === 5 ? 4 : 0, lift = [.035, .034, .033, .03, .02, .015, .012][e.c] + (e.i % 7) * .0006, ja = deg[e.a] > 2 ? wide[e.a] / 2 + 5 : -9, jb = deg[e.b] > 2 ? wide[e.b] / 2 + 5 : -9;
    // q: distance to the nearer junction, lanes, flags (1 urban, 2 oneway, 4 centre line), half width
    for (const p of f) { p.l = -h; p.r = h; p.dy = lift; const d = Math.min(p.s - ja, e.L - p.s - jb); p.q = [d, e.l, (e.u ? 1 : 0) | (e.o ? 2 : 0) | (e.c <= 2 || (!e.g && !e.u && e.c === 3) ? 4 : 0), h]; if (e.c === 6) p.y = height(p.x, p.z) + .04; }
    strip(f, kind, e.w);
    if (e.br && e.c < 6) { bridge(e, f); continue; } if (e.c > 3) continue;
    if (!e.u && !e.g) for (const s of [-1, 1]) strip(f.map(p => ({ ...p, l: s < 0 ? -h - 1.9 : h - .05, r: s < 0 ? -h + .05 : h + 1.9, dy: lift - .012, q: [0, 0, 0, h] })), 1, e.w);
    if (!e.u) continue;                      // town: kerb both sides, walk both sides on through streets and one side on residential
    for (const s of [-1, 1]) {
      const run = (off, w2, dy, kind) => { let cur = []; const flush = () => { if (cur.length > 1) kind === 3 ? kerb(cur, s) : strip(cur, kind, w2); cur = []; };
        for (const p of f) { const o = s * (h + off), cx = p.x + p.nx * o, cz = p.z + p.nz * o, hit = roadAt(cx, cz, q => q !== e && q.c < 5 && !q.br, kind === 3 ? .1 : .4); if (hit && !(hit.e.c === 4 && kind === 2)) { flush(); continue; } cur.push({ ...p, y: kind === 3 ? p.y : Math.max(p.y - .02, height(cx, cz)), l: o - w2 / 2, r: o + w2 / 2, dy, q: [0, 0, 0, h] }); } flush(); };
      run(.09, .18, 0, 3); if (e.c < 3 || s > 0 || (e.i & 3) === 0) run(e.c < 3 ? 1.9 : 2.7, 1.5, .10, 2);
    }
  }
  const kerbN = 0;
  function kerb(f, s) { for (let i = 0; i < f.length - 1; i++) { const a = f[i], b = f[i + 1], c = chunk((a.x + b.x) / 2, (a.z + b.z) / 2), q = [], at = (p, o, y, nx, ny) => q.push(c.v(p.x + p.nx * o, p.y + y, p.z + p.nz * o, p.nx * nx * s, ny, p.nz * nx * s, o, p.s, 3, 0, 0, 0, 0, 0));
    const i0 = s > 0 ? 'l' : 'r', i1 = s > 0 ? 'r' : 'l'; for (const p of [a, b]) { at(p, p[i0], 0, -1, .2); at(p, p[i0] + s * .02, .13, -1, .6); at(p, p[i0] + s * .02, .13, 0, 1); at(p, p[i1], .14, 0, 1); at(p, p[i1], .14, 1, .3); at(p, p[i1] + s * .02, -.1, 1, .1); }
    for (const k of [0, 2, 4]) { const t = [q[k], q[k + 1], q[k + 6], q[k + 1], q[k + 7], q[k + 6]]; if (s < 0) t.reverse(); c.i.push(...t); } } }
  function bridge(e, f) {
    const h = e.w / 2 + .9; strip(f.map(p => ({ ...p, l: -h, r: -e.w / 2 + .02, dy: .16 })), 8, 0); strip(f.map(p => ({ ...p, l: e.w / 2 - .02, r: h, dy: .16 })), 8, 0);
    const side = (o, y0, y1, k, n) => { for (let i = 0; i < f.length - 1; i++) { const a = f[i], b = f[i + 1], c = chunk((a.x + b.x) / 2, (a.z + b.z) / 2), q = []; for (const p of [a, b]) for (const y of [y0, y1]) q.push(c.v(p.x + p.nx * o, p.y + y, p.z + p.nz * o, p.nx * n, 0, p.nz * n, p.s, y, k, 0, 0, 0, 0, 0)); c.i.push(q[0], q[1], q[2], q[1], q[3], q[2], q[2], q[1], q[0], q[2], q[3], q[1]); } };
    for (const s of [-1, 1]) { side(s * h, -1.1, .16, 8, s); for (const y of [.55, .85, 1.15]) side(s * (h - .12), y - .05, y + .05, 9, -s); side(s * (h - .05), -.9, -.1, 8, s);
      for (let d = 0; d <= e.L; d += 2.4) { let i = 0; while (i < f.length - 2 && f[i + 1].s < d) i++; const a = f[i], b = f[i + 1], t = (d - a.s) / Math.max(.01, b.s - a.s), x = a.x + (b.x - a.x) * t + a.nx * s * (h - .12), z = a.z + (b.z - a.z) * t + a.nz * s * (h - .12), y = a.y + (b.y - a.y) * t; box(chunk(x, z), x, y + .65, z, .07, .6, .07, 9); } }
    const n = Math.floor(e.L / 18); for (let i = 1; i <= n; i++) { const d = e.L * i / (n + 1); let k = 0; while (k < f.length - 2 && f[k + 1].s < d) k++; const p = f[k], g = height(p.x, p.z); for (let o = -h + 1; o <= h - 1; o += 2.6) box(chunk(p.x, p.z), p.x + p.nx * o, (p.y - 1 + g) / 2 - .5, p.z + p.nz * o, .45, (p.y - 1 - g) / 2 + 1, .45, 8); }
    side(0, -1.05, -1.04, 8, 1); strip(f.map(p => ({ ...p, l: h, r: -h, dy: -1.1 })), 8, 0);
  }
  function box(c, x, y, z, a, b, d, k) { for (const [nx, ny, nz] of [[1, 0, 0], [-1, 0, 0], [0, 0, 1], [0, 0, -1], [0, 1, 0]]) { const ux = nz || ny, uz = -nx, vy = ny ? 0 : 1, vz = ny ? 1 : 0, q = []; for (const [s, t] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) q.push(c.v(x + (nx + ux * s) * a, y + (ny + vy * t) * b, z + (nz + uz * s + vz * t) * d, nx, ny, nz, s, t, k, 0, 0, 0, 0, 0)); c.i.push(q[0], q[1], q[2], q[0], q[2], q[3]); if (ny) c.i.push(q[2], q[1], q[0], q[3], q[2], q[0]); } }
  // junction pads: fill between incident roads so corners are rounded, not notched
  R.nodes.forEach((n, i) => {
    if (deg[i] < 3) return; const E = n.e.filter(e => e.c < 4 && !e.br); if (E.length < 3) return; const arms = E.map(e => { const s = e.a === i ? 0 : e.n - 1, t = e.a === i ? 1 : e.n - 2, dx = e.P[t * 3] - e.P[s * 3], dz = e.P[t * 3 + 2] - e.P[s * 3 + 2], l = Math.hypot(dx, dz) || 1; return { a: Math.atan2(dz, dx), dx: dx / l, dz: dz / l, w: e.w / 2, e }; }).sort((p, q) => p.a - q.a);
    const pts = []; arms.forEach((p, k) => { const q = arms[(k + 1) % arms.length], g = ((q.a - p.a) + Math.PI * 2) % (Math.PI * 2); const A = [p.dx * 0 - p.dz * p.w, p.dx * p.w], B = [q.dz * q.w, -q.dx * q.w]; if (g < 2.6 && g > .35) { const r = 6.5, u = p.w / Math.tan(g / 2), v = [n.x + A[0] + p.dx * (q.w / Math.sin(g) + p.w / Math.tan(g) + r), n.z + A[1] + p.dz * (q.w / Math.sin(g) + p.w / Math.tan(g) + r)], w = [n.x + B[0] + q.dx * (p.w / Math.sin(g) + q.w / Math.tan(g) + r), n.z + B[1] + q.dz * (p.w / Math.sin(g) + q.w / Math.tan(g) + r)], c = [n.x + A[0] + p.dx * (q.w / Math.sin(g) + p.w / Math.tan(g)), n.z + A[1] + p.dz * (q.w / Math.sin(g) + p.w / Math.tan(g))]; for (let t = 0; t <= 6; t++) { const s = t / 6; pts.push([(1 - s) ** 2 * v[0] + 2 * s * (1 - s) * c[0] + s * s * w[0], (1 - s) ** 2 * v[1] + 2 * s * (1 - s) * c[1] + s * s * w[1]]); } } else pts.push([n.x + A[0] + p.dx * 2, n.z + A[1] + p.dz * 2], [n.x + B[0] + q.dx * 2, n.z + B[1] + q.dz * 2]); });
    const c = chunk(n.x, n.z), g = E.filter(e => e.g).length * 2 > E.length ? 1 : 6, y = (x, z) => { const r = roadAt(x, z, e => E.includes(e), 8); return (r ? r.y : n.y) + .031; }, o = c.v(n.x, n.y + .036, n.z, 0, 1, 0, 0, 0, g, 0, -9, 0, 0, 99), v = pts.map(p => c.v(p[0], y(p[0], p[1]), p[1], 0, 1, 0, p[0] - n.x, p[1] - n.z, g, 0, -9, 0, 0, 99)); for (let k = 0; k < v.length; k++) c.i.push(o, v[(k + 1) % v.length], v[k]);
  });
  buildings?.driveways?.forEach(d => { const L = Math.hypot(d.x1 - d.x0, d.z1 - d.z0); if (L < 1.5) return; const n = Math.max(2, Math.ceil(L / 2)), dx = (d.x1 - d.x0) / L, dz = (d.z1 - d.z0) / L, f = []; for (let i = 0; i <= n; i++) { const t = i / n, x = d.x0 + (d.x1 - d.x0) * t, z = d.z0 + (d.z1 - d.z0) * t, e = t > .9 ? .5 : 0; f.push({ x, z, y: Math.max(height(x, z), height(x - dz * d.w / 2, z + dx * d.w / 2), height(x + dz * d.w / 2, z - dx * d.w / 2)) * (1 - t ** 4) + d.y1 * t ** 4 + .035, nx: -dz, nz: dx, s: t * L, l: -d.w / 2 - e, r: d.w / 2 + e, q: [0, 0, 0, d.w / 2] }); } strip(f, d.k, d.w); });
  buildAirport(strip, chunk);
  const m = roadMaterial(), g = new THREE.Group(); g.name = 'roads'; for (const c of chunks.values()) { const q = new THREE.BufferGeometry(); q.setAttribute('position', new THREE.Float32BufferAttribute(c.p, 3)); q.setAttribute('normal', new THREE.Float32BufferAttribute(c.n, 3)); q.setAttribute('rA', new THREE.Float32BufferAttribute(c.a, 4)); q.setAttribute('rB', new THREE.Float32BufferAttribute(c.b, 4)); q.setIndex(c.i); q.computeBoundingSphere(); const o = new THREE.Mesh(q, m); o.receiveShadow = true; o.matrixAutoUpdate = false; g.add(o); } chunks.clear(); scene.add(g); return g;
}
function roadMaterial() {
  const m = new THREE.MeshStandardNodeMaterial({ side: THREE.DoubleSide }), A = attribute('rA', 'vec4'), B = attribute('rB', 'vec4'), w = positionWorld.xz, k = A.z.add(.5).toInt(), is = v => k.equal(v), d = length(positionWorld.sub(U.cam));
  // hold the surface just clear of the coarser distant terrain
  m.positionNode = Fn(() => { const p = attribute('position', 'vec3'); return p.add(vec3(0, length(p.sub(U.cam)).mul(.0016).min(6), 0)); })();
  const s = Fn(() => {
    const n = mx_noise_float(vec3(w.mul(.11), 0)), n2 = mx_noise_float(vec3(w.mul(.6), 5)), c = vec3(.1).toVar(), r = float(.85).toVar(), hw = B.w, u = A.x, nr = smoothstep(120, 20, d);
    const asp = scan(4, w.mul(.45)).div(.225), old = scan(14, w.mul(.3)).div(.107), gr = scan(3, w.mul(.55)).div(vec3(.38, .256, .147)), con = scan(5, w.mul(.4)).div(vec3(.147, .127, .099));
    If(is(0).or(is(6)), () => {
      const track = abs(abs(fract(u.div(max(hw.mul(2).div(max(B.y, 1)), 1)).sub(.5)).sub(.5)).sub(.27)), urb = fract(B.z.mul(.5)).greaterThan(.25), base = select(urb, mix(float(.215), float(.165), smoothstep(-.2, .5, n)), float(.15));
      c.assign(vec3(1, .985, .95).mul(base).mul(mix(vec3(1), asp.mul(.6).add(old.mul(.4)), nr.mul(.8))).mul(n.mul(.16).add(1)).mul(select(is(0), mix(float(1.1), float(.9), smoothstep(.02, .16, track)), float(1)))); r.assign(.82);
      If(is(0), () => {
        const aa = max(fwidth(u), .012), ln = (x, h) => smoothstep(h.add(aa), h.sub(aa.mul(.3)), abs(u.sub(x))), on = smoothstep(0, .4, B.x), wear = smoothstep(-.75, .15, n2.add(n.mul(.5)).add(.1)).mul(.35).add(.6), fl = B.z.add(.5).toInt(), ctr = fl.bitAnd(int(4)).greaterThan(int(0)), one = fl.bitAnd(int(2)).greaterThan(int(0)), hh = float(.055), wf = min(float(1), float(.11).div(aa));
        const dash = step(fract(A.y.div(9)), .34), pass = step(.1, mx_noise_float(vec3(floor(A.y.div(180)), B.w, 3))), yel = select(ctr.and(one.not()), max(ln(float(-.11), hh), ln(float(.11), hh).mul(max(dash, pass))), float(0)), edge = select(ctr.and(urb.not()), ln(hw.sub(.22), hh).add(ln(hw.sub(.22).negate(), hh)), float(0)), ld = select(B.y.greaterThan(3.5), ln(hw.mul(.5), hh).add(ln(hw.mul(-.5), hh)).mul(step(fract(A.y.div(9)), .34)), float(0));
        c.assign(mix(c, vec3(.62, .40, .05), yel.mul(on).mul(wear).mul(wf))); c.assign(mix(c, vec3(.62, .62, .59), edge.add(ld).min(1).mul(on).mul(wear).mul(wf)));
        const stop = select(ctr.and(urb).and(one.not()), smoothstep(.0, .05, B.x.add(1.6)).mul(smoothstep(.45, .4, B.x.add(1.6))).mul(step(.15, u.mul(1))), float(0)); c.assign(mix(c, vec3(.6), stop.mul(wear).mul(.9)));
      });
    }).ElseIf(is(1), () => { const t = smoothstep(.55, .1, abs(abs(abs(u).sub(hw.mul(.5))).sub(.75))); c.assign(vec3(.235, .20, .15).mul(mix(vec3(1), gr, nr.mul(.75))).mul(n.mul(.2).add(1)).mul(t.mul(.13).add(.95))); r.assign(.97); })
      .ElseIf(is(2).or(is(5)), () => { const j = smoothstep(.03, .008, abs(fract(A.y.div(select(is(2), float(1.5), float(3)))).sub(.5)).mul(1.5)); c.assign(vec3(.34, .325, .29).mul(mix(vec3(1), con, nr.mul(.5))).mul(n.mul(.14).add(1)).mul(j.mul(nr).mul(-.45).add(1))); r.assign(.9); })
      .ElseIf(is(3), () => { c.assign(vec3(.33, .32, .29).mul(n2.mul(.15).add(1))); })
      .ElseIf(is(4), () => { c.assign(vec3(.088, .087, .084).mul(mix(vec3(1), old, nr.mul(.7))).mul(n.mul(.3).add(1.05))); })
      .ElseIf(is(7), () => { c.assign(vec3(.24, .20, .145).mul(mix(vec3(1), gr, nr.mul(.6)))); r.assign(.97); })
      .ElseIf(is(8), () => { c.assign(vec3(.30, .285, .25).mul(con.mul(.5).add(.5)).mul(n.mul(.2).add(1))); })
      .ElseIf(is(10), () => { const cr = smoothstep(.035, .01, abs(fract(A.y.div(24)).sub(.5)).mul(2)); c.assign(vec3(.125, .123, .118).mul(mix(vec3(1), asp.mul(.7).add(old.mul(.3)), nr.mul(.8))).mul(n.mul(.25).add(1)).mul(cr.mul(nr).mul(-.4).add(1))); })
      .ElseIf(is(11), () => { c.assign(vec3(.62).mul(smoothstep(-.6, .2, n2.add(.25)).mul(.3).add(.7))); })
      .ElseIf(is(12), () => { c.assign(vec3(.60, .40, .05)); })
      .Else(() => { c.assign(vec3(.35)); r.assign(.45); });
    r.assign(mix(r, float(.12), U.wet.mul(.8))); c.mulAssign(float(1).sub(U.wet.mul(.45))); return vec4(max(c, 0), r);
  })().toVar();
  m.colorNode = vec4(s.rgb, 1); m.roughnessNode = s.a; m.metalnessNode = select(is(9), float(.7), float(0));
  m.normalNode = Fn(() => { const lay = select(is(1).or(is(7)), int(3), int(4)), t = scanN(lay, w.mul(select(is(1).or(is(7)), float(.55), float(.45)))).xy.mul(2).sub(1).mul(smoothstep(60, 8, d)).mul(select(is(1), float(.8), float(.35))), n = normalWorld; return cameraViewMatrix.mul(vec4(normalize(vec3(n.x.add(t.x), n.y, n.z.sub(t.y))), 0)).xyz; })();
  return m;
}
