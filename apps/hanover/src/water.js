// Rivers and ponds: a mesh cut from the lidar water levels. The surface runs with the current (data/flow.bin), breaks white over riffles, and lets the bed show through where it is shallow.
// waterY(x, z) is what floats and splashes ask.
import { THREE, U, gz, drop, HALF, HN, CELL, clamp, rng } from './core.js';
import { chunked } from './chunks.js';
import { heightAt } from './terrain.js';
import { gMean, gC, nz, raw } from './gtex.js';
import { Fn, vec2, vec3, vec4, float, positionWorld, mix, smoothstep, cameraViewMatrix, normalize, length, attribute, varying, texture, fract, abs, exp, dFdx, dFdy, max, min, property, dot, refract, floor, If } from 'three/tsl';
let WL, FL; export async function loadWater() { const [w, f] = await Promise.all([gz('data/water.bin'), gz('data/flow.bin')]), b = new Uint8Array(w), n = HN * HN; WL = new Uint16Array(n); for (let i = 0; i < n; i++) WL[i] = b[i] | b[i + n] << 8; drop(w); FL = new Uint8Array(f); }
// Once the water is built only blocks of 64 x 64 cells with water in them are kept: the full grids are 160 MB.
let BI = null, BD; const BN = Math.ceil(HN / 64);
function pack() {
  const at = new Int16Array(BN * BN).fill(-1); let n = 0; for (let k = 0; k < HN * HN; k++) if (WL[k]) { const q = ((k / HN | 0) >> 6) * BN + (k % HN >> 6); if (at[q] < 0) at[q] = n++; }
  BD = new Uint16Array(n * 4096); for (let q = 0; q < BN * BN; q++) if (at[q] >= 0) for (let j = 0, z = (q / BN | 0) * 64; j < 64 && z + j < HN; j++) { const x = q % BN * 64, k = (z + j) * HN + x; BD.set(WL.subarray(k, k + Math.min(64, HN - x)), at[q] * 4096 + j * 64); }
  drop(WL); drop(FL); WL = FL = null; BI = at;
}
const level = (x, z) => { const j = clamp((z + HALF) / CELL | 0, 0, HN - 1), i = clamp((x + HALF) / CELL | 0, 0, HN - 1); if (!BI) return WL[j * HN + i]; const b = BI[(j >> 6) * BN + (i >> 6)]; return b < 0 ? 0 : BD[b * 4096 + (j & 63) * 64 + (i & 63)]; };
export const waterY = (x, z) => { const v = level(x, z); return v ? 200 + v * .01 : -1e9; };
// tiling ripples: slope in RG, height in B, fine froth in A
function ripples(n = 512) {
  const r = rng(77), W = []; for (let i = 0; i < 46; i++) { const f = 2 + Math.pow(r(), 1.5) * 34, a = r() * 6.283, kx = Math.round(Math.cos(a) * f), ky = Math.round(Math.sin(a) * f), k = Math.hypot(kx, ky) || 1; W.push([kx, ky || 1, r() * 6.283, 1 / Math.pow(k, 1.12)]); }
  const H = new Float32Array(n * n), GX = new Float32Array(n * n), GY = new Float32Array(n * n); const S = Array.from({ length: n }, (_, i) => Math.sin(i / n * 6.283185)), sn = i => S[((i % n) + n) % n];
  for (const [kx, ky, p, a] of W) { const P = Math.round(p / 6.283185 * n); for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) { const q = kx * x + ky * y + P, s = sn(q), c = sn(q + n / 4), i = y * n + x, e = Math.exp(s - 1); H[i] += a * e; GX[i] += a * e * c * kx; GY[i] += a * e * c * ky; } }
  let m = 0, v = 0, g = 0; for (let i = 0; i < n * n; i++) { m += H[i]; g += GX[i] ** 2 + GY[i] ** 2; } m /= n * n; for (const h of H) v += (h - m) ** 2; v = Math.sqrt(v / n / n); g = Math.sqrt(g / n / n / 2);
  const o = new Uint8Array(n * n * 4), q = x => clamp(x, 0, 255); for (let i = 0; i < n * n; i++) { o[i * 4] = q(128 + GX[i] / g * 42); o[i * 4 + 1] = q(128 + GY[i] / g * 42); o[i * 4 + 2] = q(128 + (H[i] - m) / v * 45); o[i * 4 + 3] = 90 + r() * 165; }
  const t = new THREE.DataTexture(o, n, n, THREE.RGBAFormat); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.generateMipmaps = true; t.anisotropy = 8; t.needsUpdate = true; return t;
}
export function buildWater(scene) {
  const id = new Map(), P = [], F = [], B = 22, tiles = Array.from({ length: B * B }, () => []), v = k => { let i = id.get(k); if (i === undefined) { id.set(k, i = P.length / 3); P.push((k % HN + .5) * CELL - HALF, 200 + WL[k] * .01, ((k / HN | 0) + .5) * CELL - HALF); const n = HN * HN, fx = FL[k], on = fx || FL[k + n]; F.push(on ? (fx - 128) / 127 : 0, on ? (FL[k + n] - 128) / 127 : 0, FL[k + 2 * n] / 248); } return i; };
  for (let z = 0; z < HN - 1; z++) for (let x = 0; x < HN - 1; x++) { const k = z * HN + x; if (!WL[k] || !WL[k + 1] || !WL[k + HN] || !WL[k + HN + 1]) continue; const a = v(k), b = v(k + 1), c = v(k + HN), d = v(k + HN + 1); tiles[(z * B / HN | 0) * B + (x * B / HN | 0)].push(a, c, b, b, c, d); }
  const nor = new Float32Array(P.length); for (let i = 1; i < nor.length; i += 3) nor[i] = 1; const m = new THREE.MeshStandardNodeMaterial({ metalness: 0 });
  const rip = ripples(), w0 = positionWorld.xz, dist = length(positionWorld.sub(U.cam)), flow = varying(attribute('flow', 'vec3'), 'vFlow'), nrm = property('vec4', 'waterN');
  const col = Fn(() => {
    const w = w0.toVar(), dx = dFdx(w).toVar(), dy = dFdy(w).toVar(), px = max(length(dx), length(dy)).toVar(), sp = length(flow.xy).toVar(), t = U.time, n0 = nz(w.div(60), dx.div(60), dy.div(60)).toVar(), rf = smoothstep(.25, .85, flow.z.add(n0.x.sub(.5).mul(.5))).mul(smoothstep(.1, .3, sp)).toVar();
    const dep0 = positionWorld.y.sub(heightAt(w)).toVar(), vel = flow.xy.mul(rf.mul(1.1).add(.55)).toVar(), s = vec3(0).toVar();
    // each layer slides along the current for a while and is swapped for a fresh copy before it stretches
    const lay = (L, T, k, a) => { const q = t.div(T).add(k).add(n0.y.mul(.6)), f0 = fract(q), f1 = fract(q.add(.5)), wt = abs(f0.mul(2).sub(1)), drift = vec2(.11, .07).mul(t).mul(k * .4 + .5), at = (f, o) => texture(rip, w.sub(vel.mul(f.sub(.5).mul(T))).sub(drift).div(L).add(o)).grad(dx.div(L), dy.div(L)); const v = mix(at(f0, k), at(f1, k + .37), wt).toVar(); s.addAssign(vec3(v.xy.sub(.502).mul(a), v.z.sub(.5).mul(a))); return v; };
    const calm = smoothstep(.05, .35, sp).mul(.65).add(.35), a1 = lay(11, 14, .1, .10).toVar(), a2 = lay(3.1, 5, .43, .16).toVar(), a3 = lay(.83, 2.4, .71, .13).toVar(), amp = calm.mul(rf.mul(2.2).add(1)).mul(U.wind.mul(.25).add(.75)).toVar(); s.mulAssign(amp);
    If(U.rain.greaterThan(.02), () => { const q = w.mul(1.7), r = nz(q.add(vec2(t.mul(1.3), t.mul(.9))), dx.mul(1.7), dy.mul(1.7)).xw.add(nz(q.mul(1.3).sub(vec2(t.mul(1.1), t.mul(1.7))), dx.mul(2.2), dy.mul(2.2)).wx).sub(1); s.addAssign(vec3(r.mul(.35).mul(U.rain).mul(smoothstep(80, 10, dist)), 0)); });
    const N = normalize(vec3(s.x.negate(), 1, s.y.negate())).toVar(), V = normalize(positionWorld.sub(U.cam)).toVar();
    // the bed, bent by the surface
    const R = refract(V, N, float(.752)).toVar(), w2 = w.add(R.xz.div(R.y.negate().max(.25)).mul(dep0.clamp(0, 2.2))).toVar(), dep = positionWorld.y.sub(heightAt(w2)).max(dep0.min(.04)).toVar(), path = dep.max(0).div(R.y.negate().max(.35)).toVar();
    const n1 = nz(w2.div(13), dx.div(13), dy.div(13)).toVar(), peb = raw(gC, 1, w2.mul(.45), dx.mul(.45), dy.mul(.45)).rgb.div(vec3(...gMean[1])), stone = smoothstep(.35, .6, n1.x.add(rf.mul(.3))), ca = smoothstep(.55, .95, a2.z.mul(.6).add(a3.z.mul(.5))).mul(smoothstep(1.3, .1, dep)), bed = mix(vec3(.070, .056, .034), vec3(.135, .112, .074).mul(peb.mul(.8).add(.2)), stone).mul(ca.mul(.9).add(.75)).mul(mix(vec3(1), vec3(.72, .86, .55), smoothstep(.5, .75, n1.y).mul(.7)));
    const tr = exp(path.mul(vec3(1.75, 1.25, 2.3)).negate()), body = mix(vec3(.026, .030, .015), vec3(.017, .026, .017), smoothstep(.05, .4, sp).oneMinus()).mul(n0.z.mul(.5).add(.75)), c = mix(body, bed, tr).toVar();
    // white water over riffles, a thin lip along the bank, flecks carried down
    const lace = a2.z.mul(.50).add(a3.z.mul(.42)).add(a1.z.mul(.16)), foam = max(smoothstep(.66, .84, lace.add(rf.mul(.24)).sub(.10)).mul(smoothstep(.15, .7, rf)), smoothstep(.09, .015, dep0).mul(smoothstep(.5, .7, a3.z)).mul(sp.mul(.8).add(.05))).toVar(), fleck = smoothstep(.79, .86, a3.z.mul(.5).add(a2.z.mul(.4)).add(n0.w.mul(.12))).mul(smoothstep(.2, .5, sp)).mul(.18); foam.assign(max(foam, fleck).mul(mix(float(1), float(.45), smoothstep(.02, .4, px))));
    c.assign(mix(c, vec3(.50, .51, .48), foam.mul(.82)));
    const far = smoothstep(.02, .9, px); nrm.assign(vec4(N, max(mix(float(.045), float(.20), far).add(rf.mul(.06)), foam.mul(.6)))); return c;
  })().toVar();
  m.colorNode = vec4(col, 1); m.roughnessNode = nrm.w.add(col.x.mul(0)); m.normalNode = Fn(() => cameraViewMatrix.mul(vec4(nrm.xyz.add(col.x.mul(0)), 0)).xyz.normalize())();
  const n = tiles.reduce((a, t) => a + t.length, 0), I = new Uint32Array(n), Q = []; let q = 0; const p3 = new THREE.Vector3(); for (const t of tiles) if (t.length) { I.set(t, q); const bx = new THREE.Box3(); for (const i of t) bx.expandByPoint(p3.fromArray(P, i * 3)); Q.push([q, t.length, bx.getBoundingSphere(new THREE.Sphere()), 1e9]); q += t.length; }
  const grp = chunked('water', { position: [new Float32Array(P), 3], normal: [nor, 3], flow: [new Float32Array(F), 3] }, I, Q, m);
  scene.add(grp); pack(); return grp;
}
