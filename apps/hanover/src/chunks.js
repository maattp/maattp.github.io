// Many pieces of ground as one object: a single geometry, drawn as a list of ranges chosen each frame. A piece costs one draw call but no object, which is what the CPU pays for.
// The ranges go through the renderer's batched path, which draws them directly. (An indirect buffer works too, but Chrome validates those: 2 ms a frame more in submit.)
import { THREE, PHONE, U } from './core.js';
import { send } from './fast.js';
const pm = new THREE.Matrix4(), fr = new THREE.Frustum();
// positions are already in the world, so no shader (nor the one that draws shadows) may look for a matrix per piece
const setup = THREE.NodeMaterial.prototype.setupPosition; THREE.NodeMaterial.prototype.setupPosition = function (b) { const o = b.object, was = o.isBatchedMesh; if (!was || !o._mergedDrawStarts) return setup.call(this, b); o.isBatchedMesh = false; try { return setup.call(this, b); } finally { o.isBatchedMesh = was; } };
// a mesh that draws up to n stretches of g: none() forgets them, add(first index, count) names the next
export function ranged(name, g, n, material) {
  const m = new THREE.Mesh(g, material), S = new Uint32Array(n), C = new Uint32Array(n); let k = 0; m.name = name; m.frustumCulled = false; m.matrixAutoUpdate = false; m.visible = false;
  Object.assign(m, { isBatchedMesh: true, _matricesTexture: { id: 0, version: 0 }, _indirectTexture: { version: 0 }, _colorsTexture: null, _mergedDrawStarts: S, _mergedDrawCounts: C, _mergedDrawInstanceCounts: new Uint32Array(n).fill(1), _mergedDrawCount: 0, _multiDrawBytesPerElement: 1 });
  m.userData.none = () => { k = m._mergedDrawCount = 0; m.visible = false; }; m.userData.add = (i, c) => { if (k && S[k - 1] + C[k - 1] === i) C[k - 1] += c; else { S[k] = i; C[k++] = c; } m._mergedDrawCount = k; m.visible = true; }; return m;
}
// attrs: { name: [TypedArray, itemSize, normalized] }, pieces: [[first index, index count, bounding sphere, seen to (m from its edge)]] in index order: neighbours in view become one draw
export function chunked(name, attrs, index, pieces, material) {
  const g = new THREE.BufferGeometry(); for (const k in attrs) g.setAttribute(k, new THREE.BufferAttribute(...attrs[k])); g.setIndex(new THREE.BufferAttribute(index, 1)); for (const a of [...Object.values(g.attributes), g.index]) a.own = true; g.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 2e4); send(g);
  const n = pieces.length, m = ranged(name, g, n, material), { none, add } = m.userData; m.receiveShadow = true;
  m.userData.update = (cam, range = 1) => { const f = seen(cam), { x: ex, y: ey, z: ez } = cam.position; none(); for (let i = 0; i < n; i++) { const p = pieces[i], s = p[2], o = s.center, dx = o.x - ex, dy = o.y - ey, dz = o.z - ez, q = p[3] * range + s.radius; if (dx * dx + dy * dy + dz * dz >= q * q || !inside(f, o.x, o.y, o.z, s.radius)) continue; add(p[0], p[1]); } };
  return m;
}

// ---- One mesh that draws, in each pass, only the pieces that pass can see: the picture by view and distance, every shadow layer by its own box. The near layers cover 60 m and are drawn every frame;
// a whole square of town in them cost more than the picture itself. three calls onBeforeRender with the camera of the pass right before it draws.
const V = new WeakMap(), low = PHONE ? 3 : 1;      // at most so many draws for one mesh in one pass: the smallest gaps between them are drawn along
export const seen = cam => { let v = V.get(cam); const e = cam.matrixWorldInverse.elements, q = cam.projectionMatrix.elements; if (!v) V.set(cam, v = { e: new Float64Array(32), f: new THREE.Frustum(), p: new Float64Array(24) }); let same = true; for (let i = 0; i < 16; i++) { if (v.e[i] !== e[i]) { v.e[i] = e[i]; same = false; } if (v.e[i + 16] !== q[i]) { v.e[i + 16] = q[i]; same = false; } } if (!same) v.f.setFromProjectionMatrix(pm.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse), cam.coordinateSystem, cam.reversedDepth), v.f.planes.forEach((a, i) => { v.p[i * 4] = a.normal.x; v.p[i * 4 + 1] = a.normal.y; v.p[i * 4 + 2] = a.normal.z; v.p[i * 4 + 3] = a.constant; }); return v.p; };
// written out flat: thousands of these a frame, and calls are dear where Chrome has no JavaScript compiler
export const inside = (p, x, y, z, r) => { r = -r; return p[0] * x + p[1] * y + p[2] * z + p[3] >= r && p[4] * x + p[5] * y + p[6] * z + p[7] >= r && p[8] * x + p[9] * y + p[10] * z + p[11] >= r && p[12] * x + p[13] * y + p[14] * z + p[15] >= r && p[16] * x + p[17] * y + p[18] * z + p[19] >= r && p[20] * x + p[21] * y + p[22] * z + p[23] >= r; };
let eye = new THREE.Vector3(), reach = 1; export const look = (cam, up) => { eye.copy(cam.position); reach = PHONE ? Math.max(1, up / 40) ** 2 * (cam.zoomK || 1) : 1e9; };      // once a frame. From the air more of the land is seen
export const longer = () => Math.min(3, Math.max(1, .4 / Math.max(.05, U.sunDir.value.y)));      // a low sun throws long shadows: things further off must still cast theirs
export const beyond = m => m * reach;               // how far away small things in the country are still drawn: phones only, and only from near the ground
// neighbours in twelves with a ball round each twelve: a pass that cannot see the ball need not ask for the pieces in it. The answer is the same to the piece. K: x, y, z, radius of each piece; B: of each ball
const TW = 12, balls = P => { if (P.balls?.n === P.length) return P.balls; const n = P.length, K = new Float64Array(n * 4), m = n > TW ? Math.ceil(n / TW) : 0, B = new Float64Array(m * 4); for (let i = 0; i < n; i++) { const s = P[i][2], c = s.center; K[i * 4] = c.x; K[i * 4 + 1] = c.y; K[i * 4 + 2] = c.z; K[i * 4 + 3] = s.radius; }
  for (let g = 0; g < m; g++) { const a = g * TW, b = Math.min(n, a + TW); let r = 0; for (let k = 0; k < 3; k++) { let lo = 1e9, hi = -1e9; for (let i = a; i < b; i++) { const v = K[i * 4 + k], q = K[i * 4 + 3]; if (v - q < lo) lo = v - q; if (v + q > hi) hi = v + q; } B[g * 4 + k] = (lo + hi) / 2; } for (let i = a; i < b; i++) r = Math.max(r, Math.hypot(K[i * 4] - B[g * 4], K[i * 4 + 1] - B[g * 4 + 1], K[i * 4 + 2] - B[g * 4 + 2]) + K[i * 4 + 3]); B[g * 4 + 3] = r + .01; } return P.balls = { n, K, B, m }; };
// P: [first index, count, sphere] in index order. mesh.userData.lim / .limS: how far (m, from the edge of a piece) it is drawn / throws a shadow
// most: P may be filled anew each frame, with at most so many pieces, from buffers in which strange things may lie between them: then nothing is joined over a gap
export function pieces(mesh, P, most = 0) {
  const n = most || P.length, T = most ? null : balls(P), join = most ? 1 : 900, set = () => ({ S: new Uint32Array(n), C: new Uint32Array(n), k: 0 }), main = set(), shade = set(), use = a => { mesh._mergedDrawStarts = a.S; mesh._mergedDrawCounts = a.C; mesh._mergedDrawCount = a.k; }, u = mesh.userData; u.lim ??= 1e9; u.limS ??= 1e9;
  Object.assign(mesh, { isBatchedMesh: true, _matricesTexture: { id: 0, version: 0 }, _indirectTexture: { version: 0 }, _colorsTexture: null, _mergedDrawInstanceCounts: new Uint32Array(n).fill(1), _multiDrawBytesPerElement: 1 });
  use(main);
  mesh.onBeforeRender = (r, sc, cam) => {
    const f = seen(cam), eyes = cam.isPerspectiveCamera, a = eyes ? main : shade, { S, C } = a, lim = eyes ? u.lim : u.limS, ex = eye.x, ey = eye.y, ez = eye.z; let k = 0;
    const p0 = f[0], p1 = f[1], p2 = f[2], p3 = f[3], p4 = f[4], p5 = f[5], p6 = f[6], p7 = f[7], p8 = f[8], p9 = f[9], p10 = f[10], p11 = f[11], p12 = f[12], p13 = f[13], p14 = f[14], p15 = f[15], p16 = f[16], p17 = f[17], p18 = f[18], p19 = f[19], p20 = f[20], p21 = f[21], p22 = f[22], p23 = f[23];      /* the test of inside(), written out: a call for each cost a third of all this without the compiler */
    if (T) { const { K, B, m } = T, near = lim < 1e8, N = P.length; for (let i = 0; i < N; i++) { if (m && i % TW === 0) { const g = i / TW * 4, x = B[g], y = B[g + 1], z = B[g + 2], r = B[g + 3]; let out = p0 * x + p1 * y + p2 * z + p3 < -r || p4 * x + p5 * y + p6 * z + p7 < -r || p8 * x + p9 * y + p10 * z + p11 < -r || p12 * x + p13 * y + p14 * z + p15 < -r || p16 * x + p17 * y + p18 * z + p19 < -r || p20 * x + p21 * y + p22 * z + p23 < -r; if (!out && near) { const q = lim + r, dx = x - ex, dy = y - ey, dz = z - ez; out = q <= 0 || dx * dx + dy * dy + dz * dz >= q * q; } if (out) { i += TW - 1; continue; } }
      const o = i * 4, x = K[o], y = K[o + 1], z = K[o + 2], r = K[o + 3]; if (near) { const q = lim + r, dx = x - ex, dy = y - ey, dz = z - ez; if (q <= 0 || dx * dx + dy * dy + dz * dz >= q * q) continue; } if (p0 * x + p1 * y + p2 * z + p3 < -r || p4 * x + p5 * y + p6 * z + p7 < -r || p8 * x + p9 * y + p10 * z + p11 < -r || p12 * x + p13 * y + p14 * z + p15 < -r || p16 * x + p17 * y + p18 * z + p19 < -r || p20 * x + p21 * y + p22 * z + p23 < -r) continue; const p = P[i]; if (k && p[0] - S[k - 1] - C[k - 1] < join) C[k - 1] = p[0] + p[1] - S[k - 1]; else { S[k] = p[0]; C[k++] = p[1]; } } }
    else for (let i = 0; i < P.length; i++) { const p = P[i], s = p[2], o = s.center, r = s.radius, x = o.x, y = o.y, z = o.z; if (lim < 1e8) { const q = lim + r, dx = x - ex, dy = y - ey, dz = z - ez; if (q <= 0 || dx * dx + dy * dy + dz * dz >= q * q) continue; } if (!inside(f, x, y, z, r)) continue; if (k && p[0] - S[k - 1] - C[k - 1] < join) C[k - 1] = p[0] + p[1] - S[k - 1]; else { S[k] = p[0]; C[k++] = p[1]; } }
    if (!most) while (k > low) { let b = 1, g = 1e9; for (let i = 1; i < k; i++) { const d = S[i] - S[i - 1] - C[i - 1]; if (d < g) { g = d; b = i; } } C[b - 1] = S[b] + C[b] - S[b - 1]; for (let i = b; i < k - 1; i++) { S[i] = S[i + 1]; C[i] = C[i + 1]; } k--; }
    a.k = k; use(a);
  };
  // three draws the shadow layers in the middle of the first lit object of the picture, between its onBeforeRender and its draw: that object must find its own ranges again
  mesh.onAfterRender = (r, sc, cam) => { if (!cam.isPerspectiveCamera) use(main); }; return mesh;
}
// the same for a mesh of many instances whose list stays as it is: L: [x, y, z, radius] of each instance, in runs of `by` neighbours. Each pass draws the runs in its view that are nearer than `to` and not wholly nearer than `from`
export function runs(mesh, L, by, to, from = 0) {
  const N = L.length, n = Math.ceil(N / by), K = new Float64Array(n * 4), F = new Uint32Array(n), C = new Uint32Array(n), I = mesh.geometry.index.count;
  for (let g = 0; g < n; g++) { const Q = L.slice(g * by, g * by + by); let r = 0; const c = [0, 1, 2].map(k => { let lo = 1e9, hi = -1e9; for (const q of Q) { lo = Math.min(lo, q[k] - q[3]); hi = Math.max(hi, q[k] + q[3]); } return (lo + hi) / 2; }); for (const q of Q) r = Math.max(r, Math.hypot(q[0] - c[0], q[1] - c[1], q[2] - c[2]) + q[3]); K.set([...c, r + .5], g * 4); }
  Object.assign(mesh, { isBatchedMesh: true, _matricesTexture: { id: 0, version: 0 }, _indirectTexture: { version: 0 }, _colorsTexture: null, _mergedDrawStarts: new Uint32Array(n), _mergedDrawCounts: new Uint32Array(n).fill(I), _mergedDrawInstanceCounts: C, _mergedDrawFirsts: F, _mergedDrawCount: 0, _multiDrawBytesPerElement: 1 });
  mesh.onBeforeRender = (r, sc, cam) => { const f = seen(cam), ex = eye.x, ey = eye.y, ez = eye.z; let k = 0; for (let g = 0; g < n; g++) { const o = g * 4, x = K[o], y = K[o + 1], z = K[o + 2], r = K[o + 3], dx = x - ex, dy = y - ey, dz = z - ez, d = dx * dx + dy * dy + dz * dz; if (d >= (to + r) * (to + r) || from > r && d < (from - r) * (from - r) || !inside(f, x, y, z, r)) continue; const a = g * by, c = Math.min(by, N - a); if (k && F[k - 1] + C[k - 1] === a) C[k - 1] += c; else { F[k] = a; C[k++] = c; } } mesh._mergedDrawCount = k; };
  return mesh;
}
// neighbours on the map get neighbouring numbers. (The 4096 keeps the ones west of -12000 apart; it is a power of two, so the order of all others stays what it was)
export const morton = (x, z, size) => { const f = v => { let a = Math.max(0, Math.min(65535, Math.floor((v + 12000) / size) + 4096)), o = 0; for (let i = 0; i < 16; i++) o += (a >> i & 1) * 4 ** i; return o; }; return f(x) + 2 * f(z); };
// buildings that stand together lie together in the index buffers, so a pass can draw a part of them (`pieces`)
export const together = L => L.map(b => [morton(b.x, b.z, 64), b]).sort((a, b) => a[0] - b[0]).map(a => a[1]);
const ball = (I, X, a, b) => { let x0 = 1e9, y0 = 1e9, z0 = 1e9, x1 = -1e9, y1 = -1e9, z1 = -1e9; for (let i = a; i < b; i++) { const k = I[i] * 3, x = X[k], y = X[k + 1], z = X[k + 2]; if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; if (z < z0) z0 = z; if (z > z1) z1 = z; } return new THREE.Sphere(new THREE.Vector3((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), Math.hypot(x1 - x0, y1 - y0, z1 - z0) / 2); };
// pieces from places in the index where another square of the map begins: [[square, first index], ...]
// until: the clock at which to stop; null means call again, it goes on where it was (a square of the town takes 25 ms without the compiler)
export const marked = (M, I, X, end, until = Infinity) => { const P = M.done ||= []; for (let i = M.next || 0; i < M.length; i++) { const a = M[i][1], b = M[i + 1]?.[1] ?? end; if (b > a) { let s = ball(I, X, a, b); P.push([a, b - a, s]); } if (until < Infinity && i + 1 < M.length && performance.now() > until) { M.next = i + 1; return null; } } M.done = null; M.next = 0; return P; };
// sorts the triangles of a finished index by squares of the map and returns the pieces
export function sorted(I, X, size) {
  const m = new Map(), n = I.length; for (let i = 0; i < n; i += 3) { const k = I[i] * 3, q = morton(X[k], X[k + 2], size); let l = m.get(q); if (!l) m.set(q, l = []); l.push(i); }
  const O = I.slice(), P = []; let o = 0; for (const [, l] of [...m].sort((a, b) => a[0] - b[0])) { const a = o; for (const i of l) { I[o] = O[i]; I[o + 1] = O[i + 1]; I[o + 2] = O[i + 2]; o += 3; } P.push([a, o - a, ball(I, X, a, o)]); } return P;
}
