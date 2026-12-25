// The water that runs down over the dams of dams.js (SHEETS): one still mesh for each dam, the water moves in its shader. Smooth and brown like tea where it slides, threads that whiten as it falls, churning foam at the foot.
// Also their roar, and which dam is nearest.
import { THREE, U, BARE, CELL, HALF, WEST } from './core.js';
import { attribute, vec2, vec3, vec4, uv, mix, float, smoothstep, dFdx, dFdy, cameraViewMatrix, normalize, Fn, normalLocal, varying, property } from 'three/tsl';
import { nz } from './gtex.js';
import { MORE } from './facade.js';
import { SHEETS, FAR, along, by, cutDams, flowAt } from './dams.js'; import { level } from './water.js';
import { roar } from './audio.js';
const h1 = (a, b) => { const q = Math.sin(a * 127.1 + b * 311.7) * 43758.5453; return q - Math.floor(q); };
function sheetOf(s, o) {
  const [t0, t1] = s.t, n = Math.max(1, Math.round((t1 - t0) / 1.1)), R = []; for (let i = 0; i < s.P.length; i++) { const a = s.P[i], b = s.P[i + 1]; R.push(a); const m = b ? Math.ceil((b[0] - a[0]) / 1.8) : 0; for (let k = 1; k < m; k++) R.push(a.map((v, j) => v + (b[j] - v) * k / m)); }
  const e = s.end; R[0] = [R[0][0], R[0][1] - .3, 0]; R.push([e[0] + 1.1, e[1] + .02, e[2] * .82], [e[0] + 2, e[1] - .35, e[2] * .72]);
  let run = 0; const base = o.p.length / 3, W = n + 3, L = R.map((r, j) => run += j ? Math.hypot(r[0] - R[j - 1][0], r[1] - R[j - 1][1]) : 0);
  /* each row bent a little out of its line, foam heaped up in lumps; the first and the last column hang down as a hem, so that the edge never shows light under it */
  R.forEach((r, j) => { const last = j > R.length - 3; for (let c = 0; c < W; c++) { const i = Math.min(n, Math.max(0, c - 1)), t = t0 + (t1 - t0) * i / n, w = r[2], foam = Math.max(0, Math.min(1, (w - .9) / .6)), q = along(s.p, t, r[0] + (w > .28 ? .07 * Math.sin(t * 5.1) + .05 * Math.sin(t * 11.7) : 0) + (last ? h1(i, j) * .9 - .3 : foam * (h1(i, j) - .5) * .5));
    const rim = Math.max(0, 1 - Math.min(i, n - i) * 1.1 / 2), low = s.thin ? 0 : foam * rim * rim * (r[1] - e[1] + .16); o.p.push(q[0], r[1] - low + foam * (1 - rim) * (h1(i, j + 7) - .35) * .34 - (c === 0 || c === W - 1 ? .5 : 0), q[1]); o.u.push(t, L[j]); o.k.push(w); const a = R[Math.max(0, j - 1)], b = R[Math.min(R.length - 1, j + 1)], dx = b[0] - a[0], dy = a[1] - b[1], l = Math.hypot(dx, dy) || 1; o.n.push(q[2] * dy / l, dx / l, q[3] * dy / l); } });
  for (let j = 0; j < R.length - 1; j++) for (let c = 0; c < W - 1; c++) { const a = base + j * W + c; o.i.push(a, a + W, a + 1, a + 1, a + W, a + W + 1); }
}
/* the smallest phones have no river (water.js): there a dam brings its own piece of pond and river along, so that the falls do not come out of the mud */
function pool(d, o) {
  const R = d.r + 95, n = by(d.line, ...d.line[d.line.length >> 1]), nx = n.nx, nz = n.nz, at = new Map(), f = [0, 0, 0], put = (x, y, z, up) => { f[0] = f[1] = f[2] = 0; if (!up) flowAt(x, z, f); o.p.push(x, y, z); o.n.push(0, 1, 0); o.u.push(x * nz - z * nx, x * nx + z * nz); o.k.push(up ? -1 : -1 + 2.1 * Math.max(0, (f[2] - .7) / .3)); return o.p.length / 3 - 1; }, one = (i, j, y) => { const k = i * 1e5 + j; let v = at.get(k); if (v == null) { const x = i * CELL + CELL / 2, z = j * CELL + CELL / 2; at.set(k, v = put(x, y, z, by(d.line, x, z).q > 0)); } return v; };
  for (let j = Math.floor((d.m[1] - R) / CELL); j < (d.m[1] + R) / CELL; j++) for (let i = Math.floor((d.m[0] - R) / CELL); i < (d.m[0] + R) / CELL; i++) { const x = i * CELL + CELL / 2, z = j * CELL + CELL / 2, L = [[0, 0], [0, 1], [1, 0], [1, 1]].map(([a, b]) => level(x + a * CELL, z + b * CELL)); if (L.some(v => !v)) continue; if (cutDams(x, z, (Q, up) => { const V = Q.map(p => put(...p, up)); for (let k = 2; k < V.length; k++) o.i.push(V[0], V[k - 1], V[k]); })) continue; const [a, c, b, e] = [[0, 0], [0, 1], [1, 0], [1, 1]].map(([p, q], k) => one(i + p, j + q, 200 + L[k] * .01)); o.i.push(a, c, b, b, c, e); }
}
let M = null; function material() {
  if (M) return M; const m = M = new THREE.MeshStandardNodeMaterial({ metalness: 0 }), w = varying(attribute('wk', 'float'), 'vWhite'), N = varying(normalLocal, 'vFallN'), t = U.time, q = uv(), out = property('vec4', 'fallN');
  const col = Fn(() => {
    const p = q.toVar(), dx = dFdx(p).toVar(), dy = dFdy(p).toVar(), tap = (sx, sy, v, o) => nz(vec2(p.x.mul(sx).add(o), p.y.mul(sy).sub(t.mul(sy * v))), dx.mul(vec2(sx, sy)), dy.mul(vec2(sx, sy)));
    const a = tap(.62, .055, 3.4, 0).toVar(), b = tap(.17, .023, 2.6, .4).toVar(), e = tap(1.35, .09, 3.8, .77).toVar(), c = tap(.23, .27, 1.5, .17).toVar(), d = tap(.61, .57, 1.9, .61).toVar();
    const thread = smoothstep(.60, .86, a.x.mul(.34).add(b.y.mul(.36)).add(e.x.mul(.30)).add(w.mul(.24))), churn = smoothstep(.30, .62, c.x.mul(.55).add(d.y.mul(.45)).add(w.sub(1.35).mul(.34))), k = smoothstep(.85, 1.5, w).toVar(), foam = mix(thread.mul(smoothstep(0, .6, w).mul(.8).add(.2)).mul(smoothstep(-.5, 0, w)), churn, k).toVar();
    const glass = mix(vec3(.020, .023, .014), mix(vec3(.040, .030, .015), vec3(.120, .076, .027), smoothstep(.36, .72, a.x.mul(.3).add(b.x.mul(.45)).add(e.x.mul(.25)))), smoothstep(-.6, 0, w)), white = vec3(.62, .60, .53).mul(c.z.mul(.30).add(d.z.mul(.22)).add(.74));
    out.assign(vec4(normalize(N.add(vec3(a.x.sub(.5).mul(.34), 0, a.y.sub(.5).mul(.20)).mul(k.oneMinus())).add(vec3(c.x.sub(.5), 0, d.y.sub(.5)).mul(k).mul(1.1))), mix(float(.13), float(.85), foam))); return mix(glass, white, foam);
  })().toVar();
  m.colorNode = vec4(col, 1); m.roughnessNode = out.w.add(col.x.mul(0)); m.normalNode = Fn(() => cameraViewMatrix.mul(vec4(out.xyz.add(col.x.mul(0)), 0)).xyz.normalize())(); return m;
}
MORE.push(g => { for (const f of FAR) { const o = { p: [], n: [], u: [], k: [], i: [] }; for (const s of SHEETS) if (s.n.split(',')[0] === f.n || s.n === f.n) sheetOf(s, o); if (BARE) pool(f, o); const G = new THREE.BufferGeometry(); for (const [k, a, n] of [['position', o.p, 3], ['normal', o.n, 3], ['uv', o.u, 2], ['wk', o.k, 1]]) G.setAttribute(k, new THREE.Float32BufferAttribute(a, n)); G.setIndex(o.i); G.computeBoundingSphere();
  const q = new THREE.Mesh(G, material()); q.name = 'dam water'; q.matrixAutoUpdate = false; q.castShadow = false; q.receiveShadow = true; q.userData.d = 900; g.add(q); } });
/* the roar: by how high and how wide a dam is and how far off; x, z: a point of the foot, or the nearest point of the crest */
const LOUD = SHEETS.filter(s => !s.thin).map(s => ({ p: s.p, t: s.t, y: s.end[1] + 1, v: Math.min(1, .25 + (s.P[0][1] - s.end[1]) * .16) * Math.min(1, .55 + (s.t[1] - s.t[0]) / 60) }));
let due = 0, V = 0, X = 0, Y = 0, Z = 0;
export function stepFalls(dt, cam) {
  due -= dt; if (due < 0) { due = .15; const c = cam.position; V = 0; for (const l of LOUD) { const a = l.p[l.p.length >> 1]; if (Math.abs(c.x - a[0]) > 420 || Math.abs(c.z - a[1]) > 420) continue; let b = 1e9, L = 0, x = 0, z = 0; for (let i = 1; i < l.p.length; i++) { const p = l.p[i - 1], q = l.p[i], ex = q[0] - p[0], ez = q[1] - p[1], m = Math.hypot(ex, ez), t = Math.max(0, Math.min(1, ((c.x - p[0]) * ex + (c.z - p[1]) * ez) / m / m)), at = L + t * m; L += m; if (at < l.t[0] - 1 || at > l.t[1] + 1) continue; const X = p[0] + ex * t, Z = p[1] + ez * t, d = Math.hypot(c.x - X, c.z - Z); if (d < b) { b = d; x = X; z = Z; } }
      const h = c.y - l.y, d = Math.sqrt(b * b + h * h), v = l.v / (1 + (d / 34) ** 1.55) * Math.max(0, 1 - d / 400); if (v > V) { V = v; X = x; Z = z; Y = d; } }
    const e = cam.matrixWorld.elements, l = Math.hypot(X - c.x, Z - c.z) || 1; roar(V, Y, V ? ((X - c.x) * e[0] + (Z - c.z) * e[2]) / l * Math.min(1, l / 14) : 0); }
}
