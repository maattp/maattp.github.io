// Combines: what stands round the machine of physics.js (head, auger, heaps, wagon, screen), the work, and the tally. The cut itself is a bit map in cut.js, the machines are made by tools/hanover/build_combine.py.
// A combine is an ordinary car of physics.js called 'combine'; every one of them, the player's, a parked one or another player's, gets a "rig" here (c.rig). Nothing is loaded and nothing runs before one is near.
import { THREE, U, Q, PHONE, clamp } from './core.js';
import { crop, cropRaw } from './ground.js';
import { Body, loadModel, LIT, VP } from './cars.js';
import { groundY } from './physics.js'; import { weigh } from './hitch.js';
import { uniform } from './fast.js'; import { mow, sendCuts, isCut } from './cut.js'; import { HEAD } from './crops.js'; import { flatten } from './grass.js';
import * as Haul from './haul.js'; import * as Baler from './baler.js'; import { initHay } from './hay.js'; import { dust } from './tyres.js'; import { combineSound, combineCue } from './audio.js';
import { texture, vec2, vec4, varying, mrt, mix, float, cameraViewMatrix, positionGeometry } from 'three/tsl';
const MW = uniform(new THREE.Matrix4()), MW0 = uniform(new THREE.Matrix4()), one = new THREE.Vector3(1, 1, 1), at0 = new THREE.Vector3(), qs = new THREE.Quaternion(), V = THREE.Vector3, PI = Math.PI, NAMES = ['combine', 'eight', 'draper', 'spout', 'cwheel', 'gwagon', 'gtongue', 'tractor', 'chaff', 'heapcorn', 'heapwheat', 'flowcorn', 'flowwheat'], PAINT = 0x2c7a25, GRAIN = 0xffffff;
// bushels an acre for corn, soybeans, wheat; what the tank and the wagon hold; bushels a second through the auger
const YIELD = [0, 180, 50, 90], ACRE = 4046.86, TANK = 400, HOLD = Haul.HOLD, FLOW = 6, LIFT = .215, WORD = ['', 'Corn', 'Beans', 'Wheat'], CUT = 5.75, TIP = 7.2, WAY = Math.PI * 112 / 255;
// Where they stand: at the edge of a field with a way in, looking along the rows. back: the headland behind that is cut already, left and right: how far beside the machine; wagon: left of it and ahead, metres
export const SITES = [
  { x: 1780.6, z: 166, on: 1, crop: 1, left: 9, right: 3.05, back: 42, wagon: [8, -2], name: 'Combine' },            // corn on the east side of Hanover, stubble beside it
  { x: -1186, z: -1918, on: -1, crop: 1, left: 9, right: 3.05, back: 30, wagon: [8, -2], name: 'Combine' },          // corn north-west of town, by the road
  { x: 6357, z: 1404, on: -1, crop: 3, left: 14, right: 3.8, back: 26, wagon: [8, -2], name: 'Combine' },            // wheat at a hand-made farm block
  { x: 632, z: 2106, on: 1, crop: 1, left: 12, right: 3.05, back: 40, wagon: [8, -2], name: 'Combine' },             // the big corn field south of town
];
export const marks = () => [...SITES.map(s => [s.name, s.x, s.z, 1]), ...Haul.marks(), ...Baler.marks()];
const v = new V(), v1 = new V(), v2 = new V(), fw = new V(), rt = new V(), up = new V(), q0 = new THREE.Quaternion(), q1 = new THREE.Quaternion(), q2 = new THREE.Quaternion(), e0 = new THREE.Euler(0, 0, 0, 'YXZ'), got = [0, 0, 0, 0];
const rigs = [], wagons = Haul.wagons; let state = 0, api, clock = 0, mesh = null, pen = null, drawn = -9, lead = null; const X = { ac: 0, bu: 0, best: 0 }; try { X.best = +localStorage.getItem('hanover-harvest') || 0; } catch { /* private mode */ }
export const H = { rigs, wagons, X, SITES, YIELD, isCut, Haul, Baler: Baler.B };      // for the tests
const alone = Q.get('combine') === '0';
// ---- fetched when the player comes within 700 m of one of the fields, or when somebody arrives in one
function near(P) { if (state || alone) return; let d = 1e9; for (const s of SITES) d = Math.min(d, Math.hypot(P.pos.x - s.x, P.pos.z - s.z)); if (d < 700 || api.ghosts().some(g => g.h.n === 'combine')) fetchAll(); }
function fetchAll() { if (state) return; state = 1; (async () => { for (const n of NAMES) { await loadModel(n); await new Promise(r => setTimeout(r, PHONE ? 60 : 0)); } for (const s of SITES) stand(s); sendCuts(); state = 2; })().catch(e => { state = 0; console.error('combine', e); }); }
export const ready = () => state === 2;
function stand(s) {
  const dx = Math.cos(WAY) * s.on, dz = Math.sin(WAY) * s.on, rx = -dz, rz = dx, at = (l, r) => [s.x + dx * l + rx * r, s.z + dz * l + rz * r], a = at(-s.back, -s.left), b = at(-s.back, s.right), c = at(CUT, -s.left), d = at(CUT, s.right); mow(...a, ...b, ...c, ...d, got);      // its headland
  const yaw = Math.atan2(-dx, -dz); if (!api.ghosts().some(g => g.h.n === 'combine' && Math.hypot(g.p.x - s.x, g.p.z - s.z) < 12)) { const k = api.add('combine', s.x, s.z, yaw, PAINT); k.keep = true; k.stand = [s.x, s.z, yaw]; k.b.dirt = .22; k.fill = [TANK * .55, s.crop]; for (let l = -6.6; l <= 4; l += .8) for (let q = -2.2; q <= 2.3; q += .8) flatten(...at(l, q), .6); }      // somebody has been at work with it: more than half full
  // the wagon beside it, its tongue towards the stubble behind, and a tractor there with its back to it
  const [wx, wz] = at(s.wagon[1], -s.wagon[0]), back = yaw + PI, id = SITES.indexOf(s); Haul.wagon(id, wx, wz, back, 150, s.crop); Haul.press(wx, wz, back); const [tx, tz] = at(s.wagon[1] - 13, -s.wagon[0] + .6); if (!api.ghosts().some(g => g.h.n === 'tractor' && Math.hypot(g.p.x - tx, g.p.z - tz) < 12)) { const t = api.add('tractor', tx, tz, back, PAINT); t.keep = true; t.stand = [tx, tz, back]; t.b.dirt = .25; Haul.press(tx, tz, back); }
}
// ---- a rig
const body = (n, color = 0x808080) => { const b = new Body(n, color); b.dirt = .12; b.flake = 0; return b; };
function rig(c) {
  const h = c.b.model.h, r = c.rig = { c, h, kind: c.fill?.[1] === 1 ? 0 : 1, a: LIFT, roll: 0, down: false, work: false, spin: 0, run: 0, out: 0, want: 0, aim: -1.6, pour: 0, tank: c.fill?.[0] || 0, grain: c.fill?.[1] || 1, flow: 0, last: null, lost: 0, ac: 0, given: 0, hold: null, free: 0, edge: null, look: 0, idle: 0, puff: 0, fan: 0, heads: [body('eight', PAINT), body('draper', PAINT)], spout: body('spout', PAINT), wheel: body('cwheel'), chaff: body('chaff'), heap: {}, fall: {}, off: 0, full: false };
  r.tankAt = new V(...h.tank); r.hinge = new V(...h.hinge_); r.elbow = new V(...h.elbow); r.col = new V(...h.column); r.chaff.hidden = true; if (c.rigIn) { r.tank = c.rigIn[2] * TANK; r.grain = c.rigIn[4] | 0 || 1; r.kind = c.rigIn[0] & 1; } rigs.push(r); return r;
}
function scrap(r) { for (const b of [...r.heads, r.spout, r.wheel, r.chaff, ...Object.values(r.heap), ...Object.values(r.fall)]) b.free(); rigs.splice(rigs.indexOf(r), 1); r.c.rig = r.c.ext = null; if (lead === r) lead = null; }
const half = r => r.heads[r.kind].model.h.half, local = (r, x, y, z, o) => o.set(x, y, z).applyQuaternion(r.c.b.quat).add(r.c.b.pos);
// what stands ahead of the head, within 30 m
function ahead(r) { const c = r.c, n = [0, 0, 0, 0]; for (let d = CUT; d < CUT + 30; d += 2) for (const s of [-2, 0, 2]) n[crop(c.b.pos.x + c.f.x * d + c.r.x * s, c.b.pos.z + c.f.z * d + c.r.z * s) & 3]++; let b = 0; for (let i = 1; i < 4; i++) if (n[i] > (b ? n[b] : 2)) b = i; return b; }
const standing = (x, z) => { const c = crop(x, z); return c > 0 && c < 4; };
// ---- what the driver asks for. a: 'work' (head down and thresher on, or both off) or 'unload' (auger out, or in)
export const is = c => !!c?.rig;
export function act(a, c, say, mode) {
  if (Baler.act(a, c, say, mode) || Haul.act(a, c, say, mode)) return true;
  const r = c?.rig; if (!r) return false;
  if (a === 'work') { if (r.work) { r.work = r.down = false; say('Head up'); return true; } if (r.tank >= TANK) { say('The tank is full: unload into the wagon'); return true; } const k = ahead(r), fit = k ? k === 1 ? 0 : 1 : r.kind, new_ = fit !== r.kind; r.kind = fit; r.work = r.down = true; r.full = false; say(new_ ? fit ? 'Grain head fitted, thresher on' : 'Corn head fitted, thresher on' : 'Head down, thresher on'); }
  else { r.want = r.want ? 0 : 1; r.idle = 0; say(r.want ? reach(r) ? 'Auger out' : 'Auger out: bring it over the wagon' : 'Auger in'); }
  return true;
}
// the words for the touch buttons and the line under the speed
export const buttons = c => c?.h.n === 'tractor' ? Baler.buttons(c) || Haul.buttons(c) : c?.rig ? [c.rig.work ? 'Head up' : 'Harvest', c.rig.want ? 'Auger in' : 'Unload', c.rig.work, !!c.rig.want] : null;
export const spotting = c => c.h.n === 'tractor' && (Baler.spotting(c) || Haul.spotting(c));
export const line = c => { if (c?.h.n === 'tractor') return Baler.line(c) || Haul.line(c); const r = c?.rig; return r ? `${WORD[r.grain]} ${Math.round(r.tank)} of ${TANK} bu   ${X.ac.toFixed(1)} ac${r.pour > .5 ? '   unloading' : r.full ? '   tank full' : ''}` : ''; };
// help the first time, and later only while nothing has been harvested yet
export function hello(P, say, c) { if (c.h.n === 'tractor') return Haul.hello(P, say, c); const m = P.mode; say(m === 'pad' ? 'A head down and harvest, X unload' : m === 'touch' ? 'Drive into the crop with Harvest on' : 'F head down and harvest, U unload'); }
// ---- driving: a hydrostatic drive holds a speed instead of rolling on, and with the head down it goes no faster than the thresher can swallow. With the wheel let go it keeps its line, and the edge of the crop just inside the head
export function drive(c, i, dt) {
  const r = c.rig; if (!r) return c.tow?.bl ? Baler.drive(c, i) : Haul.drive(c, i); const o = r.in ||= {}; Object.assign(o, i); const s = c.fwd, top = r.work ? r.flow > .15 ? 2.6 : 3.3 : r.a < LIFT - .05 ? 4 : 99;
  if (s < -.2 && o.brk > .05 && o.thr < .05) o.brk *= clamp((3.4 + s) * 1.6, 0, 1);      /* backwards at a walk, not at road speed */
  if (s > top) { o.thr = 0; o.brk = Math.max(o.brk, clamp((s - top) * .35, .03, .6)); } else if (o.thr > .05) o.thr *= clamp((top - s) * 1.6, .06, 1); else if (o.brk < .05 && !o.hb && Math.abs(s) > .25) o.brk = s > 0 ? c.surf ? .10 : .05 : 0;
  if (Math.abs(i.steer) > .04) { r.hold = null; r.free = 0; } else if (r.work && s > .4) {
    const hd = Math.atan2(-c.f.x, -c.f.z); if ((r.free += dt) > .25) { if (r.hold == null) { r.hold = hd; for (const w of [WAY, WAY + PI]) { const y = Math.atan2(-Math.cos(w), -Math.sin(w)), d = Math.atan2(Math.sin(hd - y), Math.cos(hd - y)); if (Math.abs(d) < .2 && row(c)) r.hold = y; } r.look = 0; }
      if ((r.look -= dt) < 0) { r.look = .2; r.edge = edge(r); } const e = r.edge ?? 0, want = r.hold - clamp(e * .22, -.2, .2), d = Math.atan2(Math.sin(hd - want), Math.cos(hd - want)); o.steer = clamp(d * 2.2, -.55, .55); } } else r.hold = null;
  return o;
}
const row = c => SITES.some(s => Math.hypot(c.p.x - s.x, c.p.z - s.z) < 1500);      // these four fields are worked in the same direction
// how far the edge of the standing crop lies to the right of where it should be under the head; null when the head is in the middle of it
function edge(r) {
  const c = r.c, h = half(r), d = CUT + 1.6, x = c.b.pos.x + c.f.x * d, z = c.b.pos.z + c.f.z * d; let a = null, b = null; for (let s = -h - 2; s <= h + 2; s += .25) if (standing(x + c.r.x * s, z + c.r.z * s)) { a ??= s; b = s; }
  if (a == null) return null; const l = a > -h - 1.8, g = b < h + 1.8; if (l && g) return (a + b) / 2; if (l) return a + h - .2; if (g) return b - h + .2; return null;
}
// ---- the auger and the wagon
function reach(r) { let b = null, bd = 13; for (const w of wagons) { if (w.gone) continue; const d = w.b.pos.distanceTo(r.c.b.pos); if (d < bd) { bd = d; b = w; } } return b; }
const end = (r, o) => { const e = r.spout.model.h.end; return o.set(e[0], e[1], e[2]).applyQuaternion(r.spout.quat).add(r.spout.pos); };
function inside(w, p) { v2.copy(p).sub(w.b.pos).applyQuaternion(q2.copy(w.b.quat).invert()); return Math.abs(v2.x) < w.box[0] - .1 && Math.abs(v2.z) < w.box[1] - .1 && v2.y > w.box[2] - .1; }
const heapOf = (o, n) => { let b = o[n]; if (!b) { b = o[n] = body(n, GRAIN); b.dirt = 0; b.size = new V(1, 1, 1); } for (const k in o) if (k !== n) o[k].hidden = true; b.hidden = false; return b; };
// ---- once a picture
export function init(a) { api = a; Haul.init(a); Baler.init(a); initHay(a.scene); }
export function step(dt, cam, P, view) {
  if (!P) return; near(P); Baler.step(dt, cam, P, api.loose(), api.ghosts()); if (state !== 2 && !rigs.length && !wagons.length && !api.ghosts().some(g => g.rigIn?.length === 8) && !Baler.hum.v && !Baler.balers.length) return; const me = P.car, L = api.loose(), G = api.ghosts(); clock += dt;
  if (state === 2) { if (me?.h.n === 'combine' && !me.rig) rig(me); for (const c of L) if (c.h.n === 'combine' && !c.rig) rig(c); for (const c of G) if (c.h.n === 'combine' && !c.rig) rig(c); }
  for (let i = rigs.length - 1; i >= 0; i--) { const r = rigs[i], c = r.c; if (c !== me && !L.includes(c) && !G.includes(c)) scrap(r); }
  const mine = !!me?.rig || Haul.busy(me) || Baler.busy(me); if (mine !== step.was) document.body.classList.toggle('reaping', step.was = mine); let bd = 1e9; lead = null; Haul.step(dt, cam, P, L, G);
  let snd = 0, pan = 0, loud = null; for (const r of rigs) {
    const c = r.c, d = c.b.pos.distanceTo(cam.position), far = d > (PHONE ? 260 : 700); r.d = d; for (const b of r.heads) b.hidden = true; r.heads[r.kind].hidden = far || c.b.hidden; r.spout.hidden = far || c.b.hidden; r.wheel.hidden = d > 30 || c.b.hidden; c.ext = { hw: half(r) + .08, zf: -TIP, zb: c.zf, k: r.kind }; if (d > 900) continue;
    if (c.ghost && c.rigIn) hear(r); else if (c !== me && r.work) { r.work = r.down = false; r.want = 0; } if (dt > 0) work(r, dt, c === me, P); place(r, dt, d);
    const n = (r.run > .02 ? 1 : c === me ? .6 : 0) / (1 + (d / 14) ** 2); if (n > snd) { snd = n; loud = r; const m = cam.matrixWorld.elements; pan = c === me ? 0 : ((c.b.pos.x - cam.position.x) * m[0] + (c.b.pos.z - cam.position.z) * m[2]) / Math.max(d, 1) * .8; } if (r.cutting > 0 && d < bd) { bd = d; lead = r; } }
  if (lead) { const c = lead.c; HEAD.at.value.set(c.b.pos.x + c.f.x * 1.65, c.b.pos.z + c.f.z * 1.65, c.f.x, c.f.z); HEAD.size.value.set(half(lead), TIP - 1.65, CUT - 1.65, 1); } else HEAD.size.value.w = 0;
  const hp = Haul.pour, sv = loud ? snd * (loud.c === me ? 1 : 1.6) : 0; const bp = Baler.hum; if (bp.v > Math.max(sv, hp.v)) combineSound(bp.v, bp.run, bp.flow, 0, bp.pan, false, 0); else if (hp.v > sv) combineSound(hp.v, 0, 0, 0, hp.pan, false, .9); else combineSound(sv, loud?.run || 0, loud ? clamp(loud.flow, 0, 1) : 0, loud?.c === me && me.back && me.fwd < -.05 ? 1 : 0, pan, view === 1 && loud?.c === me, loud ? loud.pour : 0); if (dt > 0) sendCuts(); show(me?.rig, cam, view);
}
// another player's machine: bits (grain head, head down, thresher, auger out, pouring), angle of the head, tank 0..1, auger 0..1, kind of grain. Its cut is worked out here from the way it goes
export const tell = c => [...tellRig(c), ...Baler.tellBale()]; export const solid = Baler.solid;
const tellRig = c => { const r = c.rig; return c.tow ? Baler.tell(c) || Haul.tell(c) : r ? [r.kind | (r.down ? 2 : 0) | (r.work ? 4 : 0) | (r.want ? 8 : 0) | (r.pour > .5 ? 16 : 0), Math.round(r.a * 1e3) / 1e3, Math.round(r.tank / TANK * 100) / 100, Math.round(r.aim * 100) / 100, r.grain] : []; };
export const heard = (a0, g) => { const [a, b] = Baler.split(a0); if (g && b) g.baleIn = Baler.baleOk(b, g.p.x, g.p.z); return heardRig(a); };
const heardRig = a => a.length === 9 ? Baler.heard(a) : a.length === 8 ? Haul.heard(a) : a.length === 5 ? [a[0] & 31, clamp(a[1], -.3, .4), clamp(a[2], 0, 1), clamp(a[3], -2.4, 0), clamp(a[4] | 0, 1, 3)] : null;
function hear(r) { const [b, , t, aim, g] = r.c.rigIn; r.kind = b & 1; r.down = !!(b & 2); r.work = !!(b & 4); r.want = b & 8 ? 1 : 0; r.told = !!(b & 16); r.tank = t * TANK; r.grain = g; r.aim = aim; }
function work(r, dt, mine, P) {
  const c = r.c, near = r.d < 260; r.run += clamp((r.work ? 1 : 0) - r.run, -dt / 1.6, dt / 1.3); r.out += clamp(r.want - r.out, -dt / 4.2, dt / 4.2); if (mine) { c.b.lit |= r.work || r.want || r.out > .02 ? LIT.left | LIT.right : 0; if (r.run > .02) { c.rpm = Math.max(c.rpm, 620 + 1500 * r.run); c.load = Math.max(c.load || 0, r.run * (.34 + .6 * r.flow)); } }
  // the head: it follows the ground on its skids, or is held up
  let g = 0, roll = 0; if (near) { const h = half(r) * .8; let hi = -9, l = 0; for (const s of [-1, 0, 1]) { local(r, s * h, 0, -6.2, v); const d = groundY(v.x, v.z, v.y + 1) - v.y; hi = Math.max(hi, d - Math.abs(s) * .03); l += s * d; } g = clamp(hi / 4.55, -.10, .16); roll = clamp(-l / (2 * h), -.06, .06); }
  if (mine && r.pour > .02) { c.rpm = Math.max(c.rpm, 1500); c.load = Math.max(c.load || 0, .35 * r.pour); }
  const want = r.down ? g : Math.max(LIFT, g + .12); r.a += clamp(want - r.a, -dt * .24, dt * .20); r.roll += (roll * (r.down ? 1 : .3) - r.roll) * Math.min(1, dt * 4);
  // the cut: from the line of the knives a moment ago to where it is now
  const low = r.a < g + .045, go = Math.max(0, c.fwd), h = half(r); r.cutting = 0; let made = 0; v.copy(c.b.pos).addScaledVector(fw.set(c.f.x, 0, c.f.z).normalize(), CUT); rt.set(-fw.z, 0, fw.x); const ax = v.x - rt.x * h, az = v.z - rt.z * h, bx = v.x + rt.x * h, bz = v.z + rt.z * h;
  if (low && r.work && r.run > .5 && go > .08 && go < 6) { r.cutting = 1; const q = r.last; if (!q) r.last = [ax, az, bx, bz]; else { const m = Math.max(Math.hypot(ax - q[0], az - q[1]), Math.hypot(bx - q[2], bz - q[3])); if (m > 5) r.last = [ax, az, bx, bz]; else if (m > .2) { got[1] = got[2] = got[3] = 0; mow(q[0], q[1], q[2], q[3], ax, az, bx, bz, got); q[0] = ax; q[1] = az; q[2] = bx; q[3] = bz; const a = got[1] + got[2] + got[3]; made = a / (m * h * 2); if (a && !c.ghost) { let n = 0; for (let k = 1; k < 4; k++) { n += got[k] / ACRE * YIELD[k]; if (got[k] > a / 2) r.grain = k; } r.tank = Math.min(TANK, r.tank + n); r.ac += a / ACRE; if (mine) { X.ac += a / ACRE; X.bu += n; } if (r.tank >= TANK && !r.full) { r.full = true; r.work = r.down = false; if (mine) { api.say('The tank is full: unload into the wagon'); combineCue('full'); } } } r.share = made; } } }
  else { r.last = null; r.share = 0; if (near && c.fwd > .3 && r.a < LIFT + .1 && (r.press = (r.press || 0) + c.fwd * dt) > .5) { r.press = 0; for (let s = -h; s <= h; s += .8) { const x = v.x + rt.x * s, z = v.z + rt.z * s; if (standing(x, z)) flatten(x, z, .6); } } }      // driven through the crop with the head up: it only lies down
  r.flow += ((r.cutting ? Math.min(1, r.share || 0) * clamp(go / 2, 0, 1.1) : 0) - r.flow) * Math.min(1, dt * 1.6); r.spin += dt * r.run;
  // unloading
  const w = r.out > .02 ? reach(r) : null; let to = -1.6; if (w && !c.ghost) { local(r, r.elbow.x, r.elbow.y, r.elbow.z, v1); v2.copy(w.b.pos).sub(v1); const s = v2.dot(c.r), b = -v2.dot(c.f); to = clamp(Math.atan2(s, b), -2.25, -.95); } if (!c.ghost) r.aim += clamp(to - r.aim, -dt * .35, dt * .35);
  const over = w && r.out > .97 && inside(w, end(r, v)), pour = c.ghost ? r.told : !!(over && r.tank > 0 && w.bu < HOLD && Math.abs(c.fwd) < 3); r.pour += clamp((pour ? 1 : 0) - r.pour, -dt * 3, dt * 2);
  if (pour) { const n = Math.min(FLOW * dt, r.tank, HOLD - (w?.bu ?? 0)); if (!c.ghost) { r.tank -= n; r.given += n; r.full = false; } if (w) { if (w.bu < 1) w.kind = r.grain; w.bu += n; weigh(w.car, w.bu * (w.kind === 1 ? 25.4 : 27.2)); } r.idle = 0; if (r.tank <= .01 && mine) { r.tank = 0; const b = X.ac > X.best; if (b) { X.best = X.ac; try { localStorage.setItem('hanover-harvest', X.best.toFixed(2)); } catch { /* private mode */ } } api.say(`${Math.round(r.given)} bushels of ${WORD[r.grain].toLowerCase()} in the wagon${X.ac > .05 ? `, ${X.ac.toFixed(1)} acres cut${b ? ', your most so far' : ''}` : ''}`); r.given = 0; combineCue('empty'); } }
  else if (!c.ghost && r.out > .97 && r.want) { r.idle += dt; if (r.tank <= 0 && r.idle > 3.5) { r.want = 0; r.idle = 0; } else if (over && w.bu >= HOLD && r.tank > 0 && r.idle > .3 && mine && !w.told) { w.told = true; api.say('The wagon is full. A tractor can take it to a bin'); } }
  // dust: out of the head, and thick and pale behind the chopper
  if (near && r.run > .5 && r.flow > .06 && U.wet.value < .5) { r.puff += dt * (PHONE ? 13 : 42) * (.35 + r.flow); while (r.puff > 1) { r.puff--; if (Math.random() < .68) { local(r, (Math.random() - .5) * 2.4, 1.2, 5.2 + Math.random(), v1); dust(v1.x, v1.y, v1.z, -c.f.x * 2.2 + c.v.x * .3 + (Math.random() - .5) * 2.6, .1 + Math.random() * .7, -c.f.z * 2.2 + c.v.z * .3 + (Math.random() - .5) * 2.6, .07 + .13 * r.flow); } else { local(r, (Math.random() - .5) * h * 1.7, .7, -6.1, v1); dust(v1.x, v1.y, v1.z, c.v.x * .8 + (Math.random() - .5), .3 + Math.random() * .5, c.v.z * .8 + (Math.random() - .5), .025 + .04 * r.flow); } } }
}
function place(r, dt, d) {
  const c = r.c, q = c.b.quat, hd = r.heads[r.kind], sh = r.run > .1 ? Math.sin(clock * 71) * .0008 * r.run : 0; if (r.shown !== r.kind) { hd.fresh = true; r.shown = r.kind; }
  local(r, r.hinge.x, r.hinge.y, r.hinge.z, hd.pos); hd.quat.copy(q).multiply(q0.setFromEuler(e0.set(r.a + sh, 0, r.roll))); hd.dirt = c.b.dirt; hd.lit = c.b.lit; const A = hd.ang ||= new Float64Array(4); A[0] += dt * r.run * 17; A[1] += dt * r.run * clamp(c.fwd * 1.25 / .56, 1.2, 5.5);
  const k = r.out * r.out * (3 - 2 * r.out), y = r.aim * k; local(r, r.elbow.x, r.elbow.y, r.elbow.z, r.spout.pos); r.spout.quat.copy(q).multiply(q0.setFromEuler(e0.set(-.02 - .27 * k, y, 0))); r.spout.dirt = c.b.dirt; r.spout.lit = c.b.lit;
  if (!r.wheel.hidden) { local(r, r.col.x, r.col.y, r.col.z, r.wheel.pos); r.wheel.quat.copy(q).multiply(q0.setFromEuler(e0.set(r.h.column[3], 0, 0))).multiply(q1.setFromAxisAngle(up.set(0, 1, 0), c.b.steer * 5)); }
  const close = d < (PHONE ? 90 : 200) && !c.b.hidden; if (r.tank > 3 && close) { const b = heapOf(r.heap, r.grain === 1 ? 'heapcorn' : 'heapwheat'), f = r.tank / TANK, t = r.h.tank; b.size.set(t[3] - .02, .14 + .46 * f, t[4] - .02); b.quat.copy(q); local(r, t[0], t[1] + .02 + .95 * f, t[2], b.pos); } else for (const n in r.heap) r.heap[n].hidden = true;
  const n = r.grain === 1 ? 'flowcorn' : 'flowwheat'; if (r.pour > .05 && close) { const b = heapOf(r.fall, n), was = r.off; r.off = (r.off + dt * 5.2) % .6; if (r.off < was || r.pour < .1) b.fresh = true; end(r, b.pos).y -= r.off; b.size.set(.55 + .45 * r.pour, 1, .55 + .45 * r.pour); b.quat.identity(); } else for (const m in r.fall) r.fall[m].hidden = true;
  const ch = r.chaff, on = r.flow > .05 && r.run > .4 && d < (PHONE ? 60 : 140) && !c.b.hidden; if (on !== !ch.hidden) { ch.hidden = !on; ch.fresh = true; } if (on) { const was = r.fan; r.fan = (r.fan + dt * 2.6) % 1; if (r.fan < was) { ch.fresh = true; r.turn = (r.turn || 0) + 1; } const s = Math.pow(1.5, r.fan); (ch.size ||= new V()).set(r.turn & 1 ? -s : s, s, s); local(r, 0, 1.45, 4.05, ch.pos); ch.quat.copy(q); }
}
// ---- the screen on the corner post, seen from the seat: a small canvas, drawn twice a second
function show(r, cam, view) {
  if (!r || view !== 1 || r.c.b.model !== r.c.b.model) { if (mesh) mesh.visible = false; return; } const s = r.h.screen;
  if (!mesh) { const c = document.createElement('canvas'); c.width = 320; c.height = 218; pen = c.getContext('2d'); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.generateMipmaps = false; t.minFilter = THREE.LinearFilter; const m = new THREE.MeshBasicNodeMaterial(); m.colorNode = texture(t).rgb.mul(mix(float(.95), float(.05), U.night)); m.positionNode = MW.mul(vec4(positionGeometry, 1)).xyz;      /* in the world: the renderer takes the matrix of every mesh here for the identity */ m.toneMapped = false; const w1 = MW.mul(vec4(positionGeometry, 1)), c1 = varying(VP.cur.mul(w1)), c0 = varying(VP.prev.mul(MW0.mul(vec4(positionGeometry, 1)))); m.mrtNode = mrt({ velocity: vec4(c1.xy.div(c1.w).sub(c0.xy.div(c0.w)).mul(vec2(.5, -.5)), 0, 1), normal: vec4(cameraViewMatrix.mul(MW.mul(vec4(0, 0, 1, 0))).xyz.mul(.5).add(.5), .95) }); mesh = new THREE.Mesh(new THREE.PlaneGeometry(s.w * 2, s.h * 2), m); mesh.name = 'cars'; mesh.frustumCulled = mesh.matrixAutoUpdate = false; mesh.t = t; api.scene.add(mesh); drawn = -9; }
  mesh.visible = true; const M = new THREE.Matrix4().makeBasis(v.set(...s.r), v1.set(...s.u), v2.set(...s.n)); qs.copy(r.c.b.quat).multiply(q0.setFromRotationMatrix(M)); local(r, s.c[0] + s.n[0] * .003, s.c[1] + s.n[1] * .003, s.c[2] + s.n[2] * .003, at0); MW0.value.copy(MW.value); MW.value.compose(at0, qs, one); if (clock - drawn < .5 && clock >= drawn) return; drawn = clock;
  const g = pen, T = (t, x, y, f, c, a = 'left') => { g.font = `600 ${f}px "Avenir Next","Helvetica Neue",sans-serif`; g.fillStyle = c; g.textAlign = a; g.fillText(t, x, y); }, kg = r.grain === 1 ? 25.4 : 27.2; g.fillStyle = '#10191a'; g.fillRect(0, 0, 320, 218); g.fillStyle = '#1f6f2c'; g.fillRect(0, 0, 320, 34); T(WORD[r.grain], 12, 25, 21, '#fff'); T(r.work ? 'HARVEST' : r.want ? 'UNLOAD' : 'ROAD', 308, 25, 18, r.work ? '#ffe14a' : '#dfe8dc', 'right');
  for (const [i, [a, b, u]] of [[X.ac.toFixed(2), 'Area', 'ac'], [(X.bu * kg / 1000).toFixed(1), 'Harvested', 't'], [Math.max(0, r.c.fwd * 3.6).toFixed(1), 'Speed', 'km/h'], [r.flow > .05 ? Math.round(YIELD[r.grain] * (.94 + .06 * Math.sin(clock * .7))) : 0, 'Yield', 'bu/ac']].entries()) { const x = 12 + (i & 1) * 118, y = 60 + (i >> 1) * 76; T(b, x, y, 15, '#9db0a6'); T(a + '', x, y + 34, 32, '#fff'); T(u, x, y + 52, 14, '#9db0a6'); }
  g.strokeStyle = '#9db0a6'; g.lineWidth = 2; g.strokeRect(258, 50, 44, 128); const f = r.tank / TANK; g.fillStyle = f > .9 ? '#ff7a3c' : '#e9b83a'; g.fillRect(261, 53 + 122 * (1 - f), 38, 122 * f); T(Math.round(f * 100) + '%', 280, 202, 20, '#fff', 'center'); mesh.t.needsUpdate = true;
}
