// The player: on foot, at the wheel, in the air. Input, cameras and the instruments on screen.
import { THREE, U, S, Q, PHONE, clamp, lerp } from './core.js';
import { height, klass } from './ground.js';
import { R, roadAt } from './roads.js';
import { buildingsNear } from './city.js';
import { trunks } from './trees.js';
import { waterY } from './water.js'; import { storeWalk, stepDoors } from './stores.js';
import { AIR } from './airport.js';
import { Body, loadModel, LIT } from './cars.js';
import { Car, SPEC, groundY } from './physics.js';
import { W } from './weather.js';
import * as Tr from './traffic.js';
import { seatAt, stepCockpit, pose } from './cockpit.js'; export const stepCock = () => stepCockpit(null);
import { startAudio, muted, audible } from './audio.js';
import * as Pad from './pad.js';
import { T, initTouch, showTouch, release, relayout } from './touch.js';
document.body.classList.toggle('phone', PHONE);
const v3 = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), $ = s => document.querySelector(s), keys = new Set(), PIO = Math.PI;
export const P = { pos: v3(), v: v3(), yaw: 0, pitch: 0, car: null, view: 0, ox: 0, oy: 0, idle: 9, lights: false, flap: 0, thr: 0, on: false, cy: 0, cp: v3(), shake: 0, bob: 0, step: 0, mode: PHONE ? 'touch' : 'key', paused: false, wake: 0, go: null };
// Keyboard, controller and touch all fill this one state; walking, driving and flying read nothing else.
export const I = { steer: 0, thr: 0, brk: 0, hb: false, mx: 0, my: 0, run: false, pitch: 0, roll: 0, yaw: 0, power: 0, wheel: 0, idle: 0, honk: false, back: false };
const KEYS = { KeyE: 'use', KeyC: 'view', KeyL: 'lights', KeyY: 'weather', KeyT: 'time', KeyF: 'flaps', KeyR: 'reset', KeyQ: 'left', KeyX: 'right', Space: 'jump', Escape: 'pause' }; let jump = false, lastCam = null, padRun = false, padLook = 0, turned = false;
// turn signals: a second press puts them out, and so does coming out of the turn
const signal = s => { const c = P.car; if (!c || c.plane) return; P.sig = P.sig === s ? 0 : s; P.sigYaw = Math.atan2(-c.f.x, -c.f.z); P.sigMax = 0; };
function signals(c, steer) { if (!P.sig) return 0; const y = Math.atan2(-c.f.x, -c.f.z), d = Math.atan2(Math.sin(P.sigYaw - y), Math.cos(P.sigYaw - y)) * P.sig; P.sigMax = Math.max(P.sigMax, d); if (P.sigMax > .5 && Math.abs(steer) < .15 && c.fwd > 1) P.sig = 0; return P.sig < 0 ? LIT.left : P.sig > 0 ? LIT.right : 0; }
const upright = c => { const p = c.b.pos; c.place(p.x, p.z, Math.atan2(-c.f.x, -c.f.z)); c.p.y += .3; };
// Back to the right-hand lane of the nearest road, facing the way the car was pointing, in a spot nobody is using
const taken = (x, z) => [...Tr.cars, ...Tr.loose, ...Tr.parked.values()].some(o => o && o !== P.car && o.b !== P.car?.b && Math.hypot(o.b.pos.x - x, o.b.pos.z - z) < 8);
export function rescue(c) {
  const p = c.b.pos, L = []; for (const e of R.edges) { if (e.c > 3 || e.br || e.L < 12) continue; for (let k = 0; k < e.n - 1; k++) { const x = (e.P[k * 3] + e.P[k * 3 + 3]) / 2, z = (e.P[k * 3 + 2] + e.P[k * 3 + 5]) / 2, d = Math.hypot(x - p.x, z - p.z); if (d < 3000) L.push([d, e, k, x, z]); } }
  L.sort((a, b) => a[0] - b[0]); for (const [, e, k, x, z] of L.slice(0, 40)) { let dx = e.P[k * 3 + 3] - e.P[k * 3], dz = e.P[k * 3 + 5] - e.P[k * 3 + 2]; const l = Math.hypot(dx, dz) || 1; dx /= l; dz /= l; const s = e.o || dx * c.f.x + dz * c.f.z > 0 ? 1 : -1; dx *= s; dz *= s; const o = e.o ? 0 : e.w / 4, X = x - dz * o, Z = z + dx * o; if (taken(X, Z)) continue; c.place(X, Z, Math.atan2(-dx, -dz)); c.jam = 0; P.sunk = 0; P.fresh = true; return true; }
  upright(c); return false;
}
const helpless = c => c.jam > 2 || c.wet;
export const invert = { get on() { try { return localStorage.getItem('hanover-invert') === '1'; } catch { return false; } }, set on(v) { try { localStorage.setItem('hanover-invert', v ? '1' : '0'); } catch { /* private mode */ } inv = v ? -1 : 1; } }; let inv = invert.on ? -1 : 1;
export function act(a) {
  const c = P.car; if (a === 'pause') return pause(!P.paused); if (P.paused && !['view', 'time', 'weather', 'lights', 'reset'].includes(a)) return;
  if (a === 'use' || a === 'exit') { if (c) { if (c.v.length() < 6 || !c.plane) exit(); } else { const n = near(); if (n) enter(n); } } else if (a === 'view') { P.view = (P.view + 1) % 4; if (P.view === 1 && c && !c.h.eye) P.view = 2; } else if (a === 'lights') P.lights = !P.lights; else if (a === 'weather') say(W.next()); else if (a === 'time') S.tod = (S.tod + 1) % 24;
  else if (a === 'left' || a === 'right') signal(a === 'left' ? -1 : 1);
  else if (a === 'flaps') { if (c?.plane) P.flap = P.flap >= 1 ? 0 : P.flap + .5; } else if (a === 'reset') { if (c && !c.plane) { if (c.wet || c.jam > .8 || c.u.y > .55 && !roadAt(c.p.x, c.p.z, e => e.c < 4, .5)) rescue(c); else upright(c); } } else if (a === 'jump') { if (!c) jump = true; }
}
const setMode = m => { if (P.mode === m) return false; P.mode = m; document.body.dataset.mode = m; if (m !== 'touch') release(); prompt = '-'; return true; };
function look(dx, dy) { P.idle = 0; padLook = 0; if (P.car) { P.ox -= dx; P.oy = clamp(P.oy - dy, -.5, 1.1); } else { P.yaw -= dx; P.pitch = clamp(P.pitch - dy, -1.5, 1.5); } }
export async function initPlay(renderer) {
  addEventListener('keydown', e => { if (e.metaKey || e.ctrlKey && e.code !== 'ControlLeft') return; setMode('key'); if (P.paused) { const m = (e.code === 'ArrowDown') - (e.code === 'ArrowUp'); if (e.repeat) return; if (e.code === 'Escape') back(); else if (m) pickItem(m); else if (/^(Enter|NumpadEnter|Space)$/.test(e.code)) sel?.click(); else return; e.preventDefault(); return; } if (!e.repeat && KEYS[e.code] && (P.on || e.code !== 'Escape')) act(KEYS[e.code]); keys.add(e.code); if (P.on && /^(Arrow|Space|Tab)/.test(e.code)) e.preventDefault(); }); addEventListener('keyup', e => keys.delete(e.code)); addEventListener('blur', () => keys.clear());
  const el = renderer.domElement; el.addEventListener('click', () => { if (P.on && !PHONE) el.requestPointerLock?.()?.catch?.(() => {}); }); addEventListener('mousemove', e => { if (document.pointerLockElement !== el) return; setMode('key'); if (!P.paused) look(e.movementX * .0021, e.movementY * .0021); });
  initShell(el);
  addEventListener('wheel', e => { P.zoom = clamp((P.zoom || 1) * (1 + e.deltaY * .001), .6, 2.6); }, { passive: true });
  // your pickup, by the kerb on 10th Street
  if (PHONE) for (const n of ['ram', 'cessna', 'piper']) await loadModel(n); else await Promise.all(['ram', 'cessna', 'piper'].map(loadModel)); const [sx, sz] = (Q.get('spawn') || '40,-14').split(',').map(Number), h = roadAt(sx, sz, e => e.c < 4, 60) || roadAt(0, 0, e => e.c < 4, 60), e = h.e, k = h.k, ax = e.P[k * 3], az = e.P[k * 3 + 2], dx = e.P[k * 3 + 3] - ax, dz = e.P[k * 3 + 5] - az, L = Math.hypot(dx, dz), px = ax + dx * h.t, pz = az + dz * h.t, o = e.w / 2 - 1.25, yaw = Math.atan2(-dx, -dz);
  const own = add('ram', px - dz / L * o, pz + dx / L * o, yaw, 0x14305c); own.keep = true; P.pos.set(px - dz / L * (o + 3.4), 0, pz + dx / L * (o + 3.4)); P.pos.y = groundY(P.pos.x, P.pos.z); P.yaw = yaw + .5; P.home = own;
  const a = AIR.apron; if (a) for (const [n, t] of [['cessna', .22], ['piper', .5], ['cessna', .8]]) { const z = a.z0 + (a.z1 - a.z0) * t; let x0 = 1e9, x1 = -1e9; for (let x = a.x0; x < a.x1; x += 2) if (a.has(x, z)) { x0 = Math.min(x0, x); x1 = Math.max(x1, x); } if (x1 > x0) add(n, (x0 + x1) / 2, z, PIO / 2, 0xffffff).keep = true; }
  return P;
}
export function add(name, x, z, yaw, color) { const b = new Body(name, color); b.pos.set(x, 0, z); const m = b.model, c = new Car(b, m.h, yaw); Tr.loose.push(c); return c; }
let offer = null, offerT = 0, offerD = 0;               // an offer stays good for a moment, or a slow car rolls away between reading the button and pressing it
function near() {
  const now = performance.now(), n = closest(); if (n) { offer = n; offerT = now; offerD = 0; return n; } if (!offer) return null;
  const b = offer.car ? Tr.loose.includes(offer.car) && offer.car.b : offer.drv ? Tr.cars.includes(offer.drv) && !offer.drv.crash && offer.drv.b : Tr.parked.get(offer.park)?.b; const d = b ? b.pos.distanceTo(P.pos) : 99; if (now - offerT > 900) { offerD ||= d; if (d > offerD + .6) return offer = null; }      // and at the edge of reach it stays until one of the two moves off
  return d < 9 ? offer : offer = null;
}
function closest() {                            // the closest thing with a door, what you face before what is behind you
  let b = null, bd = 1e9; const t = (body, f, zf, zb, hw, o) => { const x = P.pos.x - body.pos.x, z = P.pos.z - body.pos.z; if (x * x + z * z > 200) return; const l = clamp(x * f.x + z * f.z, -zb, -zf), s = clamp(-x * f.z + z * f.x, -hw, hw), ax = x - f.x * l + f.z * s, az = z - f.z * l - f.x * s, d = Math.hypot(ax, az), q = d + (ax * Math.sin(P.yaw) + az * Math.cos(P.yaw) < 0 ? 2 : 0); if (q < bd && d < 2.6) { bd = q; b = { ...o, body, name: SPEC[body.name].n }; } };
  for (const c of Tr.loose) t(c.b, c.f, c.zf, c.zb, c.hw, { car: c }); for (const [k, p] of Tr.parked) if (p) t(p.b, p.f, p.zf, p.zb, p.hw, { park: k }); for (const d of Tr.cars) if (!d.crash && d.v < 4) t(d.b, d.fv, d.zf, d.zb, d.hw, { drv: d }); return b;
}
export function enter(n) { offer = null; let c = n.car; if (n.park != null) { const p = Tr.takeParked(n.park); c = new Car(p.b, p.b.model.h, p.yaw); } else if (n.drv) { c = Tr.release(n.drv); if (!c) return; } const i = Tr.loose.indexOf(c); if (i >= 0) Tr.loose.splice(i, 1); c.b.lit = 0; P.car = c; c.keep = true; c.rest = 0; P.ox = P.oy = 0; P.cy = Math.atan2(-c.f.x, -c.f.z); P.thr = 0; P.flap = 0; P.fresh = true; P.view = 0; jump = false; c.b.driver = true; }
export function exit() { const c = P.car; if (!c) return; P.sig = 0; c.b.hidden = c.b.driver = c.b.cockpit = false; const s = c.hw + .7; P.pos.copy(c.b.pos).addScaledVector(c.r, -s); if (!c.plane) P.pos.addScaledVector(c.f, .4); if (blocked(P.pos.x, P.pos.z)) P.pos.addScaledVector(c.r, 2 * s); P.v.copy(c.v).multiplyScalar(.5); P.pos.y = Math.max(P.pos.y, groundY(P.pos.x, P.pos.z, P.pos.y + 1)); P.yaw = Math.atan2(-c.f.x, -c.f.z); P.pitch = 0; c.b.lit = P.lights ? LIT.head : 0; c.age = 0; Tr.loose.push(c); P.car = null; }
const blocked = (x, z) => buildingsNear(x, z).some(b => b.W.some(w => { const a = x - w.x, c = z - w.z; return Math.abs(a * w.c + c * w.s) < w.w / 2 + .3 && Math.abs(-a * w.s + c * w.c) < w.d / 2 + .3; }));
function walk(dt) {
  const f = -I.my, s = I.mx, l = Math.max(1, Math.hypot(f, s)), run = I.run, dep = waterY(P.pos.x, P.pos.z) - P.pos.y, swim = P.swim = dep > 1.3, sp = swim ? (run ? 1.9 : 1.2) : (run ? 7 : 2.6) * (1 - .6 * clamp(dep / 1.2, 0, 1)), sn = Math.sin(P.yaw), cs = Math.cos(P.yaw), tx = (-sn * f + cs * s) / l * sp, tz = (-cs * f - sn * s) / l * sp, gy = groundY(P.pos.x, P.pos.z, P.pos.y + 1), air = P.pos.y > gy + .06;
  const k = 1 - Math.exp(-dt * (swim ? 2.5 : air ? 1.5 : 11)); P.wade = clamp(dep, 0, 2); P.v.x += (tx - P.v.x) * k; P.v.z += (tz - P.v.z) * k; P.v.y -= 9.81 * dt; if (dep > 0) P.v.y += clamp(9.81 + (dep - 1.42) * 14 - P.v.y * 5, 0, 40) * clamp(dep, 0, 1) * dt;      // afloat with the head out at 1.42 m
  if (swim) jump = false; else if (!air && jump) { P.v.y = dep > .5 ? 2.2 : 4.1; jump = false; } const px = P.pos.x, pz = P.pos.z; P.pos.addScaledVector(P.v, dt); const R1 = .34; P.indoor = storeWalk(P.pos, px, pz, R1);
  if (!P.indoor) for (let n = 0; n < 2; n++) for (const b of buildingsNear(P.pos.x, P.pos.z)) for (const w of b.W) { const a = P.pos.x - w.x, c = P.pos.z - w.z, u = a * w.c + c * w.s, v = -a * w.s + c * w.c, pu = w.w / 2 + R1 - Math.abs(u), pv = w.d / 2 + R1 - Math.abs(v); if (pu <= 0 || pv <= 0 || P.pos.y > b.y + w.r) continue; if (pu < pv) { P.pos.x += w.c * Math.sign(u) * pu; P.pos.z += w.s * Math.sign(u) * pu; } else { P.pos.x += -w.s * Math.sign(v) * pv; P.pos.z += w.c * Math.sign(v) * pv; } }
  trunks(P.pos.x, P.pos.z, 2, (x, z, r) => { const a = P.pos.x - x, c = P.pos.z - z, d = Math.hypot(a, c) || 1, q = r + R1 - d; if (q > 0) { P.pos.x += a / d * q; P.pos.z += c / d * q; } });
  const bod = (b, f, zf, zb, hw, v) => { const x = P.pos.x - b.pos.x, z = P.pos.z - b.pos.z; if (x * x + z * z > 120) return; const l = x * f.x + z * f.z, s = -x * f.z + z * f.x, pl = (zb - zf) / 2 + R1 - Math.abs(l + (zf + zb) / 2), ps = hw + R1 - Math.abs(s); if (pl <= 0 || ps <= 0) return; if (ps < pl) { const q = Math.sign(s) * ps; P.pos.x -= f.z * q; P.pos.z += f.x * q; } else { const q = Math.sign(l + (zf + zb) / 2) * pl; P.pos.x += f.x * q; P.pos.z += f.z * q; } if (v > 3) { P.v.x += f.x * v * .6; P.v.z += f.z * v * .6; P.v.y = Math.max(P.v.y, 1.5); P.shake = .5; } };
  for (const c of Tr.loose) if (!c.plane) bod(c.b, c.f, c.zf, c.zb, c.hw, 0); for (const p of Tr.parked.values()) if (p) bod(p.b, p.f, p.zf, p.zb, p.hw, 0); for (const d of Tr.cars) if (!d.crash) bod(d.b, d.fv, d.zf, d.zb, d.hw, d.v);
  const g2 = groundY(P.pos.x, P.pos.z, P.pos.y + 1); if (P.pos.y <= g2) { P.pos.y = g2; if (P.v.y < 0) P.v.y = 0; } else if (!air && !swim && P.pos.y < g2 + .35 && P.v.y <= 0) P.pos.y = g2; const h = Math.hypot(P.v.x, P.v.z); P.bob += h * dt * 1.9; P.step = h;
}
const K = (...a) => a.some(k => keys.has(k)) ? 1 : 0;
function gather(dt, now) {                   // one frame of every device
  const c = P.car, g = Pad.G, h = Pad.held, d = Pad.down, k = Pad.curve;
  I.mx = clamp(K('KeyD', 'ArrowRight') - K('KeyA', 'ArrowLeft') + k(g.lx, 1.3) + T.mx, -1, 1); I.my = clamp(K('KeyS', 'ArrowDown') - K('KeyW', 'ArrowUp') + k(g.ly, 1.3) + T.my, -1, 1); I.steer = clamp(K('KeyD', 'ArrowRight') - K('KeyA', 'ArrowLeft') + k(g.lx, 1.6) + T.steer, -1, 1);
  I.thr = Math.max(K('KeyW', 'ArrowUp'), g.rt, T.thr); I.brk = Math.max(K('KeyS', 'ArrowDown'), g.lt, T.brk); I.hb = !!(K('Space') || h('A') || h('RB') || T.hb); I.honk = !!(K('KeyH') || c && h('X') && !c.plane || T.horn); I.back = !!(c && h('R3'));
  if (c?.plane) { I.pitch = clamp(K('ArrowDown') - K('ArrowUp') + (k(g.ly, 1.5) + k(T.my, 1.4)) * inv, -1, 1); I.roll = clamp(K('ArrowRight') - K('ArrowLeft') + k(g.lx, 1.5) + k(T.mx, 1.4), -1, 1); I.yaw = clamp(K('KeyD') - K('KeyA') + (h('RB') ? 1 : 0) - (h('LB') ? 1 : 0) + T.yaw, -1, 1); I.power = K('KeyW', 'ShiftLeft') - K('KeyS', 'ControlLeft') + g.rt - g.lt; I.wheel = Math.max(K('Space', 'KeyB'), h('X') ? 1 : 0, T.wbrk); I.idle = Math.max(K('KeyS'), g.lt); }
  if (d('L3')) padRun = !padRun; if (Math.hypot(g.lx, g.ly) < .1) padRun = false; I.run = !!(K('ShiftLeft') || padRun || T.run);
  if (d('Y')) act('use'); if (d('VIEW') || d('UP')) act('view'); if (d('LEFT')) act('lights'); if (d('RIGHT')) act('time'); if (d('DOWN')) act('weather'); if (d('LB') && c && !c.plane) { const s = Math.abs(g.lx) > .2 ? Math.sign(g.lx) : P.sig ? (P.sig < 0 ? 1 : 0) : -1; signal(s || P.sig); } if (d('A')) act(c?.plane ? 'flaps' : 'jump'); if (c && h('B') && Pad.long('B', .6, now)) { act('reset'); Pad.G.since[1] = 1e15; }
  if (g.rx || g.ry) { P.idle = 0; if (c) { padLook = 1; const e = 1 - Math.exp(-dt * 7); P.ox += (-g.rx * 2.4 - P.ox) * e; P.oy += (-g.ry * .65 - P.oy) * e; } else { P.yaw -= k(g.rx, 2) * dt * 3.3; P.pitch = clamp(P.pitch - k(g.ry, 2) * dt * 2.1, -1.5, 1.5); } } else if (padLook) { const e = Math.exp(-dt * 6); P.ox *= e; P.oy *= e; if (Math.abs(P.ox) + Math.abs(P.oy) < .01) padLook = 0; }   // the car camera follows the stick and comes back when it is let go
  if (T.look) P.idle = 0;
}
export function stepPlay(dt, cam) {
  if (!P.on) return; gather(dt, performance.now()); const car = P.car; P.idle += dt; if (car) { let i; if (car.plane) { P.thr = T.lever ?? clamp(P.thr + dt * .55 * I.power, 0, 1); i = { thr: P.thr, brk: I.wheel * .8 + (P.thr < .02 && car.on > 1 ? I.idle * .6 : 0), pitch: I.pitch, roll: I.roll, yaw: I.yaw, flap: P.flap }; i.steer = clamp(i.yaw + (car.on > 1 ? i.roll : 0), -1, 1); }
    else i = { thr: I.thr, brk: I.brk, steer: I.steer, hb: I.hb };
    if (P.auto) i = { ...i, ...P.auto(car) }; P.in = i; car.step(dt, i); let l = P.lights || U.night.value > .3 ? LIT.head : 0; if (!car.plane) { car.back = car.rev && i.brk > .05 || car.fwd < -.3 ? true : i.thr > .05 || car.fwd > .5 ? false : car.back; if (i.brk > .05 && !car.rev || i.hb || i.thr > .05 && car.fwd < -.8) l |= LIT.brake; if (car.back) l |= LIT.reverse; l |= signals(car, i.steer); } car.b.lit = l; if (!car.plane) { P.sunk = car.wet ? (P.sunk || 0) + dt : 0; if (P.sunk > 4) rescue(car); const m = helpless(car); if (m !== P.stuck) { P.stuck = m; if (m && P.mode !== 'touch') say(P.mode === 'pad' ? 'Stuck? Hold B to get back on the road' : 'Stuck? Press R to get back on the road'); else if (!m) say(''); } } P.pos.copy(car.b.pos); P.v.copy(car.v); P.honk = I.honk; if (car.hit > 2) P.shake = Math.min(1, P.shake + car.hit * .04); } else walk(dt); if (car) P.indoor = false; W.roof = P.indoor; stepDoors(dt, P);
  P.shake *= Math.exp(-dt * 5); if (PHONE) showTouch(dt, touchState());
}
const q1 = new THREE.Quaternion(), e1 = new THREE.Euler(0, 0, 0, 'YXZ'), t1 = v3(), t2 = v3();
export function camera(dt, cam) {
  lastCam = cam; const c = P.car; let fov = 60; if (!c) { cam.position.set(P.pos.x, P.pos.y + 1.68 + (P.swim ? Math.sin(U.time.value * 1.9) * .035 : 0) + Math.sin(P.bob * 2) * .018 * Math.min(1, P.step), P.pos.z); cam.rotation.set(P.pitch, P.yaw, Math.sin(P.bob) * .002 * P.step, 'YXZ'); fov = 66; }
  else { c.b.hidden = c.b.cockpit = false; if (P.idle > 1.6 && c.v.length() > 2) { const k = 1 - Math.exp(-dt * 2.2); P.ox -= P.ox * k; P.oy -= P.oy * k; } const sp = c.v.length(), L = c.zb - c.zf;
    if (P.view === 0) { const back = c.fwd < -1.5 && !c.plane, dir = sp > 3 && !back ? t1.copy(c.v).normalize().lerp(c.f, .8) : t1.copy(c.f), want = Math.atan2(-dir.x, -dir.z) , d = Math.atan2(Math.sin(want - P.cy), Math.cos(want - P.cy)); P.cy += d * (P.fresh ? 1 : 1 - Math.exp(-dt * (c.plane ? 2.6 : 7.5))); const pit = c.plane ? clamp(c.f.y * .8, -.8, .8) : c.f.y * .75; P.cpit = P.fresh ? pit : lerp(P.cpit || 0, pit, 1 - Math.exp(-dt * 3)); if (P.fresh) { P.cyy = c.b.pos.y; P.sp0 = c.fwd; P.surge = 0; } const acc = clamp((c.fwd - P.sp0) / Math.max(dt, .004), -12, 12); P.sp0 = c.fwd; P.surge += (acc * .055 - P.surge) * (1 - Math.exp(-dt * 3.5)); P.cyy = c.plane ? c.b.pos.y : clamp(P.cyy + (c.b.pos.y - P.cyy) * (1 - Math.exp(-dt * 8)), c.b.pos.y - .6, c.b.pos.y + .6);      // the camera rides its own spring, so the body is seen to squat, dive and heave
      P.fresh = false; const D = (L * .78 + 2.7 + sp * .022 + (c.plane ? 0 : P.surge)) * (P.zoom || 1), yaw = P.cy + P.ox + (I.back ? PIO : 0), pt = P.cpit - .15 + P.oy * -1 * -1; const el = clamp(-pt, -1.2, 1.4), H = c.top * .82 + .35, cx = c.b.pos.x + c.f.x * -c.cz * .5, cz = c.b.pos.z + c.f.z * -c.cz * .5; t2.set(cx, P.cyy + H, cz); cam.position.set(cx + Math.sin(yaw) * Math.cos(el) * D, t2.y + Math.sin(el) * D, cz + Math.cos(yaw) * Math.cos(el) * D); const gy = groundY(cam.position.x, cam.position.z, cam.position.y) + .45; if (cam.position.y < gy) cam.position.y = gy; cam.lookAt(t2); fov = 58 + Math.min(16, sp * .2); }
    else if (P.view === 1) { c.b.cockpit = true; seatAt(c.h, t1).sub(c.cg).applyQuaternion(c.q).add(c.p); cam.position.copy(t1); q1.setFromEuler(e1.set(P.oy - (c.h.look ?? .07), P.ox + (I.back ? PIO : 0), 0)); cam.quaternion.copy(c.q).multiply(q1); fov = 64; }
    else { const cock = P.view === 2; t1.set(cock && !c.plane ? 0 : 0, c.plane ? (c.h.n === 'cessna' ? 1.62 : 1.5) : cock ? (c.h.ws ? c.h.ws[1] + .16 : c.h.bar ? c.h.hood[0] : c.top * .8) : c.h.bar ? .62 : .75, c.plane ? c.zf - .3 : cock ? (c.h.ws ? c.h.ws[0] - .12 : c.h.bar ? c.h.hood[1] : c.zf * .5) : c.zf - .15).sub(c.cg).applyQuaternion(c.q).add(c.p); cam.position.copy(t1); q1.setFromEuler(e1.set(P.oy * -1 * -1, P.ox + (I.back ? PIO : 0), 0)); cam.quaternion.copy(c.q).multiply(q1); fov = 68; c.b.hidden = c.plane || !cock; } }
  if (P.shake > .01) { cam.position.x += (Math.random() - .5) * P.shake * .16; cam.position.y += (Math.random() - .5) * P.shake * .16; } cam.fov += (fov - cam.fov) * (1 - Math.exp(-dt * 6)); stepCockpit(c && P.view === 1 ? c : null, P);
}
export function seat(b, mode, cam, yaw = 0, pitch = -(b.model.h.look ?? .07), s = {}) {      // studio pictures: 1 bonnet, 2 driver's seat
  const h = b.model.h; b.cockpit = mode === 2; if (b.cockpit) { seatAt(h, t1); pose(b, { kmh: 82, rpm: 2300, steer: b.steer * -1, knots: 96, alt: 2350, vs: 300, hdg: .8, roll: .2, pitch: .08, turn: .08, yoke: .2, push: 0, ...s }); } else t1.set(0, h.ws ? h.ws[1] + .16 : h.hi[1] * .8, h.ws ? h.ws[0] - .12 : h.lo[2] * .5); cam.position.copy(t1.applyQuaternion(b.quat).add(b.pos)); cam.quaternion.copy(b.quat).multiply(q1.setFromEuler(e1.set(pitch, yaw, 0))); cam.fov = 64;
}
// ---- instruments
const say = t => { const e = $('#note'); if (!e) return; e.textContent = { fair: 'Fair weather', clear: 'Clear sky', broken: 'Broken cloud', overcast: 'Overcast', rain: 'Rain on the way' }[t] || t; e.classList.add('on'); clearTimeout(say.t); say.t = setTimeout(() => e.classList.remove('on'), 2200); };
let mm, mg, hudT = 0, lastRoad = '', prompt = ''; const COL = ['#f1c453', '#f3efe2', '#d9d6ca', '#b7b8b0', '#8b8f88', '#77807a', '#66705f'];
export function hud(dt, cam) {
  if (!mm) { mm = $('#map'); if (!mm) return; mg = mm.getContext('2d'); mm.width = mm.height = PHONE ? 336 : 440; } hudT -= dt; if (hudT > 0) return; hudT = PHONE ? 1 / 15 : 1 / 24; const c = P.car, sp = P.v.length() * 3.6, gsp = c?.plane; $('#hud').classList.toggle('drive', !!c); if (c) { $('#kmh').textContent = gsp ? Math.round(c.v.length() * 1.944) : Math.round(Math.abs(c.fwd) * 3.6); $('#unit').textContent = gsp ? 'knots' : 'km/h'; $('#sub').textContent = gsp ? `${Math.round((c.p.y - 4) * 3.281 / 10) * 10} ft   ${Math.round(((-Math.atan2(c.f.x, c.f.z) * 180 / PIO + 180 + 9.5) % 360 + 360) % 360).toString().padStart(3, '0')}°${P.mode === 'touch' ? '' : `   throttle ${Math.round(P.thr * 100)}%${P.flap ? '   flaps ' + P.flap * 40 + '°' : ''}`}${c.stall ? '   STALL' : ''}` : c.rev ? 'Reverse' : PHONE ? '' : `${c.s.n}`; }
  const n = P.near = c ? null : near(), tx = n && P.mode !== 'touch' ? `${P.mode === 'pad' ? 'Y' : 'E'}  ${verb(n.name)} ${n.name}` : ''; if (tx !== prompt) { prompt = tx; $('#ask').innerHTML = tx.replace(/^(.)  /, '<kbd>$1</kbd>'); $('#ask').classList.toggle('on', !!tx); }
  const h = roadAt(P.pos.x, P.pos.z, e => e.c < 5 && e.name >= 0, 14), rn = h ? R.names[h.e.name] : ''; if (rn !== lastRoad) { lastRoad = rn; $('#road').textContent = rn || ''; }
  const hh = Math.floor(S.tod), mn = Math.floor(S.tod % 1 * 60); $('#clock').textContent = `${(hh + 11) % 12 + 1}:${String(mn).padStart(2, '0')} ${hh < 12 ? 'am' : 'pm'}`;
  const W = mm.width, X = PHONE ? 1.35 : 1, g = mg, yaw = c ? Math.atan2(-c.f.x, -c.f.z) : P.yaw, alt = c?.plane ? Math.max(0, c.p.y - height(c.p.x, c.p.z)) : 0, span = clamp(230 + sp * 3 + alt * 5, 230, 3600), k = W / 2 / span; g.setTransform(1, 0, 0, 1, 0, 0); g.clearRect(0, 0, W, W); g.save(); g.beginPath(); g.arc(W / 2, W / 2, W / 2 - 3, 0, 7); g.clip(); g.fillStyle = 'rgba(18,24,20,.72)'; g.fillRect(0, 0, W, W); g.translate(W / 2, W * .58); g.rotate(yaw); g.scale(k, k); g.translate(-P.pos.x, -P.pos.z); g.lineCap = 'round'; g.lineJoin = 'round';
  for (const e of R.edges) { if (e.c > (span > 900 ? 3 : 5)) continue; if (!e.bb) { let a = 1e9, b = 1e9, q = -1e9, r = -1e9; for (let i = 0; i < e.n; i++) { a = Math.min(a, e.P[i * 3]); q = Math.max(q, e.P[i * 3]); b = Math.min(b, e.P[i * 3 + 2]); r = Math.max(r, e.P[i * 3 + 2]); } e.bb = [a, b, q, r]; e.path = new Path2D(); for (let i = 0; i < e.n; i++) e.path[i ? 'lineTo' : 'moveTo'](e.P[i * 3], e.P[i * 3 + 2]); } const s = span * 1.7; if (e.bb[0] > P.pos.x + s || e.bb[2] < P.pos.x - s || e.bb[1] > P.pos.z + s || e.bb[3] < P.pos.z - s) continue; g.strokeStyle = COL[e.c]; g.lineWidth = Math.max(e.w, [6, 5, 4, 3, 2, 1.5, 1][e.c] * X / k); g.stroke(e.path); }
  g.strokeStyle = '#7fb4c9'; for (const s of AIR.strips) { if (s.k !== 'runway') continue; g.lineWidth = Math.max(s.w, 7 / k); g.beginPath(); s.p.forEach((p, i) => g[i ? 'lineTo' : 'moveTo'](p[0], p[2])); g.stroke(); } if (P.home && P.home !== c) { g.fillStyle = '#e9c46a'; g.beginPath(); g.arc(P.home.b.pos.x, P.home.b.pos.z, 7 * X / k, 0, 7); g.fill(); } g.restore(); g.translate(W / 2, W * .58); g.scale(X, X); g.fillStyle = '#fff'; g.beginPath(); g.moveTo(0, -15); g.lineTo(10, 11); g.lineTo(0, 5); g.lineTo(-10, 11); g.fill();
}
// ---- the shell: pausing, menus, screen size
const verb = n => /Cessna|Piper/.test(n) ? 'Fly' : /quad|Side-by-side|Harley/.test(n) ? 'Ride' : 'Drive', touchState = () => { const c = P.car, v = c ? c.v.length() : 0, n = P.near; return { set: !c ? 'f' : c.plane ? 'p' : 'c', near: n && { name: n.name, verb: verb(n.name) }, exit: c && (c.plane ? v < 5.5 : v < 11), lights: P.lights, rev: c && (c.rev || v < .8), tipped: c && !c.plane && (c.u.y < .55 && v < 3 || helpless(c)), stuck: c && !c.plane && helpless(c), power: P.thr, flap: P.flap, ground: c && c.on > 1 }; };
const alone = navigator.standalone === true || matchMedia('(display-mode: standalone), (display-mode: fullscreen)').matches, upr = () => PHONE && matchMedia('(orientation: portrait)').matches; let kept = null;
// The picture is always landscape on a phone: turning it upright must not rebuild the buffers. A home-screen app is given a wrong height at launch, so there the size comes from the screen itself.
export function viewSize() {
  if (!PHONE) return [innerWidth, innerHeight]; const a = Math.max(screen.width, screen.height), b = Math.min(screen.width, screen.height), w = alone ? [a, b] : upr() ? kept || [a, b] : kept = [innerWidth, innerHeight], r = document.documentElement.style; r.setProperty('--vw', w[0] + 'px'); r.setProperty('--vh', w[1] + 'px'); return w;
}
let sel = null; const menu = () => $('#pause'), select = b => { sel?.classList.remove('sel'); sel = b; b?.classList.add('sel'); }, pickItem = m => { const L = items(); select(L[(L.indexOf(sel) + m + L.length) % L.length]); }, back = () => menu().classList.contains('help') ? choose('help') : pause(false), items = () => [...menu().querySelectorAll('button')].filter(b => b.offsetParent), clock = () => { const h = Math.floor(S.tod), m = Math.floor(S.tod % 1 * 60); return `${(h + 11) % 12 + 1}:${String(m).padStart(2, '0')} ${h < 12 ? 'am' : 'pm'}`; };
function label() { const t = (a, v) => { const e = menu().querySelector(`[data-a=${a}] i`); if (e) e.textContent = v; }; t('view', ['Behind', 'Inside', 'Bonnet', 'Front'][P.view]); t('time', clock()); t('weather', { fair: 'Fair', clear: 'Clear', broken: 'Broken cloud', overcast: 'Overcast', rain: 'Rain' }[W.now]); t('lights', P.lights ? 'On' : 'Auto'); t('invert', inv < 0 ? 'Up climbs' : 'Down climbs'); for (const a of ['view', 'lights', 'reset']) menu().querySelector(`[data-a=${a}]`).hidden = !P.car || a === 'reset' && P.car.plane; menu().querySelector('[data-a=invert]').hidden = !PHONE && !Pad.G.on; }
export function pause(v) {
  if (!P.on || v === P.paused) return; P.paused = v; keys.clear(); release(); Pad.G.down.clear(); I.honk = false; document.body.classList.toggle('paused', v); menu().classList.remove('help'); muted(v); if (v) { label(); P.wake = 2; select(items()[0]); document.exitPointerLock?.(); } else startAudio();
}
function choose(a) {
  if (a === 'resume') { pause(false); if (P.mode === 'key' && !PHONE && !Q.has('test')) document.querySelector('#view canvas').requestPointerLock?.()?.catch?.(() => {}); return; }
  if (a === 'help') { menu().classList.toggle('help'); return select(menu().classList.contains('help') ? items()[0] : menu().querySelector('nav [data-a=help]')); } if (a === 'invert') invert.on = inv > 0; else act(a); label(); if (lastCam) { P.fresh = true; camera(1, lastCam); hud(1, lastCam); } P.wake = 40;
}
function initShell(el) {
  document.body.dataset.mode = P.mode; for (const b of menu().querySelectorAll('button')) b.addEventListener('click', () => { select(b); choose(b.dataset.a); }); $('#helpbox').innerHTML = (PHONE ? '' : '<div>' + $('#keys').outerHTML.replace('id="keys"', 'class="k"') + '</div>') + [...document.querySelectorAll(PHONE ? '#pkeys>div' : '#pkeys>.pad')].map(e => e.outerHTML).join('');
  document.addEventListener('pointerlockchange', () => { if (!document.pointerLockElement && P.on && !P.paused && document.hasFocus()) pause(true); });      // Escape is swallowed by the browser while the mouse is captured
  if (!PHONE) return; try { if (navigator.audioSession) navigator.audioSession.type = 'playback'; } catch { /* older Safari */ }
  initTouch({ playing: () => P.on && !P.paused, act, used: () => setMode('touch'), power: () => P.thr, look: (x, y) => { const k = P.car ? .0062 : .0052; look(x * k, y * k * .8); } });
  addEventListener('touchend', () => { if (P.on && !P.paused && !audible()) startAudio(); }, true);      // iOS only lets sound begin inside a real touch
  document.addEventListener('visibilitychange', () => { if (document.hidden) { release(); pause(true); } else P.wake = 20; });
  const size = () => { const u = upr(); if (u && P.on && !P.paused) { turned = true; pause(true); } else if (!u && turned) { turned = false; pause(false); } viewSize(); relayout(); P.wake = Math.max(P.wake, 40); }; size(); let was = [innerWidth, innerHeight] + ''; addEventListener('resize', () => { was = [innerWidth, innerHeight] + ''; size(); }); const again = () => { for (const t of [120, 450, 1100]) setTimeout(() => { if ([innerWidth, innerHeight] + '' !== was) dispatchEvent(new Event('resize')); }, t); }; again(); addEventListener('orientationchange', again); screen.orientation?.addEventListener?.('change', again);
}
let stickHeld = false;
// Called first in every frame. True when there is nothing new to draw: a paused game, or a phone waiting on the title, rests.
export function resting(n) {
  const now = performance.now(), used = Pad.poll(now), d = Pad.down; if (used === 'lost') { if (P.mode === 'pad') { setMode(PHONE ? 'touch' : 'key'); pause(true); } } else if (used && setMode('pad') && !P.on) $('#msg').textContent = 'Press A to start';
  if (!P.on) { if (P.go && (d('A') || d('MENU'))) { P.go(); Pad.G.down.clear(); if (PHONE) setTimeout(() => { if (P.on && !audible()) say('Touch the screen once for sound'); }, 900); return false; } return PHONE && !!P.go && n > 240 && P.wake-- <= 0; }
  if (!P.paused) { if (d('MENU')) pause(true); return false; }
  const y = Math.abs(Pad.G.ly) > .5 ? Math.sign(Pad.G.ly) : 0, mv = (d('DOWN') ? 1 : 0) - (d('UP') ? 1 : 0) + (stickHeld ? 0 : y); stickHeld = !!y; if (mv) pickItem(mv); if (d('A')) sel?.click(); else if (d('B')) back(); else if (d('MENU')) pause(false);
  Pad.G.down.clear(); if (!P.paused) return false; return P.wake-- <= 0;
}
