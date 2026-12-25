// Hauling: the grain wagons beside the combines, a tractor that hitches one, the scale, the pit or the auger where it is emptied, the ticket and the tally. How it rolls is in hitch.js, the places are in haulplaces.js.
// harvest.js loads the models and calls step once a picture; with no wagon in the game nothing here runs.
import { THREE, S, U, PHONE, clamp } from './core.js';
import { Body, LIT, loadModel, M } from './cars.js';
import { groundY, overlap, bump, TRAIL } from './physics.js';
import { Tow, wagonCar, weigh, PIVOT, PIN, REACH } from './hitch.js';
import { POINTS } from './haulplaces.js'; import { trample } from './crops.js'; import { flatten } from './grass.js';
import { dust } from './tyres.js'; import { combineCue, clank } from './audio.js';
export const HOLD = 560, RED = 0xa3171b, WORD = ['', 'Corn', 'Beans', 'Wheat'], KG = [25.4, 25.4, 27.2, 27.2], NAMES = ['tractor', 'gwagon', 'gtongue', 'heapcorn', 'heapwheat', 'flowcorn', 'flowwheat'];
const V = THREE.Vector3, v = new V(), v1 = new V(), v2 = new V(), q0 = new THREE.Quaternion(), q1 = new THREE.Quaternion(), RUN = 14, KEY = 'hanover-grain', PARK = { thr: 0, brk: 0, steer: 0, hb: false, park: 1, lock: 0 };
export const wagons = [], pour = { v: 0, pan: 0 }; let api = null, last = null, line_ = '', lineT = 0, told = null;
const TALLY = { corn: 0, beans: 0, wheat: 0, loads: 0 }; try { const o = JSON.parse(localStorage.getItem(KEY) || '{}'); for (const k in TALLY) if (Number.isFinite(o[k])) TALLY[k] = Math.max(0, o[k]); } catch { /* private mode */ }
export const G = { wagons, POINTS, TALLY, ticket: null, last: null };      // for the tests
const total = () => Math.round(TALLY.corn + TALLY.beans + TALLY.wheat), num = x => Math.round(x).toLocaleString('en-CA').replace(/,/g, ' ');
export const init = a => { api = a; };
const body = (n, color = 0xffffff) => { const b = new Body(n, color); b.dirt = 0; b.flake = 0; return b; };
const trail = (c, on) => { const i = TRAIL.indexOf(c); if (on && i < 0) TRAIL.push(c); else if (!on && i >= 0) TRAIL.splice(i, 1); };
// ---- a wagon. id: the same one in every player's game; home: where it stands; tow: the tractor before it
export function wagon(id, x, z, yaw, bu, kind, ghost) {
  const b = new Body('gwagon', RED); b.pos.set(x, 0, z); const car = wagonCar(b, yaw), tongue = body('gtongue', 0x303030); b.dirt = .3; tongue.size = new V(1, 1, 1); const w = { id, b, car, tongue, bu, kind, start: [bu, kind], heap: {}, fall: {}, box: b.model.h.box, door: b.model.h.door, home: [x, z, yaw], phi: 0, rest: 0, still: 0, tow: null, gate: 0, open: false, off: 0, ghost, fresh: true };
  car.wagon = w; weigh(car, bu * KG[kind]); wagons.push(w); if (!ghost) TRAIL.push(car); return w;
}
function scrap(w) { for (const b of [w.b, w.tongue, ...Object.values(w.heap), ...Object.values(w.fall)]) b.free(); wagons.splice(wagons.indexOf(w), 1); const i = TRAIL.indexOf(w.car); if (i >= 0) TRAIL.splice(i, 1); }
const local = (w, x, y, z, o) => o.set(x, y, z).applyQuaternion(w.b.quat).add(w.b.pos), pinOf = (c, o) => o.set(0, PIN.y, PIN.z).applyQuaternion(c.b.quat).add(c.b.pos);
// where the loose end of the tongue lies
function tip(w, o) { return local(w, Math.sin(w.phi) * REACH, PIVOT.y, PIVOT.z - Math.cos(w.phi) * REACH, o); }
export function hitch(c, w, quiet) { c.tow = new Tow(c, w.car); c.tow.w = w; w.tow = c; w.rest = 0; w.moved = true; w.gone = false; c.keep = true; if (!quiet) clank(.5); }
export function drop(c) { const w = c?.tow?.w; if (!w) return; w.phi = clamp(c.tow.phi, -1.1, 1.1); c.tow = null; w.tow = null; w.still = w.rest = 0; w.open = false; clank(.4); }
// the wagon one could hitch: its tongue behind the drawbar, and how it lies to it
export function before(c) {
  let b = null, bd = 14; pinOf(c, v1); for (const w of wagons) { if (w.tow || w.ghost || w.gone || Math.abs(w.b.pos.x - v1.x) + Math.abs(w.b.pos.z - v1.z) > 26) continue; tip(w, v2); const dx = v2.x - v1.x, dz = v2.z - v1.z, d = Math.hypot(dx, dz); if (d < bd) { bd = d; const a = -w.phi + Math.atan2(-w.car.f.x, -w.car.f.z), y = Math.atan2(-c.f.x, -c.f.z); b = { w, d, back: -(dx * c.f.x + dz * c.f.z), right: dx * c.r.x + dz * c.r.z, turn: Math.abs(Math.atan2(Math.sin(a - y), Math.cos(a - y))) }; } }
  return b;
}
const fits = q => q && q.d < 1.05 && q.turn < 1;
// ---- where the grain goes. along, right: from the lip of the chute to the middle of the pit or hopper, as the tractor looks at it
function chute(w, o) { return local(w, ...w.door, o); }
const inside = (p, x, z, m = 0) => { const a = p.deg * Math.PI / 180, dx = x - p.x, dz = z - p.z; return Math.abs(dx * Math.cos(a) + dz * Math.sin(a)) < p.l + m && Math.abs(-dx * Math.sin(a) + dz * Math.cos(a)) < p.w + m; };
function at(w) { chute(w, v); for (const p of POINTS) if (Math.abs(p.x - v.x) < 6 && inside(p, v.x, v.z, .04)) return p; return null; }
const nearest = (x, z, r, f = p => p) => { let b = null; for (const p of POINTS) { const q = f(p); if (!q) continue; const d = Math.hypot(q.x - x, q.z - z); if (d < r) { r = d; b = p; } } return b; };
export const marks = () => POINTS.map(p => [p.kind === 'pit' ? 'Grain elevator' : 'Grain bin', p.x, p.z, 2]);
// ---- keys
export function act(a, c, say, mode) {
  if (c?.h.n !== 'tractor') return false; const w = c.tow?.w, slow = c.v.length() < 1.2, K = mode === 'pad' ? 'X' : mode === 'touch' ? 'Unload' : 'U';
  if (a === 'work') {
    if (w) { if (!slow) say('Stop first, then unhitch'); else { drop(c); told = w; say(w.bu > 1 ? 'Unhitched. The wagon stays here with its load' : 'Unhitched'); } return true; }
    const q = before(c); if (!q) { say('Back up to a wagon or a baler first'); return true; } if (!slow) say('Slower: stop with the drawbar at the tongue'); else if (!fits(q)) say(q.turn >= 1 ? 'The tractor has to stand with its back to the wagon' : `The tongue is ${q.d.toFixed(1)} m from the drawbar`); else { hitch(c, q.w); say(q.w.bu > 1 ? `Hitched, ${Math.round(q.w.bu)} bushels of ${WORD[q.w.kind].toLowerCase()} on board` : 'Hitched, the wagon is empty'); told = null; } return true;
  }
  if (!w) { say('Hitch a wagon first'); return true; } if (w.open) { w.open = false; say('Gate shut'); return true; } if (w.bu < 1) { say('The wagon is empty'); return true; }
  const p = at(w); if (!p) { say('The chute on the right side has to be over a pit or a hopper'); return true; } if (!slow) { say('Stop first'); return true; } w.open = true; w.point = p; w.given = 0; say(`Gate open. ${K} shuts it`); return true;
}
export function buttons(c) {
  if (c?.h.n !== 'tractor') return null; const w = c.tow?.w; if (w) return [c.v.length() < 1.2 ? 'Unhitch' : 'Hitched', w.open ? 'Shut gate' : 'Unload', false, w.open]; const q = before(c); return q ? ['Hitch', 'Unload', fits(q), false] : null;
}
// backing: a wagon that is pushed folds up by itself. With the wheel let go the driver looks over his shoulder and keeps it in line; with a hand on the wheel it goes where it is sent. No faster than a walk
const mine = {}; export function drive(c, i) { if (!c.tow || !(c.rev && i.brk > .05) && !(c.fwd < -.1)) return i; const o = Object.assign(mine, i), t = c.tow; if (Math.abs(i.steer) < .04) o.steer = clamp(-3 * (t.psi + 1.8 * t.phi), -1, 1); if (c.rev && c.fwd < -.5) o.brk *= clamp((1.9 + c.fwd) * 1.6, 0, 1); return o; }
export const busy = c => c?.h.n === 'tractor' && (!!c.tow || !!last?.q);
// the camera stands to one side while the tractor is being backed up to a tongue
export const spotting = c => !!(c && !c.tow && last?.q && last.q.d < 7.5 && last.q.turn < 1.2);
export const line = c => c?.h.n === 'tractor' ? line_ : '';
export function hello(P, say, c) { const q = before(c); say(P.mode === 'pad' ? 'A hitch the wagon, X unload' : P.mode === 'touch' ? 'Back up to the tongue of the wagon to hitch it' : q || wagons.length ? 'Back up to a wagon, F hitch it, U unload' : ''); }
const way = (q, lead) => `${lead} ${q.along > .6 ? q.along.toFixed(q.along < 10 ? 1 : 0) + ' m ahead' : q.along < -.6 ? (-q.along).toFixed(1) + ' m back' : 'beside you'}${Math.abs(q.right) > .25 ? `, ${Math.abs(q.right).toFixed(1)} m ${q.right > 0 ? 'right' : 'left'}` : ''}`;
function words(P, c) {
  const w = c.tow?.w, k = P.mode === 'pad' ? ['A', 'X'] : P.mode === 'touch' ? ['', ''] : ['F', 'U'], press = (i, t) => k[i] ? `${k[i]}  ${t}` : t;
  if (!w) { const q = before(c); last = { q }; if (!q) return c.rev ? 'Reverse' : 'Tractor'; if (fits(q)) return c.v.length() < 1.2 ? press(0, 'hitch the wagon') : 'Stop'; return q.back > .3 && q.turn < 1.2 ? `Tongue ${q.back.toFixed(1)} m behind${Math.abs(q.right) > .2 ? `, ${Math.abs(q.right).toFixed(1)} m ${q.right > 0 ? 'right' : 'left'}` : ''}` : 'Wagon: back up to its tongue'; }
  last = null; const load = w.bu < 1 ? 'Wagon empty' : `${WORD[w.kind]} ${Math.round(w.bu)} bu, ${(w.bu * KG[w.kind] / 1000).toFixed(1)} t`; if (w.open) return `Unloading, ${Math.round(w.bu)} bu left`; const s = w.scale;
  if (w.bu >= 1) { if (at(w)) return `${load}   ${c.v.length() < 1.2 ? press(1, 'unload') : 'stop here'}`; const p = nearest(w.b.pos.x, w.b.pos.z, 45); if (p) { if (p.scale && !w.gross && Math.hypot(p.x - w.b.pos.x, p.z - w.b.pos.z) > 17) return `${load}   scale first`; chute(w, v); const dx = p.x - v.x, dz = p.z - v.z; return `${load}   ` + way({ along: dx * w.car.f.x + dz * w.car.f.z, right: p.kind === 'pit' ? (p.x - w.b.pos.x) * w.car.r.x + (p.z - w.b.pos.z) * w.car.r.z /* a pit is as wide as the lane: the wagon goes over the middle of it */ : dx * w.car.r.x + dz * w.car.r.z }, p.kind === 'pit' ? 'Pit' : 'Hopper'); } }
  else if (s) return 'Wagon empty   back over the scale'; return load;
}
// ---- scale and ticket
const kgOf = w => { const c = w.tow; return Math.round((c.s.m + w.car.s.m) / 10) * 10; };
function weighing(w, dt, say) {
  const c = w.tow, p = nearest(w.b.pos.x, w.b.pos.z, 14, p => p.scale), s = p?.scale; if (!s || !inside(s, w.b.pos.x, w.b.pos.z, -.9) || !inside(s, c.b.pos.x, c.b.pos.z, -.9)) { w.onT = 0; w.weighed = false; return; } if (w.weighed) return; if (c.v.length() > .12) { w.onT = 0; return; } if ((w.onT += dt) < 1.1) return; w.weighed = true; const kg = kgOf(w); combineCue('empty');
  if (w.scale) { paper(w, w.scale.kg, kg); w.scale = null; w.gross = 0; } else if (w.bu >= 1) { w.gross = kg; w.scale = null; w.at = p; say(`Weighed in: ${num(kg)} kg. Now over the pit`); } else say(`${num(kg)} kg, and nothing in the wagon`);
}
const REMARKS = ['Nice corn. Heavy on the raccoon tracks.', 'Driver advised the horn is not a request for service.', 'Sample had one mitten in it. Mitten kept at the desk.', 'Dust is included at no charge.', 'You are fourth in line. There is no line.', 'Scale does not lie. Neighbours may.', 'Please do not feed the pigeons. They have an arrangement.', 'Load arrived on all four tires. Noted with approval.', 'Coffee is on. It was also on yesterday.', 'Grade 2. Same as last year, same as the driver.'];
let el = null, elT = 0;
function paper(w, gross, tare) {
  const net = Math.max(0, gross - tare), o = w.sold, n = TALLY.loads, moist = (o.kind === 1 ? 17.5 + (n * 37 % 50) / 10 : 12.6 + (n * 37 % 20) / 10).toFixed(1), h = S.tod | 0, m = (S.tod % 1 * 60) | 0, f = (a, b) => `<div><span>${a}</span><b>${b}</b></div>`; if (!el) { el = document.createElement('div'); el.id = 'ticket'; el.className = 'ui'; const st = document.createElement('style'); st.textContent = '#ticket{position:absolute;right:max(26px,env(safe-area-inset-right));top:50%;transform:translate(30px,-50%) rotate(1.2deg);opacity:0;pointer-events:none;transition:opacity .35s,transform .35s;width:250px;box-sizing:border-box;padding:16px 18px 14px;background:#f3ead0;color:#23211c;font:600 13px/1.65 ui-monospace,Menlo,monospace;box-shadow:0 6px 24px #0008;z-index:5}#ticket.on{opacity:1;transform:translate(0,-50%) rotate(-.6deg);pointer-events:auto}#ticket h4{margin:0 0 8px;font:700 15px/1.2 ui-monospace,Menlo,monospace;letter-spacing:.06em;border-bottom:2px solid #23211c;padding-bottom:7px}#ticket div{display:flex;justify-content:space-between;gap:12px}#ticket .n{border-top:1px solid #23211c;margin-top:3px;padding-top:3px;font-size:15px}#ticket p{margin:9px 0 0;font-weight:500;line-height:1.4}.phone #ticket{width:216px;padding:10px 13px;font-size:11px;line-height:1.5;right:max(16px,env(safe-area-inset-right))}.phone #ticket h4{font-size:12px;margin-bottom:5px;padding-bottom:4px}.phone #ticket .n{font-size:12px}'; document.head.append(st); (document.querySelector('#hud') || document.body).append(el); const shut = e => { e.preventDefault(); elT = 0; }; el.addEventListener('click', shut); el.addEventListener('touchend', shut); }
  el.innerHTML = `<h4>SCALE TICKET ${String(n).padStart(4, '0')}</h4>${f('Time', `${h}:${String(m).padStart(2, '0')}`)}${f('Commodity', WORD[o.kind])}${f('Gross', num(gross) + ' kg')}${f('Tare', num(tare) + ' kg')}<div class="n"><span>Net</span><b>${num(net)} kg</b></div>${f('Bushels', num(net / KG[o.kind]))}${f('Moisture', moist + ' %')}<p>${REMARKS[(n - 1 + REMARKS.length) % REMARKS.length]}</p><p>Delivered so far: ${num(total())} bu in ${n} ${n === 1 ? 'load' : 'loads'}</p>`;
  el.classList.add('on'); elT = 16; G.last = { gross, tare, net, bu: net / KG[o.kind], text: el.textContent };
}
function store() { try { localStorage.setItem(KEY, JSON.stringify({ corn: Math.round(TALLY.corn), beans: Math.round(TALLY.beans), wheat: Math.round(TALLY.wheat), loads: TALLY.loads })); } catch { /* private mode */ } }
function finished(w, say) {
  const p = w.point, n = w.given; w.open = false; if (n < 1) return; TALLY.loads++; store(); w.sold = { kind: w.kind, bu: n }; combineCue('empty'); if (p.kind === 'pit' && w.gross) { w.scale = { kg: w.gross }; say(`${num(n)} bushels down the pit. Over the scale again for the ticket`); } else say(`${num(n)} bushels of ${WORD[w.kind].toLowerCase()} ${p.kind === 'pit' ? 'down the pit, not weighed' : 'up the auger'}. ${num(total())} so far`);
}
// ---- once a picture
export function step(dt, cam, P, L, ghosts) {
  if (elT > 0 && (elT -= dt) <= 0 && el) el.classList.remove('on'); else if (elT <= 0 && el?.classList.contains('on')) el.classList.remove('on'); pour.v = 0; if (!wagons.length && !ghosts.length) return; const me = P.car, say = api.say;
  // somebody else's tractor and wagon, and one taken over from them
  for (const g of ghosts) if (g.h.n === 'tractor') told0(g, ghosts); for (const c of [me, ...L]) if (c && c.h.n === 'tractor' && c.rigIn?.length === 8) { const a = c.rigIn; c.rigIn = null; if (!c.tow) adopt(c, a); }
  for (let i = wagons.length - 1; i >= 0; i--) {
    const w = wagons[i], c = w.car, b = w.b; if (w.ghost) { if (!ghosts.includes(w.of)) { left(w); scrap(w); continue; } } else if (w.tow && w.tow !== me && !L.includes(w.tow)) { w.tow = null; w.phi = 0; w.still = w.rest = 0; }
    if (w.gone) { hide(w, true); trail(c, false); continue; } trail(c, !w.ghost); const d = b.pos.distanceTo(cam.position), near = d < (PHONE ? 300 : 700); w.d = d;
    if (!w.ghost && !w.tow) {
      if (!w.moved && w.bu !== w.start[0] && b.pos.distanceTo(P.pos) > 420) { [w.bu, w.kind] = w.start; weigh(c, w.bu * KG[w.kind]); }      /* while nobody looks it is taken away, emptied and brought back */
      if (w.moved && b.pos.distanceTo(P.pos) > 2600 && Math.hypot(w.home[0] - P.pos.x, w.home[1] - P.pos.z) > 420) { c.place(...w.home); b.fresh = true; w.moved = false; w.phi = 0; [w.bu, w.kind] = w.start; weigh(c, w.bu * KG[w.kind]); w.gross = 0; w.scale = null; }
      if (dt > 0 && d < 400) { for (const o of me && !me.plane ? [me, ...L] : L) if (Math.abs(o.p.x - b.pos.x) + Math.abs(o.p.z - b.pos.z) < 24 && (o === me || o.v.lengthSq() > .02)) { const h = overlap(o, c); if (h) { bump(o, c, h); w.rest = 0; w.moved ||= c.v.length() > .4; } }
        if (w.rest < 1) { PARK.lock = w.phi; c.step(dt, PARK); w.still = c.v.length() < .05 && c.w.length() < .05 ? w.still + dt : 0; if (w.still > .8) { w.rest = 1; c.v.set(0, 0, 0); c.w.set(0, 0, 0); } } }
    }
    if (dt > 0 && w.tow) { for (const o of L) if (o !== w.tow && Math.abs(o.p.x - b.pos.x) + Math.abs(o.p.z - b.pos.z) < 24) { const h = overlap(o, c); if (h) { bump(o, c, h); o.rest = 0; } } b.lit = w.tow.b.lit & (LIT.head | LIT.brake | LIT.left | LIT.right); w.phi = w.tow.tow.phi; if (w.tow === me) { trample(c); weighing(w, dt, say); } }
    if (dt > 0) grain(w, dt, near, me, say, cam, P); show(w, near, d);
  }
  if (me?.h.n === 'tractor' && (lineT -= dt) <= 0) { lineT = .12; line_ = words(P, me); if (last?.q && last.q.d < 9 && told !== last.q.w && !me.tow) { told = last.q.w; if (P.mode !== 'touch') say(P.mode === 'pad' ? 'Back up to the tongue, then A' : 'Back up to the tongue, then F'); } }
}
// the gate: grain runs while the chute is over the hole
function grain(w, dt, near, me, say, cam, P) {
  const c = w.car; if (w.open && !w.ghost) { const p = at(w); if (p !== w.point || !w.tow || c.v.length() > .8) { finished(w, say); if (w.bu >= 1 && w.tow === me) say('Gate shut: the chute has left the hopper'); } }
  w.gate = clamp(w.gate + (w.open ? dt : -dt) * 1.4, 0, 1); const run = w.gate > .1 && (w.ghost ? w.open : w.bu > 0); w.run = (w.run || 0) + clamp((run ? w.gate : 0) - (w.run || 0), -dt * 4, dt * 3);
  if (run && !w.ghost) { const n = Math.min(w.bu, RUN * w.gate * dt * clamp(w.bu / 25 + .25, .25, 1)); w.bu -= n; w.given += n; TALLY[WORD[w.kind].toLowerCase()] += n; if (w.bu < .5) w.bu = 0; weigh(c, w.bu * KG[w.kind]); if (!w.bu) { finished(w, say); } }
  if (w.run > .03 && w.d < 160) { const g = w.run / (1 + (w.d / 11) ** 2) * (me && w.tow === me && P.view === 1 ? .5 : 1); if (g > pour.v) { pour.v = g; const m = cam.matrixWorld.elements; pour.pan = ((w.b.pos.x - cam.position.x) * m[0] + (w.b.pos.z - cam.position.z) * m[2]) / Math.max(w.d, 1) * .7; } if (near && U.wet.value < .6) { w.puff = (w.puff || 0) + dt * (PHONE ? 5 : 11) * w.run; while (w.puff > 1) { w.puff--; chute(w, v); dust(v.x + (Math.random() - .5) * .7, v.y - .35, v.z + (Math.random() - .5) * .7, (Math.random() - .5) * 1.2, .5 + Math.random() * .7, (Math.random() - .5) * 1.2, .05 + Math.random() * .05); } } }
}
const heapOf = (o, n) => { let b = o[n]; if (!b) { b = o[n] = body(n); b.size = new V(1, 1, 1); } for (const k in o) if (k !== n) o[k].hidden = true; b.hidden = false; return b; };
function hide(w, all) { w.tongue.hidden = true; if (all) w.b.hidden = true; for (const o of [w.heap, w.fall]) for (const k in o) o[k].hidden = true; }
function show(w, near, d) {
  const b = w.b; if (!near) return hide(w); b.hidden = false; const t = w.tongue; t.hidden = d > (PHONE ? 110 : 260); t.dirt = b.dirt; local(w, 0, PIVOT.y, PIVOT.z, t.pos);
  if (w.tow || w.of) { pinOf(w.tow || w.of, v1); v1.sub(t.pos); } else { tip(w, v1); v1.y = groundY(v1.x, v1.z, v1.y + 1) + .08; v1.sub(t.pos); } const L = v1.length() || 1; t.size.z = clamp(L / REACH, .6, 1.5); v1.divideScalar(L); t.quat.setFromUnitVectors(v2.set(0, 0, -1), v1); if (w.fresh) { t.fresh = b.fresh = true; w.fresh = false; }
  /* no roll about its own length: the plate at its end stays level */ v2.set(1, 0, 0).applyQuaternion(t.quat); const up = v.set(0, 1, 0).applyQuaternion(b.quat), s = Math.asin(clamp(v2.dot(up), -1, 1)); t.quat.multiply(q0.setFromAxisAngle(v.set(0, 0, 1), -s));
  if (w.bu >= 1) { const h = heapOf(w.heap, w.kind === 1 ? 'heapcorn' : 'heapwheat'), f = clamp(w.bu / HOLD, 0, 1), [X, Z, Y1, Y0] = w.box, y = .95 + (Y1 - 1.30) * Math.pow(f, .62), H = .14 + .62 * Math.sqrt(f), k = clamp((y + .27 * H - .98) / (Y0 - .98), .08, 1); /* the hopper narrows towards the door on the right */ h.size.set(.34 + (X - .36) * k, H, .50 + (Z - .52) * k); h.quat.copy(b.quat); local(w, .76 * (1 - k), y, 0, h.pos); if (w.show !== h) { h.fresh = true; w.show = h; } } else { for (const k in w.heap) w.heap[k].hidden = true; w.show = null; }
  if (w.run > .05 && d < (PHONE ? 90 : 200)) { const h = heapOf(w.fall, w.kind === 1 ? 'flowcorn' : 'flowwheat'), was = w.off; w.off = (w.off + U.dt.value * 2.4) % .21; if (w.off < was || w.run < .15) h.fresh = true; chute(w, h.pos).y -= w.off - .10; h.size.set(1.2 * w.run + .3, .35, 1.7 * w.run + .3); h.quat.copy(b.quat); } else for (const k in w.fall) w.fall[k].hidden = true;
}
// ---- together: which wagon, open gate, grain, bushels, and where it is and how it lies as seen from the tractor: eight numbers
const r3 = x => Math.round(x * 1e3) / 1e3;
export function tell(c) { const w = c.tow?.w; if (!w) return []; q0.copy(c.b.quat).invert(); v.subVectors(w.b.pos, c.b.pos).applyQuaternion(q0); q1.copy(q0).multiply(w.b.quat); if (q1.w < 0) q1.set(-q1.x, -q1.y, -q1.z, -q1.w); return [w.id | w.kind << 3 | (w.run > .1 ? 32 : 0), Math.round(w.bu), r3(v.x), r3(v.y), r3(v.z), r3(q1.x), r3(q1.y), r3(q1.z)]; }
export function heard(a) { if (a.length !== 8 || !a.every(Number.isFinite)) return null; const b = a[0] & 63, k = b >> 3 & 3; if (!k || Math.hypot(a[2], a[4]) > 9 || Math.abs(a[3]) > 4 || Math.hypot(a[5], a[6], a[7]) > 1.001) return null; return [b, clamp(a[1], 0, HOLD), a[2], a[3], a[4], a[5], a[6], a[7]]; }
const place = (c, a, w) => { const b = w.b; v.set(a[2], a[3], a[4]); q1.set(a[5], a[6], a[7], Math.sqrt(Math.max(0, 1 - a[5] ** 2 - a[6] ** 2 - a[7] ** 2))); w.rel ||= { p: v.clone(), q: q1.clone() }; const e = w.rel.new === false ? .18 : 1; w.rel.new = false; w.rel.p.lerp(v, e); w.rel.q.slerp(q1, e); const o = w.car; o.q.copy(c.b.quat).multiply(w.rel.q); v.copy(w.rel.p).applyQuaternion(c.b.quat).add(c.b.pos); o.p.copy(o.cg).applyQuaternion(o.q).add(v); return b; };
function told0(g, ghosts) {
  const a = g.rigIn; let w = wagons.find(w => w.of === g); if (!a || a.length !== 8) { if (w) { left(w); scrap(w); } return; } if (!M.get('gwagon')?.h || !M.get('gtongue')?.h || !M.get('heapcorn')?.h || !M.get('flowwheat')?.h) return fetch_(); const id = a[0] & 7;
  if (!w) { w = wagon(id, g.b.pos.x, g.b.pos.z, 0, a[1], a[0] >> 3 & 3, true); w.of = g; } for (const o of wagons) if (!o.ghost && o.id === id && !o.tow) o.gone = true; /* also when this game's own one is only put there later */
  const c = w.car; place(g, a, w); c.v.copy(g.v); c.w.copy(g.w); w.kind = a[0] >> 3 & 3; w.bu = a[1]; w.open = !!(a[0] & 32); c.sync(); const s = c.fwd * U.dt.value; for (const o of c.W) { o.a += s / o.r; o.om = c.fwd / o.r; } pinOf(g, v1); local(w, 0, PIVOT.y, PIVOT.z, v2); v1.sub(v2); w.phi = Math.atan2(v1.dot(c.r), v1.dot(c.f)); c.steer = w.phi; w.b.lit = g.b.lit & 15; w.b.hidden = g.b.hidden;
}
// they have let go of it, or are gone: the wagon of this game stands there now
function left(w) { const o = wagons.find(o => !o.ghost && o.id === w.id); if (!o || o.tow) return; o.gone = false; o.car.q.copy(w.car.q); o.car.p.copy(w.car.p); o.car.v.set(0, 0, 0); o.car.w.set(0, 0, 0); o.bu = w.bu; o.kind = w.kind; o.phi = w.phi; weigh(o.car, o.bu * KG[o.kind]); o.car.sync(); o.b.fresh = true; o.rest = o.still = 0; o.moved = true; }
function adopt(c, a) { const id = a[0] & 7, g = wagons.find(w => w.ghost && w.id === id); if (g) scrap(g); let w = wagons.find(w => w.id === id && !w.tow); if (!w) { if (!M.get('gwagon')?.h) return; w = wagon(id, c.b.pos.x, c.b.pos.z, 0, a[1], a[0] >> 3 & 3); } w.gone = false; w.bu = a[1]; w.kind = a[0] >> 3 & 3; w.rel = null; place(c, a, w); w.car.v.copy(c.v); w.car.w.set(0, 0, 0); weigh(w.car, w.bu * KG[w.kind]); w.car.sync(); w.b.fresh = true; hitch(c, w, true); }
let fetching = false; function fetch_() { if (fetching) return; fetching = true; (async () => { for (const n of NAMES) await loadModel(n); })().catch(() => {}).finally(() => { fetching = false; }); }
export const press = (x, z, yaw) => { const dx = -Math.sin(yaw), dz = -Math.cos(yaw); for (let l = -2.6; l <= 5; l += .7) for (let q = -1.5; q <= 1.6; q += .7) flatten(x + dx * l - dz * q, z + dz * l + dx * q, .6); };
export { nearest };
