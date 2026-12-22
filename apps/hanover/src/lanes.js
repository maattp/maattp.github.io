// Driving on a road with two lanes each way: which lane to be in for a turn, changing over when it is clear, joining up where the lanes end.
// Lane 0 is beside the centre line, lane 1 beside the kerb. The kerb lane is the one that ends.
import { R } from './roads.js';
const rnd = Math.random, other = (e, n) => R.nodes[R.nodes[e.a] === n ? e.b : e.a];
const straight = (e, n) => { const l = n.E.filter(q => q !== e); return n.E.length === 2 ? l[0] : l.filter(q => q.name === e.name)[0]; };
export function prepLanes(laneOff) {                    // e.drop[0|1]: metres beyond the end of a lane (driving to a | to b) until the road has one lane each way
  for (const e of R.edges) if (e.l >= 4 && e.c < 4) { e.drop = [1e4, 1e4]; for (const k of [0, 1]) { let q = e, n = R.nodes[k ? e.b : e.a], d = 0; for (let i = 0; i < 40; i++) { const f = straight(q, n); if (!f || f === q) break; if (f.l < 4) { e.drop[k] = d; break; } d += f.L; n = other(f, n); q = f; } } }
  for (const n of R.nodes) if (n.E?.length === 2) { const [p, q] = n.E; if (Math.abs(Math.abs(laneOff(p, 1, 0)) - Math.abs(laneOff(q, 1, 0))) > .5 || p.l >= 4 !== q.l >= 4) for (const e of [p, q]) { const v = Math.min(p.l >= 4 !== q.l >= 4 ? 9 : 14, e.L * .4); if (R.nodes[e.a] === n) e.ta = v; else e.tb = v; } }
}
// sideways offset while changing over
export const lateral = (s, u) => { if (!s.u1 || u >= s.u1) return s.off; if (u <= s.u0) return s.o0; const t = (u - s.u0) / (s.u1 - s.u0); return s.o0 + (s.off - s.o0) * t * t * (3 - 2 * t); };
// may a driver in this lane take this turn? cr > 0 is to the right, c is how straight on it is
export const laneAllows = (seg, c, cr) => !(seg.e.l >= 4 && !seg.e.o) || c > .8 || (cr > 0 ? seg.lane === 1 : seg.lane === 0);
export const nextLane = (seg, e, c, cr) => e.l < 4 ? 0 : c > .8 ? (seg.e.l >= 4 ? seg.lane || 0 : 0) : cr > 0 ? 1 : 0;
export const lastLane = (s, t) => s.e && s.lane === 1 && s.e.l >= 4 && !s.e.o && t?.b?.e.l < 4 && t.sgn === 0;       // this lane ends here
function clear(d, x, z, fx, fz, cars, obs) {      // room at a place in the other lane, for cars coming up behind and the one in front
  const ok = (o, v, len) => { const dx = o.b.pos.x - x, dz = o.b.pos.z - z, a = dx * fx + dz * fz, b = dx * -fz + dz * fx; if (Math.abs(b) > 2 || Math.abs(a) > 70) return true; const c = a > 0 ? d.v - v : v - d.v; return Math.abs(a) > (d.len + len) / 2 + 2.5 + Math.max(0, c) * 2.6 + (a > 0 ? d.v * .35 : v * .45); };
  for (const o of cars) if (o !== d && !o.crash && !ok(o, o.v * Math.sign(o.fv.x * fx + o.fv.z * fz || 1), o.len)) return false;
  for (const o of obs) if (!ok(o, o.v?.x !== undefined ? o.v.x * fx + o.v.z * fz : 0, o.foot ? 1 : o.zb - o.zf)) return false; return true;
}
export const joinClear = (d, t, cars, obs) => { const p = t.b.at(Math.min(2, t.b.len)); return clear(d, p[0], p[2], p[3], p[4], cars.filter(o => o.path[o.i] !== d.path[d.i] && !(o.path[o.i].lane === 1 && o.path[o.i].e === d.path[d.i].e)), obs); };
export function changeLane(d, dt, cars, obs, lead, edgeSeg) {
  d.lt = (d.lt ?? rnd() * .6) - dt; if (d.lt > 0) return; d.lt = .45 + rnd() * .3; const s = d.path[d.i], e = s.e; if (!e || e.l < 4 || e.o || s.u1 && d.u < s.u1 + 4) return;
  const rest = s.len - d.u, run = Math.max(24, d.v * 3.1), end = e.drop ? e.drop[s.dir > 0 ? 1 : 0] + rest : 1e4; if (d.u < 3 || rest < run + 6 || d.v < 1.2 && end > 260) return;
  let go = false; if (s.lane === 1) go = end < 260 || lead.gap < d.v * 1.5 + 9 && lead.v < d.target() * .55 && end > 60; else if (end > 420) go = lead.gap < d.v * 1.5 + 9 && lead.v < d.target() * .6 || rnd() < (d.big ? .12 : .035);
  if (!go) return; const L = s.lane ? 0 : 1, n = edgeSeg(e, s.dir, L), p = n.at(d.u); if (!clear(d, p[0], p[2], p[3] , p[4], cars, obs)) return;
  n.o0 = s.off; n.k0 = s.key; n.u0 = d.u + (d.zf ? -d.zf : 2); n.u1 = n.u0 + run; d.path[d.i] = n; d.path.length = d.i + 1; d.go = null; d.sig = (L ? 1 : -1); d.extend();
}
