// Stores you can walk into: automatic doors, and what a person bumps into inside. mart.js builds the rooms, bigstores.js and plaza.js say where the doors are.
// Store coordinates as in mart.js: t metres along the front, d metres in from it (d = -o). Doors belong to any wall frame F: t along it, o out of it.
import { THREE, U } from './core.js';
import { slab } from './slabs.js';
import { swish } from './audio.js'; import { VP } from './cars.js';
import { uniformArray } from './fast.js'; import { attribute, vec2, vec3, vec4, float, mrt, varying, positionWorld, normalWorld, cameraViewMatrix, normalize, dot, abs, pow, mix } from 'three/tsl';
export const STORES = [], DOORS = [], BUY = { on: null, B: null };      // BUY: what one can take and pay, while a store is open (shopping.js)
const fr = F => ({ a: F.a, r: F.r, n: F.n, y0: F.y0 });
// a pair of leaves that part in the middle of [t0, t1]; each is a quarter of it
export const door = (F, t0, t1, o, h, c) => { const w = (t1 - t0) / 4, q = F.p((t0 + t1) / 2, 0, o); DOORS.push({ F: fr(F), w, o, h, c, m: (t0 + t1) / 2, x: q[0], y: q[1], z: q[2], k: 0, was: 0, hold: 0 }); return [t0 + w, t1 - w]; };
// m: the finished Mart (its rooms and obstacles); walls: [t0, t1, d0, d1] more to bump into; gaps: [t0, t1] ways through the front wall
export function addStore(m) {
  const F = m.F, S = { F: fr(F), kind: m.o.fn.name, y: m.y0 + F.y0, gaps: m.o.walk.gaps, walls: m.o.walk.walls || [], show: m.show, ho: (F.ho || []), ob: m.ob, zone: [], x: 0, z: 0, q: 0 }, { gaps, walls = [] } = m.o.walk, B = [1e9, -1e9, 1e9, -1e9], had = m.ob.length;
  for (const [t0, t1, d0, d1, s] of m.rooms) { S.zone.push([t0, t1, Math.max(d0, .02) - .02, d1]); slab(F.a, F.r, F.n, t0, t1, -d1, -d0, m.y0 + F.y0); for (const [k, q] of [['l', [t0 - .7, t0, d0, d1]], ['r', [t1, t1 + .7, d0, d1]], ['b', [t0, t1, d1, d1 + .7]], ['f', [t0, t1, d0 - .7, d0]]]) if (s.includes(k)) S.ob.push(q); if (!s.includes('f')) { let a = t0; for (const [g, h] of [...gaps, [t1, t1]]) { if (g > a) S.ob.push([a, g, -.12, .14]); a = h; } } }
  for (const [a, b] of gaps) S.zone.push([a, b, -.75, .3]); S.ob.push(...walls); for (const [a, b, c, d] of [...S.ob, ...S.zone]) { B[0] = Math.min(B[0], a); B[1] = Math.max(B[1], b); B[2] = Math.min(B[2], c); B[3] = Math.max(B[3], d); }
  const c = F.p((B[0] + B[1]) / 2, 0, -(B[2] + B[3]) / 2); S.x = c[0]; S.z = c[2]; S.q = Math.hypot(B[1] - B[0], B[3] - B[2]) / 2 + 2; S.simple = S.ob; S.base = S.ob.slice(had); STORES.push(S);
}
// keeps a walker of radius R out of walls and shelves; (x0, z0) is where he stood before. True inside a store, where the building's own box no longer counts
export function storeWalk(p, x0, z0, R) {
  let inside = false; for (const S of STORES) { const dx = p.x - S.x, dz = p.z - S.z; if (dx * dx + dz * dz > S.q * S.q) continue; const { a, r, n } = S.F, T = (x, z) => [(x - a[0]) * r[0] + (z - a[1]) * r[1], -(x - a[0]) * n[0] - (z - a[1]) * n[1]], [u0, v0] = T(x0, z0); let [u, v] = T(p.x, p.z);
    const hit = (t0, t1, d0, d1) => { const A = u - t0 + R, B = t1 + R - u, C = v - d0 + R, D = d1 + R - v; if (A <= 0 || B <= 0 || C <= 0 || D <= 0) return; const l = u0 <= t0 - R + .001, h = u0 >= t1 + R - .001, f = v0 <= d0 - R + .001, b = v0 >= d1 + R - .001; if (l || h || f || b) { if (l) u = t0 - R; else if (h) u = t1 + R; else if (f) v = d0 - R; else v = d1 + R; return; } const m = Math.min(A, B, C, D); if (m === A) u = t0 - R; else if (m === B) u = t1 + R; else if (m === C) v = d0 - R; else v = d1 + R; };
    for (let k = 0; k < 2; k++) for (const o of S.ob) hit(...o); for (const [t0, t1, d0, d1] of S.zone) if (u > t0 && u < t1 && v > d0 && v < d1) inside = true; p.x = a[0] + r[0] * u - n[0] * v; p.z = a[1] + r[1] * u - n[1] * v; }
  for (const D of DOORS) if (D.k < .3) { const x = p.x - D.x, z = p.z - D.z; if (x * x + z * z > 9) continue; const t = x * D.F.r[0] + z * D.F.r[1], o = x * D.F.n[0] + z * D.F.n[1]; if (Math.abs(t) < D.w && Math.abs(o) < R + .05) { const s = ((x0 - D.x) * D.F.n[0] + (z0 - D.z) * D.F.n[1] >= 0 ? 1 : -1) * (R + .05) - o; p.x += D.F.n[0] * s; p.z += D.F.n[1] * s; } }
  return inside;
}
// The renderer takes every model matrix for the identity (still in fast.js), so a leaf cannot be moved by its position: the shader slides it, by how far its door is open now and was a picture ago
const MOST = 16, OPEN = uniformArray([...Array(MOST)].map(() => new THREE.Vector4()), 'vec4');
export function doorMeshes(g) {
  const dq = attribute('dq', 'vec3'), op = OPEN.element(dq.z.toInt()), far = k => vec3(dq.x.mul(k), 0, dq.y.mul(k)), pos = attribute('position', 'vec3'), now = pos.add(far(op.x)), M = rough => mrt({ normal: vec4(cameraViewMatrix.mul(vec4(normalWorld, 0)).xyz.mul(.5).add(.5), rough), velocity: vec4(a.xy.div(a.w).sub(b.xy.div(b.w)).mul(vec2(.5, -.5)), 0, 1) });
  const a = varying(VP.cur.mul(vec4(now, 1))), b = varying(VP.prev.mul(vec4(pos.add(far(op.y)), 1))), bar = new THREE.MeshStandardNodeMaterial(); bar.colorNode = vec4(attribute('dc', 'vec3'), 1); bar.roughness = .42; bar.metalness = .35; bar.positionNode = now; bar.mrtNode = M(.42);
  const V = normalize(U.cam.sub(positionWorld)), G = new THREE.MeshStandardNodeMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide }), f = pow(float(1).sub(abs(dot(normalWorld, V))), 4); G.colorNode = vec4(.012, .016, .016, 1); G.opacityNode = mix(float(.14), float(.9), f); G.roughnessNode = float(.035); G.positionNode = now;
  const c = new OffscreenCanvas(128, 128), x = c.getContext('2d'); x.fillStyle = '#fff'; x.beginPath(); x.arc(64, 64, 60, 0, 7); x.fill(); x.strokeStyle = '#1b6b3a'; x.lineWidth = 9; x.stroke(); x.fillStyle = '#1b6b3a'; x.textAlign = 'center'; x.font = '800 19px "Avenir Next", sans-serif'; x.fillText('AUTOMATIC', 64, 60, 98); x.fillText('DOOR', 64, 84); const tx = new THREE.CanvasTexture(c); tx.colorSpace = THREE.SRGBColorSpace; const Dm = new THREE.MeshStandardNodeMaterial({ map: tx, alphaTest: .5, side: THREE.DoubleSide }); Dm.positionNode = now; Dm.mrtNode = M(.6);
  const sets = []; DOORS.forEach((D, k) => { D.i = k; let s = sets.find(s => Math.hypot(s[0].x - D.x, s[0].z - D.z) < 40); if (!s) sets.push(s = []); s.push(D); }); if (DOORS.length > MOST) console.error('more doors than stores.js has room for');
  for (const L of sets) { const kit = () => ({ p: [], n: [], c: [], q: [], u: [], i: [] }), B = kit(), P = kit(), S = kit();
    for (const D of L) { const { r, n } = D.F, R = [r[0], 0, r[1]], N = [n[0], 0, n[1]], q = (t, y, z) => [D.x + r[0] * t + n[0] * z, D.y + y, D.z + r[1] * t + n[1] * z]; for (const s of [-1, 1]) {
      const quad = (K, c4, nn, uv) => { const o = K.p.length / 3; c4.forEach((e, i) => { K.p.push(...q(...e)); K.n.push(...nn); K.c.push(...D.c); K.q.push(r[0] * s * (D.w - .06), r[1] * s * (D.w - .06), D.i); K.u.push(...(uv ? uv[i] : [0, 0])); }); K.i.push(o, o + 1, o + 2, o, o + 2, o + 3); };
      const box = (t0, t1, y0, y1, z0, z1) => { for (const [c4, nn] of [[[[t0, y0, z1], [t1, y0, z1], [t1, y1, z1], [t0, y1, z1]], N], [[[t1, y0, z0], [t0, y0, z0], [t0, y1, z0], [t1, y1, z0]], N.map(v => -v)], [[[t1, y0, z1], [t1, y0, z0], [t1, y1, z0], [t1, y1, z1]], R], [[[t0, y0, z0], [t0, y0, z1], [t0, y1, z1], [t0, y1, z0]], R.map(v => -v)], [[[t0, y1, z1], [t1, y1, z1], [t1, y1, z0], [t0, y1, z0]], [0, 1, 0]]]) quad(B, c4, nn); };
      const l = s < 0 ? -D.w : 0, h = l + D.w, e = .05, z = .035, m = (l + h) / 2, flat = (K, t0, t1, y0, y1, zz, uv) => quad(K, [[t0, y0, zz], [t1, y0, zz], [t1, y1, zz], [t0, y1, zz]], N, uv);
      for (const [p, k, u, v] of [[l, l + e, .02, D.h], [h - e, h, .02, D.h], [l, h, .02, .16], [l, h, D.h - .07, D.h], [l, h, 1.0, 1.05]]) box(p, k, u, v, z - .025, z + .025); flat(P, l, h, .02, D.h, z); flat(S, m - .11, m + .11, 1.42, 1.64, z + .03, [[0, 0], [1, 0], [1, 1], [0, 1]]); } }
    for (const [K, m, d, ro, uv, col] of [[B, bar, 260, 0, 0, 1], [P, G, 200, 2, 0, 0], [S, Dm, 45, 0, 1, 0]]) { const e = new THREE.BufferGeometry(), put = (n, a, w) => e.setAttribute(n, new THREE.Float32BufferAttribute(a, w)); put('position', K.p, 3); put('normal', K.n, 3); put('dq', K.q, 3); if (col) put('dc', K.c, 3); if (uv) put('uv', K.u, 2); e.setIndex(K.i); e.computeBoundingSphere(); const o = new THREE.Mesh(e, m); o.matrixAutoUpdate = false; o.castShadow = false; o.receiveShadow = m !== G; o.renderOrder = ro; o.name = 'door'; o.userData.d = d; g.add(o); } }
}
// Doors open for whoever comes near on foot, the player or anybody else (CROWD.L: folk.js), wait a moment and close. Early enough for somebody who runs
export const CROWD = { L: [] }; const ease = q => q * q * (3 - 2 * q);
export function stepDoors(dt, P) {
  U.indoor.value += ((P.indoor ? 2.4 - U.night.value * 2.05 : 1) - U.indoor.value) * (1 - Math.exp(-dt * 2.2)); const foot = P.on && !P.car, px = P.pos.x, pz = P.pos.z;
  for (let i = 0; i < DOORS.length; i++) { const D = DOORS[i], r = D.F.r, n = D.F.n, x = px - D.x, z = pz - D.z, q = x * x + z * z, e = OPEN.array[D.i ?? i]; let near = foot && q < 60 && Math.abs(x * r[0] + z * r[1]) < D.w + 1.8 && Math.abs(x * n[0] + z * n[1]) < 4.6;
    if (!near && q < 6400) for (let k = 0; k < CROWD.L.length; k++) { const p = CROWD.L[k], a = p.x - D.x, b = p.z - D.z; if (a * a + b * b < 9 && Math.abs(a * r[0] + b * r[1]) < D.w + .4 && Math.abs(a * n[0] + b * n[1]) < 2.3 && Math.abs(p.y - D.y) < 2) { near = true; break; } }
    if (near) { if (!D.hold && D.k < .5 && q < 900) swish(1, 1 / (1 + q / 30)); D.hold = 1.7; } else if (D.hold > 0) { D.hold = Math.max(0, D.hold - dt); if (!D.hold && D.k && q < 900) swish(0, 1 / (1 + q / 30)); }
    e.y = e.x; const to = D.hold > 0 ? 1 : 0; if (D.k === to) continue; D.k = Math.min(1, Math.max(0, D.k + Math.sign(to - D.k) * dt / (to ? .6 : .9))); e.x = ease(D.k); }
}
