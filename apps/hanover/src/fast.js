// Keeps the JavaScript per frame small. Nothing in the world has its own transform (geometry is in world coordinates, vehicles are placed in
// the shader), so matrices and settings are the same for every object: they are uploaded once per frame, not once per object and pass.
import * as THREE from 'three/webgpu';
import * as T from 'three/tsl';
import { QL } from './quality.js'; import { PHONE } from './core.js';
import { CSMShadowNode } from 'three/addons/csm/CSMShadowNode.js';
// Give memory back now. Safari collects dropped arrays late, so loading garbage counts against a phone's limit; moving a buffer empties it at once.
export const drop = a => { const b = a?.buffer || a; try { b?.transfer?.(0); } catch {} };
export const uniform = (...a) => T.uniform(...a).setGroup(T.renderGroup), uniformArray = (...a) => T.uniformArray(...a).setGroup(T.renderGroup);
const I4 = T.mat4(T.vec4(1, 0, 0, 0), T.vec4(0, 1, 0, 0), T.vec4(0, 0, 1, 0), T.vec4(0, 0, 0, 1)), I3 = T.mat3(T.vec3(1, 0, 0), T.vec3(0, 1, 0), T.vec3(0, 0, 1));
// material context for the scene and its shadow passes: every model matrix is the identity
export const still = T.overrideNodes([[T.modelWorldMatrix, () => I4], [T.modelNormalMatrix, () => I3]]);
// Once a buffer is on the GPU the script's copy is dead weight: drop it. House swaps edit the index on the GPU (houses.js).
export const R3 = { r: null };             // the renderer, once it runs
// While loading on a phone: wait until the graphics chip has taken what was sent. Until then every upload and every picture being compressed is held twice, and iOS ends the graphics process of a page that holds too much
export const calm = async () => { if (PHONE && R3.r) await R3.r.backend.device.queue.onSubmittedWorkDone(); };
// this buffer attribute's array goes as soon as the GPU has it
export const once = a => { a.once = true; a.onUploadCallback = function () { if (this.own) drop(this.array); this.array = new this.array.constructor(0); }; };
export const shed = a => { a.own = true; once(a); return a; };
// send a finished geometry to the graphics chip now and drop it here. Left to the renderer that happens when a thing is first drawn, so everything out of view, and all of loading, piles up in memory.
// Compute steps that follow each other go to the graphics chip in one pass. ?lean=0: one pass each, and three.js writes unchanged numbers again (HANOVER PATCH in its updateBinding)
const LEANER = new URLSearchParams(location.search).get('lean') !== '0'; globalThis.HANOVER_LEAN = LEANER;
export const together = (r, list) => { if (LEANER) r.compute(list); else for (const c of list) r.compute(c); };
export const send = g => { globalThis.__sent?.(g); if (!g.boundingSphere) g.computeBoundingSphere(); g.lean = true; const A = R3.r._attributes; for (const a of Object.values(g.attributes)) if (a.isBufferAttribute && a.usage === THREE.StaticDrawUsage) { if (!a.once) once(a); A.update(a, 1); } if (g.index) { if (!g.index.once) once(g.index); A.update(g.index, 2); } return g; };
export const gpuOnly = n => { n.value.own = true; once(n.value); R3.r._attributes.update(n.value, 3); return n; };      // a storage buffer that only shaders read after its first upload
const lean = o => { const g = o.geometry; if (!g || g.lean) return; g.lean = true; if (!g.boundingSphere) g.computeBoundingSphere(); for (const a of [...Object.values(g.attributes), g.index]) if (a) { const b = a.data || a; if (b.usage === THREE.StaticDrawUsage && !b.once) once(b); } };
let hold = 0; export const refresh = (n = 3) => { hold = n; };      // after a resize or a new environment map: rebind everything for a few frames
export function settle(scene) {                                     // call once per frame before drawing
  scene.matrixWorldAutoUpdate = false; const on = hold <= 0; if (hold > 0) hold--;
  for (const g of scene.children) if (!g.name) { if (g.geometry?.attributes.cid) lean(g); } else if (g.name !== 'cars' && g.name !== 'contacts' && g.name !== 'grass' && g.name !== 'crops' && g.name !== 'skids' && g.name !== 'trees') { if (g.isMesh) g.static = on && !g.geometry.isInstancedBufferGeometry; else for (const o of g.children) { const k = o.userData.dirty || 0; if (k) o.userData.dirty = k - 1; o.static = on && !k; lean(o); } }
}
// Shadow cascades: the two near ones follow every frame, the far ones take turns unless the view has moved a lot.
const AD = new THREE.Vector3(), AX = new THREE.Vector3(), AY = new THREE.Vector3();
export class Cascades extends CSMShadowNode {
  updateBefore(f) {
    const L = this.lights, c = this.camera, n = this.n = (this.n || 0) + 1, keep = this.keep ||= [], e = c.matrixWorld.elements;
    super.updateBefore(f);
    // CSMShadowNode lines the texels up from the middle of the map. The sun creeps on with every picture, so 5 km out that grid slid by a random part of a texel each time and every shadow edge shivered: line them up from a point close by
    const K = 64, ax = Math.round(c.position.x / K) * K, ay = Math.round(c.position.y / K) * K, az = Math.round(c.position.z / K) * K;
    for (const l of L) { const q = l.shadow.camera, t = (q.right - q.left) / l.shadow.mapSize.width, d = AD.subVectors(l.target.position, l.position).normalize(); AX.set(0, 1, 0).cross(d).normalize(); AY.crossVectors(d, AX); for (const v of [AX, AY]) { const s = ((l.position.x - ax) * v.x + (l.position.y - ay) * v.y + (l.position.z - az) * v.z) / t, m = (Math.round(s) - s) * t; l.position.addScaledVector(v, m); l.target.position.addScaledVector(v, m); } l.updateMatrixWorld(); l.target.updateMatrixWorld(); }
    for (let i = 0; i < L.length; i++) {
      const l = L[i], every = QL.turns[i] || 1, pad = i > 1 || every > 1 ? 1.18 : 1, sc = l.shadow.camera;      // the far layers are drawn a little wider, so a turning view can wait for its turn
      if (pad > 1 && l.padded !== sc.right) { sc.left *= pad; sc.right *= pad; sc.top *= pad; sc.bottom *= pad; sc.updateProjectionMatrix(); l.padded = sc.right; keep[i] = null; } l.shadow.autoUpdate = false;
      const kk = keep[i], turned = !kk || n - kk.n > 1 && (kk.d.x * -e[8] + kk.d.y * -e[9] + kk.d.z * -e[10] < (i === 2 ? .991 : .985) || kk.p.distanceTo(c.position) > (i === 2 ? 5 : 16));
      if (every === 1 || i > 1 && turned || i < 2 && !kk || n - kk.n >= every && n % every === [0, 1, 0, 2][i] % every) { l.shadow.needsUpdate = true; keep[i] = { n, d: new THREE.Vector3(-e[8], -e[9], -e[10]), p: c.position.clone(), a: l.position.clone(), t: l.target.position.clone() }; }
      else { l.position.copy(kk.a); l.target.position.copy(kk.t); l.updateMatrixWorld(); l.target.updateMatrixWorld(); }
    }
  }
}

// ---- meshes that come and go. Making a buffer already filled can stop Chrome for a third of a second while its graphics process finds the memory, and a mesh made anew each time leaves
// garbage on both sides. So: buffers from a pool, written a slice per frame, and handed back when the mesh goes.
export const pool = { idle: [], bytes: 0, held: 0 }; const VERT = 1, INDEX = 2, SLICE = 393216, SPARE = 24e6;
function lend(size, kind) {
  let best = -1; for (let i = 0; i < pool.idle.length; i++) { const b = pool.idle[i]; if (b.kind === kind && b.size >= size && b.size <= size * 1.6 + 65536 && (best < 0 || b.size < pool.idle[best].size)) best = i; }
  if (best >= 0) { const b = pool.idle.splice(best, 1)[0]; pool.held -= b.size; return b; }
  const n = Math.ceil(size * 1.08 / 4096) * 4096, b = R3.r.backend.device.createBuffer({ size: n, usage: (kind === INDEX ? GPUBufferUsage.INDEX : GPUBufferUsage.VERTEX) | GPUBufferUsage.COPY_DST | GPUBufferUsage.COPY_SRC }); b.kind = kind; pool.bytes += n; return b;
}
const giveBack = b => { pool.idle.push(b); pool.held += b.size; while (pool.held > SPARE) { const o = pool.idle.shift(); pool.held -= o.size; pool.bytes -= o.size; o.destroy(); } };
// queue.writeBuffer waits when the graphics process is behind (0.4 MB once took 70 ms), so slices travel in buffers that were mapped beforehand: filling those is a plain copy.
// None free: come back next frame.
const trays = []; let made = 0, dry = 0; export const traySize = () => made * SLICE;
// six do while the graphics process is two or three pictures behind; when it is further behind they all wait there, so a few more are made
const tray = () => { if (trays.length) { dry = 0; return trays.pop(); } if (made < 6 || made < 16 && ++dry > 8) { dry = 0; made++; const b = R3.r.backend.device.createBuffer({ size: SLICE, usage: GPUBufferUsage.MAP_WRITE | GPUBufferUsage.COPY_SRC, mappedAtCreation: true }); return { b, m: b.getMappedRange() }; } return null; };
const sendTray = (t, to, at, n) => { t.b.unmap(); const c = R3.r.backend.device.createCommandEncoder(); c.copyBufferToBuffer(t.b, 0, to, at, n); R3.r.backend.device.queue.submit([c.finish()]); t.b.mapAsync(GPUMapMode.WRITE).then(() => { t.m = t.b.getMappedRange(); trays.push(t); }, () => { made--; }); };
// numbers on their way into buffers that exist already: add() what goes where, step() sends one tray full and says whether all is gone. The arrays must stay as they are until then
export class Mail {
  constructor() { this.q = []; this.now = false; }
  add(buf, at, a, bytes) { if (bytes) this.q.push({ buf, at, a: new Uint8Array(a.buffer, a.byteOffset, bytes), o: 0 }); }
  clear() { this.q.length = 0; }
  step() {
    const { q } = this, D = R3.r.backend.device; if (!q.length) return true; if (this.now) { for (const e of q) { const n = e.a.length; D.queue.writeBuffer(e.buf, e.at, e.a, 0, n & ~3); if (n & 3) throw new Error('odd length'); } q.length = 0; return true; }
    const t = tray(); if (!t) return false; const m = new Uint8Array(t.m), L = []; let o = 0; while (q.length && o < SLICE) { const e = q[0], n = Math.min(e.a.length - e.o, SLICE - o) & ~3; if (!n) break; m.set(e.a.subarray(e.o, e.o + n), o); L.push([e.buf, o, e.at + e.o, n]); o += n; e.o += n; if (e.o >= e.a.length) q.shift(); }
    t.b.unmap(); const c = D.createCommandEncoder(); for (const [b, s, d, n] of L) c.copyBufferToBuffer(t.b, s, b, d, n); D.queue.submit([c.finish()]); t.b.mapAsync(GPUMapMode.WRITE).then(() => { t.m = t.b.getMappedRange(); trays.push(t); }, () => { made--; }); return !q.length;
  }
}
const pad = new Int8Array(SLICE);
export class Feed {
  // nv vertices and ni indices from arrays that may be longer; normals three or four to a vertex. The arrays must stay as they are until step() says it is done
  constructor(P, N, U, C, I, nv, ni) {
    const g = this.g = new THREE.BufferGeometry(), be = R3.r.backend; this.parts = []; this.k = this.at = 0; this.lo = [1e9, 1e9, 1e9]; this.hi = [-1e9, -1e9, -1e9]; this.n4 = N.length / P.length > 1.2;
    const put = (T, w, norm, src, n, z, kind) => { const a = new THREE.BufferAttribute(new T(0), w, norm); a.count = n; a.once = true; const b = lend(n * z + 3 & ~3, kind); be.get(a).buffer = b; R3.r._attributes.update(a, kind); this.parts.push({ a, b, src, n, z, w }); return a; };
    g.setAttribute('position', put(Float32Array, 3, false, P, nv, 12, VERT)); g.setAttribute('normal', put(Int8Array, 4, true, N, nv, 4, VERT)); g.setAttribute('bU', put(Float16Array, 4, false, U, nv, 8, VERT)); g.setAttribute('bC', put(Float16Array, 4, false, C, nv, 8, VERT));
    const s = nv < 65535; g.setIndex(put(s ? Uint16Array : Uint32Array, 1, false, I, ni, s ? 2 : 4, INDEX)); g.lean = true; g.userData.pooled = this.parts.map(p => [p.a, p.b]);
  }
  // writes up to `bytes`; true when everything is over there
  step(bytes = 0) {
    const q = R3.r.backend.device.queue, soft = !bytes; let t = null; if (soft) { bytes = SLICE; if (this.k < 5 && !(t = tray())) return false; }
    while (this.k < 5 && bytes > 0) {
      const p = this.parts[this.k], n = Math.min(p.n - this.at, Math.max(4, Math.min(bytes, SLICE) / p.z & ~3)), o = this.at; let d;
      if (this.k === 0) { d = p.src.subarray(o * 3, (o + n) * 3); const { lo, hi } = this; for (let i = 0; i < d.length; i += 3) for (let k = 0; k < 3; k++) { const v = d[i + k]; if (v < lo[k]) lo[k] = v; if (v > hi[k]) hi[k] = v; } }
      else if (this.k === 1 && !this.n4) { for (let i = 0; i < n; i++) for (let k = 0; k < 3; k++) pad[i * 4 + k] = p.src[(o + i) * 3 + k]; d = pad.subarray(0, n * 4); }
      else if (this.k === 4) { const m = n + (n & 1 && p.z === 2 ? 1 : 0); d = p.z === 2 ? new Uint16Array(pad.buffer, 0, m) : p.src.subarray(o, o + n); if (p.z === 2) { for (let i = 0; i < n; i++) d[i] = p.src[o + i]; if (m > n) d[n] = 0; } }
      else d = p.src.subarray(o * p.w, (o + n) * p.w);
      if (n) { if (soft) { new Uint8Array(t.m).set(new Uint8Array(d.buffer, d.byteOffset, d.byteLength)); sendTray(t, p.b, o * p.z, d.byteLength); bytes = 0; } else q.writeBuffer(p.b, o * p.z, d); } else if (soft) { trays.push(t); bytes = 0; } bytes -= n * p.z; this.at += n; if (this.at >= p.n) { this.k++; this.at = 0; p.src = null; }
    }
    if (this.k < 5) return false; const { lo, hi } = this; this.g.boundingSphere = new THREE.Sphere(new THREE.Vector3((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, (lo[2] + hi[2]) / 2), Math.hypot(hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2]) / 2); return true;
  }
}
const NOTHING = { destroy() {} };
export function retire(g) { for (const [a, b] of g.userData.pooled || []) { R3.r.backend.get(a).buffer = NOTHING; giveBack(b); } g.userData.pooled = null; g.dispose(); }
