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
const seen = cam => { let v = V.get(cam); const e = cam.matrixWorldInverse.elements, q = cam.projectionMatrix.elements; if (!v) V.set(cam, v = { e: new Float64Array(32), f: new THREE.Frustum(), p: new Float64Array(24) }); let same = true; for (let i = 0; i < 16; i++) { if (v.e[i] !== e[i]) { v.e[i] = e[i]; same = false; } if (v.e[i + 16] !== q[i]) { v.e[i + 16] = q[i]; same = false; } } if (!same) v.f.setFromProjectionMatrix(pm.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse), cam.coordinateSystem, cam.reversedDepth), v.f.planes.forEach((a, i) => { v.p[i * 4] = a.normal.x; v.p[i * 4 + 1] = a.normal.y; v.p[i * 4 + 2] = a.normal.z; v.p[i * 4 + 3] = a.constant; }); return v.p; };
// written out flat: thousands of these a frame, and calls are dear where Chrome has no JavaScript compiler
const inside = (p, x, y, z, r) => { r = -r; return p[0] * x + p[1] * y + p[2] * z + p[3] >= r && p[4] * x + p[5] * y + p[6] * z + p[7] >= r && p[8] * x + p[9] * y + p[10] * z + p[11] >= r && p[12] * x + p[13] * y + p[14] * z + p[15] >= r && p[16] * x + p[17] * y + p[18] * z + p[19] >= r && p[20] * x + p[21] * y + p[22] * z + p[23] >= r; };
let eye = new THREE.Vector3(), reach = 1; export const look = (cam, up) => { eye.copy(cam.position); reach = PHONE ? Math.max(1, up / 40) ** 2 * (cam.zoomK || 1) : 1e9; };      // once a frame. From the air more of the land is seen
export const longer = () => Math.min(3, Math.max(1, .4 / Math.max(.05, U.sunDir.value.y)));      // a low sun throws long shadows: things further off must still cast theirs
export const beyond = m => m * reach;               // how far away small things in the country are still drawn: phones only, and only from near the ground
// P: [first index, count, sphere] in index order. mesh.userData.lim / .limS: how far (m, from the edge of a piece) it is drawn / throws a shadow
// most: P may be filled anew each frame, with at most so many pieces, from buffers in which strange things may lie between them: then nothing is joined over a gap
export function pieces(mesh, P, most = 0) {
  const n = most || P.length, join = most ? 1 : 900, set = () => ({ S: new Uint32Array(n), C: new Uint32Array(n), k: 0 }), main = set(), shade = set(), use = a => { mesh._mergedDrawStarts = a.S; mesh._mergedDrawCounts = a.C; mesh._mergedDrawCount = a.k; }, u = mesh.userData; u.lim ??= 1e9; u.limS ??= 1e9;
  Object.assign(mesh, { isBatchedMesh: true, _matricesTexture: { id: 0, version: 0 }, _indirectTexture: { version: 0 }, _colorsTexture: null, _mergedDrawInstanceCounts: new Uint32Array(n).fill(1), _multiDrawBytesPerElement: 1 });
  use(main);
  mesh.onBeforeRender = (r, sc, cam) => {
    const f = seen(cam), eyes = cam.isPerspectiveCamera, a = eyes ? main : shade, { S, C } = a, lim = eyes ? u.lim : u.limS, ex = eye.x, ey = eye.y, ez = eye.z; let k = 0;
    for (let i = 0; i < P.length; i++) { const p = P[i], s = p[2], o = s.center, r = s.radius, x = o.x, y = o.y, z = o.z; if (lim < 1e8) { const q = lim + r, dx = x - ex, dy = y - ey, dz = z - ez; if (q <= 0 || dx * dx + dy * dy + dz * dz >= q * q) continue; } if (!inside(f, x, y, z, r)) continue; if (k && p[0] - S[k - 1] - C[k - 1] < join) C[k - 1] = p[0] + p[1] - S[k - 1]; else { S[k] = p[0]; C[k++] = p[1]; } }
    if (!most) while (k > low) { let b = 1, g = 1e9; for (let i = 1; i < k; i++) { const d = S[i] - S[i - 1] - C[i - 1]; if (d < g) { g = d; b = i; } } C[b - 1] = S[b] + C[b] - S[b - 1]; for (let i = b; i < k - 1; i++) { S[i] = S[i + 1]; C[i] = C[i + 1]; } k--; }
    a.k = k; use(a);
  };
  // three draws the shadow layers in the middle of the first lit object of the picture, between its onBeforeRender and its draw: that object must find its own ranges again
  mesh.onAfterRender = (r, sc, cam) => { if (!cam.isPerspectiveCamera) use(main); }; return mesh;
}
// neighbours on the map get neighbouring numbers. (The 4096 keeps the ones west of -12000 apart; it is a power of two, so the order of all others stays what it was)
export const morton = (x, z, size) => { const f = v => { let a = Math.max(0, Math.min(65535, Math.floor((v + 12000) / size) + 4096)), o = 0; for (let i = 0; i < 16; i++) o += (a >> i & 1) * 4 ** i; return o; }; return f(x) + 2 * f(z); };
// buildings that stand together lie together in the index buffers, so a pass can draw a part of them (`pieces`)
export const together = L => L.map(b => [morton(b.x, b.z, 64), b]).sort((a, b) => a[0] - b[0]).map(a => a[1]);
const ball = (I, X, a, b) => { let x0 = 1e9, y0 = 1e9, z0 = 1e9, x1 = -1e9, y1 = -1e9, z1 = -1e9; for (let i = a; i < b; i++) { const k = I[i] * 3, x = X[k], y = X[k + 1], z = X[k + 2]; if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; if (z < z0) z0 = z; if (z > z1) z1 = z; } return new THREE.Sphere(new THREE.Vector3((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), Math.hypot(x1 - x0, y1 - y0, z1 - z0) / 2); };
// pieces from places in the index where another square of the map begins: [[square, first index], ...]
export const marked = (M, I, X, end) => { const P = []; for (let i = 0; i < M.length; i++) { const a = M[i][1], b = M[i + 1]?.[1] ?? end; if (b > a) { let s = ball(I, X, a, b); P.push([a, b - a, s]); } } return P; };
// sorts the triangles of a finished index by squares of the map and returns the pieces
export function sorted(I, X, size) {
  const m = new Map(), n = I.length; for (let i = 0; i < n; i += 3) { const k = I[i] * 3, q = morton(X[k], X[k + 2], size); let l = m.get(q); if (!l) m.set(q, l = []); l.push(i); }
  const O = I.slice(), P = []; let o = 0; for (const [, l] of [...m].sort((a, b) => a[0] - b[0])) { const a = o; for (const i of l) { I[o] = O[i]; I[o + 1] = O[i + 1]; I[o + 2] = O[i + 2]; o += 3; } P.push([a, o - a, ball(I, X, a, o)]); } return P;
}
