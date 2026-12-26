// On-screen controls for a phone held in landscape: a floating stick under the left thumb, buttons under the right, and the free area to look around. Three sets: on foot, driving, flying.
// Every finger is tracked by its identifier, and each event is checked against the list of fingers really on the glass, so nothing can stay pressed.
import { clamp } from './core.js';
const $ = s => document.querySelector(s), svg = p => `<svg viewBox="0 0 24 24">${p}</svg>`;
const ICON = {
  pause: '<path d="M8.5 5.5v13M15.5 5.5v13"/>', view: '<path d="M3.5 8h4l1.6-2.5h5.8L16.5 8h4v10.5h-17z"/><circle cx="12" cy="13" r="3.3"/>', lights: '<path d="M11 6c-5 0-7.5 2.5-7.5 6S6 18 11 18c1.5-3.5 1.5-8.5 0-12zM15 7.5l5.5-1M15.5 12H21M15 16.5l5.5 1"/>',
  exit: '<path d="M13 4.5H5v15h8M10 12h10.5M17 8.5l3.5 3.5-3.5 3.5"/>', horn: '<path d="M4 10v4h3.5l7 4.5v-13L7.5 10zM17.5 9.5c1.2 1.5 1.2 3.5 0 5M20 7.5c2.2 2.7 2.2 6.3 0 9"/>', jump: '<path d="M12 19.5V5M6 11l6-6 6 6"/>', run: '<path d="M5 6l6 6-6 6M12.5 6l6 6-6 6"/>',
  hb: '<circle cx="12" cy="12" r="6"/><path d="M4 5.5c-2.5 4-2.5 9 0 13M20 5.5c2.5 4 2.5 9 0 13M12 8.8v4M12 15v.2"/>', flap: '<path d="M3 11c4-3.5 9-3.5 12-1.5L3 11zM15.5 10.5l5.5 5"/>'
};
const B = [   // name, sets it belongs to (f on foot, c car, p plane, d under a parachute, g disc golf, h behind a horse), class, content
  ['pause', 'fcpdgrh', 'sm', svg(ICON.pause)], ['view', 'cpdrh', 'sm', svg(ICON.view)], ['lights', 'cp', 'sm', svg(ICON.lights)], ['exit', 'cprh', 'sm', svg(ICON.exit)],
  ['chute', 'd', 'pill', '<span>Open the parachute</span>'], ['use', 'f', 'pill', '<span>Get in</span><b></b>'], ['jump', 'f', '', svg(ICON.jump)], ['run', 'f', '', svg(ICON.run)],
  ['gas', 'ch', 'pedal', '<i></i><span>Gas</span>'], ['brk', 'ch', 'pedal', '<i></i><span>Brake</span>'], ['hb', 'c', '', svg(ICON.hb)], ['horn', 'c', 'sm', svg(ICON.horn)], ['fsd', 'c', 'pill', '<span>FSD</span>'], ['reset', 'c', 'pill', '<span>Set upright</span>'],
  ['lever', 'p', 'lever', '<i></i><span>Power</span><b></b>'], ['rud', 'p', 'rud', '<i></i><span>Rudder</span>'], ['flaps', 'p', '', svg(ICON.flap) + '<span>0°</span>'], ['wbrk', 'p', '', svg(ICON.hb) + '<span>Brakes</span>'], ['throw', 'g', '', '<span>Throw</span>'], ['disc', 'g', 'pill', '<span>Driver</span>'], ['quit', 'g', 'pill', '<span>Stop playing</span>'], ['gear', 'p', 'pill', '<span>Gear up</span>'], ['smoke', 'p', 'pill', '<span>Smoke</span>'], ['nos', 'c', '', '<i></i><span>Nitrous</span>'], ['work', 'c', 'pill', '<span>Harvest</span>'], ['unload', 'c', 'pill', '<span>Unload</span>'], ['pit', 'cfh', 'pill', '<span>Start</span>'], ['pitq', 'cf', 'pill', '<span>Leave</span>'],
];
export const T = { steer: 0, thr: 0, brk: 0, hb: 0, horn: 0, wbrk: 0, throw: 0, nos: 0, lean: 0, mx: 0, my: 0, run: false, look: false, yaw: 0, lever: null };
const F = new Map(), el = {}, last = {}; let root, base, knob, cb, set = '', gas = 0, brk = 0, runLock = false;
const HOLD = new Set(['throw', 'hb', 'horn', 'wbrk', 'nos']), LIFT = new Set(['disc', 'quit', 'fsd', 'work', 'unload', 'gear', 'smoke', 'pit', 'pitq', 'use', 'exit', 'reset', 'view', 'lights', 'pause']);      // held down; done when the finger lifts, and a drag that starts there only looks around
const RX = { h: 80, g: 60, f: 58, c: 80, p: 66, d: 60 };
export function initTouch(callbacks) {
  cb = callbacks; root = document.createElement('div'); root.id = 'touch'; root.innerHTML = '<div id="base"><i></i></div>' + B.map(([n, s, c, h]) => `<div class="tb ${c}" id="t-${n}" data-b="${n}">${h}</div>`).join(''); $('#hud').after(root); base = $('#base'); knob = base.firstChild; for (const [n] of B) el[n] = $('#t-' + n);
  const o = { passive: false, capture: true }; for (const t of ['touchstart', 'touchmove', 'touchend', 'touchcancel']) addEventListener(t, e => on(t, e), o);
  for (const t of ['gesturestart', 'gesturechange', 'contextmenu', 'selectstart', 'dblclick']) document.addEventListener(t, e => { if (!e.target.closest?.('input')) e.preventDefault(); }, { passive: false }); addEventListener('blur', release);
}
export function release() { F.clear(); gas = brk = 0; runLock = false; T.steer = T.thr = T.brk = T.hb = T.horn = T.wbrk = T.throw = T.nos = T.lean = T.mx = T.my = T.yaw = 0; T.run = T.look = false; T.lever = null; if (root) { for (const [n] of B) mark(n, false); rest(); } }
const mark = (n, v) => el[n].classList.toggle('dn', v), rest = () => { base.style.transform = ''; knob.style.transform = ''; base.classList.remove('dn'); };
function pick(x, y) { let b = null, bd = 20; for (const [n, s] of B) { if (!s.includes(set) || el[n].hidden) continue; const r = el[n].getBoundingClientRect(), d = Math.hypot(Math.max(r.left - x, 0, x - r.right), Math.max(r.top - y, 0, y - r.bottom)); if (d < bd) { bd = d; b = n; } } return b; }
function on(type, e) {
  // the corner map: no click comes from a tap while another finger is down (the thumb on the stick), so the lifted finger opens it
  if (e.target.id === 'map') { if (type === 'touchend' && cb.playing()) { const t = e.changedTouches[0], r = e.target.getBoundingClientRect(); if (e.cancelable) e.preventDefault(); if (t.clientX > r.left - 12 && t.clientX < r.right + 12 && t.clientY > r.top - 12 && t.clientY < r.bottom + 12) cb.act('map'); } return; }
  if (e.target.closest?.('.ui')) return;                          // menus and the title are ordinary buttons
  if (e.cancelable) e.preventDefault(); const live = new Set([...e.touches].map(t => t.identifier)); for (const id of [...F.keys()]) if (!live.has(id)) up(id, type === 'touchend'); if (type === 'touchend' || type === 'touchcancel') return;
  
  if (!cb.playing()) return; for (const t of e.changedTouches) type === 'touchstart' ? press(t) : drag(t);
}
function press(t) {
  const x = t.clientX, y = t.clientY, fresh = cb.used(), b = fresh ? null : pick(x, y), f = { x, y, x0: x, y0: y, k: 'look', b }; F.set(t.identifier, f);      // the touch that brings the controls back presses nothing it could not see
  if (b) { f.k = b === 'gas' || b === 'brk' ? 'pedal' : b === 'lever' || b === 'rud' ? b : 'btn'; if (b === 'lever') f.v = cb.power(); mark(b, true); if (f.k === 'btn') { if (b === 'run') runLock = !runLock; else if (!HOLD.has(b) && !LIFT.has(b)) cb.act(b === 'chute' ? 'jump' : b); } }
  else if (x < innerWidth * .45 && ![...F.values()].some(q => q.k === 'stick')) { f.k = 'stick'; base.classList.add('dn'); }
  sum();
}
function drag(t) { const f = F.get(t.identifier); if (!f) return; const x = t.clientX, y = t.clientY; if (LIFT.has(f.b) && Math.hypot(x - f.x0, y - f.y0) > 14) { mark(f.b, false); f.k = 'look'; f.b = null; } if (f.k === 'look') cb.look(x - f.x, y - f.y); f.x = x; f.y = y; if (f.k === 'pedal') { const a = el.gas.getBoundingClientRect(), b = el.brk.getBoundingClientRect(), n = x > (a.left + b.right) / 2 ? 'gas' : 'brk'; if (n !== f.b) { mark(f.b, false); mark(n, true); f.b = n; f.y0 = y; } } sum(); }
function up(id, tap) { const f = F.get(id); if (!f) return; F.delete(id); if (f.b && ![...F.values()].some(q => q.b === f.b)) mark(f.b, false); if (f.k === 'stick') { rest(); if (set === 'f') runLock = false; } sum(); if (tap && LIFT.has(f.b)) cb.act({ disc: 'view', quit: 'use' }[f.b] || f.b); }
// fingers to analog values
function sum() {
  let sx = 0, sy = 0, st = null; T.hb = T.horn = T.wbrk = T.throw = T.nos = T.lean = T.yaw = gas = brk = 0; T.look = false; T.lever = null;
  for (const f of F.values()) {
    if (f.k === 'look') T.look = true; else if (f.k === 'btn') { if (f.b in T && f.b !== 'run') T[f.b] = 1; } else if (f.k === 'pedal') { if (f.b === 'gas') gas = Math.max(gas, clamp(1 - (f.y - f.y0 - 12) / 80, .3, 1)); else brk = 1; }   // sliding down eases the gas
    else if (f.k === 'lever') T.lever = clamp(f.v + (f.y0 - f.y) / (el.lever.clientHeight - 56), 0, 1); else if (f.k === 'rud') T.yaw = clamp((f.x - f.x0) / 55, -1, 1); else if (f.k === 'stick') st = f;
  }
  T.run = runLock; if (st) { if (set === 'c') { const d = st.y - st.y0; if (d < 0) st.y0 = st.y; else if (d > 90) st.y0 = st.y - 90; if (leans) T.lean = clamp((d - 22) / 48, 0, 1); }      /* a thumb pulled down is the stick pulled back: a quad stands up */
    const R = RX[set] || 60, one = set === 'c' || set === 'h'; let dx = st.x - st.x0, dy = one ? 0 : st.y - st.y0; const l = Math.hypot(dx, dy), far = l > R * 1.45; if (l > R * (set === 'f' ? 1.7 : 1.15)) { const k = 1 - R * (set === 'f' ? 1.7 : 1.15) / l; st.x0 += dx * k; st.y0 += dy * k; dx = st.x - st.x0; dy = one ? 0 : st.y - st.y0; }   // the centre follows a thumb that wanders off
    const m = Math.hypot(dx, dy), v = clamp((m - 5) / (R - 5), 0, 1); sx = m ? dx / m * v : 0; sy = m ? dy / m * v : 0; if (set === 'f' && far) T.run = true; const s = Math.min(1, R / (m || 1)); base.style.transform = `translate(${st.x0 - home[0]}px,${(one ? st.y0 : st.y0) - home[1]}px)`; knob.style.transform = `translate(${dx * s}px,${dy * s + T.lean * 20}px)`;
  }
  T.mx = sx; T.my = sy; T.steer = Math.sign(sx) * (.3 * Math.abs(sx) + .7 * sx * sx); el.rud.firstChild.style.transform = `translateX(${T.yaw * 38}px)`;
}
let leans = false, home = [0, 0]; const measure = () => { const t = base.style.transform; base.style.transform = 'none'; const r = base.getBoundingClientRect(); home = [r.left + r.width / 2, r.top + r.height / 2]; base.style.transform = t; };
export function relayout() { if (root && set) { release(); measure(); } }
const put = (n, k, v) => { const id = n + k; if (last[id] === v) return; last[id] = v; if (k === 'hidden') { el[n].hidden = v; if (v) for (const [i, f] of F) if (f.b === n) up(i); } else if (k === 'on') el[n].classList.toggle('on', v); else if (k === 'p') el[n].style.setProperty('--p', v); else el[n].querySelector(k).textContent = v; };
// once a frame: which set, what applies now, and the pedals' travel
export function showTouch(dt, s) {
  if (!root) return; if (s.set !== set) { for (const [i, f] of [...F]) if (f.k !== 'stick') { if (f.b) mark(f.b, false); F.delete(i); } else if (set !== 'g' || s.set !== 'f') { f.x0 = f.x; f.y0 = f.y; } /* walking off puts the rod away: the thumb keeps walking */ runLock = false; set = s.set; root.dataset.set = set; for (const [n, q] of B) el[n].classList.toggle('in', q.includes(set)); measure(); sum(); }
  T.thr += clamp(gas - T.thr, -dt * 9, dt * 5); T.brk += clamp(brk - T.brk, -dt * 10, dt * 5);
  if (set === 'f') { const on = [...F.values()].some(f => f.b === 'use'); if (!on) put('use', 'hidden', !s.near); if (s.near && !on) { put('use', 'span', s.near.verb); put('use', 'b', s.near.name); } put('run', 'on', T.run); }
  else if (set === 'g' && s.fish) { const q = s.fish, show = q.phase === 'show', busy = show || q.phase === 'fly' || q.phase === 'free' || q.phase === 'lost'; put('throw', 'hidden', busy && !show); put('throw', 'span', q.label); put('disc', 'hidden', busy || q.phase === 'fight'); put('disc', 'span', q.list ? 'Close list' : 'My best'); put('quit', 'hidden', busy); put('quit', 'span', 'Put rod away'); }
  else if (set === 'g') { put('throw', 'span', 'Throw'); const q = s.golf, aim = q.phase === 'aim'; put('throw', 'hidden', !aim); put('disc', 'hidden', !aim); put('quit', 'hidden', !aim && q.phase !== 'card'); put('quit', 'span', aim ? 'Stop playing' : 'Done'); if (aim) put('disc', 'span', ['Driver', 'Midrange', 'Putter'][q.disc]); }
  else if (set === 'd') put('chute', 'hidden', s.open);
  else if (set === 'r') put('exit', 'hidden', false); else if (set === 'h') { put('exit', 'hidden', false); put('gas', 'span', 'Urge'); put('brk', 'span', 'Hold'); put('gas', 'p', T.thr.toFixed(2)); put('brk', 'p', T.brk.toFixed(2)); put('pit', 'hidden', !s.race.go); if (s.race.go) put('pit', 'span', s.race.go); } else { put('exit', 'hidden', !s.exit); put('lights', 'on', s.lights); put('lights', 'hidden', !!s.pad); }
  if (set === 'c') { leans = s.lean; put('nos', 'hidden', s.nos == null); if (s.nos != null) put('nos', 'p', s.nos.toFixed(2)); const w = s.pad; put('horn', 'hidden', !!w); put('gas', 'span', w ? 'Paddle' : 'Gas'); put('hb', 'on', !!w?.bail); put('fsd', 'span', w ? 'Fish' : 'FSD'); { const q = s.cut; put('work', 'hidden', !q); put('unload', 'hidden', !q); if (q) { put('work', 'span', q[0]); put('unload', 'span', q[1]); put('work', 'on', q[2]); put('unload', 'on', q[3]); } } put('fsd', 'hidden', w ? !w.fish : !s.fsd); put('fsd', 'on', s.fsd === 2); put('gas', 'p', T.thr.toFixed(2)); put('brk', 'p', T.brk.toFixed(2)); put('brk', 'span', w ? 'Back' : s.rev ? 'Reverse' : 'Brake'); put('reset', 'hidden', !s.tipped); put('reset', 'span', w ? 'To midstream' : s.stuck ? 'Back to road' : 'Set upright'); }
  if (set === 'c' || set === 'f') { const q = s.pit; put('pit', 'hidden', !q?.[0]); put('pitq', 'hidden', !q?.[1]); if (q?.[0]) put('pit', 'span', q[0]); if (q?.[1]) put('pitq', 'span', q[1]); }
  if (set === 'p') { put('lever', 'p', s.power.toFixed(3)); put('lever', 'b', Math.round(s.power * 100) + '%'); put('flaps', 'span', `Flaps ${s.flap * 40}°`); put('flaps', 'on', s.flap > 0); put('wbrk', 'hidden', !s.ground && !s.jet); put('wbrk', 'span', s.ground ? 'Brakes' : 'Airbrake'); put('gear', 'hidden', !s.jet || s.ground && !s.gearUp); put('gear', 'span', s.gearUp ? 'Gear down' : 'Gear up'); put('smoke', 'hidden', !s.jet); put('smoke', 'on', s.smoke); }
}
