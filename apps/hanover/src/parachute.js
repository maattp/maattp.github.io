// Leaving an aeroplane in the air: a free fall, a ram-air canopy that is steered and flared, and the canopy left lying on the ground. Also what becomes of the aeroplane.
import { THREE, U, clamp, lerp } from './core.js';
import { height } from './ground.js'; import { waterY } from './water.js'; import { groundY } from './physics.js';
import { buildingsNear } from './city.js';
import { VP } from './cars.js'; import { chuteSound } from './audio.js'; import { hang } from './folk.js';
import { trunks } from './trees.js';
import { uniform } from './fast.js';
import { attribute, varying, vec2, vec4, float, mrt, normalize, dot, max, positionGeometry, normalGeometry, cameraViewMatrix } from 'three/tsl';
const OPEN = 150, LOW = 25, PIO = Math.PI, v3 = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z); let mine = null, lay = null, body = null, where = null; const LOOK = { tutor: [[.62, .012, .02], [.80, .80, .78]], piper: [[.80, .30, .015], [.02, .045, .16]], cessna: [[.85, .52, .02], [.03, .16, .34]] };
// ---- the canopy: nine cells on an arc over the harness, each blown up between its ribs, open at the nose; lines from the ribs to two risers
const R0 = 6.2, CH = 2.75, CELLS = 9, SUB = 4;
function shape() {            // colour: share of the first cloth, of the second, and of grey
  const p = [], n = [], c = [], ix = [], thick = t => 5 * .15 * CH * (.2969 * Math.sqrt(t) - .126 * t - .3516 * t * t + .2843 * t ** 3 - .1036 * t ** 4), S = CELLS * SUB, TT = [0, .015, .05, .12, .22, .35, .5, .66, .83, 1];
  const at = (i, t, up) => { const a = (i / S - .5) * 1.22, f = i / SUB % 1, puff = Math.sin(f * PIO) ** .6, y = thick(t) * (up ? 1 + .30 * puff : -.35 - .22 * puff) + (up ? .05 * puff * (1 - t) : 0), r = R0 + y; return [Math.sin(a) * r, 1.4 + Math.cos(a) * r, (t - .42) * CH + .05]; };
  for (const up of [1, 0]) { const o = p.length / 3, W = TT.length; for (let i = 0; i <= S; i++) for (const t of TT) p.push(...at(i, t, up)); for (let i = 0; i < S; i++) for (let j = 0; j < W - 1; j++) { const a = o + i * W + j, b = a + W; up ? ix.push(a, a + 1, b, b, a + 1, b + 1) : ix.push(a, b, a + 1, b, b + 1, a + 1); }
    for (let i = 0; i <= S; i++) for (const t of TT) { const k = Math.min(CELLS - 1, Math.floor(i / SUB)), q = k === 4 || k === 0 || k === 8 ? [0, 1] : [1, 0], seam = i % SUB ? 1 : .72, d = (up ? 1 : .8) * seam * (t < .02 && !up ? .15 : 1); c.push(q[0] * d, q[1] * d, 0); } }
  const line = (a, b, w, q) => { const o = p.length / 3, d = v3(b[0] - a[0], b[1] - a[1], b[2] - a[2]).normalize(), x = v3(0, 0, 1).cross(d).normalize(), y = d.clone().cross(x); for (const e of [a, b]) for (let k = 0; k < 3; k++) { const s = Math.sin(k * 2.0944) * w, m = Math.cos(k * 2.0944) * w; p.push(e[0] + x.x * m + y.x * s, e[1] + x.y * m + y.y * s, e[2] + x.z * m + y.z * s); c.push(...q); } for (let k = 0; k < 3; k++) { const l = (k + 1) % 3; ix.push(o + k, o + l, o + 3 + k, o + l, o + 3 + l, o + 3 + k); } };
  const GR = [0, 0, .42], BK = [0, 0, .02]; for (let i = 0; i <= S; i += SUB) { const s = i * 2 < S ? -1 : 1; for (const [t, z] of [[.06, -.07], [.34, -.02], [.62, .04]]) line([s * .25, 2.02, z], at(i, t, 0), .008, GR); if (i < SUB * 3 || i > S - SUB * 3) line([s * .30, 1.86, .06], at(i, 1, 0), .0065, [.7, 0, 0]); } for (const s of [-1, 1]) for (const z of [-.06, .04]) line([s * .17, 1.34, z], [s * .25, 2.04, z], .017, BK);
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(c, 3)); g.setIndex(ix); g.computeVertexNormals(); return g;
}
// one canopy: its place now and a picture ago, its two colours
let geo = null; export function canopy() {
  const M1 = uniform(new THREE.Matrix4()), M0 = uniform(new THREE.Matrix4()), T0 = uniform(new THREE.Vector3()), T1 = uniform(new THREE.Vector3());
  const m = new THREE.MeshStandardNodeMaterial({ side: THREE.DoubleSide }), wp = M1.mul(vec4(positionGeometry, 1)).xyz, n = normalize(varying(M1.mul(vec4(normalGeometry, 0)).xyz)), ca = attribute('color', 'vec3'), col = varying(T0.mul(ca.x).add(T1.mul(ca.y)).add(ca.z)), a = varying(VP.cur.mul(vec4(wp, 1))), b = varying(VP.prev.mul(M0.mul(vec4(positionGeometry, 1)))), N = cameraViewMatrix.mul(vec4(n, 0)).xyz.normalize();
  m.positionNode = wp; m.normalNode = N; m.colorNode = vec4(col, 1); m.roughnessNode = float(.7); m.metalnessNode = float(0); m.emissiveNode = col.mul(U.sunCol).mul(max(dot(n, U.sunDir).negate(), 0)).mul(.10);      // the sun shines through the cloth
  m.mrtNode = mrt({ normal: vec4(N.mul(.5).add(.5), .7), velocity: vec4(a.xy.div(a.w).sub(b.xy.div(b.w)).mul(vec2(.5, -.5)), 0, 1) });
  const mesh = new THREE.Mesh(geo ||= shape(), m); mesh.name = 'chute'; mesh.frustumCulled = false; mesh.matrixAutoUpdate = false; mesh.castShadow = true; mesh.receiveShadow = false; mesh.visible = false; where.add(mesh); return { mesh, M1, M0, T0, T1, tint(n) { const L = LOOK[n] || LOOK.cessna; T0.value.set(...L[0]); T1.value.set(...L[1]); }, free() { where.remove(mesh); m.dispose(); } };
}
export function initChute(scene) { where = scene; mine = canopy(); }
// ---- jumping
const above = p => p.y - Math.max(groundY(p.x, p.z, p.y + 1), waterY(p.x, p.z)); export const highUp = c => above(c.p) > 4 && c.on < 1;
export function jumpOut(P, c, inside, say) {
  if (!inside(c.p.x, c.p.z)) { say('Fly back over the map to jump'); return false; } if (above(c.p) < LOW) { say('Too low to jump'); return false; }
  c.empty = { t: 0, thr: Math.max(.35, Math.min(P.thr, .6)) }; P.v.copy(c.v); if (c.jet) { P.pos.copy(c.p).addScaledVector(c.u, 2.5); P.v.addScaledVector(c.u, 15); } else { P.pos.copy(c.p).addScaledVector(c.r, -1.9).addScaledVector(c.u, -1.6); P.v.addScaledVector(c.r, -3); }
  const yaw = Math.atan2(-c.f.x, -c.f.z); P.air = { open: false, k: 0, yaw, turn: 0, bank: 0, surge: 0, t: 0, n: c.h.n, first: P.air1 || false }; P.yaw = yaw; P.pitch = -.35; P.step = 0; P.wade = 0; P.swim = false; P.back = 0; lay = null; mine.mesh.visible = false; chuteSound('jump'); return true;
}
export function openChute(P) { const a = P.air; if (!a || a.open) return; a.open = true; a.yaw = P.yaw; if (P.pitch < -.25) a.level = 1; mine.tint(a.n); a.new = true; chuteSound('open'); }
const roofs = p => { let y = null; for (const b of buildingsNear(p.x, p.z)) for (const w of b.W) { const a = p.x - w.x, c = p.z - w.z, u = a * w.c + c * w.s, v = -a * w.s + c * w.c, pu = w.w / 2 + .5 - Math.abs(u), pv = w.d / 2 + .5 - Math.abs(v); if (pu <= 0 || pv <= 0) continue; const top = b.y + w.r; if (p.y > top - 1) { if (p.y < top + .05) y = Math.max(y ?? -1e9, top); } else if (pu < pv) { p.x += w.c * Math.sign(u) * pu; p.z += w.s * Math.sign(u) * pu; } else { p.x -= w.s * Math.sign(v) * pv; p.z += w.c * Math.sign(v) * pv; } } return y; };
// One step in the air. True once the feet are down.
export function fall(dt, P, I) {
  const a = P.air, v = P.v, G = 9.81, up = above(P.pos); a.t += dt; const mx = I.mx, my = I.my;
  if (!a.open) {                                 // arms and legs out: 53 m/s downwards, and a lean of the body carries one some way across
    const s = Math.sin(P.yaw), c = Math.cos(P.yaw), sp = v.length(), d = Math.min(45, G / 2809 * sp * sp) / Math.max(sp, .1); v.x += (-v.x * d + (s * my + c * mx) * 7) * dt; v.z += (-v.z * d + (c * my - s * mx) * 7) * dt; v.y += (-G - v.y * d) * dt; if (up < Math.max(OPEN, -v.y * 2.6) && a.t > .7) openChute(P);
  } else {
    a.k = Math.min(1, a.k + dt / 1.7); a.turn += (mx - a.turn) * Math.min(1, dt * 2.2); const dy = -a.turn * 1.05 * a.k * dt; a.yaw += dy; P.yaw += dy; if (a.level) { P.pitch += (-.16 - P.pitch) * Math.min(1, dt * 1.8); if (P.pitch > -.2) a.level = 0; }
    const dive = Math.max(0, -my), hold = Math.max(0, my), sp = 9.5 + dive * 6 - hold * 6, sink = 5.4 + dive * 7.5 - hold * 3.4 + Math.abs(a.turn) * 1.6, e = a.k * a.k, k = 1 - Math.exp(-dt * (.15 + 2.1 * e)), tx = -Math.sin(a.yaw) * sp, tz = -Math.cos(a.yaw) * sp; v.x += (tx - v.x) * k; v.z += (tz - v.z) * k; v.y += (-sink - v.y) * k - G * dt * (1 - e) * .8; a.bank += (-a.turn * .5 - a.bank) * Math.min(1, dt * 2.4); a.surge += ((dive * .16 - hold * .20) + (1 - a.k) * .5 - a.surge) * Math.min(1, dt * 2);
  }
  P.pos.addScaledVector(v, dt); const r = up < 60 ? roofs(P.pos) : null; if (r != null) { P.pos.y = r; v.y = Math.max(v.y, 0); if (Math.hypot(v.x, v.z) < 4) { v.x -= Math.sin(a.yaw) * 6 * dt; v.z -= Math.cos(a.yaw) * 6 * dt; } }      // feet slide over a roof and off its edge
  if (up < 9) trunks(P.pos.x, P.pos.z, 2, (x, z, r) => { const dx = P.pos.x - x, dz = P.pos.z - z, d = Math.hypot(dx, dz) || 1, q = r + .34 - d; if (q > 0) { P.pos.x += dx / d * q; P.pos.z += dz / d * q; } });
  P.step = 0; const w = waterY(P.pos.x, P.pos.z), g = groundY(P.pos.x, P.pos.z, P.pos.y + 2), wet = w > g + 1.1 && P.pos.y <= w - 1; if (!wet && P.pos.y > g) return false;
  const hit = -v.y; if (!wet) P.pos.y = g; v.y = 0; v.x *= .45; v.z *= .45; P.shake = clamp((hit - 2.5) * .08, 0, .8); lay = { t: 0, yaw: a.yaw, pos: P.pos.clone(), surge: a.surge }; P.air = null; chuteSound('land', wet ? 1.4 : 1); return true;
}
// How far the eye stands behind the person: 1 under the open canopy, 0 on foot
export const eyeBack = (dt, P) => { const w = P.air?.open && !P.air.first ? 1 : 0; P.back = clamp((P.back || 0) + clamp(w - (P.back || 0), -dt * 1.5, dt * .8), 0, 1); return P.back * P.back * (3 - 2 * P.back); };
const A = new THREE.Matrix4(), B = new THREE.Matrix4(), E = new THREE.Euler(0, 0, 0, 'YXZ');
// After the camera: where canopy and person are drawn
export function drawChute(dt, P) {
  if (!mine) return; const a = P.air; lay = spread(mine, a, lay, P.pos, P.pos, dt);
  body = hang(body, (P.back || 0) > .12 ? P.pos : null, (a ? a.yaw : P.yaw) + PIO);
}
// a: over somebody at pos, or null; lay: on the ground. What is left of lay comes back
export function spread(o, a, lay, pos, eye, dt) {
  const mesh = o.mesh, m = o.M1.value; o.M0.value.copy(m);
  if (a?.open) { const k = a.k, e = k * k * (3 - 2 * k), t = U.time.value; mesh.visible = true; m.makeTranslation(pos.x, pos.y + 1.3, pos.z).multiply(A.makeRotationFromEuler(E.set(a.surge + Math.sin(t * 1.1) * .012, a.yaw, a.bank + Math.sin(t * .8) * .015))).multiply(B.makeScale(.16 + .84 * e, .82 + .18 * e, .35 + .65 * e)).multiply(A.makeTranslation(0, -1.3, 0)); if (a.new) { o.M0.value.copy(m); a.new = false; } }
  else if (lay) { lay.t += dt; const e = clamp(lay.t / 2.2, 0, 1), q = e * e * (3 - 2 * e), p = lay.pos, gy = height(p.x + Math.sin(lay.yaw) * 6, p.z + Math.cos(lay.yaw) * 6); mesh.visible = eye.distanceTo(p) < (lay.far || 90); m.makeTranslation(p.x, lerp(p.y + 1.3, p.y + .1, q), p.z).multiply(A.makeRotationFromEuler(E.set(lerp(lay.surge, PIO / 2 - Math.atan2(gy - p.y, 6), q), lay.yaw, 0))).multiply(B.makeScale(1 - .25 * q, 1 - .12 * q, 1 - .93 * q)).multiply(A.makeTranslation(0, -1.3, 0)); if (!mesh.visible && !lay.far) lay = null; }
  else mesh.visible = false; return lay;
}
// ---- the aeroplane left behind flies a slow descending turn until it meets the ground, and stands at the airport again once nobody is near
export const pilotless = c => { const o = c.empty; if (c.on > 0 && c.v.length() < 25 || c.hit > 5 || c.wet || c.p.y - height(c.p.x, c.p.z) < 1.8) o.down = true; if (o.down) { c.smoke = false; return { thr: 0, brk: .3, steer: 0, pitch: 0, roll: 0, yaw: 0, flap: 0, park: c.v.length() < 1 }; } c.hold = -3.2; return { thr: o.thr, brk: 0, steer: 0, pitch: 0, roll: clamp((.22 - Math.atan2(-c.r.y, c.u.y)) * 1.4 - c.w.dot(c.f) * .3, -1, 1), yaw: 0, flap: 0 }; };
export function stepEmpty(dt, P, Tr) { for (const c of Tr.loose) { const o = c.empty, h = c.stand; if (!o || !h) continue; o.t += dt; const d = c.p.distanceTo(P.pos); if (!(o.t > 25 && d > (o.down ? 700 : 2500) || o.t > 150 && d > 500) || Math.hypot(h[0] - P.pos.x, h[1] - P.pos.z) < 300) continue; c.empty = null; c.power = 0; c.gearUp = false; c.gearK = 1; c.flap = 0; c.lid = c.jet ? 1 : 0; c.lit0 = null; c.hit = 0; c.rest = 0; c.ctl = { e: 0, a: 0, r: 0 }; c.place(...h); } }
