// Vehicle models and their instanced renderer. One storage record per vehicle; wheels spin and steer in the vertex shader.
import { THREE, gz, U, S, clamp, PHONE, bitmap, squeeze, drop } from './core.js';
import { Fn, vec2, vec3, vec4, float, int, uint, attribute, storage, texture, varying, mix, smoothstep, select, step, max, min, abs, fract, sin, cos, normalize, dot, pow, cross, cameraViewMatrix, positionWorld, mrt, If, mx_noise_float, length } from 'three/tsl';
import { uniform, uniformArray, shed } from './fast.js';
export const MAXV = 640, REC = 9, data = new Float32Array(MAXV * REC * 4), M = new Map();
const buf = new THREE.StorageBufferAttribute(data, 4), rec = storage(buf, 'vec4', MAXV * REC).toReadOnly();
export const VP = { cur: uniform(new THREE.Matrix4()), prev: uniform(new THREE.Matrix4()) };   // unjittered view-projection, for motion vectors
let scene; const slots = [], free = []; for (let i = MAXV - 1; i >= 0; i--) free.push(i);
export const LIT = { head: 1, brake: 2, left: 4, right: 8, siren: 16, reverse: 32 };
export async function loadModel(name) {
  if (M.has(name)) return M.get(name); const pr = (async () => {
    const b = await gz(`cars/${name}.bin`), dv = new DataView(b), n = dv.getUint32(0, true), h = JSON.parse(new TextDecoder().decode(new Uint8Array(b, 4, n))), o = 4 + n, nv = h.nv, src = new Uint8Array(b, o, nv * 20), idx = new Uint32Array(b.slice(o + nv * 20));
    // three needs 4-byte aligned attributes: repack to float position plus byte quads
    const P = new Float32Array(nv * 3), A = new Uint8Array(nv * 4), N = new Int8Array(nv * 4), Cc = new Uint8Array(nv * 4), T = new Uint16Array(nv * 2), d2 = new DataView(b, o);
    for (let i = 0; i < nv; i++) { const q = i * 20; for (let k = 0; k < 3; k++) { P[i * 3 + k] = d2.getInt16(q + k * 2, true) * h.s; N[i * 4 + k] = d2.getInt8(q + 8 + k); Cc[i * 4 + k] = src[q + 12 + k]; } A[i * 4] = src[q + 6]; A[i * 4 + 1] = src[q + 7]; A[i * 4 + 2] = src[q + 11]; A[i * 4 + 3] = src[q + 15]; T[i * 2] = d2.getUint16(q + 16, true); T[i * 2 + 1] = d2.getUint16(q + 18, true); }
    const at = { position: new THREE.BufferAttribute(P, 3), normal: new THREE.BufferAttribute(N, 4, true), vA: new THREE.BufferAttribute(A, 4), vC: new THREE.BufferAttribute(Cc, 4, true), vT: new THREE.BufferAttribute(T, 2, true) }, ix = new THREE.BufferAttribute(idx, 1); if (PHONE) { Object.values(at).forEach(shed); shed(ix); drop(b); }
    let tex = null; if (h.tex) tex = PHONE ? squeeze(await bitmap(`cars/${name}.webp`), { srgb: true }) : null; if (h.tex && !tex) { tex = await new THREE.TextureLoader().loadAsync(`cars/${name}.webp`); tex.colorSpace = THREE.SRGBColorSpace; tex.flipY = false; tex.anisotropy = 8; tex.generateMipmaps = true; tex.minFilter = THREE.LinearMipmapLinearFilter; }
    const m = { name, h, lods: [], tex, mats: mkMats(h, tex) }; let zz = 0;
    for (const [l, seg] of h.lods.entries()) { const ids = new THREE.InstancedBufferAttribute(new Uint32Array(96), 1); ids.gpuType = THREE.IntType; ids.setUsage(THREE.DynamicDrawUsage); const L = { ids, n: 0, mesh: [] }; seg.forEach(([a, c], k) => { if (!c) return; const g = new THREE.InstancedBufferGeometry(); for (const q in at) g.setAttribute(q, at[q]); g.setIndex(ix); g.setAttribute('cid', ids); g.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 1e9); g.setDrawRange(a, c); g.instanceCount = 0; const o = new THREE.Mesh(g, m.mats[k]); o.frustumCulled = false; o.visible = false; o.castShadow = !k; o.receiveShadow = !k; o.renderOrder = k ? 5 : 0; o.matrixAutoUpdate = false; scene.add(o); L.mesh.push(o); }); m.lods.push(L); }
    return m; })(); M.set(name, pr); const m = await pr; M.set(name, m); return m;
}
function mkMats(h, tex) {
  const nw = Math.max(1, h.wheels.length), W = uniformArray([...Array(nw)].map((_, i) => new THREE.Vector4(...(h.wheels[i] || [0, 0, 0, 1]).slice(0, 4))), 'vec4'), zf = Math.min(0, ...h.wheels.map(w => w[2])) * .55, ax = uniformArray([...Array(nw)].map((_, i) => { const w = h.wheels[i] || [0, 0, 0]; return new THREE.Vector4(w[2] < zf ? 1 : 0, (w[2] < 0 ? 0 : 2) + (w[0] > 0 ? 1 : 0), 0, 0); }), 'vec4');
  const mk = glass => {
    const m = glass ? new THREE.MeshPhysicalNodeMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide }) : new THREE.MeshPhysicalNodeMaterial({ side: THREE.DoubleSide }), A = attribute('vA', 'uvec4'), id = attribute('cid', 'uint').toInt(), R = k => rec.element(id.mul(REC).add(k)), p0 = attribute('position', 'vec3'), n0 = attribute('normal', 'vec4').xyz, part = A.x.toInt(), isW = part.greaterThan(0).and(part.lessThanEqual(nw)), wi = max(part.sub(1), 0).min(nw - 1), w = W.element(wi), a = ax.element(wi), st = R(7), sus = R(8);
    const roll = (v, spin, steer) => { const s = sin(spin), c = cos(spin), q = vec3(v.x, v.y.mul(c).sub(v.z.mul(s)), v.y.mul(s).add(v.z.mul(c))), t = steer.mul(a.x), ss = sin(t), cc = cos(t); return vec3(q.x.mul(cc).add(q.z.mul(ss)), q.y, q.z.mul(cc).sub(q.x.mul(ss))); }, up = select(a.y.lessThan(.5), sus.x, select(a.y.lessThan(1.5), sus.y, select(a.y.lessThan(2.5), sus.z, sus.w)));
    const loc = spin => select(isW, roll(p0.sub(w.xyz), spin.div(max(w.w, .1)), st.y).add(w.xyz).add(vec3(0, up, 0)), p0), app = (v, k, t) => vec3(dot(R(k).xyz, v).add(R(k).w.mul(t)), dot(R(k + 1).xyz, v).add(R(k + 1).w.mul(t)), dot(R(k + 2).xyz, v).add(R(k + 2).w.mul(t)));
    const lp = loc(st.x), wp = app(lp, 0, 1); m.positionNode = wp; const nl = select(isW, roll(n0, st.x.div(max(w.w, .1)), st.y), n0), nW = varying(app(nl, 0, 0)), c1 = varying(VP.cur.mul(vec4(wp, 1))), c0 = varying(VP.prev.mul(vec4(app(loc(st.z), 3, 1), 1)));
    m.mrtNode = mrt({ velocity: vec4(c1.xy.div(c1.w).sub(c0.xy.div(c0.w)).mul(vec2(.5, -.5)), 0, 1) });
    m.normalNode = Fn(() => { const n = normalize(nW), v = normalize(U.cam.sub(positionWorld)); return cameraViewMatrix.mul(vec4(select(dot(n, v).lessThan(-.15), n.negate(), n), 0)).xyz.normalize(); })(); m.clearcoatNormalNode = m.normalNode;
    const kf = varying(A.y.toFloat()), mr = varying(vec2(A.z.toFloat(), A.w.toFloat()).div(255)), vc = attribute('vC', 'vec4').rgb, lin = pow(vc, vec3(2.2)), inf = varying(R(6)), lpv = varying(p0), textured = kf.greaterThan(15.5), k = kf.mod(16).add(.5).floor(), is = v => k.sub(v).abs().lessThan(.5), base = varying(lin).toVar(); const tc = tex ? texture(tex, attribute('vT', 'vec2')).rgb : vec3(1);
    const fl = inf.w, bit = b => step(.5, fract(fl.div(b * 2).floor().mul(0).add(fl.div(b)).floor().mul(.5))), front = lpv.z.lessThan(0);
    if (glass) { const v = normalize(U.cam.sub(positionWorld)), f = pow(float(1).sub(abs(dot(normalize(nW), v))), 4); m.colorNode = vec4(.012, .015, .016, 1); m.opacityNode = mix(float(.42), float(.97), f); m.roughnessNode = float(.03); m.metalnessNode = float(0); m.ior = 1.55; m.envMapIntensity = 1.6; return m; }
    const dirt = mx_noise_float(lpv.mul(vec3(2.1, 3.3, 1.7))).mul(.5).add(.5).mul(smoothstep(.75, .1, lpv.y)).mul(.22);
    const col = select(textured, tc.mul(select(is(1), inf.rgb, vec3(1))), select(is(1), inf.rgb, base)); m.colorNode = vec4(mix(col, vec3(.16, .135, .10), dirt.mul(select(is(3), float(0), float(1)))), 1);
    m.roughnessNode = select(is(1), float(.42), select(is(7), float(.92), mr.y)).add(dirt.mul(.6)).min(1); m.metalnessNode = select(is(1), float(.35), mr.x); m.clearcoatNode = select(is(1), float(1), float(0)).mul(dirt.mul(2.4).oneMinus()); m.clearcoatRoughnessNode = float(.04).add(dirt.mul(.5));
    const hd = bit(LIT.head), br = bit(LIT.brake), bl = step(.5, fract(U.time.mul(1.45))).mul(select(lpv.x.lessThan(0), bit(LIT.left), bit(LIT.right))), rearRed = lpv.z.greaterThan(0);
    m.emissiveNode = select(is(4), select(front, vec3(1, .93, .8).mul(hd.mul(U.night.mul(26).add(5)).add(.02)), vec3(0)), select(is(5), vec3(1, .035, .02).mul(br.mul(3.2).add(hd.mul(mix(float(1.2), float(.35), U.night)))), select(is(6), vec3(1, .32, .02).mul(bl.mul(8)), vec3(0))));
    return m;
  }; return [mk(false), mk(true)];
}
const m4 = new THREE.Matrix4(), one = new THREE.Vector3(1, 1, 1);
// a drawable vehicle: set pos/quat etc, then draw() collects it for this frame
export class Body {
  constructor(name, color = 0x888888) { this.name = name; this.pos = new THREE.Vector3(); this.quat = new THREE.Quaternion(); this.color = new THREE.Color(color); this.spin = 0; this.steer = 0; this.sus = [0, 0, 0, 0]; this.lit = 0; this.id = free.pop(); this.fresh = true; this.model = null; slots[this.id] = this; const m = M.get(name); if (m && m.h) this.model = m; else loadModel(name).then(m => this.model = m); }
  free() { if (slots[this.id] === this) { slots[this.id] = null; free.push(this.id); } this.dead = true; }
}
export function initCars(sc) { scene = sc; }
export const bodies = () => slots;
const fr = new THREE.Frustum(), sp = new THREE.Sphere();
export function drawCars(cam, viewProj) {
  fr.setFromProjectionMatrix(m4.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse), cam.coordinateSystem, cam.reversedDepth); const used = []; let hiId = 0;
  for (const m of M.values()) if (m.lods) for (const l of m.lods) l.n = 0;
  for (const b of slots) {
    if (!b || !b.model || b.hidden) continue; const o = b.id * REC * 4, e = m4.compose(b.pos, b.quat, one).elements; hiId = Math.max(hiId, b.id);
    if (!b.fresh) for (let i = 0; i < 12; i++) data[o + 12 + i] = data[o + i]; const ps = b.fresh ? b.spin : data[o + 28];
    for (let r = 0; r < 3; r++) { data[o + r * 4] = e[r]; data[o + r * 4 + 1] = e[4 + r]; data[o + r * 4 + 2] = e[8 + r]; data[o + r * 4 + 3] = e[12 + r]; } if (b.fresh) { for (let i = 0; i < 12; i++) data[o + 12 + i] = data[o + i]; b.fresh = false; }
    data[o + 24] = b.color.r; data[o + 25] = b.color.g; data[o + 26] = b.color.b; data[o + 27] = b.lit; data[o + 28] = b.spin; data[o + 29] = b.steer; data[o + 30] = ps; data[o + 31] = 0; for (let i = 0; i < 4; i++) data[o + 32 + i] = b.sus[i];
    const d = b.pos.distanceTo(cam.position), H = b.model.h, R = Math.max(H.hi[2], -H.lo[2]) + 1; if (d > 1400) continue; if (d > 60) { sp.center.copy(b.pos); sp.radius = R + 6; if (!fr.intersectsSphere(sp)) continue; }
    const z = cam.zoomK || 1, l = b.lod ?? (d * z < (PHONE ? 7 : b.lot ? 11 : 26) ? 0 : d * z < (PHONE ? 26 : b.lot ? 36 : 110) ? 1 : 2), L = b.model.lods[l]; if (L.n < 96) L.ids.array[L.n++] = b.id;
  }
  buf.needsUpdate = true; for (const m of M.values()) if (m.lods) for (const l of m.lods) { if (l.n) l.ids.needsUpdate = true; for (const o of l.mesh) { o.visible = l.n > 0; o.geometry.instanceCount = l.n; } }
}
