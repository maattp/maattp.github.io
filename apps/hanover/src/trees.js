// 1.9 million surveyed trees. Models grown offline (tools/hanover/grow_trees.py) are thinned continuously with distance, then handed over to
// octahedral impostors baked at boot from the same models. One compute pass sorts every tree into indirect draws for the view and for each shadow cascade.
import { watch } from './counts.js';
import { hidden } from './occ.js';
import { QL } from './quality.js';
import { Q, THREE, gz, U, HALF, SIZE, SIZEZ, clamp, bitmap, PHONE, LEAN, free, squeeze, Grow, attr, indexOf, drop } from './core.js';
import { height, klass, pavedAt } from './ground.js';
import { VP } from './cars.js';
import { cloudShadow } from './clouds.js';
import { Fn, vec2, vec3, vec4, float, int, uint, attribute, instancedArray, storage, instanceIndex, positionGeometry, texture, textureLoad, ivec2, varying, mix, smoothstep, abs, fract, floor, step, max, min, select, length, dot, cross, normalize, sin, cos, cameraViewMatrix, atomicAdd, atomicStore, atomicLoad, If, Discard, mrt, interleavedGradientNoise, screenCoordinate, clamp as tcl, pow, exp, normalView, diffuseColor, positionViewDirection, positionWorld, uv, output, outputStruct, property } from 'three/tsl';
import { uniform, uniformArray, gpuOnly, send } from './fast.js';
export const T = { cells: null, X: null, Z: null, H: null, R: null, ty: null, sd: null, n: 0, CN: SIZE / 256, CZ: SIZEZ / 256, extra: null, pos: null };
export async function loadTrees() {
  const [b, p, lc, ln, bc, bn] = await Promise.all([gz('data/trees.bin'), gz('data/plants.bin'), ...['leafc', 'leafn', 'barkc', 'barkn'].map(n => bitmap(`tex/${n}.webp`))]), c = T.CN * T.CZ, cnt = new Uint32Array(b, 0, c); let n = 0; T.cells = new Uint32Array(c + 1);
  for (let i = 0; i < c; i++) { T.cells[i] = n; n += cnt[i]; } T.cells[c] = n; T.n = n;
  const a = k => new Uint8Array(b, c * 4 + k * n, n); T.X = a(0); T.Z = a(1); T.H = a(2); T.R = a(3); T.ty = a(4); T.sd = a(5); A.raw = p; A.img = { lc, ln, bc, bn };
}
const A = {};                                // assets between load and build
// trees whose trunk is within reach of a point, for collisions: calls f(x, z, trunkRadius)
export function trunks(x, z, reach, f) {
  if (T.extra) for (let i = Math.floor((x - reach) / 32); i <= Math.floor((x + reach) / 32); i++) for (let j = Math.floor((z - reach) / 32); j <= Math.floor((z + reach) / 32); j++) for (const p of T.extra.get(i * 4096 + j) || []) if (Math.abs(p[0] - x) < reach && Math.abs(p[1] - z) < reach) f(p[0], p[1], p[2]);
  const P = T.pos, q = reach + 4, u = 272 / 65535; if (!P) return;      // a trunk may stand a little outside the cell that lists it
  for (let cz = Math.floor((z - q + HALF) / 256); cz <= Math.floor((z + q + HALF) / 256); cz++) for (let cx = Math.floor((x - q + HALF) / 256); cx <= Math.floor((x + q + HALF) / 256); cx++) { if (cx < 0 || cz < 0 || cx >= T.CN || cz >= T.CZ) continue; const c = cz * T.CN + cx, x0 = cx * 256 - HALF - 8 - x, z0 = cz * 256 - HALF - 8 - z; for (let i = T.cells[c]; i < T.cells[c + 1]; i++) { const dx = P[i * 2] * u + x0; if (dx > reach || dx < -reach) continue; const dz = P[i * 2 + 1] * u + z0; if (dz > reach || dz < -reach || T.H[i] < 18) continue; f(dx + x, dz + z, clamp(T.H[i] * .2 * .0135, .06, .42), true); } }
}
// ------------------------------------------------------------ which model stands where
const MAPLE = [0, 1, 22], TINTS = [[1, 1, 1], [.62, .13, .62], [.86, 1.02, 1.5], [1.18, 1.10, .92], [1.16, 1.12, .62], [.84, .92, .86], [1.06, .98, .80], [1, 1, 1]];
export const h1 = (x, z) => { const s = Math.sin(x * 127.1 + z * 311.7) * 43758.5453; return s - Math.floor(s); };
const near = (x, z, r, f) => f(klass(x + r, z)) || f(klass(x - r, z)) || f(klass(x, z + r)) || f(klass(x, z - r)), WET = k => k === 2 || k === 3 || k === 12, TOWN = k => k === 9 || k === 11, OPEN = k => k !== 1 && k !== 3;
// share, model + tint * 256, share, model ...: which kinds stand in each sort of place. The evergreen of this country is the eastern white cedar (14, 15): swamps, river banks, fencerows, old pasture. Spruce is planted: a few plantations, yards
const PK = [[.75, 14, .25, 16], [.80, 15, .13, 19, .07, 17], [.58, 18, .20, 17, .22, 15], [.93, 15, .07, 18], [.85, 17, .15, 18], [.62, 15, .14, 17, .18, 18, .06, 16], [.45, 12, .30, 13, .25, 11], [.7, 11, .3, 12], [.42, 11, .24, 8, .22, 7, .12, 10], [.34, 4, .20, 5, .16, 20, .12, 8, .18, 9], [.62, 7, .24, 8, .14, 2], [.30, 0, .22, 1, .16, 22, .12, 6, .10, 5, .10, 23], [.60, 2, .18, 3, .09, 6, .07, 23, .03, 20, .03, 5], [.30, 2, .26, 3, .17, 23, .13, 6, .08, 5, .06, 20], [.8, 14, .2, 16], [.30, 16, .22, 528, .30, 14, .12, 18, .06, 529], [.18, 16, .04, 528, .68, 14, .10, 18], [.72, 12, .14, 13, .14, 268], [.62, 12, .25, 13, .13, 10], [.30, 10, .10, 1546, .34, 11, .10, 267, .16, 12], [.42, 9, .24, 4, .14, 5, .12, 8, .08, 20], [.26, 11, .10, 267, .18, 8, .18, 22, .08, 278, .12, 1029, .08, 7], [.20, 0, .16, 1, .13, 22, .08, 256, .16, 772, .10, 6, .08, 1029, .06, 8, .03, 9], [.24, 0, .20, 1, .14, 22, .12, 6, .11, 5, .06, 20, .07, 4, .06, 23]];
const pick = (a, q) => { let i = 0; for (; i < a.length - 2; i += 2) { if (q < a[i]) break; q -= a[i]; } return a[i + 1]; };
// where the spruces of the block really were planted; the evergreens of its bush are nearly all cedar
const PLANTED = [[4638, 2096, 4830, 2246], [6210, 715, 6290, 796], [4880, 1866, 4934, 1882]];
function choose(i, x, z) {                   // model + tint * 256
  if (T.ty[i] >> 2) { let m = (T.ty[i] >> 2 & 31) - 1; if (m > 15 && m < 19 && T.ty[i] & 2 && !PLANTED.some(b => x > b[0] && z > b[1] && x < b[2] && z < b[3])) { const h = T.H[i] * .2, u = h1(T.sd[i] + x * .013, z * .017); if (m === 16 ? h < 12 && u < .7 : m === 17 ? u < (h < 17.5 ? .95 : .65) : h < 17.5 && u < .5) m = m === 16 ? 14 : 15; } return T.ty[i] >> 7 ? m | (m > 13 ? 512 : 256) : m; }      // the block says which kind it is (block.js)
  const own = T.own?.(x, z, T.H[i] * .2, T.sd[i]); if (own !== undefined) return own;
  const wood = T.ty[i] & 2, sd = T.sd[i], H = T.H[i] * .2, r = h1(sd + x * .013, z * .017 + sd * 1.7), con = (T.ty[i] & 1) && (wood || (sd * 7 & 255) < (TOWN(klass(x, z)) ? 105 : 150)), g = h1(Math.floor(x / 70), Math.floor(z / 70));
  if (wood) {
    const wet = klass(x, z) === 3 || near(x, z, 14, WET), edge = near(x, z, 9, OPEN);
    if (con) { if (H < 5) return pick(PK[0], r); if (wet) return pick(PK[1], r); if (H > 18) return pick(PK[2], r); return g < .60 ? pick(PK[3], r) : g < .72 ? pick(PK[4], r) : pick(PK[5], r); }
    if (H < 5) return edge ? pick(PK[6], r) : pick(PK[7], r);
    if (H < 11) return pick(PK[8], r);
    if (wet) return pick(PK[9], r);
    if (g < .16) return pick(PK[10], r);
    if (edge) return pick(PK[11], r);
    return g < .62 ? pick(PK[12], r) : pick(PK[13], r);
  }
  const town = TOWN(klass(x, z)) || near(x, z, 16, TOWN);
  if (con) return H < 3.4 ? pick(PK[14], r) : town ? pick(PK[15], r) : pick(PK[16], r);
  if (H < 3.2) return town ? pick(PK[17], r) : pick(PK[18], r);
  if (H < 6.5) return pick(PK[19], r);
  if (!town && near(x, z, 12, WET)) return pick(PK[20], r);
  if (town) return H < 10 ? pick(PK[21], r) : pick(PK[22], r);
  return pick(PK[23], r);
}
// ------------------------------------------------------------ leaf light: wrapped diffuse, light through the blade, a little wax. No grazing sheen, which is what washed crowns white
class LeafLight extends THREE.LightingModel {
  constructor(m) { super(); this.m = m; }
  direct({ lightDirection: L, lightColor, reflectedLight }) {
    const m = this.m, nl = dot(normalView, L), V = positionViewDirection, thru = max(nl.negate().mul(.8).add(.2), 0), fwd = pow(max(dot(V.negate(), L), 0), 5), hv = normalize(L.add(V)), sp = pow(max(dot(m.leafN || normalView, hv), 0), mix(float(18), float(60), U.wet)).mul(mix(float(.045), float(.30), U.wet)).mul(max(nl, 0)).mul(m.gloss ?? 1);
    reflectedLight.directDiffuse.addAssign(lightColor.mul(diffuseColor.rgb.mul(max(nl.mul(.80).add(.20), 0)).add(m.trans.mul(thru.mul(.55).add(fwd.mul(.95))))).mul(1 / Math.PI)); reflectedLight.directSpecular.addAssign(lightColor.mul(sp).mul(1 / Math.PI));
  }
  indirect({ context }) { const m = this.m, sc = U.sunCol.mul(max(U.sunDir.y, 0).pow(.6)).mul(m.inner); context.reflectedLight.indirectDiffuse.addAssign(context.irradiance.mul(diffuseColor.rgb.add(m.trans.mul(.30))).add(sc.mul(m.trans.mul(.75).add(diffuseColor.rgb.mul(.35)))).mul(m.aoN).mul(1 / Math.PI)); }
}
export class LeafMaterial extends THREE.MeshStandardNodeMaterial { constructor(p, sun = null) { super(p); this.trans = vec3(0); this.aoN = float(1); this.gloss = float(1); this.leafN = null; this.inner = varying(sun || cloudShadow(positionWorld)).mul(.21); } setupLightingModel() { return new LeafLight(this); } }
// wind: gusts roll across the land, crowns lean with them, clusters bob, blades flutter
export const gust = Fn(([p, t]) => { const a = p.x.mul(.021).add(p.z.mul(.013)).sub(t.mul(.62)), b = p.x.mul(-.009).add(p.z.mul(.027)).sub(t.mul(.41)); return sin(a).mul(sin(b.add(1.7))).mul(.5).add(.5).mul(.75).add(.25); });
const WP = () => pow(U.wind, 1.45);
const sway = (p, H, t) => { const g = gust(p, t).mul(WP()), ph = t.mul(float(5.2).div(H.max(3).sqrt())).add(p.x.mul(.7)).add(p.z.mul(.9)); return vec3(g.mul(.55).add(sin(ph).mul(.30).mul(g)), 0, g.mul(.24).add(cos(ph.mul(.83)).mul(.24).mul(g))).mul(H).mul(.0085); };
export const motion = (m, now, was) => { const a = varying(VP.cur.mul(vec4(now, 1))), b = varying(VP.prev.mul(vec4(was, 1))); m.mrtNode = mrt({ velocity: vec4(a.xy.div(a.w).sub(b.xy.div(b.w)).mul(vec2(.5, -.5)), 0, 1) }); };
// ------------------------------------------------------------ models from the grower
function readModels() {
  const n = new DataView(A.raw).getUint32(0, true), head = JSON.parse(new TextDecoder().decode(new Uint8Array(A.raw, 4, n))), o0 = 4 + n; let nc = 0; for (const h of head) nc += h.n;
  const L = { p: new Float32Array(nc * 12), o: new Float32Array(nc * 12), cn: new Int8Array(nc * 16), n: new Int8Array(nc * 16), e: new Int8Array(nc * 16), uv: new Uint16Array(nc * 8), i: new Uint32Array(nc * 6) }, W = { p: new Grow(Float32Array, 3e5), o: new Grow(Float32Array, 3e5), n: new Grow(Int8Array, 4e5), uv: new Grow(Float32Array, 2e5), m: new Grow(Float32Array, 2e5), i: new Grow(Uint32Array, 6e5) }; let c = 0;
  head.forEach((h, k) => {
    let q = o0 + h.at; const N = h.n, i16 = m => { const a = new Int16Array(A.raw, q, m); q += m * 2; return a; }, i8 = m => { const a = new Int8Array(A.raw, q, m); q += m; return a; }, u8 = m => { const a = new Uint8Array(A.raw, q, m); q += m; return a; }, b = i16(N * 3), e = i8(N * 3), nn = i8(N * 3), cn = i8(N * 3); if (q & 1) { q--; q++; }
    const sb = new DataView(A.raw, q, N * 2); q += N * 2; const cell = u8(N), a0 = u8(N), a1 = u8(N); q += (q - (o0 + h.at)) & 1; h.first = c;
    for (let i = 0; i < N; i++, c++) {
      const S = sb.getInt16(i * 2, true) / 1000, E = [0, 1, 2].map(j => e[i * 3 + j] / 127), M = [0, 1, 2].map(j => nn[i * 3 + j] / 127), D = [E[1] * M[2] - E[2] * M[1], E[2] * M[0] - E[0] * M[2], E[0] * M[1] - E[1] * M[0]], flip = i * 7 % 2 ? 1 : -1, cu = (cell[i] & 3) / 4, cv = (cell[i] >> 2) / 4;
      for (let v = 0; v < 4; v++) {
        const s = v === 0 || v === 3 ? -.5 : .5, t = v > 1 ? 1 : 0, w = c * 4 + v; for (let j = 0; j < 3; j++) { L.p[w * 3 + j] = b[i * 3 + j] / 1000; L.o[w * 3 + j] = (D[j] * s + E[j] * t) * S; L.cn[w * 4 + j] = cn[i * 3 + j]; L.n[w * 4 + j] = nn[i * 3 + j]; L.e[w * 4 + j] = e[i * 3 + j]; }
        L.cn[w * 4 + 3] = (t ? a1[i] : a0[i]) >> 1; L.n[w * 4 + 3] = i / N * 127 | 0; L.e[w * 4 + 3] = (i * 73 % 127) * flip; L.uv[w * 2] = (cu + (s * flip + .5) * .25) * 65535; L.uv[w * 2 + 1] = (cv + (1 - t) * .25) * 65535;
      } const z = c * 4; L.i.set([z, z + 1, z + 2, z, z + 2, z + 3], c * 6);
    }
    const ln = new Uint16Array(A.raw.slice(q, q + h.chains * 2)); q += h.chains * 2; const pt = new Int16Array(A.raw.slice(q, q + h.pts * 6)); q += h.pts * 6; const rr = new Uint16Array(A.raw.slice(q, q + h.pts * 2)); q += h.pts * 2; const ao = u8(h.pts); h.wood = [];
    for (const [min, seg, step] of [[0, r => r > .13 ? 14 : r > .06 ? 8 : r > .02 ? 5 : 3, 1], [.024, r => r > .12 ? 7 : r > .05 ? 4 : 3, 1], [.055, r => r > .12 ? 5 : 3, 2]]) {
      const i0 = W.i.length; let at = 0; for (let ci = 0; ci < h.chains; at += ln[ci++]) {
        const n0 = ln[ci], r0 = Math.max(rr[at], rr[at + 1]) / 1e4; if (r0 < min) continue; const sg = seg(r0), idx = []; for (let j = 0; j < n0; j += (j + step < n0 - 1 || j === n0 - 1 ? step : n0 - 1 - j) || 1) idx.push(j); if (idx[idx.length - 1] !== n0 - 1) idx.push(n0 - 1);
        const P = j => new THREE.Vector3(pt[(at + j) * 3] / 1000, pt[(at + j) * 3 + 1] / 1000, pt[(at + j) * 3 + 2] / 1000), X = new THREE.Vector3(), Y = new THREE.Vector3(), t = new THREE.Vector3(); let len = 0, base = -1; X.set(1, 0, 0); const cir = Math.max(1, Math.round(r0 * 6.283 / .55 * 2) / 2);
        idx.forEach((j, z) => {
          const p = P(j), a = P(idx[Math.max(0, z - 1)]), b2 = P(idx[Math.min(idx.length - 1, z + 1)]); t.subVectors(b2, a).normalize(); if (z) len += p.distanceTo(a); X.addScaledVector(t, -X.dot(t)); if (X.lengthSq() < .01) X.set(0, 0, 1).addScaledVector(t, -t.z); X.normalize(); Y.crossVectors(t, X); const r = rr[at + j] / 1e4, b0 = W.p.length / 3, root = j === 0 && p.y < .05 && ci < 9;
          for (let s = 0; s <= sg; s++) { const an = s / sg * 6.2832, fl = root ? 1.12 + .25 * Math.sin(an * 4 + k) : 1, nx = X.x * Math.cos(an) + Y.x * Math.sin(an), ny = X.y * Math.cos(an) + Y.y * Math.sin(an), nz = X.z * Math.cos(an) + Y.z * Math.sin(an); W.p.push(p.x, root ? -.12 : p.y, p.z); W.o.push(nx * r * fl, ny * r * fl, nz * r * fl); W.n.push(nx * 127, ny * 127, nz * 127, ao[at + j] >> 1); W.uv.push(s / sg * cir, len / 1.1 + ci * .37); W.m.push(h.bark, r0 < .02 ? 1 : 0); }
          if (base >= 0) for (let s = 0; s < sg; s++) W.i.push(base + s, b0 + s, base + s + 1, base + s + 1, b0 + s, b0 + s + 1); base = b0;
        });
      } h.wood.push([i0, W.i.length - i0]);
    }
  });
  const g = new THREE.BufferGeometry(), w = new THREE.BufferGeometry(), B = (a, k, z) => new THREE.BufferAttribute(a, k, z);
  g.setAttribute('position', B(L.p, 3)); g.setAttribute('tO', B(L.o, 3)); g.setAttribute('tC', B(L.cn, 4, true)); g.setAttribute('tN', B(L.n, 4, true)); g.setAttribute('tE', B(L.e, 4, true)); g.setAttribute('uv', B(L.uv, 2, true)); g.setIndex(B(L.i, 1));
  w.setIndex(attr(W.i, 1)); w.setAttribute('position', attr(W.p, 3)); w.setAttribute('tO', attr(W.o, 3)); w.setAttribute('tC', attr(W.n, 4, true)); w.setAttribute('uv', attr(W.uv, 2)); w.setAttribute('tM', attr(W.m, 2)); for (const q of [g, w]) for (const a of [...Object.values(q.attributes), q.index]) a.own = true;
  for (const q of [g, w]) { q.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 1e6); send(q); } drop(A.raw); A.raw = null; return { head, leaf: g, wood: w };
}
const AOC = a => pow(a, .7).mul(.85).add(.40).min(1.1);      // light that has bounced through green leaves fills the crown
const K1 = .42, K2 = .13, D0 = PHONE ? 17 : 26, D1 = PHONE ? 40 : 62, D2 = PHONE ? 78 : 118, F = 8, FP = +Q.get('fp') || (LEAN ? 56 : PHONE ? 80 : 96), SSB = PHONE && FP > 48 ? 2 : 4, GX = 6, EXT = 1.3;
// the share of the trees that is drawn at a distance d: deep in a wood a few broader crowns stand for all of them. U.wood is the picture quality
const stay = (wood, d) => select(wood, tcl(U.wood.mul(3200).div(d), U.wood.mul(.16), 1), tcl(U.wood.mul(5200).div(d), U.wood.mul(.3), 1)), stay1 = (wood, d) => select(wood, tcl(float(3200).div(d), .16, 1), tcl(float(5200).div(d), .3, 1));
const HOLD = +(Q.get('hold') ?? 30);      // pictures a tree is still drawn after it was last seen: swaying leaves in front hide it and show it again, and it would blink. bC holds that picture's number (whole part) and the cloud shadow (the rest)
const thin = d => { const a = smoothstep(D0 * .5, D0 * .97, d), b = smoothstep(D0 * 1.05, D1 * .97, d), c = smoothstep(D1 * 1.05, D2 * .9, d); return mix(mix(mix(float(1.2), float(K1), a), float(K2), b), float(K2 * .72), c); };   // share of the cards still shown at a distance
const frameDir = Fn(([f]) => { const e = f.div(F - 1).mul(2).sub(1), p = vec2(e.x.add(e.y), e.x.sub(e.y)).mul(.5), y = float(1).sub(abs(p.x)).sub(abs(p.y)); return normalize(vec3(p.x, max(y, 0), p.y)); });
const basis = d => { const up = select(abs(d.y).greaterThan(.999), vec3(0, 0, 1), vec3(0, 1, 0)), rt = normalize(cross(up, d)); return [rt, cross(d, rt)]; };
const oct = n => { const s = abs(n.x).add(abs(n.y)).add(abs(n.z)), p = n.xy.div(s), q = vec2(float(1).sub(abs(p.y)).mul(select(p.x.greaterThanEqual(0), 1, -1)), float(1).sub(abs(p.x)).mul(select(p.y.greaterThanEqual(0), 1, -1))); return select(n.z.greaterThanEqual(0), p, q).mul(.5).add(.5); };
const unoct = e => { const f = e.mul(2).sub(1), z = float(1).sub(abs(f.x)).sub(abs(f.y)), t = max(z.negate(), 0); return normalize(vec3(f.x.add(select(f.x.greaterThanEqual(0), t.negate(), t)), f.y.add(select(f.y.greaterThanEqual(0), t.negate(), t)), z)); };
export const JT = uniform(.06); export const PL = {};                        // shared with grass.js: leaf and bark textures, frustum planes
export async function makeTrees(renderer, scene, shrubs = [], drives = []) {
  const { head, leaf, wood } = readModels(), NM = head.length, tx = (b, srgb, k = 8) => { const z = squeeze(b, { srgb, aniso: k }); if (z) return z; const t = free(new THREE.Texture(b)); t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; t.flipY = false; t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; t.anisotropy = k; t.needsUpdate = true; return t; };
  const stack = (b, srgb) => { const z = squeeze(b, { srgb, w: 512, h: 512, wrap: true, aniso: 8, array: true }); if (z) return z; const S = 512, n = b.height / S, cv = new OffscreenCanvas(S, b.height), g = cv.getContext('2d', { willReadFrequently: true }); g.drawImage(b, 0, 0); const t = free(new THREE.DataArrayTexture(new Uint8Array(g.getImageData(0, 0, S, b.height).data.buffer), S, S, n)); t.format = THREE.RGBAFormat; t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.generateMipmaps = true; t.anisotropy = 8; t.needsUpdate = true; return t; };
  const lc = PL.lc = tx(A.img.lc, true), ln = PL.ln = tx(A.img.ln, false, 4), bc = stack(A.img.bc, true), bn = stack(A.img.bn, false), DIM = uniformArray(head.map(h => new THREE.Vector4(h.H, h.R, h.con, h.bark)), 'vec4'), TN = uniformArray(TINTS.map(t => new THREE.Vector3(...t)), 'vec3');
  const tC = attribute('tC', 'vec4'), tN = attribute('tN', 'vec4'), tE = attribute('tE', 'vec4'), tO = attribute('tO', 'vec3');
  // leaf colour: shaded inner leaves are darker and bluer, the outer ones sunlit and yellower
  const leafCol = (c0, rnd, ao) => mix(c0, vec3(dot(c0, vec3(.3, .6, .1))).mul(vec3(1.04, 1, .80)), .30).mul(mix(vec3(1.10, 1.16, 1.14), vec3(1.52, 1.46, 1.25), smoothstep(.1, .75, ao))).mul(rnd.mul(.34).add(.83));
  const barkCol = (uvb, lay, thinB) => mix(texture(bc, uvb).depth(int(lay.add(.5))).rgb.mul(vec3(.80, .74, .68)), vec3(.075, .062, .046), thinB.mul(.75)).mul(.92);
  // ---------- bake: every model from 64 directions, 4x oversampled, then averaged down. Colour + coverage; normal, occlusion, depth
  const cw = F * FP, AW = GX * cw, AH = Math.ceil(NM / GX) * cw, big = new THREE.RenderTarget(cw * SSB, cw * SSB, { count: 2, type: THREE.UnsignedByteType, depthBuffer: true, generateMipmaps: false, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter }), atlas = new THREE.RenderTarget(AW, AH, { count: 2, type: THREE.UnsignedByteType, depthBuffer: false });
  for (const r of [big, atlas]) { r.textures[0].name = 'output'; r.textures[1].name = 'bakeN'; } for (const t of atlas.textures) { t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.anisotropy = 2; }
  {
    const um = uniform(0, 'int'), dim = DIM.element(um), mk = isLeaf => {
      const m = new THREE.NodeMaterial(); m.side = THREE.DoubleSide; const fr = vec2(instanceIndex.mod(F).toFloat(), instanceIndex.div(F).toFloat()), d = frameDir(fr), [rt, up] = basis(d), sc = vec3(dim.y, dim.x.mul(.5), dim.y), p = positionGeometry.add(tO).div(sc).sub(vec3(0, 1, 0)), q = vec2(dot(p, rt), dot(p, up)).div(EXT), z = dot(p, d).div(EXT * 1.42);
      const c = fr.add(.5).div(F).mul(2).sub(1), cp = vec2(c.x, c.y.negate()).add(q.div(F)); m.vertexNode = vec4(cp, z.mul(.45).add(.5), 1); const qv = varying(q), zv = varying(z.mul(.5).add(.5)), ao = varying(tC.w), cn = varying(tC.xyz);
      let alb, al, n; if (isLeaf) { const t = texture(lc, uv()), k = texture(ln, uv()).xy.mul(2).sub(1), s = varying(cross(tE.xyz, tN.xyz)), e = varying(tE.xyz), nn = varying(tN.xyz); alb = leafCol(t.rgb, varying(abs(tE.w)), ao); al = t.a; n = normalize(normalize(cn).mul(.85).add(s.mul(k.x).add(e.mul(k.y)).mul(.45)).add(nn.mul(select(dot(nn, cn).lessThan(0), -.25, .25)))); }
      else { const tm = varying(attribute('tM', 'vec2')); alb = barkCol(uv(), tm.x, tm.y); al = float(1); n = normalize(cn); }
      const out = Fn(() => { Discard(al.lessThan(.42).or(max(abs(qv.x), abs(qv.y)).greaterThan(.985))); return vec4(pow(alb, vec3(1 / 2.2)), 1); })(); m.fragmentNode = out; m.mrtNode = null; return [m, vec4(oct(n), ao, zv)];
    };
    const sc = new THREE.Scene(), cam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1), [ml, nl] = mk(true), [mw, nw] = mk(false); ml.fragmentNode = outputStruct(ml.fragmentNode, nl); mw.fragmentNode = outputStruct(mw.fragmentNode, nw);
    const g2 = q => { const o = new THREE.InstancedBufferGeometry(); for (const k in q.attributes) o.setAttribute(k, q.attributes[k]); o.setIndex(q.index); o.instanceCount = F * F; o.boundingSphere = q.boundingSphere; return o; }, ol = new THREE.Mesh(g2(leaf), ml), ow = new THREE.Mesh(g2(wood), mw); for (const o of [ol, ow]) { o.frustumCulled = false; sc.add(o); }
    const b0 = texture(big.textures[0]), b1 = texture(big.textures[1]), org = uniform(new THREE.Vector2()), dm = new THREE.NodeMaterial(), P = ivec2(floor(screenCoordinate.xy.sub(org))).mul(SSB); dm.depthTest = dm.depthWrite = false;
    const avg = t => Fn(() => { const s = vec4(0).toVar(); for (let j = 0; j < SSB; j++) for (let i = 0; i < SSB; i++) s.addAssign(textureLoad(t.value, P.add(ivec2(i, j)))); return s.div(SSB * SSB); })(); dm.fragmentNode = outputStruct(avg(b0), avg(b1)); const quad = new THREE.QuadMesh(dm), ac = renderer.autoClear;
    renderer.setMRT(null); renderer.setClearColor(0x000000, 0); renderer.setRenderTarget(atlas); renderer.clear();
    head.forEach((h, k) => { um.value = k; ol.geometry.setDrawRange(h.first * 6, h.n * 6); ow.geometry.setDrawRange(...h.wood[0]); renderer.autoClear = true; renderer.setRenderTarget(big); renderer.render(sc, cam); renderer.autoClear = false; const x = k % GX * cw, y = (k / GX | 0) * cw; org.value.set(x, y); atlas.viewport.set(x, y, cw, cw); atlas.scissor.set(x, y, cw, cw); atlas.scissorTest = true; renderer.setRenderTarget(atlas); quad.render(renderer); });
    renderer.autoClear = ac; renderer.setRenderTarget(null); atlas.scissorTest = false; atlas.viewport.set(0, 0, AW, AH); big.dispose();
  }
  const gt = t => renderer.backend.get(t).texture, view0 = squeeze(gt(atlas.textures[0]), { aniso: 2 }) || atlas.textures[0], view1 = view0 === atlas.textures[0] ? atlas.textures[1] : squeeze(gt(atlas.textures[1]), { aniso: 2 }); if (view0 !== atlas.textures[0]) atlas.dispose();
  // ---------- instances
  const N = T.n + shrubs.length, pos = PHONE ? new Uint32Array(N * 2) : new Float32Array(N * 4);
  // where each stands and how high it is. On a phone in 8 bytes instead of 16: x and z in 1/64 m (21 bits each), y in 5 cm above 200 m (13 bits, 0: taken away), height in 10 cm (9 bits)
  const whole = (v, m) => clamp(Math.round(v), 0, m), stand = PHONE ? (i, x, y, z, H) => { const Z = whole((z + HALF) * 64, 2097151); pos[i * 2] = whole((x + HALF) * 64, 2097151) | Z << 21; pos[i * 2 + 1] = Z >> 11 | whole((y - 200) * 20, 8191) << 10 | whole(H * 10, 511) << 23; } : (i, x, y, z, H) => { pos[i * 4] = x; pos[i * 4 + 1] = y; pos[i * 4 + 2] = z; pos[i * 4 + 3] = H; };
  const PX = PHONE ? i => (pos[i * 2] & 2097151) / 64 - HALF : i => pos[i * 4], PZ = PHONE ? i => (pos[i * 2] >>> 21 | (pos[i * 2 + 1] & 1023) << 11) / 64 - HALF : i => pos[i * 4 + 2], fell = PHONE ? i => { pos[i * 2 + 1] &= ~(8191 << 10); } : i => { pos[i * 4 + 1] = -500; };
  const meta = new Uint32Array(N), kind = new Uint8Array(N), wide = new Uint8Array(N);
  for (let q = 0; q < T.CN * T.CZ; q++) { const x0 = (q % T.CN) * 256 - HALF, z0 = (q / T.CN | 0) * 256 - HALF; for (let i = T.cells[q]; i < T.cells[q + 1]; i++) {
    const s = T.sd[i]; let x = x0 + T.X[i] + (s & 15) / 16, z = z0 + T.Z[i] + (s >> 4) / 16; const H = T.H[i] * .2, c = pavedAt(x, z);
    if (c > -.5) { const gx = pavedAt(x + 1.5, z) - pavedAt(x - 1.5, z), gz2 = pavedAt(x, z + 1.5) - pavedAt(x, z - 1.5), l = Math.hypot(gx, gz2); if (l > .1) { const m = Math.min(3, c + .9); x -= gx / l * m; z -= gz2 / l * m; } }      // the crown's peak hangs over the pavement, the trunk stands beside it
    const mt = choose(i, x, z), m = mt & 255, t = mt >> 8, h = head[m], k = h.R / h.H, R = clamp(T.R[i] * .05 * (T.ty[i] & 2 ? 1.04 : .95), H * k * .62, H * k * (H < 3.2 ? 2.1 : h.con ? 1.35 : 1.5)); stand(i, x, T.H[i] ? height(x, z) : -500, z, H); meta[i] = Math.min(255, R / .05) | s << 8 | m << 16 | (T.ty[i] >> 1 & 1) << 21 | t << 22;
  } }
  for (const d of drives) { const L = Math.hypot(d.x1 - d.x0, d.z1 - d.z0) || 1, ux = (d.x1 - d.x0) / L, uz = (d.z1 - d.z0) / L, mx = (d.x0 + d.x1) / 2, mz = (d.z0 + d.z1) / 2, R = L / 2 + 4;     // nothing grows on a driveway or against its house
    for (let cz = Math.floor((mz - R + HALF) / 256); cz <= Math.floor((mz + R + HALF) / 256); cz++) for (let cx = Math.floor((mx - R + HALF) / 256); cx <= Math.floor((mx + R + HALF) / 256); cx++) for (let q = cz * T.CN + cx, i = T.cells[q]; i < T.cells[q + 1]; i++) { const a = PX(i) - d.x0, b = PZ(i) - d.z0, u = a * ux + b * uz, v = Math.abs(a * uz - b * ux), rr = T.R[i] * .05; if (u > -2 && u < L && v < d.w / 2 + (T.H[i] < 35 ? Math.min(rr, 2) * .8 : .7)) { fell(i); T.H[i] = 0; } } }
  shrubs.forEach(([x, z, h, r, sp, q = h1(x, z)], k) => { const i = T.n + k, m = sp === 4 ? 14 : sp === 7 ? 16 : sp === 8 ? 11 : sp === 9 ? 9 : sp === 5 ? 21 : sp === 6 ? MAPLE[q * 3 | 0] : q < .62 ? 12 : 21; stand(i, x, height(x, z) - .04, z, h); meta[i] = clamp(r * 1.15 / .05 | 0, 1, 255) | (q * 255 | 0) << 8 | m << 16 | (sp !== 4 && q > .5 && q < .57 ? 1 : 0) << 22; });
  for (let i = 0; i < N; i++) { kind[i] = meta[i] >> 16 & 31; wide[i] = meta[i] & 255; } const bush = new Map(); shrubs.forEach(([x, z, h], k) => { const q = clamp((x + HALF) / 256 | 0, 0, T.CN - 1) + T.CN * clamp((z + HALF) / 256 | 0, 0, T.CZ - 1); (bush.get(q) || bush.set(q, []).get(q)).push([x, z, h, T.n + k]); });
  // what collisions need: where in its 256 m cell each trunk stands (4 mm steps) and its height
  { const p = T.pos = new Uint16Array(T.n * 2); for (let q = 0; q < T.CN * T.CZ; q++) { const x0 = (q % T.CN) * 256 - HALF - 8, z0 = (q / T.CN | 0) * 256 - HALF - 8; for (let i = T.cells[q]; i < T.cells[q + 1]; i++) { p[i * 2] = clamp((PX(i) - x0) / 272 * 65535 + .5, 0, 65535); p[i * 2 + 1] = clamp((PZ(i) - z0) / 272 * 65535 + .5, 0, 65535); } } const b = T.X.buffer; T.H = T.H.slice(); T.X = T.Z = T.R = T.ty = T.sd = null; drop(b); }
  // ---------- buckets: model x 3 detail levels, model x 2 near shadow cascades, then impostors for the view and the 2 far cascades
  const bQ = gpuOnly(instancedArray(pos, PHONE ? 'uvec2' : 'vec4')), bP = { element: i => { if (!PHONE) return bQ.element(i); const u = bQ.element(i), y = u.y.shiftRight(10).bitAnd(8191), v = (a, m) => a.toFloat().div(m); return vec4(v(u.x.bitAnd(2097151), 64).sub(HALF), select(y.equal(uint(0)), float(-500), v(y, 20).add(200)), v(u.x.shiftRight(21).bitOr(u.y.bitAnd(1023).shiftLeft(11)), 64).sub(HALF), v(u.y.shiftRight(23), 10)).toVar(); } }, bM = gpuOnly(instancedArray(meta, 'uint')), caps = []; for (const c of PHONE ? [420, 1500, 3400, 700, 1500] : [700, 2600, 5600, 900, 1900]) for (let m = 0; m < NM; m++) caps.push(c); caps.push(1000000, 40000, 90000); const NB = caps.length, base = []; caps.reduce((a, c) => (base.push(a), a + c), 0);
  const bC = gpuOnly(instancedArray(N, 'float')), list = gpuOnly(instancedArray(base[NB - 1] + caps[NB - 1], 'uint')), cnt = instancedArray(NB, 'uint').toAtomic(), quadG = () => { const g = new THREE.PlaneGeometry(2, 2); g.boundingSphere = leaf.boundingSphere; return g; };
  const draws = [], grp = f => { const o = []; f((ic, fi, b) => { o.push(draws.length * 20); draws.push([ic, fi, b]); }); return o; }, share = [1, K1, K2, K1 * .62, K2];
  const LV = [0, 1, 2, 3, 4].map(l => ({ leaf: grp(p => head.forEach((h, m) => p(Math.ceil(h.n * share[l]) * 6, h.first * 6, l * NM + m))), wood: grp(p => head.forEach((h, m) => p(h.wood[[0, 1, 2, 1, 2][l]][1], h.wood[[0, 1, 2, 1, 2][l]][0], l * NM + m))) })), IM = [0, 1, 2].map(q => grp(p => p(6, 0, NM * 5 + q)));
  const args = new Uint32Array(draws.length * 5); draws.forEach(([ic, fi, b], i) => args.set([ic, 0, fi, 0, base[b]], i * 5)); const ind = new THREE.IndirectStorageBufferAttribute(args, 5); watch(ind, draws.map(d => caps[d[2]])); const aInd = storage(ind, 'uint', args.length), dB = instancedArray(new Uint32Array(draws.map(d => d[2])), 'uint'), capB = instancedArray(new Uint32Array(caps), 'uint'), baseB = instancedArray(new Uint32Array(base), 'uint');
  const pl = PL.planes = uniformArray([...Array(6)].map(() => new THREE.Vector4()), 'vec4'), cs = uniformArray([...Array(4)].map(() => new THREE.Vector4()), 'vec4'), sun = uniform(new THREE.Vector3(0, 1, 0)), zoom = uniform(1), tick = uniform(0);      // tick: pictures so far, 0 to 1023 (U.frame starts again at 64)

  const reset = Fn(() => { atomicStore(cnt.element(instanceIndex), uint(0)); })().compute(NB), finish = Fn(() => { const b = dB.element(instanceIndex); aInd.element(instanceIndex.mul(5).add(1)).assign(min(atomicLoad(cnt.element(b)), capB.element(b))); })().compute(draws.length);
  const put = (b, v) => { const n = atomicAdd(cnt.element(b), uint(1)); If(n.lessThan(capB.element(b)), () => { list.element(baseB.element(b).add(n)).assign(v); }); };
  const cull = Fn(() => {
    const p = bP.element(instanceIndex), m = bM.element(instanceIndex), c = p.xyz.add(vec3(0, p.w.mul(.5), 0)), d = length(c.sub(U.cam)).toVar(), R = max(p.w.mul(.62), m.bitAnd(255).toFloat().mul(.06)), sp = m.shiftRight(16).bitAnd(31);
    If(p.y.greaterThan(-100), () => {
      const k = float(1e9).toVar(); for (let i = 0; i < 4; i++) k.assign(min(k, dot(pl.element(i).xyz, c).add(pl.element(i).w)));
      const sd = m.shiftRight(8).bitAnd(255).toFloat().div(255), inW = m.shiftRight(21).bitAnd(1).equal(uint(1)), keep = stay(inW, d), s = tcl(p.w.div(14), .32, 1.35).mul(zoom), e = d.div(s);
      If(k.greaterThan(R.negate()).and(sd.lessThanEqual(keep)), () => { const was = bC.element(instanceIndex).toVar(), now = tick.toVar(), seen = was.floor().toVar(); If(hidden(c, R.mul(1.15).add(.5)).lessThan(.5), () => { seen.assign(now); }); bC.element(instanceIndex).assign(seen.add(cloudShadow(c).clamp(0, .999))); If(now.sub(seen).add(1024).mod(1024).lessThan(HOLD), () => { If(e.lessThan(D2), () => { put(select(e.lessThan(D0), uint(0), select(e.lessThan(D1), uint(1), uint(2))).mul(NM).add(sp), instanceIndex); }); If(e.greaterThan(D2 * .84), () => { put(uint(NM * 5), instanceIndex); }); }); });
      If(d.lessThan(1500), () => { for (let i = 0; i < 4; i++) { const S = cs.element(i), v = c.sub(S.xyz), a = dot(v, sun), pr = length(v.sub(sun.mul(a))); If(pr.lessThan(S.w.add(R)).and(a.greaterThan(S.w.add(R).negate())).and(a.lessThan(S.w.add(float(34).div(max(sun.y, .06))))), () => { put(i < 2 ? uint((3 + i) * NM).add(sp) : uint(NM * 5 + i - 1), instanceIndex); }); } });
    });
  })().compute(N);
  // ---------- shared per-instance frame
  const inst = () => { const id = list.element(instanceIndex), p = bP.element(id), mt = bM.element(id), sd = mt.shiftRight(8).bitAnd(255).toFloat().div(255), sp = mt.shiftRight(16).bitAnd(31).toInt(), rr = mt.bitAnd(255).toFloat().mul(.05), a = sd.mul(6.2832 * 7), ca = cos(a), sa = sin(a); return { id, p, sd, sp, rr, dim: DIM.element(sp), rot: v => vec3(v.x.mul(ca).sub(v.z.mul(sa)), v.y, v.x.mul(sa).add(v.z.mul(ca))), unrot: v => vec3(v.x.mul(ca).add(v.z.mul(sa)), v.y, v.z.mul(ca).sub(v.x.mul(sa))), wd: mt.shiftRight(21).bitAnd(1).toFloat(), tn: TN.element(mt.shiftRight(22).bitAnd(7).toInt()).mul(select(sp.equal(14).or(sp.equal(15)), vec3(.66, .74, .72), vec3(1))), e: length(p.xyz.add(vec3(0, p.w.mul(.5), 0)).sub(U.cam)).div(tcl(p.w.div(14), .32, 1.35).mul(zoom)) }; };
  const hue = q => q.tn.mul(vec3(q.sd.sub(.5).mul(.22).add(1), 1, q.sd.mul(7).fract().sub(.5).mul(.20).add(1))).mul(q.sd.mul(13).fract().mul(.28).add(.86)), dith = interleavedGradientNoise(screenCoordinate.xy.add(U.frame.mod(8).mul(5.588)));
  const shell = (q, l) => { const sx = q.rr.div(q.dim.y), sy = q.p.w.div(q.dim.x), sc = vec3(sx, sy, sx), yy = positionGeometry.y.mul(sy); return { sc, yy, grow: tcl(pow(sx.mul(sx).mul(sy), 1 / 3), .4, 1.5) }; };
  const group = new THREE.Group(); group.name = 'trees'; scene.add(group); const add = (g, off, m, layer) => { const q = new THREE.BufferGeometry(); for (const k in g.attributes) q.setAttribute(k, g.attributes[k]); q.setIndex(g.index); q.boundingSphere = g.boundingSphere; q.setIndirect(ind, off); const o = new THREE.Mesh(q, m); o.frustumCulled = false; o.receiveShadow = true; o.castShadow = layer > 0; if (layer) o.layers.set(layer); group.add(o); return o; };
  const leafMat = l => {
    const m = new LeafMaterial({ side: THREE.DoubleSide, alphaTest: .5 }, bC.element(list.element(instanceIndex)).fract()), q = inst(), { sc, yy, grow } = shell(q), sh = l > 2, keep = sh ? float(share[l] * 1.25) : thin(q.e), rank = tN.w.mul(127 / 126), w = tcl(keep.sub(rank).div(keep.mul(.22)), 0, 1), size = w.mul(pow(max(float(1).div(min(keep, 1)), 1), .40)).mul(grow), rnd = abs(tE.w);
    const an = positionGeometry.mul(sc), at = t => { const g = gust(q.p.xyz, t).mul(WP()), ph = t.mul(rnd.mul(1.6).add(1.9)).add(rnd.mul(40)).add(an.x), bob = vec3(sin(ph), sin(ph.mul(1.31).add(2)).mul(.7), cos(ph.mul(.87))).mul(g).mul(.030), fl = tN.xyz.mul(sin(t.mul(rnd.mul(5).add(7)).add(rnd.mul(90)).add(tO.x.mul(9))).mul(g).mul(length(tO)).mul(.055)); return q.p.xyz.add(q.rot(an.add(tO.mul(size)).add(fl.mul(size)).add(bob))).add(sway(q.p.xyz, q.p.w, t).mul(yy.div(q.p.w).pow(1.6))); };
    const P1 = at(U.time); m.positionNode = P1; if (l < 2) motion(m, P1, at(U.time.sub(U.dt)));
    const t = texture(lc, uv()), al = t.a.mul(l === 0 ? 1.12 : l === 1 ? 1.16 : 1.4); if (sh) { m.colorNode = vec4(0, 0, 0, al); return m; }
    const nk = texture(ln, uv()), cn = varying(q.rot(tC.xyz.div(sc))), s = varying(q.rot(cross(tE.xyz, tN.xyz)).mul(select(tE.w.lessThan(0), 1, -1).mul(1))), e = varying(q.rot(tE.xyz)), nn = varying(q.rot(tN.xyz).mul(select(dot(tN.xyz, tC.xyz).lessThan(-.05), -1, 1))), tint = varying(hue(q)), K = varying(vec4(tC.w, rnd, mix(float(1), yy.div(q.p.w).mul(.55).add(.5), q.wd), smoothstep(D2 * .84, D2, q.e))), ao = K.x, rv = K.y, wd = K.z, k = nk.xy.mul(2).sub(1);
    const alb = leafCol(t.rgb, rv, ao).mul(tint), fade = K.w, N1 = normalize(s.mul(k.x).add(e.mul(k.y)).add(nn.mul(.9))), N0 = normalize(cn), lf = l === 0 ? .62 : l === 1 ? .5 : .36;
    m.colorNode = Fn(() => { if (l === 2) Discard(fade.greaterThan(dith)); return vec4(alb.mul(mix(float(1), float(.72), U.wet)), al); })(); m.normalNode = cameraViewMatrix.mul(vec4(normalize(N0.mul(vec3(1, .7, 1)).add(vec3(0, .3, 0)).add(N1.mul(lf))), 0)).xyz.normalize(); m.leafN = cameraViewMatrix.mul(vec4(N1, 0)).xyz.normalize(); m.roughnessNode = float(.75);
    m.aoN = AOC(ao).mul(wd); m.trans = alb.mul(vec3(1.02, 1.05, .46)).mul(nk.z.oneMinus().mul(1.25).min(1)).mul(ao.mul(.75).add(.25)); m.gloss = varying(q.dim.z).oneMinus().mul(.8).add(.2); return m;
  };
  const woodMat = l => {
    const m = new THREE.MeshStandardNodeMaterial({ side: l > 2 ? THREE.DoubleSide : THREE.FrontSide }), q = inst(), { sc, yy, grow } = shell(q), th = mix(sc.x, sc.y, .5), at = t => q.p.xyz.add(q.rot(positionGeometry.mul(sc).add(tO.mul(th)))).add(sway(q.p.xyz, q.p.w, t).mul(yy.div(q.p.w).max(0).pow(1.6))), P1 = at(U.time); m.positionNode = P1; if (l > 2) return m; if (l < 2) motion(m, P1, at(U.time.sub(U.dt)));
    const tm = varying(attribute('tM', 'vec2')), u2 = uv(), n = varying(q.rot(tC.xyz)), K = varying(vec4(tC.w, positionGeometry.y.mul(sc.y), q.wd, smoothstep(D2 * .84, D2, q.e))), ao = K.x, low = K.y, wd = K.z, side = normalize(cross(vec3(0, 1, 0), n).add(vec3(.001, 0, 0))), nt = texture(bn, u2).depth(int(tm.x.add(.5))), k = nt.xy.mul(2).sub(1), fade = K.w, c = barkCol(u2, tm.x, tm.y), moss = smoothstep(1.6, .1, low).mul(smoothstep(-.2, .8, n.z.negate().add(n.x.mul(.3)))).mul(wd).mul(.55);
    m.colorNode = Fn(() => { if (l === 2) Discard(fade.greaterThan(dith)); return vec4(mix(c, vec3(.075, .095, .03), moss).mul(mix(float(1), float(.6), wd)).mul(mix(float(1), float(.6), U.wet)), 1); })(); m.normalNode = cameraViewMatrix.mul(vec4(normalize(n.add(side.mul(k.x.mul(.9))).add(vec3(0, k.y.mul(.6), 0))), 0)).xyz.normalize(); m.roughnessNode = mix(nt.z, float(.45), U.wet.mul(.6)); m.aoNode = pow(ao, .8).mul(1.2).add(.08).min(1).mul(mix(float(1), smoothstep(-.1, .5, low).mul(.4).add(.6), 1)); return m;
  };
  for (let l = 0; l < 5; l++) { const layer = l < 3 ? 0 : 7 + l; add(leaf, LV[l].leaf, leafMat(l), layer); add(wood, LV[l].wood, woodMat(l), layer); }
  // ---------- impostors: a card facing the viewer (or the sun), looked up in the nearest baked views by reprojecting through the stored depth
  const impostor = k => {
    const sh = k > 0, m = new LeafMaterial({ side: THREE.DoubleSide, alphaTest: .5 }, bC.element(list.element(instanceIndex)).fract()), q = inst(), far = smoothstep(3000, 9000, length(q.p.xyz.sub(U.cam))), dd = length(q.p.xyz.sub(U.cam)), broad = pow(stay1(q.wd.greaterThan(.5), dd).div(max(stay(q.wd.greaterThan(.5), dd), .004)), .42).min(2.6), sc = sh ? vec3(q.rr, q.p.w.mul(.5), q.rr) : vec3(q.rr.mul(broad), q.p.w.mul(.5), q.rr.mul(broad)).mul(far.mul(.25).add(1)), ctr = q.p.xyz.add(vec3(0, q.p.w.mul(.5), 0)), v0 = sh ? q.unrot(sun) : q.unrot(U.cam.sub(ctr)), v1 = normalize(v0.div(sc)), vd = normalize(vec3(v1.x, max(v1.y, .001), v1.z)), [rt, up] = basis(vd), xy = positionGeometry.xy, loc = rt.mul(xy.x).add(up.mul(xy.y)).mul(EXT);
    const wp = ctr.add(q.rot(loc.mul(sc))); m.positionNode = wp; const o1 = vd.xz.div(abs(vd.x).add(vd.y).add(abs(vd.z))), e = vec2(o1.x.add(o1.y), o1.x.sub(o1.y)).mul(.5).add(.5).mul(F - 1), cr = q.rot(vec3(1, 0, 0)), K1v = varying(vec4(e, q.sp.mod(GX).toFloat(), q.sp.div(GX).toFloat())), K2v = varying(vec4(hue(q), cr.x)), K3v = varying(vec4(positionGeometry.xy.mul(.5).add(.5), cr.z, smoothstep(D2 * .84, D2, q.e))), K4v = varying(vec4(loc, q.wd)), ev = K1v.xy, org = K1v.zw, pv = K4v.xyz, dv = varying(vd);
    const jt = (o => vec2(interleavedGradientNoise(screenCoordinate.xy.add(o)), interleavedGradientNoise(screenCoordinate.yx.add(47).add(o))).sub(.5).mul(JT).add(.5))(U.frame.mod(8).mul(5.588).mul(select(JT.lessThan(.9), float(1), float(0)))), look = Fn(() => {
      const f = sh ? floor(ev.add(.5)) : tcl(floor(ev.add(jt)), 0, F - 1), d = frameDir(f), [r1, u1] = basis(d), P = pv.toVar(), at = p => org.mul(F).add(f).add(tcl(vec2(dot(p, r1), dot(p, u1).negate()).div(EXT * 2).add(.5), .012, .988)).div(vec2(GX * F, Math.ceil(NM / GX) * F));
      const a0 = at(P); if (!sh) { const c0 = texture(view0, a0).level(1).a, z0 = texture(view1, a0).level(1).w.div(max(c0, .1)).mul(2).sub(1).mul(EXT * 1.42), t = z0.sub(dot(P, d)).div(max(dot(dv, d), .3)); P.addAssign(dv.mul(t.mul(step(.15, c0)))); } return vec3(at(P), 0);
    })().toVar(), dx = K3v.xy.div(vec2(GX * F, Math.ceil(NM / GX) * F)), smp = t => texture(t, look.xy).grad(dx.dFdx(), dx.dFdy());
    const c = smp(view0).toVar(), cov = max(c.a, .04); const px = length(dx.dFdx().mul(vec2(AW, AH))).max(1).log2(), al = c.a.mul(px.mul(.28).add(1.05)); if (sh) { m.colorNode = vec4(0, 0, 0, al); return m; }
    const g = smp(view1).div(cov).toVar(), nl = unoct(tcl(g.xy, 0, 1)), cs2 = vec3(K2v.w, 0, K3v.z), nW = normalize(vec3(nl.x.mul(cs2.x).sub(nl.z.mul(cs2.z)), nl.y, nl.x.mul(cs2.z).add(nl.z.mul(cs2.x)))), tint = K2v.xyz, yy = pv.y.add(1).mul(.5), alb = pow(c.rgb.div(cov), vec3(2.2)).mul(tint), fade = K3v.w, wd = K4v.w;
    m.colorNode = Fn(() => { Discard(fade.lessThanEqual(dith)); return vec4(alb.mul(mix(float(1), float(.72), U.wet)), al); })(); m.normalNode = cameraViewMatrix.mul(vec4(normalize(nW.mul(vec3(1, .7, 1)).add(vec3(0, .3, 0))), 0)).xyz.normalize(); m.roughnessNode = float(.85); m.gloss = float(.25); const ao = g.z; m.aoN = AOC(ao).mul(mix(float(1), tcl(yy, 0, 1).mul(.55).add(.5), wd)); m.trans = alb.mul(vec3(1.02, 1.05, .46)).mul(.7).mul(ao.mul(.75).add(.25));
    const zz = g.w.mul(2).sub(1).mul(EXT * 1.42), axis = varying(q.rot(vd.mul(sc))); m.receivedShadowPositionNode = positionWorld.add(axis.mul(zz)); return m;
  };
  add(quadG(), IM[0], impostor(0), 0); add(quadG(), IM[1], impostor(1), 12); add(quadG(), IM[2], impostor(2), 13);
  const fz = new THREE.Frustum(), pm = new THREE.Matrix4(), fw = new THREE.Vector3(), SPL = [.12, 14, 60, 240, 900], look = group.userData;
  look.atlas = atlas; look.ind = ind; look.cnt = cnt; look.caps = caps; look.NM = NM; look.list = list; look.base = base; look.csm = null; look.update = cam => { tick.value = (tick.value + 1) % 1024;
    pm.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse); fz.setFromProjectionMatrix(pm, cam.coordinateSystem, cam.reversedDepth); for (let i = 0; i < 4; i++) pl.array[i].set(fz.planes[i].normal.x, fz.planes[i].normal.y, fz.planes[i].normal.z, fz.planes[i].constant); U.cam.value.copy(cam.position);
    const ty = Math.tan(cam.fov * Math.PI / 360), t2 = ty * ty * (1 + cam.aspect * cam.aspect); zoom.value = .577 / ty * QL.tree; cam.getWorldDirection(fw); sun.value.copy(look.light || U.sunDir.value);
    for (let i = 0; i < 4; i++) { const n = SPL[i] * .9, f = SPL[i + 1] * 1.05, c = Math.min(f, (n + f) / 2 * (1 + t2)), r = Math.max(Math.sqrt((f - c) ** 2 + f * f * t2), Math.sqrt((c - n) ** 2 + n * n * t2)); cs.array[i].set(cam.position.x + fw.x * c, cam.position.y + fw.y * c, cam.position.z + fw.z * c, r); } ask(cam.position);
    look.csm?.lights.forEach((l, i) => { l.shadow.camera.layers.mask = 1 | 1 << 10 + i; }); renderer.compute(reset); renderer.compute(cull); renderer.compute(finish);
  };
  // Which models can have a tree in which bucket: the rest are not asked for. An empty indirect draw still costs, most of all in Safari, and nine in ten were empty.
  // It may say yes too often, never no: everything is widened by what the camera can move and turn before the next look.
  const may = new Uint8Array(NM * 5), was = { p: new THREE.Vector3(1e9, 0, 0), f: new THREE.Vector3(), z: 0, s: new THREE.Vector3() }, sets = LV.flatMap((l, k) => [[l.leaf, k], [l.wood, k]]).map(([off, k], i) => ({ g: group.children[i].geometry, off, k, key: '' })), G = 3, DL = [0, D0, D1, D2];
  const one1 = (x, z, H, i, c) => { const v = kind[i], sun1 = may[3 * NM + v] && may[4 * NM + v]; if (sun1 && (may[v] && may[NM + v] && may[NM * 2 + v] || Math.abs(x - c.x) > D2 * 1.35 * zoom.value + G || Math.abs(z - c.z) > D2 * 1.35 * zoom.value + G)) return; const y = height(x, z) + H * .5, R = Math.max(H * .62, wide[i] * .06), m = kind[i], dx = x - c.x, dy = y - c.y, dz = z - c.z, d = Math.sqrt(dx * dx + dy * dy + dz * dz), P = pl.array, S = cs.array, u = sun.value, g = G + d * .09 + .5, e = clamp(H / 14, .32, 1.35) * zoom.value;
    if (d - G < D2 * e) { let ok = true; for (let k = 0; k < 4 && ok; k++) ok = P[k].x * x + P[k].y * y + P[k].z * z + P[k].w > -R - g; if (ok) for (let l = 0; l < 3; l++) if (d - G < DL[l + 1] * e && d + G >= DL[l] * e) may[l * NM + m] = 1; }
    if (sun1) return; for (let k = 0; k < 2; k++) { if (may[(3 + k) * NM + m]) continue; const a = x - S[k].x, b = y - S[k].y, q = z - S[k].z, t = a * u.x + b * u.y + q * u.z, w = S[k].w + R + G + S[k].w * .3; if (t > -w && t < w + 34 / Math.max(u.y, .06) && (a - u.x * t) ** 2 + (b - u.y * t) ** 2 + (q - u.z * t) ** 2 < w * w) may[(3 + k) * NM + m] = 1; } };
  const ask = c => {
    if (c.distanceToSquared(was.p) < 4 && fw.dot(was.f) > .9985 && was.z === zoom.value && was.s.distanceToSquared(sun.value) < 1e-5) return; was.p.copy(c); was.f.copy(fw); was.z = zoom.value; was.s.copy(sun.value); may.fill(0);
    const u = sun.value, S = cs.array, far = D2 * 1.35 * zoom.value + G + 14, r34 = 34 / Math.max(u.y, .06), uh = Math.hypot(u.x, u.z) || 1; let x0 = c.x - far, x1 = c.x + far, z0 = c.z - far, z1 = c.z + far; for (let k = 0; k < 2; k++) { const w = S[k].w * 1.3 + G + 26, hx = u.x * (w + r34), hz = u.z * (w + r34); x0 = Math.min(x0, S[k].x - w + Math.min(0, hx)); x1 = Math.max(x1, S[k].x + w + Math.max(0, hx)); z0 = Math.min(z0, S[k].z - w + Math.min(0, hz)); z1 = Math.max(z1, S[k].z + w + Math.max(0, hz)); }
    const I = (v, n = T.CN) => clamp((v + HALF) / 256 | 0, 0, n - 1); for (let cz = I(z0 - 8, T.CZ); cz <= I(z1 + 8, T.CZ); cz++) for (let cx = I(x0 - 8); cx <= I(x1 + 8); cx++) { const q = cz * T.CN + cx, mx = (cx + .5) * 256 - HALF, mz = (cz + .5) * 256 - HALF; if (Math.hypot(mx - c.x, mz - c.z) > far + 190) { let ok = false; for (let k = 0; k < 2 && !ok; k++) { const w = S[k].w * 1.3 + G + 26 + 190, a = mx - S[k].x, b = mz - S[k].z; ok = Math.abs(a * u.z - b * u.x) / uh < w && (a * u.x + b * u.z) / uh > -w && (a * u.x + b * u.z) / uh < w + (w + r34) * uh; } if (!ok) continue; } const ox = cx * 256 - HALF - 8, oz = cz * 256 - HALF - 8; for (let i = T.cells[q]; i < T.cells[q + 1]; i++) { if (!T.H[i]) continue; const x = ox + T.pos[i * 2] * (272 / 65535), z = oz + T.pos[i * 2 + 1] * (272 / 65535); if (x > x0 && x < x1 && z > z0 && z < z1) one1(x, z, T.H[i] * .2, i, c); } for (const [x, z, H, i] of bush.get(q) || []) one1(x, z, H, i, c); }
    for (const o of sets) { let key = ''; for (let m = 0; m < NM; m++) if (may[o.k * NM + m]) key += String.fromCharCode(65 + m); if (key === o.key) continue; o.key = key; o.g.setIndirect(ind, key ? [...key].map(q => o.off[q.charCodeAt(0) - 65]) : [o.off[0]]); }
  }; look.ask = ask; look.may = may; look.NM = NM;
  A.img = null; return group;
}
