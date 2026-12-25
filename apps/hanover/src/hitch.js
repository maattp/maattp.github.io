// A four-wheeled wagon behind a drawbar: the front axle of the wagon turns with the tongue, the tongue is held by a pin. Physics only; what one sees and does is in haul.js.
// The tractor's step (physics.js) calls before, sub and after, so both bodies move in the same small steps and the pull is worked out in every one of them.
import { THREE, clamp } from './core.js';
import { Car, SPEC, overlap, bump } from './physics.js';
const V = THREE.Vector3, G = 9.81, n = new V(), t = new V(), up = new V(0, 1, 0), P0 = new V(), P1 = new V(), ra = new V(), rb = new V(), va = new V(), vb = new V(), k1 = new V(), k2 = new V(), qi = new THREE.Quaternion(), ang = (a, b) => Math.atan2(Math.sin(a - b), Math.cos(a - b));
export const PIVOT = { y: .53, z: -1.55 }, PIN = { y: .47, z: 2.42 }, REACH = 2.62;      // under the front axle of the wagon; the hole in the drawbar; the length of the tongue
const STOP = 1.18, TURN = 1.36;      // how far the tongue swings under the wagon, and the wagon behind the tractor, before steel meets steel
// a wagon is a car of its own with springs that suit what it carries
export function wagonCar(b, yaw) { const c = new Car(b, b.model.h, yaw); c.s = { ...c.s, v: 90 }; c.load0 = -1; weigh(c, 0); return c; }
export const EMPTY = 2700;
// kg of grain in it: mass, springs, how high the weight sits and how hard it is to turn
export function weigh(c, kg) {
  if (Math.abs(kg - c.load0) < 40 && c.load0 >= 0) return; c.load0 = kg; const s = c.s, f = clamp(kg / 14500, 0, 1), y0 = c.cg.y; s.m = EMPTY + kg; s.c = c.cg.y = .82 + .36 * f; c.p.addScaledVector(c.u, c.cg.y - y0); c.big = true;
  for (const w of c.W) { w.st = s.m * G / 4; w.k = w.st / w.sag; w.c = 2 * Math.sqrt(w.k * w.st / G) * 1.6; w.arb = w.k * .7; w.I = 30; } const L = 4.7, W = 2.5, T = 1.7; c.I.set((L * L + T * T) / 12 * s.m, (L * L + W * W) / 12 * s.m, (W * W + T * T) / 12 * s.m * 1.5);
}
// what a push at a place does to a body: speed and turn for one unit, and how easily it gives way
const inv = (c, a, o) => { o.copy(a).applyQuaternion(qi.copy(c.q).invert()); return o.set(o.x / c.I.x, o.y / c.I.y, o.z / c.I.z).applyQuaternion(c.q); };
// one row of the contact: l pushes a at ra and pulls b at rb; ta, tb: turns as well. Returns nothing, changes the speeds so that l.v becomes `want` (least, most: which way it may push)
const row = { la: new V(), aa: new V(), lb: new V(), ab: new V() };
function solve(a, b, want, lo, hi, gain) {
  const { la, aa, lb, ab } = row, v = la.dot(a.v) + aa.dot(a.w) + lb.dot(b.v) + ab.dot(b.w); inv(a, aa, k1); inv(b, ab, k2); const K = la.lengthSq() / a.s.m + aa.dot(k1) + lb.lengthSq() / b.s.m + ab.dot(k2); if (!(K > 1e-12)) return 0; const j = clamp((want - v) / K, lo, hi) * (gain ?? 1);
  a.v.addScaledVector(la, j / a.s.m); a.w.addScaledVector(k1, j); b.v.addScaledVector(lb, j / b.s.m); b.w.addScaledVector(k2, j); return j;
}
export class Tow {
  constructor(tractor, wagon) { this.a = tractor; this.b = wagon; this.in = { thr: .04, brk: 0, steer: 0, hb: false, park: 0, lock: 0 }; this.phi = 0; this.psi = 0; this.pull = 0; this.reach(); this.len = clamp(this.len, 1.9, 3.4); }
  // both ends of the tongue in the world, its length, and its angles to the wagon and to the tractor (right is positive)
  reach() {
    const { a, b } = this; P0.set(0, PIN.y - a.cg.y, PIN.z - a.cz).applyQuaternion(a.q); ra.copy(P0); P0.add(a.p); P1.set(0, PIVOT.y - b.cg.y, PIVOT.z - b.cz).applyQuaternion(b.q); rb.copy(P1); P1.add(b.p); n.subVectors(P0, P1); const d = n.length() || 1e-3; if (this.len == null) this.len = d; n.divideScalar(d); this.d = d;
    b.f.set(0, 0, -1).applyQuaternion(b.q); b.r.set(1, 0, 0).applyQuaternion(b.q); a.f.set(0, 0, -1).applyQuaternion(a.q); a.r.set(1, 0, 0).applyQuaternion(a.q); this.phi = Math.atan2(n.dot(b.r), n.dot(b.f)); this.psi = Math.atan2(n.dot(a.r), n.dot(a.f)); return d;
  }
  // straight behind the tractor: after it was set down somewhere else
  straight() { const { a, b } = this, l = PIN.z + REACH - PIVOT.z, yaw = Math.atan2(-a.f.x, -a.f.z), o = a.b.pos; b.place(o.x - a.f.x * l, o.z - a.f.z * l, yaw, o.y + 1.5); b.v.copy(a.v); b.b.fresh = true; this.len = REACH; this.reach(); }
  before(dt, c) {
    const { a, b } = this; if (this.reach() > 5.5 || Math.abs(P0.y - P1.y) > 2.2) this.straight(); this.len += clamp(REACH - this.len, -dt * .7, dt * .7);
    const go = Math.abs(c.thr || 0) > .02 || c.brk > .05 && a.fwd < .8 && c.park == null, i = this.in, still = a.v.length() < .3 && !go; i.park = still || c.park || c.hb && a.v.length() < 3 ? 1 : 0; i.hb = false; i.thr = still ? 0 : .04;
    /* brakes that work when the wagon runs up on the tractor, and with the tractor's own; not when it is pushed back on purpose */ const back = a.fwd < .4 && a.rev; i.brk = back ? 0 : clamp(Math.max((c.brk || 0) * .32, this.pull < 0 && a.fwd > 1 ? clamp(-this.pull / 16000, 0, .4) : 0), 0, .4); b.before(dt, i);
  }
  sub(h) {
    const { a, b } = this, i = this.in; i.lock = clamp(this.phi, -.95, .95); b.sub(h, i); const d = this.reach(); let j = 0;
    row.la.copy(n); row.aa.crossVectors(ra, n); row.lb.copy(n).negate(); row.ab.crossVectors(rb, n).negate(); j = solve(a, b, clamp((this.len - d) * .16 / h, -.9, .9), -1e9, 1e9); this.pull += (-j / h - this.pull) * Math.min(1, h * 12);      /* pull: newtons on the tongue, less than nothing when the wagon pushes */
    // the stops: only the turning beyond them is taken away
    for (const [x, lim, w] of [[this.phi, STOP, 1], [this.psi, TURN, 0]]) { const over = Math.abs(x) - lim; if (over < 0) continue; const s = Math.sign(x); /* x grows when the pin moves right as seen from the wagon, or when that body turns left */ t.crossVectors(n, up).normalize(); row.la.copy(t).multiplyScalar(s / d); row.aa.crossVectors(ra, row.la); row.lb.copy(row.la).negate(); row.ab.crossVectors(rb, row.lb); (w ? row.ab : row.aa).addScaledVector(up, s); solve(a, b, -Math.min(.6, over * 4), -1e9, 0); }
  }
  after(dt) { const { a, b } = this; b.after(dt, this.in, b.p.x, b.p.y, b.p.z); b.lit = 0; if (dt > 0 && a.v.distanceToSquared(b.v) < 400) { const o = overlap(a, b); if (o) { o.d = Math.min(o.d, .05); bump(a, b, o); } } for (const c of [a, b]) if (!Number.isFinite(c.p.x + c.v.x + c.w.x + c.q.x)) { this.straight(); break; } }
}
// A trailer on one axle whose own drawbar ends in the pin: a ball joint. EYE is the hole at its end (baler.js)
const AX = [new V(1, 0, 0), new V(0, 1, 0), new V(0, 0, 1)];
export class Pin {
  constructor(tractor, trailer) { this.a = tractor; this.b = trailer; this.eye = new V(...trailer.h.eye_); this.in = { thr: .04, brk: 0, steer: 0, hb: false, park: 0, lock: 0 }; this.phi = 0; this.psi = 0; this.reach(); this.soft = clamp(this.d, 0, 1.2); }
  reach() { const { a, b } = this; ra.set(0, PIN.y - a.cg.y, PIN.z - a.cz).applyQuaternion(a.q); P0.copy(ra).add(a.p); rb.set(0, this.eye.y - b.cg.y, this.eye.z - b.cz).applyQuaternion(b.q); P1.copy(rb).add(b.p); n.subVectors(P0, P1); for (const c of [a, b]) { c.f.set(0, 0, -1).applyQuaternion(c.q); c.r.set(1, 0, 0).applyQuaternion(c.q); } /* the angle between the two: positive when the tractor points further right than what it pulls */ this.psi = -Math.atan2(b.f.dot(a.r), b.f.dot(a.f)); return this.d = n.length(); }
  straight() { const { a, b } = this, l = PIN.z - this.eye.z, o = a.b.pos; b.place(o.x - a.f.x * l, o.z - a.f.z * l, Math.atan2(-a.f.x, -a.f.z), o.y + 1.5); b.v.copy(a.v); b.b.fresh = true; this.soft = 0; this.reach(); }
  before(dt, c) { const { a, b } = this; if (this.reach() > 2.6) this.straight(); this.soft = Math.max(0, this.soft - dt * .7); const go = Math.abs(c.thr || 0) > .02 || c.brk > .05 && a.fwd < .8 && c.park == null, i = this.in, still = a.v.length() < .3 && !go; i.park = still || c.park || c.hb && a.v.length() < 3 ? 1 : 0; i.thr = still ? 0 : .04; i.brk = 0; b.before(dt, i); }
  sub(h) {
    const { a, b } = this; b.sub(h, this.in); for (let k = 0; k < 2; k++) { this.reach(); const d = this.d, e = d > this.soft ? (d - this.soft) / (d || 1) : 0; for (const x of AX) { row.la.copy(x); row.aa.crossVectors(ra, x); row.lb.copy(x).negate(); row.ab.crossVectors(rb, x).negate(); solve(a, b, clamp(-n.dot(x) * e * .16 / h, -.9, .9), -1e9, 1e9); } }
    const o = Math.abs(this.psi) - FOLD; if (o > 0) { const s = Math.sign(this.psi); row.la.set(0, 0, 0); row.lb.set(0, 0, 0); row.aa.copy(up).multiplyScalar(s); row.ab.copy(up).multiplyScalar(-s); solve(a, b, Math.min(.8, o * 4), 0, 1e9); }      /* steel against the wheel of the tractor */
  }
  after(dt) { const { a, b } = this; b.after(dt, this.in, b.p.x, b.p.y, b.p.z); b.lit = 0; for (const c of [a, b]) if (!Number.isFinite(c.p.x + c.v.x + c.w.x + c.q.x)) { this.straight(); break; } }
}
const FOLD = 1.12;
