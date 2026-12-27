// People and moving vehicles: noticing one in time, the way out, a leap at the last moment, a tumble when it was too late, and what comes after. Also small signs between people and drivers.
// Slapstick, for all audiences: whoever goes over sits there dazed, gets up, brushes the dust off and shakes a fist. Nobody is ever hurt. Children, whoever is with a child or a dog, older people and whoever mows always get clear.
// Nobody stops a vehicle: a bump takes a few percent of the speed of the one that did it. folk.js calls watch() once a picture, dodge() for each person near the camera and tumble() for whoever is in the middle of something.
import { U, clamp } from './core.js';
import { folk, act, blocked, inBox, F, idling, pose, wrap } from './folk.js'; import { field } from './field.js'; import { info } from './people.js'; import { N as Net } from './link.js'; import * as Tr from './traffic.js'; import { peopleSound } from './audio.js';
const H1 = (a, b) => a + (b - a) * Math.random(), FAR = 75, ONCE = { fall: 1, dive: 1, up: 1, upp: 1 };
export const threats = [], count = { hit: 0, dive: 0, clear: 0 }; const pool = []; let tick = 0, horn = false;
// ---- the vehicles worth looking at: the player's, whatever was knocked loose, other players'
function add(c, mine) { const t = pool[threats.length] ||= {}; const v = Math.sqrt(c.v.x * c.v.x + c.v.z * c.v.z), m = v > .5; t.c = c; t.v = v; t.fx = m ? c.v.x / v : c.f.x; t.fz = m ? c.v.z / v : c.f.z; t.mine = mine; t.reach = Math.max(-c.zf, c.zb); t.honk = mine && horn; if (!((tick + threats.length) % 6) || c.offRoad == null) { const e = field(c.b.pos.x, c.b.pos.z); c.offRoad = !e || e.d > .35; } t.off = c.offRoad; threats.push(t); }
export function watch(P) { tick++; horn = !!(P?.car && P.honk); threats.length = 0; if (P?.car && !P.car.plane) add(P.car, true); for (const l of Tr.loose) if (l.v && l.v.x * l.v.x + l.v.z * l.v.z > 2 && l !== P?.car && !l.plane) add(l, false); for (const g of Net.ghosts) if (!g.plane && Math.abs(g.fwd) > 1.4) add(g, false); }
// who is never touched, whatever happens
export const guarded = p => p.kind === 'k' || p.kind === 'd' || p.age === 3 || !!p.dog || p.job === 'mow' || p.mate?.kind === 'k' || p.chat?.kind === 'k' || !!p.mate?.dog;
const free = p => { if (p.seat) { p.seat.who = [null, null]; p.seat = null; } if (p.mode === 'sit') { if (p.chat) p.chat.chat = null; p.chat = null; p.mode = 'stand'; p.poses = ['idle', 'hip']; p.pt = 4; p.lift = 0; p.noSpot = true; } if (idling[p.mode] && !p.spot && !p.noSpot) { const e = field(p.x, p.z); if (!e || e.d > .2) p.spot = [p.x, p.z, 0]; } };
const quiet = p => { if (!p.held) { p.held = p.over; p.over = [-1, -1]; } };
export function perform(p, seq) { p.seq = seq; p.si = 0; p.st = 0; p.watch = 0; quiet(p); begin(p); }
function begin(p) { const n = p.seq[p.si][0]; act(p, n, p.si ? .28 : ONCE[n] ? .10 : .25); if (ONCE[n]) p.fb = 0; }
// a person is moving at kx, kz (hop: upwards) and takes a while to stop
function throwIt(p, x, z, up) { p.kx = x; p.kz = z; p.hv = up; p.hop = Math.max(p.hop || 0, .001); p.flee = p.shock = p.frz = 0; p.v = 0; }
const temper = p => { const r = Math.random(); return r < .45 ? ['fist', H1(2, 3.2)] : r < .8 ? ['huh', H1(1.8, 2.8)] : ['hip', H1(1.6, 2.4)]; };
function bowl(p, t, r, need) {      // over they go: out of the way to the side, a little along with it
  const c = t.c, s = r === 0 ? 1 : Math.sign(r), u = Math.min(t.v * .7, 7), T = Math.max(.12, t.reach * 2 / Math.max(t.v - u, 2.5)), w = clamp(need / T * 1.15, 1.8, 7), X = t.fx * u - t.fz * s * w, Z = t.fz * u + t.fx * s * w, back = Math.sin(p.yaw) * t.fx + Math.cos(p.yaw) * t.fz < .25;
  free(p); p.sc = c; p.stare = 6; p.wary = 60; p.ty = back ? Math.atan2(-X, -Z) : Math.atan2(X, Z); settle(p, back ? -1 : 1); throwIt(p, X, Z, clamp(t.v * .16, .5, 2.1)); perform(p, back ? [['fall', H1(1.05, 1.25)], ['daze', H1(1.5, 3.2)], ['up', 1.35], ['dust', H1(1.3, 2.1)], temper(p)] : [['dive', .95], ['upp', H1(1.5, 1.8)], ['dust', H1(1.3, 2.1)], temper(p)]);
  p.safe = .5; count.hit++; if (t.mine || Tr.loose.includes(c)) { const k = 1 - clamp(62 / (c.s?.m || 1500), .02, .10); c.v.x *= k; c.v.z *= k; } peopleSound('bump', clamp(.25 + t.v / 22, .2, .9) / (1 + p.d / 14)); stir(p, 17);
}
function leap(p, t, o, need, T) { free(p); const w = clamp(need / T, 3.4, 6.4); p.sc = t.c; p.stare = 5; p.wary = 60; p.fx = -t.fz * o; p.fz = t.fx * o; p.ty = Math.atan2(p.fx, p.fz); settle(p, 1); throwIt(p, p.fx * w, p.fz * w, 1.1); perform(p, [['dive', .95], ['upp', H1(1.5, 1.9)], ['dust', H1(1.2, 1.9)], temper(p)]); count.dive++; peopleSound('land', .5 / (1 + p.d / 14), .62); stir(p, 13); }
// whoever stands near turns round, some with their hands at their cheeks; one goes over and asks
export function stir(p, R) { let best = null, bd = 144; for (let k = 0; k < folk.length; k++) { const q = folk[k]; if (q === p || q.pin || q.kind === 'd' || q.seq || q.flee > 0 || q.mode === 'cross' || q.job === 'mow') continue; const d2 = (q.x - p.x) ** 2 + (q.z - p.z) ** 2; if (d2 > R * R) continue; q.watch = H1(3.5, 6.5); q.wx = p; q.first = d2 < 90 && Math.random() < .5 ? 'gasp' : q.mode === 'sit' ? '' : 'idle'; q.wary = Math.max(q.wary || 0, 25); if (d2 < bd && !q.mate && !q.dog && q.kind !== 'k' && q.mode !== 'sit' && q.job !== 'jog') { bd = d2; best = q; } }
  if (best) { const e = field(p.x, p.z); if (!e || e.d > .3) { if (idling[best.mode] && !best.spot) best.spot = [best.x, best.z, 0]; best.aid = p; best.watch = 11; best.bye = 0; best.goal = [best.tx, best.tz]; } } }
// ---- once a picture for each person near by
export function dodge(p, dt) {
  if (p.wary > 0) p.wary -= dt; if (p.safe > 0) p.safe -= dt; p.halt = 0; const G = guarded(p), down = p.seq && p.seq[p.si][0] !== 'fist' && p.seq[p.si][0] !== 'huh' && p.seq[p.si][0] !== 'hip';
  for (let k = 0; k < threats.length; k++) {
    const t = threats[k], c = t.c, b = c.b.pos, dx = p.x - b.x, dz = p.z - b.z, d2 = dx * dx + dz * dz; if (d2 > FAR * FAR || Math.abs(b.y - p.y) > 2.6) continue;
    const v = t.v, f = dx * t.fx + dz * t.fz, r = dx * -t.fz + dz * t.fx, half = c.hw + .32, run = f - t.reach, T = Math.max(.05, run / Math.max(v, .4)), wide = half + (G ? .85 : .42) + (t.off ? .25 : 0) + (p.wary > 0 ? .25 : 0);
    if (f > 0 && !down) {
      const see = (G ? 2.5 : 1.05 * p.heed) + (t.off ? .3 : 0) + (t.honk ? 1.1 : 0) + (p.wary > 0 ? .35 : 0), ar = Math.abs(r);
      if (v > .8 && T < see && ar < wide) {
        if (!(p.flee > 0) || p.sc !== c) {      // which way: the shorter one, unless something stands there; off the road rather than onto it; behind a post or a parked car rather than into the open
          if (!(p.frz > 0) || p.sc !== c) { p.frz = !G && Math.random() < .22 ? H1(.2, .5) : 0; p.dv = Math.random() < .85; }
          let o = 0, bc = 1e9; for (const s of [1, -1]) { const n = wide - r * s, x = p.x - t.fz * s * n, z = p.z + t.fx * s * n, mx = p.x - t.fz * s * Math.min(n, .9), mz = p.z + t.fx * s * Math.min(n, .9); const e = field(x, z); let q = n + (blocked(mx, mz) ? 5 : 0) + (inBox(x, z, .25) ? 4 : blocked(x, z) ? 1.5 : 0) + (e && e.d < 0 ? 1.1 : 0); if (blocked(x - t.fx * 1.3, z - t.fz * 1.3, .3)) q -= .7; if (q < bc) { bc = q; o = s; } } p.es = o; free(p);
        }
        p.sc = c; p.stare = 2.5; if (p.frz > 0) { p.frz -= dt; p.shock = Math.max(p.shock || 0, .12); p.fx = p.fz = 0; if (p.frz > 0) continue; p.shock = 0; }
        const o = p.es, need = wide - r * o, top = G ? 7 : p.job === 'jog' ? 5.8 : 4.7; p.fx = -t.fz * o; p.fz = t.fx * o;
        if (!G && p.dv && v > 4.5 && T < .75 && need > .4 && need > top * T * .8 && !p.seq) { leap(p, t, o, need, T); return; }
        if (p.seq) stop(p); p.fv = clamp(need / Math.max(T - .15, .1), 1.5, top); p.flee = Math.max(p.flee, .35); p.close = Math.max(p.close || 0, v > 6 || t.off ? 1 : .3);
      } else if (v < 3 && t.honk && run < 9 && ar < wide && !(p.flee > 0)) { p.sc = c; p.stare = 2; p.es = Math.sign(r) || 1; p.fx = -t.fz * p.es; p.fz = t.fx * p.es; p.fv = 1.9; p.flee = .4; free(p); }
      else if (t.honk && d2 < 900 && p.stare <= 0 && Math.random() < dt * 5) { p.sc = c; p.stare = H1(1, 2.2); }
      else if (v > 13 && t.off && T < 3.5 && ar < 9 && p.stare <= 0) { p.sc = c; p.stare = 1.5; }
      // not into the way of something that is coming
      if (v > 1.5 && T < 3.2 && ar > wide && ar < wide + 2.4 && p.v > .2) { const w = Math.sin(p.yaw) * -t.fz + Math.cos(p.yaw) * t.fx; if (w * r < 0 && Math.abs(w) * p.v * T > ar - wide - .3) { p.halt = 1; if (p.stare <= 0) { p.sc = c; p.stare = 1; } } }
    }
    // touched. By the front of something that moves: bowled over. Otherwise shoved aside. The vehicle goes on either way
    const m = down ? .55 : .24, l = -(dx * c.f.x + dz * c.f.z), a = dx * -c.f.z + dz * c.f.x; if (Math.abs(a) >= c.hw + m || l <= c.zf - m || l >= c.zb + m) continue;
    if (v > 1.7 && !G && !(p.safe > 0) && f > t.reach - Math.max(1.2, v * dt * 1.6) && (!down || v > 3)) { bowl(p, t, r, half + .5 - Math.abs(r)); }
    const pa = c.hw + m - Math.abs(a), pl = l < (c.zf + c.zb) / 2 ? l - (c.zf - m) : c.zb + m - l, side = pa < pl + .2 || v > 1.7; if (side) { const s = a > 0 ? 1 : -1, g = p.seq ? Math.min(pa, dt * 9) : pa; p.x += -c.f.z * g * s; p.z += c.f.x * g * s; } else { const s = l < (c.zf + c.zb) / 2 ? 1 : -1; p.x += c.f.x * pl * s; p.z += c.f.z * pl * s; }
  }
}
export function stop(p) { p.seq = null; p.hop = 0; p.kx = p.kz = 0; p.lift = 0; if (p.held) { p.over = p.held; p.held = null; } }
// the fright is over: a word with the driver, or a shake of the head
export function after(p) { const near = p.close || 0; p.close = 0; if (near >= 1) { count.clear++; p.wary = 45; if (p.kind !== 'k' && p.job !== 'mow' && !p.dog && Math.random() < .6) { perform(p, [temper(p)]); return; } } if (near > 0) p.nope = 1.8; }
// is there room for a body to lie: o = 1 head forward, -1 head backward
const room = (p, a, o) => { const s = Math.sin(a) * o, c = Math.cos(a) * o; return !inBox(p.x + s * .55, p.z + c * .55, .24) && !inBox(p.x + s * 1.02, p.z + c * 1.02, .24) && !inBox(p.x - s * .6, p.z - c * .6, .12); };
const settle = (p, o) => { for (let k = 0; k < 9; k++) { const a = p.ty + (k + 1 >> 1) * .4 * (k % 2 ? 1 : -1); if (room(p, a, o)) { p.ty = a; return; } } };
// ---- in the middle of falling, sitting there, getting up, brushing off, making a sign. Returns the way to look
export function tumble(p, dt) {
  const q = p.seq[p.si], n = q[0]; p.st += dt; let yw = p.yaw;
  if (p.hop > 0) { p.hv -= 9.8 * dt; p.hop += p.hv * dt; if (p.hop <= 0) { p.hop = 0; p.kx *= .72; p.kz *= .72; if (n === 'fall' || n === 'dive') peopleSound('land', .35 / (1 + p.d / 14), 1); } } else { const e = Math.exp(-dt * 4.2); p.kx *= e; p.kz *= e; }
  if (p.kx * p.kx + p.kz * p.kz > .003) { const x = p.x + p.kx * dt, z = p.z + p.kz * dt; if (blocked(x, z, .55, false) && !blocked(p.x, p.z, .5, false)) { p.kx *= -.25; p.kz *= -.25; } else { p.x = x; p.z = z; } } p.lift = p.hop;
  if (ONCE[n]) p.fb = Math.min(31, p.st / q[1] * 31); else p.fb += dt * (n === 'dust' || n === 'fist' ? 12 : 8); if (p.k < 1) p.k = Math.min(1, p.k + dt * p.kt);
  if (n !== 'fist' && n !== 'huh' && n !== 'hip') { yw = p.ty; const o = n === 'fall' || n === 'daze' || n === 'up' ? -1 : 1; if (!room(p, p.ty, o)) { let mx = 0, mz = 0; for (let k = 0; k < 8; k++) { const a = k * Math.PI / 4, s = Math.sin(a), c = Math.cos(a); if (inBox(p.x + s * .8, p.z + c * .8, .1)) { mx -= s; mz -= c; } } const l = Math.sqrt(mx * mx + mz * mz); if (l > .1 && !blocked(p.x + mx / l * .2, p.z + mz / l * .2, .25, false)) { p.x += mx / l * dt * 1.4; p.z += mz / l * dt * 1.4; } p.ty += room(p, p.ty + .5, o) || !room(p, p.ty - .5, o) ? dt * 7 : -dt * 7; } } else if ((n === 'fist' || n === 'huh' || n === 'hip') && p.sc) yw = Math.atan2(p.sc.b.pos.x - p.x, p.sc.b.pos.z - p.z);
  if (p.st >= q[1]) { p.si++; p.st = 0; if (p.si < p.seq.length) begin(p); else { stop(p); p.fb %= 32; if (Math.random() < .5) p.nope = 1.6; } } return yw;
}
// somebody saw it: they stop and look, and one goes over. Returns how fast they walk, or -1 when there is nothing more to see
export function gawk(p, dt) {
  const w = p.wx; p.watch -= dt; if (!w || !folk.includes(w) || p.watch <= 0) { p.watch = 0; if (p.aid) { p.tx = p.goal[0]; p.tz = p.goal[1]; } p.aid = p.wx = null; return -1; } const dx = w.x - p.x, dz = w.z - p.z, d = Math.sqrt(dx * dx + dz * dz) || 1; p.face = Math.atan2(dx, dz);
  if (p.aid === w) { if (!w.seq && w.stare < 1) { p.watch = Math.min(p.watch, 1.2); if (!p.bye) { p.bye = 1; hail(p); } } if (d > 1.25) { p.tx = w.x - dx / d * 1.1; p.tz = w.z - dz / d * 1.1; return 1.9; } act(p, 'talk', .4); return 0; }
  if (p.first === 'gasp' && p.watch < 2.4) p.first = 'hip'; if (p.first) act(p, p.first, .3); return 0;
}
// a hand raised while walking on: thanks to a driver who waits, hello to somebody one knows
export function hail(p) { if (p.held || p.over[1] >= 0 || p.seq || p.hail > 0) return false; p.hail = 1.5; p.over = [p.over[0], info().id.wave + .97]; return true; }
export function lower(p, dt) { if ((p.hail -= dt) <= 0) { p.hail = 0; if (!p.held) p.over = [p.over[0], -1]; } else if (p.over[1] >= 0) p.over[1] = info().id.wave + clamp(Math.min(p.hail, 1.5 - p.hail) * 5, .02, .97); }
