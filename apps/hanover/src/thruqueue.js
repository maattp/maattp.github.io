// Other cars at the drive-thru: drivers of the street (traffic.js) that turn in at meal times, order, wait at the window and join the street again. Only at lanes that leave the near lane of a wide street to the right and come back onto it to the right (street: 1 in drivelanes.js), only near the player, never with another player close by.
// A driver keeps its place in Tr.cars; its way is three pieces: the street up to the driveway, the lane (a made-up road that no junction knows), the street from there on. Nobody turns in unless the whole car, and everyone before it, has room behind the window or behind whatever stands in the lane: so no tail is ever left in the street.
import { S, clamp } from './core.js'; import { R, roadAt } from './roads.js'; import { groundY } from './physics.js'; import * as Tr from './traffic.js'; import { LANES, pt, dirOf, round, windowAt } from './drivelanes.js'; import { N } from './link.js'; import { serve } from './drivethru.js'; import { M } from './cars.js';
const RAMP = 11, SLOW = 3.1, FAKE = { v: 40, l: 1, n: 0, c: 1, u: 1, w: 3.5, ta: 0, tb: 0, L: 1, P: [], S: [], vk: [], thru: true }, NOWHERE = { E: [], x: 0, z: 0 }, KIN = /^(f150|ram|pickup90|civic|minivan|suvgen|rav4|compass|q7|model3|cruze|corolla|fj|c10|passat|suburban|bronco|mustang|camaro|corvette)$/;
export const Q = { force: null, off: false, W: null }; let tick = 0, obsNow = [];
const hour = t => t > 11.3 && t < 13.6 || t > 16.6 && t < 19 ? .5 : t > 10 && t < 21.5 ? .12 : 0, chance = (L, t) => Q.force ?? (L.kind === 'coffee' ? t > 6 && t < 10 ? .55 : Math.max(hour(t), t > 5 && t < 22 ? .12 : 0) : hour(t));
// ---- a lane as a road: from a point in the kerb lane of the street, along the numbers of drivelanes.js, to a point in the kerb lane again
function lay(id) {
  const L = LANES[id], [x0, z0, ux, uz] = L.b, sv = p => [(p[0] - x0) * ux + (p[2] - z0) * uz, -(p[0] - x0) * uz + (p[2] - z0) * ux], end = (q, k) => { const [x, z] = pt(L, q[0], q[1]), sg = Math.sign(q[1]), h = roadAt(x, z, e => e.c < 4 && e.l >= 4 && !e.o && !e.ring, 9); if (!h) return null; const e = h.e, d = dirOf(L, sg, 0), a = Tr.edgeSeg(e, 1, 1), p = a.at(Math.max(0, h.s - e.ta)), dir = p[3] * d[0] + p[4] * d[1] > 0 ? 1 : -1, s = Tr.edgeSeg(e, dir, 1), u = (dir > 0 ? h.s - e.ta : e.L - e.tb - h.s) + k * RAMP; const m = s.at(u - k * RAMP); if (u < 1) return null; if (u > s.len - 6 && k > 0) { const n = s.node, f = n.E.length === 2 && n.E.find(q => q !== e); if (!f || f.l < 4) return null; const g = Tr.edgeSeg(f, R.nodes[f.a] === n ? 1 : -1, 1), w = Math.max(.5, u - s.len); return { e: f, dir: g.dir, u: w, m, p: g.at(w) }; } return { e, dir, u, m, p: s.at(u) }; };
  const P = L.path, A = end(P[0], -1), B = end(P[P.length - 1], 1); if (!A || !B) return null; const a = sv(A.m), b = sv(B.m), way = round([sv(A.p), [P[0][0], a[1], 6.5], ...P.slice(1, -1), [P[P.length - 1][0], b[1], 6.5], sv(B.p)]), n = way.length, X = new Float32Array(n), Y = new Float32Array(n), Z = new Float32Array(n), U = new Float32Array(n);
  way.forEach(([s, v], i) => { const p = pt(L, s, v); X[i] = p[0]; Z[i] = p[1]; Y[i] = groundY(p[0], p[1]) + .02; if (i) U[i] = U[i - 1] + Math.sqrt((X[i] - X[i - 1]) ** 2 + (Z[i] - Z[i - 1]) ** 2); });
  const near = (x, z) => { let k = 0, m = 1e9; for (let i = 0; i < n; i++) { const d = (X[i] - x) ** 2 + (Z[i] - z) ** 2; if (d < m) { m = d; k = i; } } return [U[k], Math.sqrt(m)]; }, stops = [...L.order.slice(0, 1).map(([s, v]) => ({ u: near(...pt(L, s, v))[0], t: [5, 11] })), ...L.win.map((_, i) => ({ u: near(...pt(L, ...windowAt(L, i).at))[0], t: [7, 15], w: i + 1 }))], half = B.e.w / 2 + .7;
  let line = U[n - 1]; for (let i = n - 1; i > 0; i--) if (roadAt(X[i], Z[i], e => e.c < 4 && e.l >= 4, .6)) line = U[i]; else break; return { id, L, A, B, n, X, Y, Z, U, len: U[n - 1], near, stops, line, half, x: X[n >> 1], z: Z[n >> 1], shut: 0 };
}
function piece(W) { let k = 0; const { X, Y, Z, U, n } = W; return { thru: W.id, e: FAKE, dir: 1, lane: 0, off: 0, len: W.len, node: NOWHERE, from: NOWHERE, key: 'thru' + W.id, sgn: 0, at(u) { while (k < n - 2 && U[k + 1] < u) k++; while (k > 0 && U[k] > u) k--; const l = U[k + 1] - U[k] || 1, f = (u - U[k]) / l, dx = (X[k + 1] - X[k]) / l, dz = (Z[k + 1] - Z[k]) / l; return [X[k] + dx * f * l, Y[k] + (Y[k + 1] - Y[k]) * clamp(f, 0, 1), Z[k] + dz * f * l, dx, dz]; } }; }
const after = W => { const s = Tr.edgeSeg(W.B.e, W.B.dir, 1), at = s.at, o = W.B.u; return { ...s, len: s.len - o, key: 'out' + W.id, at: u => at(u + o) }; };
// ---- who is in the lane, and is there room for one more: the cars before the first thing that stands in it, or before the window, take up their lengths
function room(W, d) {
  let end = W.stops[W.stops.length - 1].u + 1.5, sum = d.len + 3, n = 0; for (const o of obsNow) { if (o.me || o.foot) continue; const [u, r] = W.near(o.b.pos.x, o.b.pos.z); if (r < 2.4 && u > 4 && u < W.line) end = Math.min(end, u - (o.zb - o.zf) / 2 - 1.5); }
  for (const o of Tr.cars) { const t = o.thru; if (!t || t.W !== W || o === d) continue; const s = o.path[o.i]; if (s.thru && o.u > end) continue; if (s.key === 'out' + W.id) continue; sum += o.len + 2.6; n++; } return n < 4 && sum < end - RAMP - 3;
}
// the street behind and beside the place where one joins it
function clear(W, d, need) {
  const p = W.B.m, fx = p[3], fz = p[4], ok = (o, v) => { const dx = o.b.pos.x - p[0], dz = o.b.pos.z - p[2], a = dx * fx + dz * fz, b = -dx * fz + dz * fx; if (Math.abs(b) > 2.1 || a > 26 || a < -75) return true; return a > 0 ? a > 13 || v > 4 && a > 5 : -a > 7 + d.len / 2 + Math.max(0, v) * need; };
  for (const o of Tr.cars) if (o !== d && !o.crash && !o.path[o.i].thru && !ok(o, o.v * (o.fv.x * fx + o.fv.z * fz))) return false; for (const o of obsNow) if (o.me !== d && !(o.me && o.me.path[o.me.i].thru) && !ok(o, o.v?.x !== undefined ? o.v.x * fx + o.v.z * fz : 0)) return false; return true;
}
const T0 = (d, W) => ({ W, k: 0, t: 0, wait: 0, stay: 0, go: false, ob: { me: d, b: d.b, f: d.fv, v: { x: 0, z: 0 }, hw: 1, zf: -2, zb: 2 } });
function divert(d, W, j) { const a = Tr.edgeSeg(W.A.e, W.A.dir, 1), q = piece(W), b = after(W); a.len = W.A.u; a.node = NOWHERE; q.sgn = 1; b.sgn = 1; d.path.splice(j, d.path.length, a, q, b); if (d.go && !d.path.includes(d.go)) d.go = null; d.end = false; d.thru = T0(d, W); d.lt = 2; }
function cancel(d) { const W = d.thru.W, j = d.path.findIndex(s => s.thru); d.path.splice(j - 1, d.path.length, Tr.edgeSeg(W.A.e, W.A.dir, 1)); d.thru = null; d.extend(); }
// ---- asked by traffic.js for each of these drivers: how fast, and how far to where it has to wait
Tr.lane.hold = (d, dt, obs, o) => {
  const T = d.thru, W = T.W, s = d.path[d.i], front = -d.zf; let { v0, gap, dv } = o; d.lt = 2; const halt = r => { const g = Math.max(r + 2.2, .05); if (g < gap) { gap = g; dv = d.v; } };
  if (!s.thru && s.key !== 'out' + W.id) { let j = d.i, rest = -d.u; while (j < d.path.length && !d.path[j].thru) rest += d.path[j++].len; if (j < d.path.length) { v0 = Math.min(v0, Math.sqrt(SLOW * SLOW + 2 * 1.6 * Math.max(0, rest - front))); if (rest < 30 && !room(W, d)) cancel(d); } else d.thru = null; return { v0, gap, dv }; }
  if (s.thru) {
    v0 = T.go ? 4.5 : SLOW; const e = d.b.model?.h?.eye?.[2] ?? -.35, q = W.stops[T.k]; if (q) { const r = q.u + e - d.u; if (r < -1.2) { T.k++; T.t = 0; } else { halt(r); if (r < .7 && d.v < .3) { if (!T.t) T.stay = q.t[0] + Math.random() * (q.t[1] - q.t[0]); T.t += dt; if (q.w && T.t > .8 && T.t < T.stay - .8) serve(W.id, q.w - 1, .5); if (T.t > T.stay) { T.k++; T.t = 0; } } } }
    const r = W.line - .8 - front - d.u; if (!T.go) { if (r < 12 && r > -1.5) { if (d.v < .4) T.wait += dt; if (r < 2.5 && clear(W, d, T.wait > 25 ? 2.3 : 3.3)) T.go = true; } if (!T.go) halt(Math.max(r, 0)); }
    if (d.v < .25 && !T.t && !(r < 3)) T.stuck = (T.stuck || 0) + dt; else T.stuck = 0; if (T.stuck < 25) d.honk = false; return { v0, gap, dv };
  }
  const real = W.B, at = real.u + d.u; for (const c of Tr.cars) { if (c === d || c.crash) continue; const p = c.path[c.i]; if (p.e !== real.e || p.dir !== real.dir || p.lane !== 1 || p.key === s.key || c.u <= at) continue; const g = c.u - at - front - c.zb; if (g < gap) { gap = g; dv = d.v - c.v; } }
  if (d.u > 9) { const n = Tr.edgeSeg(real.e, real.dir, 1); d.path = [n]; d.i = 0; d.u = at; d.go = null; d.thru = null; d.lt = 3; d.extend(); } return { v0, gap, dv };
};
// to the others on the street a car that is half in it is a body in the way
Tr.lane.obs = obs => { obsNow = obs; for (const d of Tr.cars) { const T = d.thru; if (!T || d.crash) continue; const s = d.path[d.i]; if (!s.thru && s.key !== 'out' + T.W.id || s.thru && d.u > 14 && d.u < T.W.line - 7) continue; const o = T.ob; o.hw = d.hw; o.zf = d.zf; o.zb = d.zb; o.v.x = d.fv.x * d.v; o.v.z = d.fv.z * d.v; obs.push(o); } };
// whoever comes near finds the cars that would have come already: the last one of them at the window, the others behind it
function fill(W, p) {
  if (Tr.cars.some(d => d.thru?.W === W)) return; const L = Tr.kinds().filter(n => KIN.test(n) && M.get(n)?.h); if (!L.length) return; let u = W.stops[W.stops.length - 1].u, k = W.stops.length - 1; for (let i = 0; i < 3 && Math.random() < p * 1.3; i++) { const q = piece(W), d = new Tr.Driver(q, u, L[Math.random() * L.length | 0]); d.path = [q, after(W)]; d.i = 0; d.end = false; d.thru = T0(d, W); d.path[1].sgn = 1; while (k > 0 && W.stops[k - 1].u > u - 1) k--; d.thru.k = k; d.extend(); d.pose(0); Tr.cars.push(d); u -= d.len + 3; if (u < 30) break; }
}
// ---- twice a second: who of those in the kerb lane is hungry
export function step(dt, cam) {
  if ((tick -= dt) > 0 || Q.off) return; tick = .5; const x = cam.position.x, z = cam.position.z; if (!Q.W) { if (!R.nodes[0]?.E || (x - 1000) ** 2 + (z + 300) ** 2 > 4e6) return; Q.W = Object.keys(LANES).filter(id => LANES[id].street).map(lay).filter(Boolean); }
  if (N.follow) return; for (const W of Q.W) {
    if (W.shut > 0) W.shut -= .5; const was = W.r, r = W.r = (W.x - x) ** 2 + (W.z - z) ** 2; for (const d of Tr.cars) if (d.thru?.W === W && d.thru.stuck > 60) { W.shut = 60; const p = d.b.pos; if (d.thru.stuck > 120 && (p.x - x) ** 2 + (p.z - z) ** 2 > 14400) d.done = true; }
    if (r > 270 * 270 || W.shut > 0 || N.on && N.near(W.x, W.z, 300)) continue; const p = chance(W.L, S.tod); if (!p) continue; if (!(was <= 270 * 270) && r > 110 * 110) fill(W, p);
    for (const d of Tr.cars) { if (d.thru || d.crash || d.ride || !KIN.test(d.name) || Math.abs(d.b.pos.x - W.A.m[0]) + Math.abs(d.b.pos.z - W.A.m[2]) > 180) continue; const s = d.path[d.i]; if (s.u1 && d.u < s.u1 + 2) continue; let j = d.i, rest = W.A.u - d.u; for (; j < d.path.length; j++) { const q = d.path[j]; if (q.e === W.A.e && q.dir === W.A.dir) break; rest += q.len; } if (j >= d.path.length || d.path[j].lane !== 1 || d.path[j].key.length) { d.fed = null; continue; } if (d.fed === W.id || rest < 10 + d.v * d.v / 3.2) continue; d.fed = W.id; if (Math.random() < p && room(W, d)) divert(d, W, j); }
  }
}
