// Drivers on a lane graph: car-following, curve speeds, stop signs, signals, gaps for left turns. Cars you hit become real bodies.
import { THREE, U, S, clamp, rng, PHONE } from './core.js';
import { R, roadAt, pave, controls } from './roads.js';
import { C, buildingsNear, allKind, inW } from './city.js';
import { height, klass } from './ground.js';
import { waterY } from './water.js';
import { T, trunks } from './trees.js';
import { cropAt } from './crops.js';
import { laneAt } from './farmlanes.js';
import { flatten } from './grass.js';
import { AIR } from './airport.js';
import { Body, loadModel, LIT, M, CAMO } from './cars.js';
import { Car, overlap, bump, groundY, SPEC } from './physics.js';
const v3 = (x, y, z) => new THREE.Vector3(x, y, z), rnd = Math.random;
import { STALLS, share, rankStalls } from './strip.js'; import { onRoad } from './folk.js'; import { prepLanes, lateral, laneAllows, nextLane, lastLane, joinClear, changeLane } from './lanes.js';
const MIX = [['f150', 9], ['ram', 6], ['pickup90', 4], ['civic', 9], ['compact', 5], ['hatch', 5], ['minivan', 7], ['suvgen', 7], ['tucson', 7], ['compass', 6], ['q7', 2], ['model3', 3], ['cruze', 6], ['corolla', 6], ['fj', 3], ['c10', 4], ['passat', 4], ['sedan10', 5], ['suburban', 3], ['bronco', 1.4], ['mustang', 1], ['camaro', .8], ['corvette', .25]], WORK = [['sprinter', 3], ['service', 1.5], ['postvan', 1.5], ['schoolbus', .6], ['garbage', .6], ['towtruck', .8], ['cascadia', 2.2], ['dump', 1.6], ['crownvic', .7], ['ambulance', .3]];
const pick = (a, r) => { let t = a.reduce((s, q) => s + q[1], 0) * r; for (const q of a) if ((t -= q[1]) <= 0) return q[0]; return a[0][0]; };
export const PAINT = [[0xd9d9d6, 24], [0x0c0d0f, 20], [0x4c4f53, 18], [0x9b9ea1, 14], [0x7a0d10, 8], [0x14305c, 8], [0x2f3b45, 4], [0x3d1c12, 2], [0x1f3a2a, 2], [0x8a7a5a, 2]];
export const paint = r => pick(PAINT, r); const FIX = { crownvic: 0xf2f2f0, cascadia: 0x8c1414, sprinter: 0xe6e6e2 };
const OWN = { corolla: [[0x96141c, 40], [0xb4b7ba, 20], [0xe4e4e1, 14], [0x111214, 12], [0x55595d, 8], [0x2a3f5c, 6]], c10: [[0x1f4a7c, 1]], fj: [[0xf0f0ec, 60], [0xe0a81c, 22], [0x2d62a8, 20], [0xa3a7a9, 16], [0x111214, 16], [0x9c1b1b, 12], [0x6d6a4a, 14]] };   // the paints they were sold in
const colour = (n, r) => FIX[n] ?? (OWN[n] ? pick(OWN[n], r) : paint(r));
export const cars = [], parked = new Map(), loose = [];
export const self = { d: null };      // the player's car while it drives itself (fsd.js): to the others it is one more driver, with a place on the road and a turn at junctions
const every = () => self.d ? [...cars, self.d] : cars;
const drivable = e => e.c < 4 && !(e.own && e.c === 3), segsOn = new Map(), turning = new Map(); let signals = [];
export function initTraffic() {
  if (!R.nodes[0].E) controls();             // signals, stop signs and stop lines are set where the paint is (roads.js)
  for (const e of R.edges) { if (!drivable(e)) continue; e.ta = Math.min(R.nodes[e.a].E.length > 2 ? (e.sa ?? 5) + .5 : .4, e.L * .42); e.tb = Math.min(R.nodes[e.b].E.length > 2 ? (e.sb ?? 5) + .5 : .4, e.L * .42);
    e.vk = new Float32Array(e.n).fill(99); for (let k = 1; k < e.n - 1; k++) { const P = e.P, a = Math.atan2(P[k * 3 + 2] - P[k * 3 - 1], P[k * 3] - P[k * 3 - 3]), b = Math.atan2(P[k * 3 + 5] - P[k * 3 + 2], P[k * 3 + 3] - P[k * 3]), d = Math.abs(Math.atan2(Math.sin(b - a), Math.cos(b - a))), l = (e.S[k + 1] - e.S[k - 1]) / 2; e.vk[k] = Math.sqrt(2.3 * Math.max(l, 6) / Math.max(d, .002)); } }
  prepLanes(laneOff);
  signals = R.nodes.filter(n => n.sig); for (const n of signals) { const a = away(n, n.E[0]); n.ax = a; n.off = (n.x * .37 + n.z * .11) % 60; }
  // a phone gets a dozen kinds, one at a time (warm.js): all of them at once is what closed it
  if (PHONE) { const keep = new Set(['f150', 'pickup90', 'civic', 'minivan', 'suvgen', 'tucson', 'cruze', 'corolla', 'fj', 'c10', 'hatch', 'sprinter', 'cascadia', 'schoolbus']); for (const L of [MIX, WORK]) L.splice(0, L.length, ...L.filter(([n]) => keep.has(n))); }
  else fetchKinds();
}
export const kinds = () => [...new Set([...MIX, ...WORK].map(([n]) => n))];
export async function fetchKinds() { for (const [n] of [...MIX, ...WORK]) { const p = loadModel(n); if (PHONE) { await p; await new Promise(r => setTimeout(r, 250)); } }
}
const away = (n, e) => { const s = R.nodes[e.a] === n ? 0 : e.n - 1, t = s ? e.n - 2 : 1, dx = e.P[t * 3] - e.P[s * 3], dz = e.P[t * 3 + 2] - e.P[s * 3 + 2], l = Math.hypot(dx, dz) || 1; return [dx / l, dz / l]; };
// seconds of green left on this road, or -1
export const sigTime = (n, e) => { const a = away(n, e), main = Math.abs(a[0] * n.ax[0] + a[1] * n.ax[1]) > .7, t = (((U.time.value + n.off) % 56) + 56) % 56, q = main ? t : (t + 28) % 56; return q < 22 ? 22 - q : -1; };
export const sigState = (n, e) => { const a = away(n, e), main = Math.abs(a[0] * n.ax[0] + a[1] * n.ax[1]) > .7, t = (((U.time.value + n.off) % 56) + 56) % 56, q = main ? t : (t + 28) % 56; return q < 22 ? 0 : q < 25.5 ? 1 : 2; };   // 0 green 1 amber 2 red
const stopAt = (e, node) => R.nodes[e.a] === node ? e.stopA : e.stopB;
const laneOff = (e, dir, lane) => e.pk ? dir * 2.3 : e.o ? (lane ? 1 : -1) * (e.l > 1 ? e.w / 4 : 0) : dir * (e.l === 3 ? e.w / 3 : e.l >= 4 ? e.w / 4 * (lane ? 1.5 : .5) : e.w / 4 + (e.w > 9 ? .3 : 0));
export function edgeSeg(e, dir, lane, ride) {
  const s = { e, dir, lane, len: Math.max(.5, e.L - e.ta - e.tb), node: R.nodes[dir > 0 ? e.b : e.a], from: R.nodes[dir > 0 ? e.a : e.b], key: e.i * 4 + (dir > 0 ? 2 : 0) + lane, off: ride && !e.o ? dir * (e.w / 2 - 1.05) : laneOff(e, dir, lane), k: 0, ride }, yo = .02 + (e.g ? .032 : .02) * (e.w / 4 - Math.abs(s.off));
  s.at = u => { const t = dir > 0 ? e.ta + u : e.L - e.tb - u, S = e.S, P = e.P; let k = s.k; while (k < e.n - 2 && S[k + 1] < t) k++; while (k > 0 && S[k] > t) k--; s.k = k; const L = S[k + 1] - S[k] || 1, f = (t - S[k]) / L, dx = (P[k * 3 + 3] - P[k * 3]) / L, dz = (P[k * 3 + 5] - P[k * 3 + 2]) / L, O = lateral(s, u); return [P[k * 3] + dx * f * L - dz * O, P[k * 3 + 1] + (P[k * 3 + 4] - P[k * 3 + 1]) * f + yo, P[k * 3 + 2] + dz * f * L + dx * O, dx * dir, dz * dir]; }; return s;
}
export function turnSeg(a, b) {
  const p = a.at(a.len), q = b.at(0), d = Math.hypot(q[0] - p[0], q[2] - p[2]), cr = p[3] * q[4] - p[4] * q[3], dt = p[3] * q[3] + p[4] * q[4], h = d * (dt < -.5 ? .9 : .39), c1 = [p[0] + p[3] * h, p[2] + p[4] * h], c2 = [q[0] - q[3] * h, q[2] - q[4] * h], X = [], Z = [], S = [0], n = 14; for (let i = 0; i <= n; i++) { const t = i / n, m = 1 - t; X.push(m ** 3 * p[0] + 3 * m * m * t * c1[0] + 3 * m * t * t * c2[0] + t ** 3 * q[0]); Z.push(m ** 3 * p[2] + 3 * m * m * t * c1[1] + 3 * m * t * t * c2[1] + t ** 3 * q[2]); if (i) S.push(S[i - 1] + Math.hypot(X[i] - X[i - 1], Z[i] - Z[i - 1])); }
  const len = Math.max(S[n], .2), ang = Math.abs(Math.atan2(cr, dt)), s = { turn: true, node: a.node, a, b, len, key: 'x' + a.key + '_' + b.key, sgn: ang < .45 || a.e.ring && b.e.ring ? 0 : cr > 0 ? 1 : -1, X, Z, vmax: ang < .2 ? 99 : Math.sqrt(2.1 * len / ang) }; // sgn 1 right, -1 left
  s.at = u => { let k = 0; while (k < n - 1 && S[k + 1] < u) k++; const L = S[k + 1] - S[k] || 1, f = (u - S[k]) / L, dx = (X[k + 1] - X[k]) / L, dz = (Z[k + 1] - Z[k]) / L; return [X[k] + dx * f * L, p[1] + (q[1] - p[1]) * clamp(u / len, 0, 1), Z[k] + dz * f * L, dx, dz]; }; return s;
}
function choose(seg, ride) {
  const n = seg.node, p = seg.at(seg.len); let best = null, bw = 0; for (const e of n.E) { if (e === seg.e && n.E.length > 1) continue; const dir = R.nodes[e.a] === n ? 1 : -1; if (e.o && dir < 0 && e !== seg.e) continue; if (e === seg.e && e.o) continue; const a = away(n, e), c = p[3] * a[0] + p[4] * a[1]; if (c < -.75 && n.E.length > 1) continue; const cr = p[3] * a[1] - p[4] * a[0]; if (!laneAllows(seg, c, cr) && n.E.length > 2) continue; const w = (c > .8 ? 3.2 : 1) * (ride ? (e.g ? 4 : e.c < 2 ? .02 : .4) : [3, 3, 2, 1][e.c] * (e.g ? .1 : e.u || e.c < 3 ? 1 : .5)) * (e.L < 80 && R.nodes[dir > 0 ? e.b : e.a].E.length < 2 ? .02 : 1) * (.2 + rnd()); if (w > bw) { bw = w; best = [e, dir, c, cr]; } }
  // round a roundabout: a quarter leave at the first way out, most straight on, the rest at the third
  if (seg.e.ring && n.E.length > 2) { const out = n.E.find(e => !e.ring && R.nodes[e.a] === n), on = n.E.find(e => e.ring && R.nodes[e.a] === n); if (out && on) { const k = seg.exits || 0, go = rnd() < [.25, .7, 1][Math.min(k, 2)], s = edgeSeg(go ? out : on, 1, 0, ride); if (!go) s.exits = k + 1; return s; } }
  if (!best) return null; const [e, dir, c, cr] = best; if (e.ring) { const s = edgeSeg(e, 1, 0, ride); s.exits = seg.exits || 0; return s; } return edgeSeg(e, dir, e.o ? e.l > 1 ? seg.lane || 0 : 0 : nextLane(seg, e, c, cr), ride);
}
export class Driver {
  constructor(seg, u, name) { if (!seg) return; this.name = name; this.path = [seg]; this.i = 0; this.u = u; this.v = 0; this.ride = !!COATS[name]; this.b = new Body(name, this.ride ? COATS[name][rnd() * COATS[name].length | 0] : colour(name, rnd())); this.b.driver = true; this.s = SPEC[name]; this.f = .93 + rnd() * .17; this.T = 1.05 + rnd() * .7; this.wait = 0; this.stopped = 0; this.big = this.s.m > 5000; this.acc = this.big ? .95 : 1.7 + rnd() * .5; this.a = 0; this.extend(); this.v = this.target() * .85; this.len = 5; this.pose(0); }
  extend() { while (this.path.length - this.i < 4) { const l = this.path[this.path.length - 1], n = choose(l, this.ride); if (!n) { this.end = true; break; } this.path.push(turnSeg(l, n), n); } while (this.i > 2) { this.path.shift(); this.i--; } }
  target() { const s = this.path[this.i], e = s.e || s.b.e; return Math.min(e.v / 3.6 * this.f, this.big ? 24 : this.ride ? 11 : 99, s.turn ? s.vmax : 99); }
  ahead(d) { let i = this.i, u = this.u + d; while (u > this.path[i].len && i < this.path.length - 1) { u -= this.path[i].len; i++; } while (u < 0 && i > 0) { i--; u += this.path[i].len; } return this.path[i].at(u); }
  pose(dt) { const h = this.b.model?.h, wb = h?.wheels.length > 1 ? (h.wheels[h.wheels.length - 1][2] - h.wheels[0][2]) / 2 : 1.4, F = this.ahead(wb), B = this.ahead(-wb), b = this.b, dx = F[0] - B[0], dz = F[2] - B[2], l = Math.hypot(dx, dz) || 1; this.len = h ? h.hi[2] - h.lo[2] : 5; this.hw = h ? h.hi[0] : 1; this.zf = h?.lo[2] ?? -2.4; this.zb = h?.hi[2] ?? 2.4; this.top = h?.hi[1] ?? 1.5; this.f3 = this.f3 || v3(); this.fv = { x: dx / l, z: dz / l };
    b.pos.set((F[0] + B[0]) / 2, (F[1] + B[1]) / 2, (F[2] + B[2]) / 2); this.dive = (this.dive || 0) + (clamp(-this.a * .007, -.02, .03) - (this.dive || 0)) * Math.min(1, dt * 5); let yaw = Math.atan2(-dx, -dz); if (this.slip) { const s = this.slip; s.k *= Math.exp(-this.v * dt / 5); b.pos.x += s.x * s.k; b.pos.z += s.z * s.k; yaw += s.y * s.k; this.fv = { x: -Math.sin(yaw), z: -Math.cos(yaw) }; if (s.k < .01) this.slip = null; } this.yr = dt ? (this.yr || 0) * .85 + .15 * Math.atan2(Math.sin(yaw - (this.yaw ?? yaw)), Math.cos(yaw - (this.yaw ?? yaw))) / dt : 0; this.yaw = yaw; b.quat.setFromEuler(new THREE.Euler(Math.atan2(F[1] - B[1], l) - this.dive, yaw, clamp(-this.yr * this.v * .0045, -.05, .05), 'YXZ')); b.steer = clamp(Math.atan2(F[3] * -dz / l + F[4] * dx / l, F[3] * dx / l + F[4] * dz / l) * 1.6, -.6, .6); b.spin -= this.v * dt; }
}
const conflict = (a, b) => { if (a.a.key === b.a.key) return false; for (let i = 1; i < 14; i += 2) for (let j = 1; j < 14; j += 2) if ((a.X[i] - b.X[j]) ** 2 + (a.Z[i] - b.Z[j]) ** 2 < 8.6) return true; return false; };
// Into a roundabout: whoever is on the ring goes first. Every car on it whose way leads past this entry must be more than a few seconds off.
function gapInRing(d, t) {
  const n = t.node, need = (d.big ? 4.2 : 3.1) * (d.wait > 16 ? .7 : 1); for (const o of every()) { if (o === d || o.crash) continue; const s = o.path[o.i]; if (!(s.e || s.b.e).ring && !(s.turn && s.a.e.ring)) continue; let a = -o.u; for (let i = o.i; i < o.path.length && a < 45; i++) { const q = o.path[i]; if (q.turn && q.node === n) { if (conflict(t, q) && a / Math.max(o.v, 3) < need || q.b.key === t.b.key && a < 8) return false; break; } a += q.len; } } return true;
}
function mayGo(d, t, rest) {                 // t: the turn about to be entered
  const n = t.node; if (n.E.length < 3) return true; const e = t.a.e, sig = n.sig ? sigState(n, e) : -1; if (sig === 2 && !(t.sgn === 1 && d.stopped > 1.2) || sig === 1 && rest > d.v * d.v / 5.5) return false; if (e.ring) { for (const o of turning.get(n) || []) if (o !== d && o.path[o.i].a.e !== e && conflict(t, o.path[o.i])) return false; return true; } if (t.b.e.ring) return gapInRing(d, t); const stop = sig < 0 && stopAt(e, n) || sig === 2; if (stop && d.stopped < .7) return false;
  for (const o of turning.get(n) || []) if (o !== d && o.path[o.i].turn && conflict(t, o.path[o.i])) return false; for (const o of every()) if (o !== d && o.go && o.go.node === n && !o.crash && o.go === o.path[o.i + 1] && conflict(t, o.go)) return false; if (!stop && t.sgn !== -1) return true; if (d.wait > (n.sig ? 75 : 40)) return true; const need = Math.max(stop ? 5.2 : 4.4, 2 + t.len / 4.6) * (d.wait > 14 ? .62 : 1);
  for (const o of every()) { if (o === d || o.crash) continue; const s = o.path[o.i]; if (s.turn || s.node !== n || s.e === e) continue; const ot = o.path[o.i + 1]; if (!ot || !conflict(t, ot)) continue; const r = s.len - o.u, os = n.sig ? sigState(n, s.e) === 2 : stopAt(s.e, n); if (os) { if (stop && o.stopped > d.stopped + .2 && r < 4) return false; continue; } if (r / Math.max(o.v, 2) < need && (o.v > .5 || r < 6 && o.stopped < 3)) return false; } return true;
}
// What a driver sees: the speed that the road, its bends and its junctions allow, and how far it is to the car in front or to the line where one must wait
export function sense(d, obs = []) {
  let v0 = d.target(), gap = 1e9, dv = 0, dist = -d.u; const front = -d.zf, i0 = d.i;
    for (let i = i0; i < d.path.length && dist < 90; i++) { const s = d.path[i], base = dist; for (const o of s.u1 && i === i0 && d.u < s.u1 ? [...segsOn.get(s.key) || [], ...segsOn.get(s.k0) || []] : segsOn.get(s.key) || []) if (o !== d && (i > i0 || o.u > d.u || o.u === d.u && o.b.id > d.b.id)) { const g = base + o.u - front - o.zb; if (g < gap) { gap = g; dv = d.v - o.v; } }
      if (s.turn && i > i0 && s.vmax < v0) { const r = Math.max(0, base); v0 = Math.min(v0, Math.sqrt(s.vmax ** 2 + 2 * 1.9 * r)); } if (s.e) { const e = s.e, p = s.dir > 0 ? e.ta : e.L - e.tb; for (let k = 1; k < e.n - 1; k++) { if (e.vk[k] > v0) continue; const u = s.dir > 0 ? e.S[k] - p : p - e.S[k], r = base + u; if (r > -4 && r < 90) v0 = Math.min(v0, Math.sqrt(e.vk[k] ** 2 + 2 * 1.9 * Math.max(0, r))); }
        const t = d.path[i + 1]; if (t && base + s.len < 70 && t.node.E.length > 2) { const rest = base + s.len - front - .9; if (rest > -1.5 && (d.go !== t || i > i0) && !(i === i0 && rest < 26 && mayGo(d, t, rest) && (d.go = t))) { if (rest < gap && (i === i0 ? rest < Math.max(30, d.v * d.v / 3.5 + 12) || stopAt(s.e, t.node) || t.node.sig : stopAt(s.e, t.node))) { gap = Math.max(rest + 1.6, .05); dv = d.v; } } } }
        if (lastLane(s, d.path[i + 1])) { const t = d.path[i + 1], rest = base + s.len - front - .5; if (rest > -1 && rest < 40 && !(rest < 9 && joinClear(d, t, cars, obs)) && rest < gap) { gap = Math.max(rest + 1.6, .05); dv = d.v; } }
      dist = base + s.len; }
  return { v0, gap, dv };
}
// anything else standing or walking in the way
export function bodies(d, obs, { v0, gap, dv }) {
  const front = -d.zf; d.honk = false; for (const o of obs) { const x = o.b.pos.x - d.b.pos.x, z = o.b.pos.z - d.b.pos.z; if (x * x + z * z > 2500 || Math.abs(o.b.pos.y - d.b.pos.y) > 4) continue; const rad = d.hw + .35, L = o.foot ? 0 : (o.zb - o.zf) / 2; for (let r = 0; r < 44; r += 2.2) { const p = d.ahead(front + r); let hit = false; for (const m of o.foot ? [0] : [-L * .8, 0, L * .8]) { const fx = o.f?.x || 0, fz = o.f?.z || 0; if ((p[0] - o.b.pos.x - fx * m) ** 2 + (p[2] - o.b.pos.z - fz * m) ** 2 < (rad + o.hw) ** 2) hit = true; } if (hit) { const g = Math.max(r - 1.2, .02), w = o.v ? Math.max(0, o.v.x * p[3] + o.v.z * p[4]) : 0; if (g < gap) { gap = g; dv = d.v - w; if (d.v < 1 && !o.calm) d.honk = true; } break; } } }
  return { v0, gap, dv };
}
let seen = null; const eye = v3();
export function stepTraffic(dt, cam, player, want = PHONE ? 45 : 90) {
  eye.copy(cam.position); segsOn.clear(); turning.clear(); for (const d of every()) { if (d.crash) continue; const s = d.path[d.i], l = segsOn.get(s.key); if (l) l.push(d); else segsOn.set(s.key, [d]); if (s.u1 && d.u < s.u1) { const o = segsOn.get(s.k0); if (o) o.push(d); else segsOn.set(s.k0, [d]); } if (s.turn) { const t = turning.get(s.node); if (t) t.push(d); else turning.set(s.node, [d]); } }
  const obs = []; if (player?.car) obs.push(player.car); else if (player?.pos) obs.push({ foot: true, b: { pos: player.pos }, hw: .5, zf: -.5, zb: .5 }); for (const l of loose) obs.push(l); onRoad(obs);
  for (const d of cars) { if (d.crash) continue; let { v0, gap, dv } = sense(d, obs);
    changeLane(d, dt, cars, obs, { gap, v: d.v - dv }, edgeSeg);
    ({ gap, dv } = bodies(d, obs, { v0, gap, dv }));
    const sS = 2.2 + Math.max(0, d.v * d.T + d.v * dv / (2 * Math.sqrt(d.acc * 2.3))); d.a = clamp(d.acc * (1 - (d.v / Math.max(v0, .5)) ** 4 - (gap < 1e8 ? (sS / Math.max(gap, .3)) ** 2 : 0)), -7.5, d.acc); d.v = Math.max(0, d.v + d.a * dt); if (d.v < .25) { d.stopped += dt; d.wait += dt; if (gap < 2.4) d.v = 0; } else if (d.v > 3) { d.stopped = 0; d.wait = 0; }
    d.u += d.v * dt; while (d.u > d.path[d.i].len) { if (d.i >= d.path.length - 1) { d.done = true; break; } d.u -= d.path[d.i].len; d.i++; d.stopped = 0; } d.extend(); d.pose(dt); const nx = d.path[d.i].turn ? d.path[d.i] : d.path[d.i + 1]; let lit = U.night.value > .02 || U.wet.value > .3 ? LIT.head : 0; if (d.a < -.7 || d.v < .3) lit |= LIT.brake; if (d.path[d.i].u1 > d.u) lit |= d.sig > 0 ? LIT.right : LIT.left; else if (nx?.sgn && (d.path[d.i].turn || d.path[d.i].len - d.u < 45)) lit |= nx.sgn > 0 ? LIT.right : LIT.left; d.b.lit = lit; }
  // contact: a driver struck by the player's car or by a loose body becomes a loose body
  const dyn = player?.car ? [player.car, ...loose] : loose; for (const a of [...dyn]) { if (a.v.length() < .3 && a !== player?.car) continue; for (const d of cars) { if (d.crash || Math.abs(d.b.pos.x - a.p.x) + Math.abs(d.b.pos.z - a.p.z) > 20) continue; d.f = d.fk || (d.fk = d.f); const h = overlap(a, { b: d.b, f: d.fv, hw: d.hw, zf: d.zf, zb: d.zb, top: d.top }); if (h) { const c = release(d); if (c) bump(a, c, h); } }
    for (const [k, p] of parked) { if (!p || !p.b.model || Math.abs(p.b.pos.x - a.p.x) + Math.abs(p.b.pos.z - a.p.z) > 20) continue; const H = p.b.model.h, h = overlap(a, { b: p.b, f: p.f, hw: H.hi[0], zf: H.lo[2], zb: H.hi[2], top: H.hi[1] }); if (h) { const c = new Car(p.b, H, p.yaw); c.parked = true; loose.push(c); parked.set(k, null); bump(a, c, h); } } }
  for (let i = 0; i < loose.length; i++) { const a = loose[i]; for (let j = i + 1; j < loose.length; j++) { const h = overlap(a, loose[j]); if (h) bump(a, loose[j], h); } if (player?.car && a !== player.car) { const h = overlap(player.car, a); if (h) bump(player.car, a, h); } if (a.v.length() > .08 || a.w.length() > .05 || !a.rest) { a.step(dt, { thr: 0, brk: a.plane ? .3 : .55, steer: 0, hb: false, park: a.v.length() < 1, pitch: 0, roll: 0, yaw: 0 }); a.still = a.v.length() < .06 ? (a.still || 0) + dt : 0; a.rest = a.still > .5; } if (a.drv) { a.knock = Math.max(a.knock, a.hit); if (a.rest && (a.pause = (a.pause || 0) + dt) > 4 && resume(a)) { loose.splice(i--, 1); continue; } } a.age = (a.age || 0) + dt; if (!a.keep && a.age > 20 && a.b.pos.distanceTo(eye) > 260) { a.b.free(); loose.splice(i--, 1); } }
  for (let i = cars.length - 1; i >= 0; i--) { const d = cars[i], far = Math.hypot(d.b.pos.x - eye.x, d.b.pos.z - eye.z); if (d.crash || d.done || !(far <= 1150)) { if (!d.crash) d.b.free(); cars.splice(i, 1); } }
  plan(); if (cars.length < want && M.get('civic')?.h) for (let t = 0; t < (seen ? 4 : 400) && cars.length < want; t++) spawn(cam, !seen); seen = true;
  park(eye); parkLots(eye); parkQuads(eye);
}
export function release(d) { if (!d.b.model) return null; const c = new Car(d.b, d.b.model.h, d.yaw); c.v.set(d.fv.x * d.v, 0, d.fv.z * d.v); c.b.lit = LIT.left | LIT.right | LIT.brake; d.crash = true; c.drv = d; c.knock = 0; loose.push(c); return c; }
// After a small bump a driver collects themselves for a few seconds and carries on: back on the path it was on, the leftover offset dies away over the next metres
function resume(c) {
  const d = c.drv; if (c.knock > 4 || c.u.y < .95 || c.wet || !d.path[d.i]) { c.drv = null; return false; } const P = c.b.pos; let bd = 3.2, bu = null; for (let u = -8; u < 30; u += .5) { const p = d.ahead(u), q = Math.hypot(p[0] - P.x, p[2] - P.z); if (q < bd && p[3] * c.f.x + p[4] * c.f.z > .9) { bd = q; bu = u; } } if (bu == null) { c.drv = null; return false; }
  d.u += bu; while (d.u < 0 && d.i > 0) { d.i--; d.u += d.path[d.i].len; } while (d.u > d.path[d.i].len && d.i < d.path.length - 1) { d.u -= d.path[d.i].len; d.i++; } d.u = clamp(d.u, 0, d.path[d.i].len); const yaw = Math.atan2(-c.f.x, -c.f.z), x = P.x, z = P.z; d.v = d.a = d.wait = d.stopped = 0; d.slip = null; d.crash = false; d.extend(); d.pose(0);
  const y = Math.atan2(Math.sin(yaw - d.yaw), Math.cos(yaw - d.yaw)); d.slip = { x: x - P.x, z: z - P.z, y, k: 1 }; d.pose(0); cars.push(d); return true;
}
// How many cars a road carries: cars on each kilometre at midday, both directions together. A concession sees a car every few minutes, a county road one every quarter minute.
const LOAD = { hwy: 4, county: 2.2, side: .35, gravel: .09, main: 11, mid: 6, street: 2.2 }, KIND = Object.keys(LOAD), kind = e => e.u ? e.c < 2 ? 4 : e.c === 2 ? 5 : 6 : e.g ? 3 : e.c === 0 ? 0 : e.c <= 2 ? 1 : 2, quota = new Float32Array(7), count = new Float32Array(7), luck = new Float32Array(7), at0 = v3(1e9, 0, 0);
const busy = () => { const t = S.tod; return t < 5 ? .08 : t < 7 ? .08 + (t - 5) * .4 : t < 19 ? 1 : t < 23 ? 1 - (t - 19) * .19 : .16; };      // share of the midday traffic
let luckT = -1e9; function plan() {                            // road length of each kind around the camera, when it has moved on
  if ((eye.x - at0.x) ** 2 + (eye.z - at0.z) ** 2 > 150 * 150) { at0.copy(eye); quota.fill(0); for (const e of R.edges) { if (!drivable(e)) continue; const k = kind(e); for (let i = 0; i < e.n - 1; i++) { const x = (e.P[i * 3] + e.P[i * 3 + 3]) / 2 - eye.x, z = (e.P[i * 3 + 2] + e.P[i * 3 + 5]) / 2 - eye.z; if (x * x + z * z < 1e6) quota[k] += (e.S[i + 1] - e.S[i]) / 1000; } } for (let k = 0; k < 7; k++) quota[k] *= LOAD[KIND[k]]; }
  if (U.time.value - luckT > 60) { luckT = U.time.value; for (let k = 0; k < 7; k++) luck[k] = rnd(); }      // two fifths of a car: one car, two times out of five
  count.fill(0); for (const d of cars) { const s = d.path[d.i]; count[kind(s.e || s.a.e)]++; }
}
function spawn(cam, first) {
  const a = rnd() * 6.283, r = first ? 30 + rnd() * 900 : 380 + rnd() * 600, x = eye.x + Math.cos(a) * r, z = eye.z + Math.sin(a) * r, h = roadAt(x, z, drivable, 22); if (!h || h.e.L < 25 || rnd() > [1, 1, .55, h.e.u ? .22 : .5][h.e.c]) return; const kd = kind(h.e); if (count[kd] >= Math.floor(quota[kd] * busy() + luck[kd])) return; const e = h.e, dir = e.o ? 1 : rnd() < .5 ? 1 : -1, rider = e.g && hrOK() && cars.filter(d => d.ride).length < 2 && rnd() < .5 && M.get('quad')?.h, s = edgeSeg(e, dir, e.l >= 4 || (e.o && e.l > 1) ? rnd() * 2 | 0 : 0, rider), u = clamp(dir > 0 ? h.s - e.ta : e.L - e.tb - h.s, 1, s.len - 1); if (s.len < 6) return;
  const p = s.at(u); for (const o of cars) if ((o.b.pos.x - p[0]) ** 2 + (o.b.pos.z - p[2]) ** 2 < 500) return; if (Math.hypot(p[0] - eye.x, p[2] - eye.z) < (first ? 25 : 340)) return; const name = rider ? M.get('sportquad')?.h && rnd() < .3 ? 'sportquad' : 'quad' : rnd() < (e.c < 2 ? .16 : .05) ? pick(WORK, rnd()) : pick(MIX, rnd()); if (!M.get(name)?.h) return; cars.push(new Driver(s, u, name)); count[kd]++;
}
const hrOK = () => U.sunDir.value.y > .08 && U.rain.value < .3;      // nobody is out on a quad in the dark or the rain
let pk = 0; function park(p) {              // a car in most driveways, always the same one
  const D = C.driveways; for (let n = 0; n < 60 && D.length; n++) { pk = (pk + 1) % D.length; const d = D[pk], q = (d.x0 - p.x) ** 2 + (d.z0 - p.z) ** 2, has = parked.get(pk); if (q > 420 * 420) { if (has) has.b.free(); if (parked.has(pk)) parked.delete(pk); continue; } if (parked.has(pk) || q > 330 * 330) continue; const r = rng(pk * 77 + 5); if (r() < .38 || d.free) { parked.set(pk, null); continue; } const L = Math.hypot(d.x1 - d.x0, d.z1 - d.z0); if (L < 7.5) { parked.set(pk, null); continue; } const name = pick(MIX, r()); if (!M.get(name)?.h) continue;
    const ux = (d.x1 - d.x0) / L, uz = (d.z1 - d.z0) / L, out = r() < .25, s = d.b?.drives?.length ? 3.4 + r() * .8 : 2.5 + r() * Math.min(3, L - 7), o = d.o ?? (d.w > 5 ? (r() < .5 ? -1.35 : 1.35) : 0), x = d.x0 + ux * s - uz * o, z = d.z0 + uz * s + ux * o, yaw = Math.atan2(out ? -ux : ux, out ? -uz : uz) + (r() - .5) * .06, b = new Body(name, colour(name, r())); b.pos.set(x, 0, z); const c = new Car(b, M.get(name).h, yaw); parked.set(pk, { b, yaw, f: { x: -Math.sin(yaw), z: -Math.cos(yaw) }, hw: c.hw, zf: c.zf, zb: c.zb }); }
}
let lk = 0, ln = 0, ranked = false; function parkLots(p) {     // the shops' lots: stalls that hold a car, from strip.js
  if (!ranked) { ranked = true; rankStalls(); }
  for (let n = 0; n < 60 && n < STALLS.length; n++) { lk = (lk + 1) % STALLS.length; const d = STALLS[lk], key = 's' + lk, q = (d.x - p.x) ** 2 + (d.z - p.z) ** 2, has = parked.get(key), shut = d.h ? !(S.tod > d.h[0] || S.tod < d.h[1]) : d.k > share(S.tod, d.late); if (q > 300 * 300 || shut && !(q < 8100 && d.on)) { if (d.on) { has?.b.free(); parked.delete(key); d.on = 0; ln--; } continue; } if (d.on || q > 250 * 250 || ln >= 260) continue; const r = rng(lk * 91 + 13), name = d.m ? d.m[r() * d.m.length | 0] : pick(MIX, r()); if (!M.get(name)?.h) { if (d.sale && !fetching) { fetching = true; loadModel(name).finally(() => { fetching = false; }); } continue; }
    const b = new Body(name, colour(name, r())); b.lot = 1; if (d.sale) b.dirt = 0; b.pos.set(d.x, 0, d.z); const c = new Car(b, M.get(name).h, d.yaw); parked.set(key, { b, yaw: d.yaw, f: { x: -Math.sin(d.yaw), z: -Math.cos(d.yaw) }, hw: c.hw, zf: c.zf, zb: c.zb }); d.on = 1; ln++; }
}
// Quads in the country: by barns, at the edge of woods and hayfields, beside houses that stand alone. The places are worked out once, tested against everything solid, and filled only near the player.
export const COATS = { quad: [0x9c1010, 0x1f5a2a, CAMO], sportquad: [0xc9a400, 0x1246a8], sxs: [0x9c1010, 0x1f5a2a, CAMO] }, RIDES = [];
function clear(x, z, r) {                      // open, fairly level ground with nothing within r metres
  if ([2, 3, 12].includes(klass(x, z)) || [1, 2, 3, 5].includes(cropAt(x, z)) || roadAt(x, z, null, r + .6) || (pave(x, z)?.d ?? 9) < r + .6) return false; const ln = laneAt(x, z, r + .5); if (ln && ln.le < r + .5) return false; const h = height(x, z);
  for (let i = 0; i < 8; i++) { const a = i * Math.PI / 4, X = x + Math.cos(a) * r, Z = z + Math.sin(a) * r; if (Math.abs(height(X, Z) - h) > r * .16 || waterY(X, Z) > height(X, Z) - .3 || [2, 3, 12].includes(klass(x + Math.cos(a) * 9, z + Math.sin(a) * 9))) return false; for (const b of buildingsNear(X, Z)) for (const w of b.W) if (inW(w, X, Z, -.35)) return false; }
  for (const b of buildingsNear(x, z)) for (const w of b.W) if (inW(w, x, z, -r * .7)) return false; for (const d of C.driveways) if (Math.abs(d.x0 - x) + Math.abs(d.z0 - z) < 60) { const X = d.x1 - d.x0, Z = d.z1 - d.z0, t = clamp(((x - d.x0) * X + (z - d.z0) * Z) / (X * X + Z * Z || 1), 0, 1); if (Math.hypot(x - d.x0 - X * t, z - d.z0 - Z * t) < d.w / 2 + 1.2) return false; } for (const p of C.posts) if (Math.abs((p.x ?? p[0]) - x) + Math.abs((p.z ?? p[2] ?? p[1]) - z) < 2.5) return false;
  let ok = true; trunks(x, z, r + .8, () => { ok = false; }); return ok;
}
function findRides() {
  const r = rng(4177), near = (x, z, d) => RIDES.some(q => (q.x - x) ** 2 + (q.z - z) ** 2 < d * d), cell = new Map(), key = (x, z) => Math.floor(x / 150) * 4096 + Math.floor(z / 150); const homes = allKind('house'); for (const b of homes) { const k = key(b.W[0].x, b.W[0].z); cell.set(k, (cell.get(k) || 0) + 1); }
  const lone = (x, z, m) => { let n = 0; for (let i = -1; i < 2; i++) for (let j = -1; j < 2; j++) n += cell.get(key(x + i * 150, z + j * 150)) || 0; return n <= m; }, mix = L => L.map(b => [r(), b]).sort((a, b) => a[0] - b[0]).map(a => a[1]), put = (x, z, yaw, why, w) => RIDES.push({ x, z, yaw, why, n: pick(w, r()), c: r(), i: RIDES.length });
  const wall = (b, why, w, off) => { const q = b.W.reduce((a, c) => a.w * a.d > c.w * c.d ? a : c); for (let t = 0; t < 10; t++) { const side = r() * 4 | 0, L = side & 1 ? q.d : q.w, H = (side & 1 ? q.w : q.d) / 2 + off + r() * .8, u = (r() - .5) * L * .7, s = side < 2 ? 1 : -1, a = side & 1 ? H * s : u, c = side & 1 ? u : H * s, x = q.x + a * q.c - c * q.s, z = q.z + a * q.s + c * q.c; if (!clear(x, z, 1.75)) continue; const ox = side & 1 ? q.c * s : -q.s * s, oz = side & 1 ? q.s * s : q.c * s, out = r() < .5; put(x, z, (out ? Math.atan2(-ox, -oz) : Math.atan2(-oz, ox)) + (r() - .5) * .3, why, w); return true; } return false; };
  let n = 0; for (const b of mix(allKind('barn'))) { if (n >= 30) break; const q = b.W[0]; if (!lone(q.x, q.z, 5) || near(q.x, q.z, 420)) continue; if (wall(b, 'barn', [['quad', 6], ['sxs', 3], ['sportquad', 1]], 1.6)) n++; }
  n = 0; for (const b of mix(homes)) { if (n >= 9) break; const q = b.W[0]; if (!lone(q.x, q.z, 4) || near(q.x, q.z, 420)) continue; if (wall(b, 'house', [['quad', 4], ['sportquad', 4], ['sxs', 2]], 7.5)) n++; }
  n = 0; for (let t = 0; t < 60000 && n < 14; t++) { const x = (r() - .5) * 21000, z = (r() - .5) * 21000, k = klass(x, z); if (![0, 7, 8, 14].includes(k) || !lone(x, z, 5) || near(x, z, 700)) continue; let e = null; for (let i = 0; i < 8 && !e; i++) { const a = i * Math.PI / 4; if (klass(x + Math.cos(a) * 12, z + Math.sin(a) * 12) === 1 && klass(x - Math.cos(a) * 12, z - Math.sin(a) * 12) !== 1) e = a; } if (e == null || !roadAt(x, z, e => e.c < 6, 26) && t < 30000 || !clear(x, z, 1.9)) continue; put(x, z, e + (r() < .5 ? 0 : Math.PI) + (r() - .5) * .5, 'edge', [['quad', 6], ['sportquad', 3], ['sxs', 2]]); n++; }      // along the trees
}
const settle = (c, d) => { c.place(d.x, d.z, d.yaw); for (let i = 0; i < 45; i++) c.step(1 / 60, { thr: 0, brk: 1, steer: 0, park: 1 }); };      // onto uneven ground; done again close by, where the ground is finer
let rk = 0, fetching = false; function parkQuads(p) {
  if (!RIDES.length) { if (!C.list.length || !T.cells) return; findRides(); if (!RIDES.length) RIDES.push({ x: 1e9, z: 1e9 }); } for (let n = 0; n < 8; n++) { rk = (rk + 1) % RIDES.length; const d = RIDES[rk], key = 'q' + rk, q = Math.hypot(d.x - p.x, d.z - p.z), has = parked.get(key); if (q > 420) { if (has) has.b.free(); parked.delete(key); continue; } if (has && !has.near && q < 80) { has.near = true; settle(has.car, d); } if (parked.has(key) || q > 360) continue;
    if (!M.get(d.n)?.h) { if (!fetching) { fetching = true; loadModel(d.n).finally(() => { fetching = false; }); } continue; } const L = COATS[d.n], b = new Body(d.n, L[d.c * L.length | 0]); b.lot = 1; b.dirt = .35 + d.c * .5; b.pos.set(d.x, 0, d.z); const c = new Car(b, M.get(d.n).h, d.yaw); settle(c, d); for (const e of [c.zf * .6, 0, c.zb * .6]) flatten(d.x + Math.sin(d.yaw) * e, d.z + Math.cos(d.yaw) * e, .8); parked.set(key, { b, yaw: d.yaw, f: { x: -Math.sin(d.yaw), z: -Math.cos(d.yaw) }, hw: c.hw, zf: c.zf, zb: c.zb, car: c }); }
}
export function takeParked(k) { const p = parked.get(k); parked.set(k, null); return p; }
