// Rivers and ponds: a mesh cut from the lidar water levels. The surface runs with the current (data/flow.bin), breaks white over riffles, and lets the bed show through where it is shallow.
// waterY(x, z) is what floats and splashes ask.
import { THREE, BARE, U, PHONE, gz, drop, Blocks, Grow, HALF, HN, NZ, CELL, clamp, rng } from './core.js';
import { chunked, look, beyond } from './chunks.js';
import { loadBlock, blockWater, inside } from './block.js';
import { setDams, cutDams } from './dams.js'; import { heightAt } from './terrain.js'; import { height, H16, KL, onGround } from './ground.js';
import { gMean, gC, nz, raw } from './gtex.js';
import { Fn, vec2, vec3, vec4, float, positionWorld, mix, smoothstep, cameraViewMatrix, normalize, length, attribute, varying, texture, fract, abs, exp, dFdx, dFdy, max, min, property, dot, refract, floor, If } from 'three/tsl';
// level (cm above 200 m, 0 = dry) and the three planes of the current, as blocks of 64 x 64 cells: whole grids would be 160 MB, nearly all of it dry land
let WL, FL; export async function loadWater() { const n = HN * NZ, w = new Uint8Array(await gz('data/water.bin')); await loadBlock(); blockWater((i, j, v) => { const k = j * HN + i; w[k] = v & 255; w[k + n] = v >> 8; }); await onGround; banks(w, n); WL = new Blocks(Uint16Array, HN, 6, w, w.subarray(n), NZ); drop(w); const f = new Uint8Array(await gz('data/flow.bin')); FL = [0, 1, 2].map(i => new Blocks(Uint8Array, HN, 6, f.subarray(i * n), null, NZ)); drop(f); }
// The survey carries the surface 12 m past every shore, so that it ends inside the bank; where the bank is flat or low it lay on lawns and round houses (29 ha of the map). There the first 4 m of bank are
// raised to just above the water, and past them there is none.
const LAWN = [[1182, -560], [1160, -604], [1052, -1106], [1240, -550]];      // ten metres of 'water' on the map in a back yard, against the house: grass
const FILL = [[-10157, 3121, 15], [1095, 1708, 12]];      // x, z, radius: the corner of a building stood in the water
// Water the map does not know, read off the photo in Mildmay: the pond of the Rotary Park (level, outline) and Otter Creek beside it, against the flow ([x, z, level])
const POND = [298.2, [[-7616, 11668], [-7617, 11675], [-7613, 11684], [-7607, 11695], [-7601, 11702], [-7593, 11706], [-7585, 11704], [-7579.4, 11697], [-7579, 11688], [-7583, 11681], [-7586.4, 11679], [-7586, 11675], [-7580, 11670], [-7579, 11664], [-7584, 11659], [-7598, 11659], [-7610, 11662]]];
const BROOK = [[-7459, 11958, 298.8], [-7461, 11947, 298.77], [-7463, 11932, 298.7], [-7469, 11924, 298.51], [-7478, 11918, 298.36], [-7490, 11900, 298.18], [-7504, 11884, 298.09], [-7504, 11868, 298.02], [-7498, 11856, 297.95], [-7492, 11840, 297.9], [-7502, 11836, 297.82], [-7522, 11834, 297.7], [-7532, 11824, 297.65], [-7536, 11808, 297.59], [-7534, 11790, 297.5], [-7520, 11781, 297.3], [-7506, 11780, 297.16], [-7502, 11756, 296.78], [-7512, 11738, 296.66], [-7522, 11716, 296.59], [-7533, 11712, 296.55], [-7540, 11692, 296.52], [-7548, 11665, 296.42], [-7555, 11638, 296.13], [-7550, 11623, 295.9], [-7552, 11610, 295.75], [-7570, 11575, 295.58], [-7580, 11563, 295.52], [-7587, 11538, 295.39], [-7568, 11517, 295.27], [-7566, 11495, 295.22], [-7582, 11488, 295.17]];
function unmapped(w, n) {
  const K = KL, H = H16, cell = (x0, z0, x1, z1, f) => { for (let j = (z0 + HALF) / CELL | 0; j <= (z1 + HALF) / CELL; j++) for (let i = (x0 + HALF) / CELL | 0; i <= (x1 + HALF) / CELL; i++) f(j * HN + i, (i + .5) * CELL - HALF, (j + .5) * CELL - HALF); }, near = (P, x, z, shut) => { let b = [1e9, 0]; for (let i = shut ? 0 : 1; i < P.length; i++) { const p = P.at(i - 1), q = P[i], dx = q[0] - p[0], dz = q[1] - p[1], t = clamp(((x - p[0]) * dx + (z - p[1]) * dz) / (dx * dx + dz * dz || 1), 0, 1), d = Math.hypot(x - p[0] - dx * t, z - p[1] - dz * t); if (d < b[0]) b = [d, p[2] + (q[2] - p[2]) * t]; } return b; };
  const wet = (k, y, d, deep) => { const v = Math.round((y - 200) * 100); w[k] = v & 255; w[k + n] = v >> 8; if (d < 0) { H[k] = Math.min(H[k], v - Math.min(deep, 25 - d * 14)); K[k] = K[k] & 240 | 2; } else H[k] = Math.max(H[k], v + 5); };
  cell(-7626, 11648, -7568, 11716, (k, x, z) => { let on = false; const P = POND[1]; for (let i = 0, j = P.length - 1; i < P.length; j = i++) if (P[i][1] > z !== P[j][1] > z && x < (P[j][0] - P[i][0]) * (z - P[i][1]) / (P[j][1] - P[i][1]) + P[i][0]) on = !on; const d = near(P, x, z, 1)[0] * (on ? -1 : 1); if (d < 5) wet(k, POND[0], d + .6, 170); });
  cell(-7600, 11476, -7450, 11968, (k, x, z) => { const [d, y] = near(BROOK, x, z); if (d < 7) wet(k, y, d - 2.6, 40); });
}
function banks(w, n) {
  unmapped(w, n); setDams(w, n, H16);
  const K = KL, H = H16; for (const [x, z] of LAWN) { const ci = (x + HALF) / CELL | 0, cj = (z + HALF) / CELL | 0; for (let j = cj - 6; j <= cj + 6; j++) for (let i = ci - 6; i <= ci + 6; i++) { const k = j * HN + i, v = w[k] | w[k + n] << 8; if (!v) continue; H[k] = Math.max(H[k], v); w[k] = w[k + n] = 0; if ((K[k] & 15) === 2) K[k] = 9; } }
  for (const [x, z, r] of FILL) { const q = Math.ceil(r / CELL), ci = (x + HALF) / CELL | 0, cj = (z + HALF) / CELL | 0; for (let j = cj - q; j <= cj + q; j++) for (let i = ci - q; i <= ci + q; i++) { if (Math.hypot((i + .5) * CELL - HALF - x, (j + .5) * CELL - HALF - z) > r) continue; const k = j * HN + i, v = w[k] | w[k + n] << 8; if (!v) continue; H[k] = Math.max(H[k], v + 12); w[k] = w[k + n] = 0; if ((K[k] & 15) === 2) K[k] = 9; } }
  const near = [-1, 1, -HN, HN, -HN - 1, -HN + 1, HN - 1, HN + 1]; for (let i = HN; i < n - HN; i++) {
    const v = w[i] | w[i + n] << 8; if (!v || H[i] >= v) continue; const c = K[i] & 15; if (c === 2 || c === 12) continue; const x = (i % HN) * CELL - HALF, z = (i / HN | 0) * CELL - HALF; if (inside(x, z)) continue;
    let shore = false; for (const d of near) if ((K[i + d] & 15) === 2) { shore = true; break; } if (shore) H[i] = v + 4; else w[i] = w[i + n] = 0; }
}
const level = (x, z) => WL.at(clamp((x + HALF) / CELL | 0, 0, HN - 1), clamp((z + HALF) / CELL | 0, 0, NZ - 1));
export const waterY = (x, z) => { const v = level(x, z); return v ? 200 + v * .01 : -1e9; };
// tiling ripples: slope in RG, height in B, fine froth in A
function ripples(n = 512) {
  const r = rng(77), W = []; for (let i = 0; i < 46; i++) { const f = 2 + Math.pow(r(), 1.5) * 34, a = r() * 6.283, kx = Math.round(Math.cos(a) * f), ky = Math.round(Math.sin(a) * f), k = Math.hypot(kx, ky) || 1; W.push([kx, ky || 1, r() * 6.283, 1 / Math.pow(k, 1.12)]); }
  const H = new Float32Array(n * n), GX = new Float32Array(n * n), GY = new Float32Array(n * n); const S = Array.from({ length: n }, (_, i) => Math.sin(i / n * 6.283185)), E1 = Float64Array.from(S, s => Math.exp(s - 1)), E2 = E1.map((e, i) => e * S[(i + n / 4) % n]);
  for (const [kx, ky, p, a] of W) { const P = Math.round(p / 6.283185 * n); for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) { const q = kx * x + ky * y + P & n - 1, i = y * n + x, g = a * E2[q]; H[i] += a * E1[q]; GX[i] += g * kx; GY[i] += g * ky; } }
  let m = 0, v = 0, g = 0; for (let i = 0; i < n * n; i++) { m += H[i]; g += GX[i] ** 2 + GY[i] ** 2; } m /= n * n; for (const h of H) v += (h - m) ** 2; v = Math.sqrt(v / n / n); g = Math.sqrt(g / n / n / 2);
  const o = new Uint8Array(n * n * 4), q = x => clamp(x, 0, 255); for (let i = 0; i < n * n; i++) { o[i * 4] = q(128 + GX[i] / g * 42); o[i * 4 + 1] = q(128 + GY[i] / g * 42); o[i * 4 + 2] = q(128 + (H[i] - m) / v * 45); o[i * 4 + 3] = 90 + r() * 165; }
  const t = new THREE.DataTexture(o, n, n, THREE.RGBAFormat); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.generateMipmaps = true; t.anisotropy = 8; t.needsUpdate = true; return t;
}
// kept apart from buildWater: its shader functions live as long as the game, and would keep all this alive with them
function surface() {
  const P = new Grow(Float32Array, 3e5), F = new Grow(Float32Array, 3e5), B = PHONE ? 44 : 22, tiles = Array.from({ length: B * Math.ceil(B * NZ / HN) }, () => null); let up = new Int32Array(HN).fill(-1), dn = new Int32Array(HN).fill(-1);
  const v = (ids, x, z, w) => { let i = ids[x]; if (i < 0) { ids[x] = i = P.length / 3; P.push((x + .5) * CELL - HALF, 200 + w * .01, (z + .5) * CELL - HALF); const fx = FL[0].at(x, z), fz = FL[1].at(x, z), on = fx || fz; F.push(on ? (fx - 128) / 127 : 0, on ? (fz - 128) / 127 : 0, FL[2].at(x, z) / 248); } return i; };
  for (let z = 0; z < NZ - 1; z++) { for (let x = 0; x < HN - 1; x++) { if (!(x & 63) && WL.I[(z >> 6) * WL.w + (x >> 6)] === -1) { x += 63; continue; } const wa = WL.at(x, z), wb = wa && WL.at(x + 1, z), wc = wb && WL.at(x, z + 1), wd = wc && WL.at(x + 1, z + 1); if (!wd) continue; if (cutDams((x + .5) * CELL - HALF, (z + .5) * CELL - HALF, o => { const k = P.length / 3, T = tiles[(z * B / HN | 0) * B + (x * B / HN | 0)] ||= new Grow(Uint32Array, 384), fx = FL[0].at(x, z), fz = FL[1].at(x, z), on = fx || fz; for (const p of o) { P.push(...p); F.push(on ? (fx - 128) / 127 : 0, on ? (fz - 128) / 127 : 0, FL[2].at(x, z) / 248); } for (let i = 2; i < o.length; i++) T.push(k, k + i - 1, k + i); })) continue; const a = v(up, x, z, wa), b = v(up, x + 1, z, wb), c = v(dn, x, z + 1, wc), d = v(dn, x + 1, z + 1, wd); (tiles[(z * B / HN | 0) * B + (x * B / HN | 0)] ||= new Grow(Uint32Array, 384)).push(a, c, b, b, c, d); } const t = up; up = dn; dn = t.fill(-1); }
  const p = P.take(), n = tiles.reduce((a, t) => a + (t?.length || 0), 0), I = new Uint32Array(n), Q = []; let q = 0; const p3 = new THREE.Vector3(); for (const t of tiles) if (t) { const i = t.take(); I.set(i, q); const bx = new THREE.Box3(); for (const k of i) bx.expandByPoint(p3.fromArray(p, k * 3)); Q.push([q, i.length, bx.getBoundingSphere(new THREE.Sphere()), 1e9]); q += i.length; drop(i); }
  FL = null; return { P: p, F: F.take(), I, Q };
}
export function buildWater(scene) { if (BARE) { const o = new THREE.Group(); o.name = 'water'; o.userData.update = () => {}; return o; }
  const { P, F, I, Q } = surface(), n0 = P.length / 3, W = new Int8Array(n0 * 4);      // the current: the two directions as they were measured (1/127), then the speed in two halves
  for (let i = 0; i < n0; i++) { const v = Math.round(F[i * 3 + 2] * 248); W[i * 4] = Math.round(F[i * 3] * 127); W[i * 4 + 1] = Math.round(F[i * 3 + 1] * 127); W[i * 4 + 2] = v >> 1; W[i * 4 + 3] = v & 1; } drop(F);
  const nor = new Int8Array(n0 * 4); for (let i = 1; i < nor.length; i += 4) nor[i] = 127; const m = new THREE.MeshStandardNodeMaterial({ metalness: 0 });
  const rip = ripples(), w0 = positionWorld.xz, dist = length(positionWorld.sub(U.cam)), flow = varying((f => vec3(f.xy, f.z.mul(2).add(f.w).mul(127 / 248)))(attribute('flow', 'vec4')), 'vFlow'), nrm = property('vec4', 'waterN');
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
    const n1 = nz(w2.div(13), dx.div(13), dy.div(13)).toVar(), peb = raw(gC, 1, w2.mul(.45), dx.mul(.45), dy.mul(.45)).rgb.div(vec3(...gMean[1])), stone = smoothstep(.35, .6, n1.x.add(rf.mul(.3))), ca = smoothstep(.55, .95, a2.z.mul(.6).add(a3.z.mul(.5))).mul(smoothstep(1.3, .1, dep)), bed = mix(vec3(.070, .056, .034), vec3(.135, .112, .074).mul(peb.mul(.8).add(.2)), stone).mul(ca.mul(.9).add(.75)).mul(mix(vec3(1), vec3(.72, .86, .55), smoothstep(.5, .75, n1.y).mul(.7))).toVar();
    const clr = smoothstep(27, 25, length(w.sub(vec2(4909, 1970)))).mul(.55).add(smoothstep(39, 37, length(w.sub(vec2(6152, 847))))).toVar(); bed.assign(mix(bed, vec3(.24, .215, .16).mul(peb.mul(.25).add(.75)), clr));      // two dug ponds with sand bottoms are clear
    const tr = exp(path.mul(mix(vec3(1.75, 1.25, 2.3), vec3(1.35, .50, .52), clr)).negate()), body = mix(mix(vec3(.026, .030, .015), vec3(.017, .026, .017), smoothstep(.05, .4, sp).oneMinus()).mul(n0.z.mul(.5).add(.75)), vec3(.017, .046, .050), clr), c = mix(body, bed, tr).toVar();
    // white water over riffles, a thin lip along the bank, flecks carried down
    const lace = a2.z.mul(.50).add(a3.z.mul(.42)).add(a1.z.mul(.16)), foam = max(smoothstep(.66, .84, lace.add(rf.mul(.24)).sub(.10)).mul(smoothstep(.15, .7, rf)), smoothstep(.09, .015, dep0).mul(smoothstep(.5, .7, a3.z)).mul(sp.mul(.8).add(.05))).toVar(), fleck = smoothstep(.79, .86, a3.z.mul(.5).add(a2.z.mul(.4)).add(n0.w.mul(.12))).mul(smoothstep(.2, .5, sp)).mul(.18); foam.assign(max(foam, fleck).mul(mix(float(1), float(.45), smoothstep(.02, .4, px))));
    c.assign(mix(c, vec3(.50, .51, .48), foam.mul(.82)));
    const far = smoothstep(.02, .9, px); nrm.assign(vec4(N, max(mix(float(.045), float(.20), far).add(rf.mul(.06)), foam.mul(.6)))); return c;
  })().toVar();
  m.colorNode = vec4(col, 1); m.roughnessNode = nrm.w.add(col.x.mul(0)); m.normalNode = Fn(() => cameraViewMatrix.mul(vec4(nrm.xyz.add(col.x.mul(0)), 0)).xyz.normalize())();
  const grp = chunked('water', { position: [P, 3], normal: [nor, 4, true], flow: [W, 4, true] }, I, Q, m), up = grp.userData.update;
  // from the ground a river far off lies hidden behind its banks and the woods. (This runs before the town's update, which asks for the same view)
  grp.userData.update = cam => { look(cam, cam.position.y - height(cam.position.x, cam.position.z)); const far = beyond(2600); for (const q of Q) q[3] = far; up(cam); }; scene.add(grp); return grp;
}
