// Baling hay: the round baler a tractor hitches, its work, the bales it leaves and the tally. How it is held is in hitch.js (Pin), the fields are in hayplaces.js, hay.js draws windrows and bales; the machine is made by tools/hanover/build_baler.py.
// harvest.js calls step once a picture; with no field near and no bale made nothing here runs.
import { THREE, U, PHONE, clamp } from './core.js';
import { Body, LIT, loadModel, M } from './cars.js';
import { height } from './ground.js';
import { Car, groundY, overlap, bump, TRAIL } from './physics.js';
import { roadAt } from './roads.js';
import { buildingsNear, roofAt } from './city.js'; import { trunks } from './trees.js';
import { Pin, PIN } from './hitch.js'; import { mow, isCut } from './cut.js';
import { HAY, SWATH, SWEPT, TAKE, swept, mid, at, reach, rowAt, onHay, fieldOf, along } from './hayplaces.js'; import { drawHay, drawBales } from './hay.js';
import { trample } from './crops.js'; import { dust } from './tyres.js'; import { combineCue, clank } from './audio.js'; import { before as wagonNear, press } from './haul.js';
const V = THREE.Vector3, v = new V(), v1 = new V(), v2 = new V(), q0 = new THREE.Quaternion(), q1 = new THREE.Quaternion(), X = new V(1, 0, 0), Z1 = new V(0, 0, -1), G = 9.81, KEY = 'hanover-bales', PARTS = ['baler', 'bgate', 'bpick', 'bram', 'bshaft'], NAMES = ['tractor', ...PARTS], PARK = { thr: 0, brk: 0, steer: 0, hb: false, park: 1, lock: 0 };
export const FULL = 400, MOSTKG = 440, SMALL = 80, RB = .76, MOST = 30; const WRAP = 4.2, HALF = .93, WIN = -1.18, LIP = [.36, .56], got = [0];      // kilograms; a bale has a radius of .76 m; seconds of wrapping; half the pickup and where it is; the edge a bale rolls over
export const balers = [], bales = [], hum = { v: 0, pan: 0, run: 0, flow: 0 }; let api = null, state = 0, last = null, line_ = '', lineT = 0, told = null, dirty = false, moving = 0, sayT = 0;
const T = { made: 0, kg: 0 }; try { const o = JSON.parse(localStorage.getItem(KEY) || '{}'); for (const k in T) if (Number.isFinite(o[k])) T[k] = Math.max(0, o[k]); } catch { /* private mode */ }
export const B = { balers, bales, T, HAY, hum, state: () => state };      // for the tests
export const init = a => { api = a; };
const local = (o, x, y, z, r) => r.set(x, y, z).applyQuaternion(o.b.quat).add(o.b.pos), pinOf = (c, o) => o.set(0, PIN.y, PIN.z).applyQuaternion(c.b.quat).add(c.b.pos), eye = (o, r) => local(o, ...o.eye, r), num = x => Math.round(x).toLocaleString('en-CA').replace(/,/g, ' ');
const trail = (c, on) => { const i = TRAIL.indexOf(c); if (on && i < 0) TRAIL.push(c); else if (!on && i >= 0) TRAIL.splice(i, 1); };
// ---- a baler. Its weight rests on its two wheels and the drawbar; standing alone two wheels nobody sees take the place of the jack
function carry(c, on) { for (const w of c.W) { w.st = on ? w.front ? 0 : c.s.m * G * .43 : c.s.m * G / 4; w.k = w.st / w.sag; w.c = 2 * Math.sqrt(w.k * w.st / G) * 1.5; w.arb = w.k * .5; w.I = 30; } }
export function baler(id, x, z, yaw, paint, ghost) {
  const b = new Body('baler', paint); b.pos.set(x, 0, z); const c = new Car(b, b.model.h, yaw), h = b.model.h, part = (n, col = paint) => { const p = new Body(n, col); p.dirt = b.dirt; p.flake = 0; p.fresh = true; return p; }; b.dirt = .3; b.flake = 0; c.s = { ...c.s }; c.big = true; carry(c, false); const m = c.s.m; c.I.set((9 + 5) / 12 * m, (9 + 5) / 12 * m, (5 + 5) / 12 * m * 1.4);
  const o = { id, b, car: c, gate: part('bgate'), pick: part('bpick'), rams: [part('bram'), part('bram')], shaft: part('bshaft'), eye: h.eye_, h, paint, home: [x, z, yaw], tow: null, ghost, rest: 0, still: 0, kg: 0, full: false, wrap: 0, open: false, ga: 0, up: 1, down: false, run: 0, spin: 0, flow: 0, bale: null, hold: 0, puff: 0, last: null };
  for (const p of [...o.rams, o.shaft]) p.size = new V(1, 1, 1); c.baler = o; balers.push(o); if (!ghost) TRAIL.push(c); return o;
}
const all = o => [o.b, o.gate, o.pick, o.shaft, ...o.rams];
function scrap(o) { for (const b of all(o)) b.free(); balers.splice(balers.indexOf(o), 1); trail(o.car, false); const i = bales.indexOf(o.bale); if (i >= 0 && o.bale.inn) { bales.splice(i, 1); dirty = true; } }
export function hitch(c, o, quiet) { c.tow = new Pin(c, o.car); c.tow.bl = o; o.tow = c; o.rest = 0; o.moved = true; o.gone = false; c.keep = true; carry(o.car, true); if (!quiet) clank(.5); }
export function drop(c) { const o = c?.tow?.bl; if (!o) return; c.tow = null; o.tow = null; o.still = o.rest = 0; o.down = false; o.last = null; carry(o.car, false); clank(.4); }
function before(c) {
  let b = null, bd = 14; pinOf(c, v1); for (const o of balers) { if (o.tow || o.ghost || o.gone || Math.abs(o.b.pos.x - v1.x) + Math.abs(o.b.pos.z - v1.z) > 26) continue; eye(o, v2); const dx = v2.x - v1.x, dz = v2.z - v1.z, d = Math.hypot(dx, dz); if (d < bd) { bd = d; const f = o.car.f; b = { o, d, back: -(dx * c.f.x + dz * c.f.z), right: dx * c.r.x + dz * c.r.z, turn: Math.acos(clamp((f.x * c.f.x + f.z * c.f.z) / (Math.hypot(f.x, f.z) * Math.hypot(c.f.x, c.f.z) || 1), -1, 1)) }; } }
  if (b) { const w = wagonNear(c); if (w && w.d < b.d) return null; } return b;
}
const fits = q => q && q.d < 1.05 && q.turn < .95, tractor = c => c?.h.n === 'tractor';
// ---- keys. work: hitch or let go; unload: the bale
export function act(a, c, say, mode) {
  if (!tractor(c)) return false; const o = c.tow?.bl; if (!o && c.tow) return false; const slow = c.v.length() < 1.2, K = mode === 'pad' ? 'X' : mode === 'touch' ? 'Drop bale' : 'U';
  if (a === 'work') {
    if (o) { if (!slow) say('Stop first, then unhitch'); else { drop(c); told = o; say('Unhitched. The baler stays here'); } return true; }
    const q = before(c); if (!q) return false; if (!slow) say('Slower: stop with the drawbar at the tongue'); else if (!fits(q)) say(q.turn >= .95 ? 'The tractor has to stand with its back to the baler' : `The tongue is ${q.d.toFixed(1)} m from the drawbar`); else { hitch(c, q.o); told = null; say('Hitched. Drive along a windrow: the pickup goes down by itself'); } return true;
  }
  if (!o) { if (!before(c)) return false; say('Hitch the baler first'); return true; }
  if (o.open) { say('Pull ahead a little, the gate closes behind the bale'); return true; } if (o.kg < SMALL) { say(o.kg < 5 ? 'The baler is empty' : `Too little for a bale: ${Math.round(o.kg)} kg`); return true; } if (!slow) { say('Stop first'); return true; }
  if (o.wrap >= 1) { o.open = true; clank(.35); return true; } if (!o.full) { o.full = true; o.down = false; say('A small bale: wrapping it'); } else say(`Still wrapping. ${K} when it is done`); return true;
}
export function buttons(c) { if (!tractor(c)) return null; const o = c.tow?.bl; if (o) return [c.v.length() < 1.2 ? 'Unhitch' : 'Hitched', 'Drop bale', false, o.open || o.wrap >= 1]; if (c.tow) return null; const q = before(c); return q ? ['Hitch', 'Drop bale', fits(q), false] : null; }
export const busy = c => tractor(c) && (!!c.tow?.bl || !!last), spotting = c => !!(c && !c.tow && last && last.d < 7.5 && last.turn < 1.2);
export const line = c => tractor(c) && (c.tow?.bl || last) ? line_ : '';
function words(P, c) {
  const o = c.tow?.bl, k = P.mode === 'pad' ? ['A', 'X'] : P.mode === 'touch' ? ['', ''] : ['F', 'U'], press = (i, t) => k[i] ? `${k[i]}  ${t}` : t;
  if (!o) { const q = c.tow ? null : before(c); last = q; if (!q) return ''; if (fits(q)) return c.v.length() < 1.2 ? press(0, 'hitch the baler') : 'Stop'; return q.back > .3 && q.turn < 1.2 ? `Tongue ${q.back.toFixed(1)} m behind${Math.abs(q.right) > .2 ? `, ${Math.abs(q.right).toFixed(1)} m ${q.right > 0 ? 'right' : 'left'}` : ''}` : 'Baler: back up to its tongue'; }
  last = null; const slow = c.v.length() < 1.2, made = T.made ? `   ${num(T.made)} made` : ''; if (o.open) return o.bale && !o.bale.inn ? 'Bale out: pull ahead' : 'Gate opening'; if (o.wrap >= 1) return `Bale ${Math.round(o.kg)} kg wrapped   ${slow ? press(1, 'drop it') : 'stop to drop it'}`; if (o.full) return o.wrap > 0 ? `Net wrap ${Math.round(o.wrap * 100)} %` : 'Bale full: stop to wrap it';
  return `Bale ${Math.round(o.kg / FULL * 100)} %, ${Math.round(o.kg)} kg${o.down ? '' : !fieldOf(o.b.pos.x, o.b.pos.z, 20) ? '' : '   drive over a windrow'}${made}`;
}
// with the wheel let go it follows the windrow, and no faster than the pickup can take it; backwards it keeps the baler in line
const mine = {}; export function drive(c, i) {
  const o = c.tow?.bl; if (!o) return i; const r = Object.assign(mine, i), free = Math.abs(i.steer) < .04;
  if (c.rev && i.brk > .05 || c.fwd < -.1) { if (free) r.steer = clamp(3.2 * c.tow.psi, -1, 1); if (c.rev && c.fwd < -.5) r.brk *= clamp((1.9 + c.fwd) * 1.6, 0, 1); return r; }
  if (o.down && c.fwd > .3) { const top = o.flow > .1 ? 2.9 : 3.6; if (c.fwd > top) { r.thr = 0; r.brk = Math.max(r.brk, clamp((c.fwd - top) * .3, .02, .5)); } else r.thr *= clamp((top - c.fwd) * 1.6, .06, 1); }
  if (free && c.fwd > .4) { const x = c.b.pos.x + c.f.x * 1.5, z = c.b.pos.z + c.f.z * 1.5, w = rowAt(x, z); if (w && Math.abs(w.off) < 1.9 && (o.down || ahead(o, c))) { const h = w.h, hd = Math.atan2(-c.f.x, -c.f.z), f = c.f.x * h.c + c.f.z * h.s > 0 ? 1 : -1, y = Math.atan2(-h.c * f, -h.s * f), e = w.off * f, d = Math.atan2(Math.sin(hd - y + clamp(e * .30, -.3, .3)), Math.cos(hd - y + clamp(e * .30, -.3, .3))); if (Math.abs(d) < .6) r.steer = clamp(d * 1.8, -.6, .6); } } return r;
}
const lies = (x, z) => onHay(x, z) && !isCut(x, z);
// hay under or before the pickup, within reach of the next seconds
function ahead(o, c) { const f = o.car.f, r = o.car.r; for (let l = 0; l < 7; l += .7) for (const s of [0, -.5, .5]) if (lies(o.b.pos.x - f.x * (WIN - l) + r.x * s, o.b.pos.z - f.z * (WIN - l) + r.z * s)) return true; return false; }
// ---- a bale: a cylinder lying on its side. It rolls one way, slides the other, and stays where the ground is not steep. vel, impulse and the measures are those of a Car, so that bump() can push it
class Bale {
  constructor(kg) { this.s = { m: kg, n: 'bale' }; this.R = RB * Math.sqrt(kg / FULL); this.p = new V(); this.v = new V(); this.w = new V(); this.q = new THREE.Quaternion(); this.b = { pos: new V(), lit: 0, quat: this.q }; this.f = new V(0, 0, -1); this.r = new V(1, 0, 0); this.u = new V(0, 1, 0); this.yaw = 0; this.turn = 0; this.tilt = 0; this.hw = .60; this.W = []; this.h = { n: 'bale', wheels: [] }; this.hit = 0; this.scrape = 0; this.rest = 0; this.still = 0; this.seed = Math.random(); this.wrapped = true; this.cz = 0; this.fwd = 0; this.size(); }
  size() { this.zf = -this.R * .93; this.zb = this.R * .93; this.top = this.R * 2; }
  vel(at, o) { const x = at.x - this.p.x, z = at.z - this.p.z; return o.set(this.v.x + this.w.y * z, this.v.y, this.v.z - this.w.y * x); }
  impulse(j, at) { const m = this.s.m, x = at.x - this.p.x, z = at.z - this.p.z; this.v.x += j.x / m; this.v.z += j.z / m; this.w.y = clamp(this.w.y + (z * j.x - x * j.z) / (m * .30), -3, 3); this.rest = 0; }
  sync() { this.f.set(-Math.sin(this.yaw), 0, -Math.cos(this.yaw)); this.r.set(-this.f.z, 0, this.f.x); this.q.setFromAxisAngle(v.set(0, 1, 0), this.yaw).multiply(q0.setFromAxisAngle(v.set(0, 0, 1), this.tilt)).multiply(q0.setFromAxisAngle(X, this.turn)); this.b.pos.set(this.p.x, this.p.y - this.R, this.p.z); }
  step(dt, lip) {      // lip: the edge of an open baler, while the bale is still over it
    const { p, v: s, f, r, R } = this, g = (l, a) => groundY(p.x + f.x * l + r.x * a, p.z + f.z * l + r.z * a, p.y), y0 = g(0, 0), lie = R - .035; let floor = y0 + lie, held = false; if (lip) { const y = lip(p, R); if (y > floor) { floor = y; held = true; } }
    if (p.y <= floor + .01) {
      if (s.y < -1.5) clankSoft(this, -s.y); s.y = 0; p.y += (floor - p.y) * Math.min(1, dt * 25); if (!held) {
        const sf = (g(.6, 0) - g(-.6, 0)) / 1.2, sa = (g(0, .55) - g(0, -.55)) / 1.1; let a = s.x * f.x + s.z * f.z, c = s.x * r.x + s.z * r.z; a -= G * sf / Math.hypot(1, sf) * dt * .667; c -= G * sa / Math.hypot(1, sa) * dt; const ra = (roadAt(p.x, p.z, null, .3) ? .035 : .10) * G * dt, rc = .7 * G * dt;      /* hay on stubble: it starts to roll where the slope is more than one in seven */
        a = Math.abs(a) < ra ? 0 : a - Math.sign(a) * ra; c = Math.abs(c) < rc ? 0 : c - Math.sign(c) * rc; const l = Math.hypot(a, c); if (l > 9) { a *= 9 / l; c *= 9 / l; } this.turn -= a * dt / R; s.x = f.x * a + r.x * c; s.z = f.z * a + r.z * c; this.w.y *= Math.exp(-dt * 5); this.tilt += (Math.atan(sa) - this.tilt) * Math.min(1, dt * 8); }
      else this.turn -= (s.x * f.x + s.z * f.z) * dt / R; } else s.y -= G * dt;
    this.yaw += this.w.y * dt; p.addScaledVector(s, dt); if (p.y < y0 + lie - .2) p.y = y0 + lie - .2; this.walls(); this.sync(); if (s.lengthSq() < .0025 && Math.abs(this.w.y) < .04 && !held) { if ((this.still += dt) > .5) { this.rest = 1; s.set(0, 0, 0); this.w.set(0, 0, 0); } } else this.still = 0; dirty = true;
  }
  walls() {
    const p = this.p, R = this.R, out = (nx, nz, d) => { p.x += nx * d; p.z += nz * d; const k = this.v.x * nx + this.v.z * nz; if (k < 0) { this.v.x -= nx * k * 1.2; this.v.z -= nz * k * 1.2; } };
    trunks(p.x, p.z, R + 1.2, (x, z, r) => { const a = p.x - x, c = p.z - z, d = Math.hypot(a, c) || 1, e = r + R * .95 - d; if (e > 0) out(a / d, c / d, e); });
    for (const b of buildingsNear(p.x, p.z)) for (const w of b.W) { const a = p.x - w.x, c = p.z - w.z, u = a * w.c + c * w.s, t = -a * w.s + c * w.c, pu = w.w / 2 + R - Math.abs(u), pv = w.d / 2 + R - Math.abs(t); if (pu <= 0 || pv <= 0 || p.y - R > roofAt(b, w, u, t) - .3) continue; if (pu < pv) out(w.c * Math.sign(u), w.s * Math.sign(u), pu); else out(-w.s * Math.sign(t), w.c * Math.sign(t), pv); }
  }
}
const clankSoft = (b, k) => { if (b.near) { for (let i = 0; i < 3; i++) dust(b.p.x + (Math.random() - .5), b.p.y - b.R + .1, b.p.z + (Math.random() - .5), (Math.random() - .5) * 2, .5, (Math.random() - .5) * 2, .10); } };
/* a full bale takes what comes while one is still stopping, and hay goes in again as soon as the bale is out */ const room = o => o.open ? !o.bale?.inn : !o.full || !o.wrap && o.kg < MOSTKG - 1;
function lay(b) { const o = b.inn, k = Math.min(1, o.kg / FULL), ch = o.h.cham; b.R = Math.max(.2, RB * Math.sqrt(k)); b.s.m = Math.max(20, o.kg); local(o, 0, LIP[1] + b.R, ch[1], b.p); b.v.copy(o.car.v); b.yaw = Math.atan2(-o.car.f.x, -o.car.f.z); b.turn = o.spin * .5; b.tilt = Math.asin(clamp(o.car.r.y, -1, 1)); b.wrapped = o.wrap > .1; b.size(); b.sync(); }      // inside the chamber
function push(b) { bales.push(b); dirty = true; const free = bales.filter(x => !x.inn); if (free.length > MOST) { const i = bales.indexOf(free[0]); trail(bales[i], false); bales.splice(i, 1); } }
export function lone(x, z, yaw, kg) { const b = new Bale(kg); b.p.set(x, height(x, z) + b.R - .035, z); b.yaw = yaw; b.rest = 1; b.sync(); push(b); return b; }
// ---- fetched when one of the fields is near, or somebody arrives with a baler
function near(P) { if (state) return; if (HAY.some(h => Math.hypot(P.pos.x - h.x, P.pos.z - h.z) < 700) || api.ghosts().some(g => g.rigIn?.length === 9)) fetchAll(); }
function fetchAll() { if (state) return; state = 1; (async () => { for (const n of NAMES) { await loadModel(n); await new Promise(r => setTimeout(r, PHONE ? 60 : 0)); } HAY.forEach(stand); state = 2; })().catch(e => { state = 0; console.error('baler', e); }); }
// the baler on a windrow somebody has begun, a tractor before it with its back to it
function stand(h, id) {
  const k = h.mid + h.row, e = h.end, l0 = -e * (reach(h, k, -e) - 16), dx = h.c * e, dz = h.s * e, yaw = Math.atan2(-dx, -dz), [x, z] = at(h, l0, mid(k)), [tx, tz] = at(h, l0 + e * 7.4, mid(k)), gone = (n, x, z) => api.ghosts().some(g => g.h.n === n && Math.hypot(g.p.x - x, g.p.z - z) < 12);
  const p = (l, v) => at(h, l, mid(k) + v), a = l0 - e * 18, b = l0 + e * 10; mow(...p(a, -1.2), ...p(a, 1.2), ...p(b, -1.2), ...p(b, 1.2), got, swept);
  const o = baler(id, x, z, yaw, h.paint); o.kg = 90; press(x, z, yaw); if (!gone('tractor', tx, tz)) { const t = api.add('tractor', tx, tz, yaw, 0x2c7a25); t.keep = true; t.stand = [tx, tz, yaw]; t.b.dirt = .25; press(tx, tz, yaw); }
}
export const marks = () => HAY.map(h => { const [x, z] = at(h, -h.end * (h.len - 16), mid(h.mid + h.row)); return ['Round baler', x, z, 1]; });
// ---- once a picture
export function step(dt, cam, P, L, ghosts) {
  if (!P) return; near(P); drawHay(cam); hum.v = 0; if (!balers.length && !bales.length && !ghosts.some(g => g.rigIn?.length === 9 || g.baleIn)) return; const me = P.car, say = api.say;
  for (const g of ghosts) { told0(g, ghosts); if (g.baleIn) news(g); } for (const c of [me, ...L]) if (tractor(c) && c.rigIn?.length === 9) { const a = c.rigIn; c.rigIn = null; if (!c.tow) adopt(c, a); }
  for (let i = balers.length - 1; i >= 0; i--) {
    const o = balers[i], c = o.car, b = o.b; if (o.ghost) { if (!ghosts.includes(o.of)) { left(o); scrap(o); continue; } } else if (o.tow && o.tow !== me && !L.includes(o.tow)) { o.tow = null; o.still = o.rest = 0; carry(c, false); }
    if (o.gone) { for (const p of all(o)) p.hidden = true; trail(c, false); continue; } trail(c, !o.ghost); const d = o.d = b.pos.distanceTo(cam.position);
    if (!o.ghost && !o.tow) {
      if (o.moved && b.pos.distanceTo(P.pos) > 2600 && Math.hypot(o.home[0] - P.pos.x, o.home[1] - P.pos.z) > 420) { c.place(...o.home); b.fresh = true; o.moved = false; o.kg = 90; o.full = o.open = false; o.wrap = 0; }
      if (dt > 0 && d < 400) { for (const q of me && !me.plane ? [me, ...L] : L) if (Math.abs(q.p.x - b.pos.x) + Math.abs(q.p.z - b.pos.z) < 24 && (q === me || q.v.lengthSq() > .02)) { const h = overlap(q, c); if (h) { bump(q, c, h); o.rest = 0; o.moved ||= c.v.length() > .4; } }
        if (o.rest < 1) { c.step(dt, PARK); o.still = c.v.length() < .05 && c.w.length() < .05 ? o.still + dt : 0; if (o.still > .8) { o.rest = 1; c.v.set(0, 0, 0); c.w.set(0, 0, 0); } } }
    }
    if (dt > 0 && o.tow) { for (const q of L) if (q !== o.tow && Math.abs(q.p.x - b.pos.x) + Math.abs(q.p.z - b.pos.z) < 24) { const h = overlap(q, c); if (h) { bump(q, c, h); q.rest = 0; } } b.lit = o.tow.b.lit & (LIT.head | LIT.brake | LIT.left | LIT.right); if (o.tow === me) trample(c); }
    if (dt > 0) work(o, dt, me, say, cam, P); show(o, d);
  }
  if (dt > 0) roll(dt, me, L, P); drawBales(bales, dirty); dirty = false;
  if (tractor(me) && (lineT -= dt) <= 0) { lineT = .12; line_ = words(P, me); if (last && last.d < 9 && told !== last.o && !me.tow) { told = last.o; if (P.mode !== 'touch') say(P.mode === 'pad' ? 'Back up to the tongue, then A' : 'Back up to the tongue, then F'); } } else if (!tractor(me)) last = null;
}
const store = () => { try { localStorage.setItem(KEY, JSON.stringify({ made: T.made, kg: Math.round(T.kg) })); } catch { /* private mode */ } };
function work(o, dt, me, say, cam, P) {
  const c = o.car, t = o.tow || o.of, mine = o.tow === me && !!me, slow = c.v.length() < .35, close = o.d < 200;
  // the pickup: down by itself while there is hay before it, up again a little after the last
  if (!o.ghost) { const hay = !!o.tow && room(o) && c.fwd > -.4 && (o.look = (o.look || 0) - dt) > 0 ? o.saw : (o.look = .15, o.saw = !!o.tow && room(o) && c.fwd > -.4 && ahead(o)); o.hold = hay ? 1.8 : Math.max(0, o.hold - dt); o.down = o.hold > 0 && room(o); }
  o.up += clamp((o.down ? 0 : 1) - o.up, -dt / .9, dt / 1.1); o.run += clamp((o.down || o.full && o.wrap < 1 && o.kg > 5 && slow ? 1 : 0) - o.run, -dt / 1.5, dt / 1.1); o.spin = (o.spin + dt * o.run * 3.4) % 1e3;
  // what lies under the tines: from where they were to where they are
  let made = 0; if (o.up < .15 && o.run > .5 && c.fwd > .08 && c.fwd < 6) { local(o, -HALF, 0, WIN, v1); local(o, HALF, 0, WIN, v2); const q = o.last; if (!q) o.last = [v1.x, v1.z, v2.x, v2.z]; else { const m = Math.max(Math.hypot(v1.x - q[0], v1.z - q[1]), Math.hypot(v2.x - q[2], v2.z - q[3])); if (m > 5) o.last = null; else if (m > .2) { got[0] = 0; mow(q[0], q[1], q[2], q[3], v1.x, v1.z, v2.x, v2.z, got, swept); o.last = [v1.x, v1.z, v2.x, v2.z]; made = o.share = got[0] / (m * SWEPT * 2); if (!o.ghost) o.kg = Math.min(MOSTKG, o.kg + got[0] * TAKE); } else made = o.share || 0; } } else { o.last = null; o.share = 0; }
  o.flow += (Math.min(1, made) * clamp(c.fwd / 2, 0, 1.1) - o.flow) * Math.min(1, dt * 2.5); if (mine) { if (o.run > .02) { me.rpm = Math.max(me.rpm, 700 + 1000 * o.run); me.load = Math.max(me.load || 0, o.run * (.28 + .5 * o.flow)); } if (o.down || o.open || o.full) me.b.lit |= LIT.left | LIT.right; }
  if (!o.ghost) {
    if (!o.full && o.kg >= FULL - .5) { o.full = true; if (mine) { combineCue('full'); say('The bale is full. Stop, and the net goes round it'); } }
    if (o.full && o.wrap < 1 && slow && !o.open) { o.wrap += dt / WRAP; if (o.wrap >= 1) { o.wrap = 1; clank(.3); if (mine) say(P.mode === 'pad' ? 'Wrapped. X drops the bale' : P.mode === 'touch' ? 'Wrapped. Drop bale opens the gate' : 'Wrapped. U drops the bale'); } }
  }
  // the gate and the bale
  const inside = o.bale?.inn; if (!inside && o.kg > 12 && !(o.bale && o.open)) { o.bale = new Bale(FULL); o.bale.inn = o; o.bale.ghost = !!o.ghost; bales.push(o.bale); dirty = true; } if (inside && o.kg <= 12) { bales.splice(bales.indexOf(o.bale), 1); o.bale = null; dirty = true; } if (o.bale?.inn) { lay(o.bale); if (o.run > .02 || c.v.lengthSq() > .001 || o.kg !== o.bale.was_) { dirty = true; o.bale.was_ = o.kg; } }
  o.ga += clamp((o.open ? 1 : 0) - o.ga, -dt / 2.2, dt / 2.6);
  if (o.open && o.ga > .72 && o.bale?.inn) { const b = o.bale; b.inn = null; b.from = o; b.wrapped = true; b.v.copy(c.v).addScaledVector(c.f, -.9); bales.splice(bales.indexOf(b), 1); if (o.ghost && bales.some(q => !q.inn && q.p.distanceTo(b.p) < 3.5)) dirty = true; else push(b); b.t0 = 0; b.theirs = !!o.ghost; if (!o.ghost) { b.own = true; T.made++; T.kg += o.kg; store(); if (mine) { const n = T.made; say(n === 1 ? 'Your first bale. Pull ahead and the gate closes' : `${num(n)} bales so far, ${(T.kg / 1000).toFixed(1)} t`); } } o.kg = 0; o.full = false; }
  if (o.open && !o.bale?.inn && !o.ghost) { const b = o.bale; let clear = true; if (b) { v.subVectors(b.p, c.b.pos); clear = -(v.x * c.f.x + v.z * c.f.z) > 2.15 + (b.R - RB) || v.lengthSq() > 30; b.wait = (b.wait || 0) + dt; } if (clear && o.ga > .98) { o.open = false; o.wrap = 0; o.bale = null; clank(.25); } }
  if (o.ghost && !o.open && o.bale && !o.bale.inn) o.bale = null;
  // sound and dust
  if (o.run > .03 && o.d < 160) { const g = o.run / (1 + (o.d / 12) ** 2) * (mine && P.view === 1 ? .55 : 1) * .8; if (g > hum.v) { hum.v = g; hum.run = o.run * .8; hum.flow = o.flow; const m = cam.matrixWorld.elements; hum.pan = ((o.b.pos.x - cam.position.x) * m[0] + (o.b.pos.z - cam.position.z) * m[2]) / Math.max(o.d, 1) * .7; } }
  if (close && o.flow > .05 && U.wet.value < .5) { o.puff += dt * (PHONE ? 7 : 20) * (.3 + o.flow); while (o.puff > 1) { o.puff--; const hi = Math.random() < .4; local(o, (Math.random() - .5) * 1.5, hi ? 1.1 : .5, hi ? .9 : -1.0, v1); dust(v1.x, v1.y, v1.z, c.v.x * .4 + (Math.random() - .5) * 1.4, .15 + Math.random() * .5, c.v.z * .4 + (Math.random() - .5) * 1.4, .03 + .06 * o.flow); } }
}
// the loose bales: only those that something touches or that still roll cost anything
const lipOf = o => (p, R) => { v.copy(p).sub(o.b.pos).applyQuaternion(q1.copy(o.b.quat).invert()); if (v.z > LIP[0] + R || v.z < -1.2 || Math.abs(v.x) > 1.2) return -1e9; const y = v.z < LIP[0] ? LIP[1] + R : LIP[1] + Math.sqrt(Math.max(0, R * R - (v.z - LIP[0]) ** 2)); return o.b.pos.y + y; };
function roll(dt, me, L, P) {
  const cars = []; if (me && !me.plane) cars.push(me); for (const c of L) if (!c.plane) cars.push(c); for (const c of TRAIL) if (c.b && !(c instanceof Bale)) cars.push(c); moving = 0;      /* what another player's machines push, that player tells of */
  for (const b of bales) { if (b.inn) continue; const near_ = b.near = Math.abs(b.p.x - P.pos.x) + Math.abs(b.p.z - P.pos.z) < 300; if (b.far !== !near_) b.far = !near_; if (!near_) { if (b.trail) trail(b, b.trail = false); continue; }
    const from = b.from; if (from) { b.t0 += dt; v.subVectors(b.p, from.b.pos); const z = -(v.x * from.car.f.x + v.z * from.car.f.z); if (z > 2.1 || b.t0 > 25) b.from = null; else if (z < LIP[0] + .25) { const k = from.car.f, s = -(b.v.x * k.x + b.v.z * k.z) + (from.car.v.x * k.x + from.car.v.z * k.z); if (s < .75) { b.v.x -= k.x * (.75 - s); b.v.z -= k.z * (.75 - s); } b.rest = 0; } }
    for (const c of cars) { if (from && c === from.car || c.b.hidden && c !== me) continue; const y = c.b.pos.y; if (Math.abs(c.b.pos.x - b.p.x) + Math.abs(c.b.pos.z - b.p.z) > 9 || c !== me && c.v.lengthSq() < .02 && b.rest) continue; const h = overlap(c, b); if (h) { bump(c, b, h); if (b.v.lengthSq() > 81) b.v.setLength(9); b.rest = 0; b.goal = null; if (!b.touched || b.theirs) b.old = b.theirs || !b.old ? [b.p.x, b.p.z] : b.old; b.touched = true; b.tt = performance.now(); b.theirs = false; } }
    if (b.goal) glide(b, dt);
    if (b.rest < 1) { moving++; const n = Math.max(1, Math.ceil(dt / .012)); for (let i = 0; i < n; i++) b.step(dt / n, b.from && lipOf(b.from)); for (const o of bales) if (o !== b && !o.inn) { const x = b.p.x - o.p.x, z = b.p.z - o.p.z, d = Math.hypot(x, z), e = (b.R + o.R) * .96 - d; if (e <= 0 || d < 1e-4 || Math.abs(b.p.y - o.p.y) > 1.2) continue; const nx = x / d, nz = z / d, k = (o.v.x - b.v.x) * nx + (o.v.z - b.v.z) * nz; b.p.x += nx * e * .5; b.p.z += nz * e * .5; o.p.x -= nx * e * .5; o.p.z -= nz * e * .5; if (k > 0) { b.v.x += nx * k * .55; b.v.z += nz * k * .55; o.v.x -= nx * k * .55; o.v.z -= nz * k * .55; } o.rest = 0; o.sync(); b.sync(); }
      const on = !!roadAt(b.p.x, b.p.z, null, 1.5); if (on !== !!b.trail) trail(b, b.trail = on); } }
}
export const solid = f => { for (const o of balers) if (!o.gone) f(o.b, o.car.f, o.car.zf, o.car.zb, o.car.hw); for (const b of bales) if (!b.inn) f(b.b, b.f, b.zf, b.zb, b.hw); };      // for somebody on foot (play.js)
// ---- where everything is in this picture
const E0 = new THREE.Euler(); function show(o, d) {
  const b = o.b, c = o.car, h = o.h, far = d > (PHONE ? 260 : 700), t = o.tow || o.of; b.hidden = o.gate.hidden = o.pick.hidden = far || !!o.of?.b.hidden; const close = !b.hidden && d < (PHONE ? 90 : 220); for (const p of [o.shaft, ...o.rams]) p.hidden = !close; if (b.hidden) return;
  b.sus[0] = b.sus[1] = 0; const A = b.ang ||= new Float64Array(4), s = o.spin * 1.5; A[0] = -(s % (24 * Math.PI / 180)); A[1] = s * 5; for (const p of [o.gate, o.pick]) { p.quat.copy(b.quat); p.dirt = b.dirt; p.lit = b.lit; } const g = o.ga * o.ga * (3 - 2 * o.ga) * 1.22;
  local(o, ...h.pivot, o.gate.pos); o.gate.quat.multiply(q0.setFromAxisAngle(X, -g)); (o.gate.ang ||= new Float64Array(4))[2] = -(s % (24 * Math.PI / 180));
  /* the pickup rides on its own two wheels */ let lift = .30 * o.up; if (o.up < 1 && d < 120) { local(o, 0, 0, WIN + .2, v); lift += (1 - o.up) * clamp(groundY(v.x, v.z, v.y + 1) - v.y, -.12, .15); } o.lift = (o.lift ?? lift) + (lift - (o.lift ?? lift)) * .3; local(o, ...h.pick, o.pick.pos); o.pick.quat.multiply(q0.setFromAxisAngle(X, o.lift / .55)); (o.pick.ang ||= new Float64Array(4))[0] = -o.spin * 3.2;
  if (!close) return; o.rams.forEach((r, i) => { const e = i ? 1 : -1; local(o, e * h.ram[0], h.ram[1], h.ram[2], r.pos); v1.set(e * h.horn[0], h.horn[1], h.horn[2]).applyQuaternion(o.gate.quat).add(o.gate.pos).sub(r.pos); r.size.z = v1.length(); r.quat.setFromUnitVectors(Z1, v1.normalize()); r.dirt = b.dirt; });
  local(o, ...h.shaft, o.shaft.pos); if (t) { v1.set(0, .76, 1.95).applyQuaternion(t.b.quat).add(t.b.pos); } else local(o, 0, .74, -3.02, v1); v1.sub(o.shaft.pos); o.shaft.size.z = clamp(v1.length(), .8, 3); o.shaft.quat.setFromUnitVectors(Z1, v1.normalize());
}
// ---- together. A tractor tells of its baler in nine numbers: which one and what it does, how full, how far the gate and net are, and where it is as seen from the tractor. How the hay goes is worked out in every game from the way it is driven
const r3 = x => Math.round(x * 1e3) / 1e3, r2 = x => Math.round(x * 100) / 100, MARK = -77;
export function tell(c) { const o = c.tow?.bl; if (!o) return null; q0.copy(c.b.quat).invert(); v.subVectors(o.b.pos, c.b.pos).applyQuaternion(q0); q1.copy(q0).multiply(o.b.quat); if (q1.w < 0) q1.set(-q1.x, -q1.y, -q1.z, -q1.w); return [o.id | (o.down ? 8 : 0) | (o.open ? 16 : 0) | (o.full ? 32 : 0) | (o.paint === HAY[1].paint ? 64 : 0), Math.round(o.kg), r2(o.wrap), r3(v.x), r3(v.y), r3(v.z), r3(q1.x), r3(q1.y), r3(q1.z)]; }
export function heard(a) { if (a.length !== 9 || !a.every(Number.isFinite) || Math.hypot(a[3], a[5]) > 9 || Math.abs(a[4]) > 4 || Math.hypot(a[6], a[7], a[8]) > 1.001) return null; return [a[0] & 127, clamp(a[1], 0, MOSTKG), clamp(a[2], 0, 1), a[3], a[4], a[5], a[6], a[7], a[8]]; }
// and any vehicle tells of one bale at a time: where it was when it last lay still, where it is, which way it lies, its weight; those that move at once, the others now and then, so that whoever comes later has them too
let turnOf = 0, next = 0; export function tellBale() {
  const t = performance.now(), run = bales.filter(b => !b.inn && !b.theirs && b.touched && b.rest < 1); let b = run.length ? run[turnOf++ % run.length] : null; if (!b) { const done = bales.filter(b => !b.inn && !b.theirs && b.end !== b.p.x + b.p.z); b = done[0]; if (b) { b.reps = (b.reps || 0) + 1; if (b.reps > 5) { b.reps = 0; b.end = b.p.x + b.p.z; b.old = [b.p.x, b.p.z]; } } else if (t > next) { next = t + 900; const own = bales.filter(b => !b.inn && !b.theirs && (b.own || b.touched)); b = own[turnOf++ % (own.length || 1)]; } } if (!b) return []; const o = b.old || [b.p.x, b.p.z]; return [MARK, r2(o[0]), r2(o[1]), r2(b.p.x), r2(b.p.z), r2(b.yaw % 6.2832), Math.round(b.s.m)];
}
export const split = a => a.length >= 7 && a[a.length - 7] === MARK ? [a.slice(0, -7), a.slice(-6)] : [a, null];
export const baleOk = (a, x, z) => a && a.every(Number.isFinite) && Math.hypot(a[2] - x, a[3] - z) < 900 && Math.hypot(a[0] - a[2], a[1] - a[3]) < 400 && Math.abs(a[4]) < 7 && a[5] >= SMALL - 1 && a[5] <= MOSTKG ? a : null;
function news(g) {
  const a = g.baleIn, key = a.join(); g.baleIn = null; if (g.baleWas === key || balers.some(o => o.of === g && (o.open || o.ga > .1) && o.bale?.inn)) return; /* its bale is just about to fall out here */ g.baleWas = key; const [ox, oz, x, z, yaw, kg] = a; let b = null, bd = 3.2; const D = (p, a, c) => p ? Math.hypot(p[0] - a, p[1] - c) : 1e9;
  for (const o of bales) if (!o.inn) { const d = Math.min(Math.hypot(o.p.x - x, o.p.z - z), D(o.o0 || [o.p.x, o.p.z], ox, oz), D(o.old, x, z)); if (d < bd) { bd = d; b = o; } } if (b && !b.theirs && b.touched && (b.rest < 1 || performance.now() - b.tt < 3000)) return;      /* this player is pushing it, or was just now: the other has not heard of it yet */
  if (!b) b = lone(x, z, yaw, kg);
  b.o0 = [ox, oz]; if (!b.from && Math.hypot(b.p.x - x, b.p.z - z) + Math.abs(b.yaw - yaw) > .05) { b.goal = [x, z, yaw]; b.theirs = true; b.touched = false; }
}
// a bale somebody else has moved rolls to where they have it
function glide(b, dt) {
  const [x, z, yaw] = b.goal, dx = x - b.p.x, dz = z - b.p.z, d = Math.hypot(dx, dz), k = d > 8 ? 1 : 1 - Math.exp(-dt * 9), f = b.f; b.turn -= (dx * f.x + dz * f.z) * k / b.R; b.p.x += dx * k; b.p.z += dz * k; b.p.y = groundY(b.p.x, b.p.z, b.p.y + 1) + b.R - .035; b.yaw += Math.atan2(Math.sin(yaw - b.yaw), Math.cos(yaw - b.yaw)) * k; b.v.set(0, 0, 0); b.w.set(0, 0, 0); b.rest = 1; b.sync(); dirty = true; if (d < .01) b.goal = null;
}
const place = (c, a, o) => { v.set(a[3], a[4], a[5]); q1.set(a[6], a[7], a[8], Math.sqrt(Math.max(0, 1 - a[6] ** 2 - a[7] ** 2 - a[8] ** 2))); o.rel ||= { p: v.clone(), q: q1.clone(), new: true }; const e = o.rel.new ? 1 : .18; o.rel.new = false; o.rel.p.lerp(v, e); o.rel.q.slerp(q1, e); const k = o.car; k.q.copy(c.b.quat).multiply(o.rel.q); v.copy(o.rel.p).applyQuaternion(c.b.quat).add(c.b.pos); k.p.copy(k.cg).applyQuaternion(k.q).add(v); };
const loaded = () => PARTS.every(n => M.get(n)?.h), paintOf = a => a[0] & 64 ? HAY[1].paint : HAY[0].paint;
function told0(g) {
  const a = tractor(g) ? g.rigIn : null; let o = balers.find(o => o.of === g); if (!a || a.length !== 9) { if (o) { left(o); scrap(o); } return; } if (!loaded()) return; const id = a[0] & 7; if (!o) { o = baler(id, g.b.pos.x, g.b.pos.z, 0, paintOf(a), true); o.of = g; } for (const q of balers) if (!q.ghost && q.id === id && !q.tow) q.gone = true;
  const c = o.car; place(g, a, o); c.v.copy(g.v); c.w.copy(g.w); o.down = !!(a[0] & 8); o.full = !!(a[0] & 32); if (!(o.open && !(a[0] & 16) && o.bale?.inn && o.ga > .3)) o.open = !!(a[0] & 16); if (!o.open || o.bale?.inn && a[1] > 12) o.kg = a[1]; o.wrap = a[2]; c.sync(); const s = c.fwd * U.dt.value; for (const w of c.W) { w.a += s / w.r; w.om = c.fwd / w.r; } o.b.lit = g.b.lit & 15;
}
function left(o) { const q = balers.find(q => !q.ghost && q.id === o.id); if (!q || q.tow) return; q.gone = false; q.car.q.copy(o.car.q); q.car.p.copy(o.car.p); q.car.v.set(0, 0, 0); q.car.w.set(0, 0, 0); for (const k of ['kg', 'full', 'wrap']) q[k] = o[k]; q.open = false; q.car.sync(); q.b.fresh = true; q.rest = q.still = 0; q.moved = true; }
function adopt(c, a) { const id = a[0] & 7, g = balers.find(o => o.ghost && o.id === id); if (g) scrap(g); let o = balers.find(o => o.id === id && !o.tow); if (!o) { if (!loaded()) return; o = baler(id, c.b.pos.x, c.b.pos.z, 0, paintOf(a)); } o.gone = false; o.kg = a[1]; o.full = !!(a[0] & 32); o.wrap = a[2]; o.open = false; o.rel = null; place(c, a, o); o.car.v.copy(c.v); o.car.w.set(0, 0, 0); o.car.sync(); o.b.fresh = true; hitch(c, o, true); }
