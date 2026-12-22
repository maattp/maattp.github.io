// FSD, in the Model 3 only: the car drives itself along the road it is on. It thinks with the same head as the other drivers (traffic.js: signals, stop signs, giving way, the roundabout, the car in front),
// but it moves the real car, through the wheel and the pedals. Straight on wherever the road goes on; where it ends, a turn; at a dead end, round in three points. A turn signal asks for the next turning that way.
import { Driver, edgeSeg, turnSeg, sense, bodies, sigState, cars, loose, self } from './traffic.js'; import { R, roadAt, away } from './roads.js'; import { field } from './field.js'; import { onRoad } from './folk.js'; import { clamp } from './core.js';
const DRIVE = e => e.c < 4 && !!e.vk, LIMIT = 25; let D = null, want = 0, msg = '';
export const FSD = { get on() { return !!D; }, able: c => !!c && c.h.n === 'model3', sig: 0, limit: 0, off: 0, get turning() { return !!D?.turn; }, path: () => D && { red: D.red, d: D }, why: () => { const m = msg; msg = ''; return m; } };
// the way on: straight ahead and the same name first. The ring of a roundabout is left at the way out opposite
function next(seg) {
  const n = seg.node, p = seg.at(seg.len), out = []; for (const e of n.E) { if (e === seg.e || !e.vk) continue; const dir = R.nodes[e.a] === n ? 1 : -1; if (e.o && e.o !== dir) continue; const a = away(n, e); out.push({ e, dir, c: p[3] * a[0] + p[4] * a[1], cr: p[3] * a[1] - p[4] * a[0] }); }
  const go = q => { const s = edgeSeg(q.e, q.dir, 0); s.exits = q.e.ring ? (seg.exits || 0) + (seg.e.ring && n.E.length > 2 ? 1 : 0) : 0; return s; };
  if (!out.length) return seg.e.o ? null : edgeSeg(seg.e, -seg.dir, 0);                      // the end of the road
  if (seg.e.ring) { const x = out.find(q => !q.e.ring), on = out.find(q => q.e.ring); if (x && on) { const k = seg.exits || 0, w = want > 0 ? 0 : want < 0 ? 2 : 1; if (k >= w) want = 0; return go(k >= w ? x : on); } return go(on || x); }
  if (out.length > 1 && want && !out.some(q => q.e.ring)) { const t = out.filter(q => q.cr * want > .45).sort((a, b) => Math.abs(b.cr) - Math.abs(a.cr))[0]; if (t) { want = 0; const s = go(t); s.asked = 1; return s; } }
  const v = q => q.c + (q.e.name === seg.e.name ? .5 : 0) - Math.max(0, q.e.c - seg.e.c) * .12 - (q.e.g && !seg.e.g ? .25 : 0) - (q.e.L < 60 && R.nodes[q.dir > 0 ? q.e.b : q.e.a].E.length < 2 ? .6 : 0); out.sort((a, b) => v(b) - v(a)); return go(out[0]);
}
class Self extends Driver {
  constructor(seg, u, car) { super(null); this.path = [seg]; this.i = 0; this.u = u; this.car = car; this.f = 1; this.T = 1.3; this.acc = 1.9; this.a = 0; this.wait = this.stopped = 0; this.big = false; this.side = this.aim = 0; this.zf = car.zf; this.zb = car.zb; this.hw = car.hw; this.len = car.zb - car.zf; this.b = car.b; this.v = Math.max(0, car.fwd); this.extend(); }
  extend() { this.end = false; while (this.path.length - this.i < 4) { const l = this.path[this.path.length - 1], n = next(l); if (!n) { this.end = true; break; } this.path.push(turnSeg(l, n), n); } while (this.i > 2) { this.path.shift(); this.i--; } }
  ahead(d) { const p = super.ahead(d); if (this.side) { p[0] += p[4] * this.side; p[2] -= p[3] * this.side; } return p; }      // side: metres to the left of the lane, to pass something that stands in it
  target() { const s = this.path[this.i], e = s.e || s.b.e; return Math.min(e.v / 3.6, LIMIT, s.turn ? s.vmax : 99); }
}
export function engage(car) {
  if (D) return stop('FSD off'); if (!FSD.able(car)) return; const h = roadAt(car.p.x, car.p.z, DRIVE, 9); if (!h) { msg = 'FSD needs a road: drive onto one first'; return; } if (car.u.y < .8) return;
  const e = h.e, k = h.k * 3, P = e.P, l = Math.hypot(P[k + 3] - P[k], P[k + 5] - P[k + 2]) || 1, dot = ((P[k + 3] - P[k]) * car.f.x + (P[k + 5] - P[k + 2]) * car.f.z) / l, dir = e.o || (dot >= 0 ? 1 : -1), s = edgeSeg(e, dir, 0); want = 0;
  D = new Self(s, clamp(dir > 0 ? h.s - e.ta : e.L - e.tb - h.s, 0, s.len), car); D.turn = null; D.merge = Math.abs(h.d - (dir > 0 ? 1 : -1) * e.w / 4) > 1.1; D.held = 0; msg = 'FSD on';
}
export function stop(m = '') { if (D) { D = self.d = null; FSD.sig = 0; msg = m; } }
// the driver flicks the signal: look again at every junction not yet begun
export function ask(sig) { if (!D) return; want = sig; const keep = D.path[D.i].turn ? D.i + 1 : D.path[D.i + 1] && D.go === D.path[D.i + 1] ? D.i + 2 : D.i; D.path.length = Math.min(D.path.length, keep + 1); D.extend(); }
// where on the path the car is: the nearest place a little behind to a little ahead of the last one
function locate(car, dt) {
  let bd = 1e9, bu = 0; const n = 14, a = -1.5, b = Math.max(2.5, car.fwd * dt * 2 + 2); for (let i = 0; i <= n; i++) { const du = a + (b - a) * i / n, p = D.ahead(du), d = (p[0] - car.p.x) ** 2 + (p[2] - car.p.z) ** 2; if (d < bd) { bd = d; bu = du; } }
  D.u += bu; while (D.u < 0 && D.i > 0) { D.i--; D.u += D.path[D.i].len; } D.u = Math.max(0, D.u); while (D.u > D.path[D.i].len && D.i < D.path.length - 1) { D.u -= D.path[D.i].len; D.i++; D.stopped = 0; } D.extend(); return Math.sqrt(bd);
}
// is this strip of the road free: v metres left of the lane, from a to b ahead. test picks who counts
const others = (v, a, b, test) => { const p = Driver.prototype.ahead.call(D, 0); for (const o of [...cars, ...loose]) { if (o.crash) continue; const x = o.b.pos.x - D.b.pos.x, z = o.b.pos.z - D.b.pos.z; if (x * x + z * z > 14000 || o.b === D.b) continue; const f = o.fv || o.f, al = x * p[3] + z * p[4], sp = o.fv ? o.v : o.v.length(), q = al > 0 ? Driver.prototype.ahead.call(D, al) : p, lt = (o.b.pos.x - q[0]) * q[4] - (o.b.pos.z - q[2]) * q[3] - (al > 0 ? 0 : 0); if (al > a && al < b && Math.abs(lt - v) < D.hw + o.hw + .25 && test({ al, sp, f: f.x * p[3] + f.z * p[4], o })) return true; } return false; };
const still = q => !q.o.fv && q.sp < .3;
const HOLD = { thr: 0, brk: 0, steer: 0, hb: true };
// Round in the width of the road: forward to one edge, back to the other, until the way out lies ahead
function pointTurn(car, dt) {
  const m = D.turn, q = D.path[m.to].at(4), al = car.f.x * q[3] + car.f.z * q[4], v = car.fwd, end = m.dir > 0 ? car.zf - .5 : car.zb + .5, x = car.p.x - car.f.x * end, z = car.p.z - car.f.z * end, off = (field(x, z)?.d ?? 9) > (m.dir > 0 ? .1 : .3); m.t += dt; m.s += Math.abs(v) * dt; m.k = Math.abs(v) < .12 ? m.k + dt : 0;
  if (al > .8) { D.i = m.to; D.u = 0; D.turn = null; let bd = 1e9; const s = D.path[D.i]; for (let u = 0; u < Math.min(s.len, 25); u += 1) { const p = s.at(u), d = Math.hypot(p[0] - car.p.x, p[2] - car.p.z); if (d < bd) { bd = d; D.u = u; } } D.extend(); return { ...HOLD }; }
  if (m.t > .9 && (off && m.s > .6 || m.s > 9 || m.k > 1.2)) { m.dir = -m.dir; m.t = m.s = m.k = 0; if (++m.n > 14) { stop('FSD off: no room to turn round'); return { ...HOLD }; } }
  if (m.t < .7) return { thr: 0, brk: 0, steer: -m.dir, hb: true }; const w = 1.7 - Math.abs(v); return m.dir > 0 ? { thr: clamp(w * .22, 0, .3), brk: w < -.4 ? .2 : 0, steer: -1, hb: false } : v > .3 ? { thr: 0, brk: 0, steer: 1, hb: true } : { thr: 0, brk: clamp(w * .3, .06, .4), steer: 1, hb: false };
}
export function drive(car, dt, hand) {
  if (!D) return null; if (D.car !== car || car.u.y < .5 || car.wet) { stop('FSD off'); return null; } if (hand.brk > .1 || hand.hb || Math.abs(hand.steer) > .3) { stop('FSD off: you have the wheel'); return null; }
  self.d = D; D.v = Math.max(0, car.fwd); if (D.turn) { FSD.sig = -1; FSD.limit = 0; return pointTurn(car, dt); }
  const off = locate(car, dt); FSD.off = off; if (off < 1.2) D.settled = 1; if (off > (D.settled ? 4.5 : 18)) { stop('FSD off: lost the road'); return null; } if (D.end && D.i >= D.path.length - 1 && D.path[D.i].len - D.u < 12) { stop('FSD off: end of the road'); return { ...HOLD }; }
  { const g = D.path[D.i], x = g.turn ? null : D.path[D.i + 1]; D.red = false; if (x?.turn && x !== D.over && g.len - D.u < -car.zf - .4) { D.over = x; D.red = !!x.node.sig && x.sgn !== 1 && sigState(x.node, g.e) === 2; } }      // for the test: nose over the line on red
  const s = D.path[D.i], t = s.turn ? s : D.path[D.i + 1], back = t?.a && t.a.e === t.b.e; if (back && (s.turn || s.len - D.u < 1.2 + Math.max(0, -car.zf) * .3) && car.fwd < 3.5) { D.turn = { dir: 1, t: 0, s: 0, k: 0, n: 0, to: D.path.indexOf(t) + 1 }; return pointTurn(car, dt); }
  // ---- how fast
  const obs = loose.slice(); onRoad(obs); for (const o of cars) if (!o.crash && Math.abs(o.b.pos.x - car.p.x) + Math.abs(o.b.pos.z - car.p.z) < 70) obs.push({ b: o.b, f: o.fv, hw: o.hw, zf: o.zf, zb: o.zb, v: { x: o.fv.x * o.v, z: o.fv.z * o.v }, calm: true });
  // something stands in the lane (a broken-down car, a hay wagon): pass it on the left once nobody comes the other way
  if (s.turn || (s.e.u && !s.e.o ? false : s.e.ring)) D.aim = 0; else { const by = others(0, -7, 26, still), W = 3.1; if (!by) D.aim = 0; else if (!D.aim && s.len - D.u > 30 && !others(W, -9, 40, still) && !others(W, 0, 110, k => k.f < 0 && k.sp > .3) && !others(W, -30, 8, k => k.f > 0 && k.sp > .3)) D.aim = W; }
  D.side += clamp(D.aim - D.side, -1, 1) * Math.min(1, dt * (.5 + D.v * .35)); if (Math.abs(D.side) < .02 && !D.aim) D.side = 0;
  // pulling out from the side of the road: look back first
  if (D.merge) { if (off < 1) D.merge = false; else if (car.fwd < 2.5) { D.held += dt; if (D.held < 30 && others(0, -70, 7, k => k.f > 0 && k.sp > .5 && -k.al < 8 + k.sp * 5)) { FSD.sig = -1; return { ...HOLD }; } } }
  let q = sense(D); { const l = bodies(D, obs.filter(o => !o.calm && !o.foot && o.hw), { v0: 0, gap: 1e9, dv: 0 }); if (l.gap < 1e8 && l.gap - 4.5 < q.gap) q = { v0: q.v0, gap: Math.max(.05, l.gap - (D.side > 1 ? 0 : 4.5)), dv: l.dv }; } if (D.side) q.v0 = Math.min(q.v0, 7); q = bodies(D, obs, q); let v0 = q.v0, a; if (back) v0 = Math.min(v0, Math.sqrt(4 + 2 * 1.6 * Math.max(0, s.len - D.u))); const v = D.v, sS = 2.4 + Math.max(0, v * D.T + v * q.dv / (2 * Math.sqrt(D.acc * 2.3)));
  a = clamp(D.acc * (1 - (v / Math.max(v0, .5)) ** 4 - (q.gap < 1e8 ? (sS / Math.max(q.gap, .3)) ** 2 : 0)), -8, D.acc); if (v < .3) { D.stopped += dt; D.wait += dt; } else if (v > 3) { D.stopped = 0; D.wait = 0; }
  // ---- which way: towards a point on the path some way ahead, seen from the back axle
  const rx = car.p.x - car.f.x * car.wb / 2, rz = car.p.z - car.f.z * car.wb / 2, L = clamp(v * .62 + 3.4, 4.2, 20), p = D.ahead(L - car.wb / 2), dx = p[0] - rx, dz = p[2] - rz, side = dx * car.r.x + dz * car.r.z, l2 = dx * dx + dz * dz, ang = Math.atan(car.wb * 2 * side / Math.max(l2, 4)); FSD.limit = Math.round((s.e || s.b.e).v);
  const steer = clamp(ang / Math.max(car.lim || .7, .02), -1, 1); let sg = 0; { const x = s.turn ? s : t; if (x?.sgn && (s.turn || s.len - D.u < 45)) sg = x.sgn; } FSD.sig = sg;
  if (a < -.05 && v < .95) return { thr: 0, brk: 0, steer, hb: true }; const push = a + .35 + v * v * .0016; return { thr: Math.max(hand.thr, a > -.25 ? clamp(push / 6.5, 0, .75) : 0), brk: a < -.55 && v > .9 && !hand.thr ? clamp((-a - .3) / 8.5, 0, 1) : 0, steer, hb: false };
}
