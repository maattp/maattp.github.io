// Playing together. Everyone drives their own vehicle with the full physics and tells the others where it is, 15 times a second, through a room of the site's worker (/sf/*: a relay that passes "rtc" messages from one player to another as they are).
// The room's host (whoever is in it longest) sets the clock and the weather. Of players near each other the first in the list runs the traffic, and the others' games show the same cars.
import * as Cut from './harvest.js'; import * as Paddle from './paddle.js'; import { THREE, S, U, Q, clamp, LESS, PHONE } from './core.js';
import { N } from './link.js';
import { Body, loadModel, M } from './cars.js';
import { Car, SPEC, overlap, bump, groundY } from './physics.js';
import { ENGINE } from './engines.js';
import { W } from './weather.js';
import { R } from './roads.js';
import * as Tr from './traffic.js';
import * as Folk from './folk.js';
import { canopy, spread, jumpOut, highUp } from './parachute.js'; import { inEdge } from './core.js'; import { P, say, goTo, viewSize, pause, Big, add } from './play.js'; import { redraw } from './bigmap.js'; import * as Pit from './pit.js'; import * as Races from './races.js';
const API = /^(localhost|127\.0\.0\.1)$/.test(location.hostname) && Q.get('api') || 'https://cloudflare-backend.maattp.workers.dev', PROTO = 'hanover-net1', RATE = 1 / 15, v3 = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), t1 = v3(), t2 = v3(), q1 = new THREE.Quaternion(), PIO = Math.PI;
const get = k => { try { return localStorage.getItem(k) || ''; } catch { return ''; } }, put = (k, v) => { try { localStorage.setItem(k, v); } catch { /* private mode */ } }, clean = s => String(s ?? '').replace(/[<>&"'`]/g, '').trim().slice(0, 12), now = () => performance.now();
const COLOR = ['#7cc4ff', '#ffb35c', '#9be38a', '#ff8fa3', '#cfa8ff', '#ffe27a', '#7fe3d4', '#e0e0e0'];
export const Z = { ws: null, code: '', id: -1, host: false, state: 'off', peers: new Map(), rtt: 80, tries: 0, cid: 0, sent: 0, got: 0 };      // state: off, joining, on, again, gone
let el = null, tags = null, sendT = 0, trafT = 0, lastCar = null, left = null, wasPaused = false, renewed = 0, readied = 0, pongAt = 0, timer = 0, tod = null, sig = null, weather = '', retry = 0, held = false;
// ---- the room
const wsBase = API.replace(/^http/, 'ws');
export async function start() { status('joining', 'Opening a room'); try { const r = await fetch(API + '/sf/rooms', { method: 'POST' }); if (!r.ok) throw 0; const { code } = await r.json(); join(code); } catch { status('off', 'Could not reach the server. Check your connection and try again.'); } }
export function join(code) {
  code = String(code || '').toUpperCase().replace(/[^A-Z0-9]/g, ''); if (code.length !== 5) return status('off', 'A room code has five letters or digits.'); hangUp(); Z.code = code; status(Z.tries ? 'again' : 'joining', Z.tries ? 'Connection lost. Trying again' : 'Joining ' + code);
  let ws, open = false; try { ws = Z.ws = new WebSocket(`${wsBase}/sf/rooms/${code}/ws`); } catch { return lost(false); }
  const late = setTimeout(() => { if (Z.ws === ws && Z.id < 0) ws.close(); }, 9000);
  ws.onopen = () => { open = true; pongAt = now(); ws.send(JSON.stringify({ t: 'hello', name: clean(get('hanover-name')) || 'Player', ver: PROTO })); };
  ws.onmessage = e => { if (Z.ws !== ws) return; pongAt = now(); if (e.data === 'pong') return; let m; try { m = JSON.parse(e.data); } catch { return; } try { hear(m); } catch (err) { console.warn('net: ' + err.message); } };
  ws.onclose = e => { clearTimeout(late); if (Z.ws !== ws) return; Z.ws = null; if (e.code === 1008) { const r = e.reason; quiet(); status('off', r === 'room full' ? 'That room is full.' : r === 'version mismatch' ? 'You have different versions of the game. Both of you: reload it, then join again.' : 'The room did not let you in. Try again.'); } else if (e.code === 1001 && Z.peers.size < 1 && open) { quiet(); status('off', 'The room closed because nobody joined for 45 minutes. Start a new one.'); } else lost(open); };
}
// gone without saying so: a phone that slept, a tunnel. The room lives as long as one player is in it
async function lost() {
  Z.id = -1; clearTimeout(retry); if (Z.state === 'off') return; const code = Z.code; let there = null; try { const r = await fetch(`${API}/sf/rooms/${code}`); if (r.ok) there = (await r.json()).exists; else if (r.status === 400) there = false; } catch { /* no network yet */ } if (Z.code !== code || Z.ws || Z.state === 'off') return;
  if (there === false) { quiet(); return status('off', Z.tries || Z.was === code ? 'That room is gone: everyone left it. Start a new one.' : 'There is no room ' + code + '. Check the code.'); } if (++Z.tries > 40) { quiet(); return status('off', 'No connection to the room.'); }
  status('again', 'Connection lost. Trying again'); retry = setTimeout(() => { if (!document.hidden) join(code); }, Math.min(8000, 500 * 1.6 ** Z.tries));
}
export const me = () => Z.id;
const hangUp = () => { clearTimeout(retry); const w = Z.ws; Z.ws = null; Z.id = -1; try { w?.close(); } catch { /* closing */ } };
function quiet() { hangUp(); Z.tries = 0; Z.host = false; if (N.ride) alight(); for (const id of [...Z.peers.keys()]) drop(id); N.on = N.follow = false; N.ghosts.length = N.feet.length = N.snd.length = 0; N.plane = null; N.horn = 0; comeBack(true); if (held) S.holdWeather = held = false; tod = null; if (tags) tags.textContent = ''; }
export function leave() { quiet(); Z.was = ''; status('off', ''); }
const tell = (to, d) => { const w = Z.ws; if (w?.readyState !== 1 || w.bufferedAmount > 65536) return; w.send(JSON.stringify({ t: 'rtc', to, d })); Z.sent++; }, all = d => { for (const id of Z.peers.keys()) tell(id, d); }; export { all as toAll };
function hear(m) {
  if (m.t === 'welcome') { Z.id = m.id; Z.host = !!m.host; Z.was = Z.code; Z.tries = 0; put('hanover-room', Z.code); N.on = true; if (!sig) { sig = { v: U.time.value, at: Date.now() }; N.sig = () => sig.v + (Date.now() - sig.at) / 1000; } sendT = 0; renewed = 0; readied = 0; weather = W.now; tod = { v: S.tod, at: Date.now() }; lastCar = undefined; status('on', ''); beat(); return; }
  if (m.t === 'roster') return roster(m.players || []);
  if (m.t === 'peer-left' || m.t === 'host-left') { const id = m.t === 'peer-left' ? m.id : [...Z.peers.values()].find(p => p.host)?.id; if (id != null) { const p = Z.peers.get(id); Z.left = id; if (p) { drop(id); if (P.on) say(p.name + ' left'); show(); } } return; }
  if (m.t === 'pp') { const r = now() - m.ts; if (r > 0 && r < 5000) Z.rtt = Z.rtt * .7 + r * .3; return; }
  if (m.t === 'rtc') { const p = Z.peers.get(m.from); if (p && m.d) { Z.got++; if (m.d.k === 's') placed(p, m.d); else if (m.d.k === 't') cars(p, m.d); else if (m.d.k === 'w') sky0(p, m.d); else if (m.d.k === 'p') Pit.hear(p, m.from, m.d); else if (m.d.k === 'r') Races.hear(p, m.from, m.d); } }
}
function roster(L) {
  const ids = new Set(), old = Z.left; let fresh = false; Z.host = false; Z.left = null; for (const q of L) { if (q.id === old && old !== Z.id) continue;      // the list that follows a goodbye still names the one who went
    if (q.id === Z.id) { Z.host = !!q.host; if (!q.ready && !q.host && now() - readied > 500) { readied = now(); Z.ws?.send('{"t":"ready","ready":true}'); } continue; } ids.add(q.id); let p = Z.peers.get(q.id); const name = clean(q.name) || 'Player'; if (p && p.name !== name) { drop(q.id); p = null; } if (!p) { p = { id: q.id, name, off: null, at: now(), s: null, car: null, color: COLOR[q.id % COLOR.length], gone: new Set(), map: new Map() }; Z.peers.set(q.id, p); fresh = true; if (P.on) say(name + ' is here'); } p.host = !!q.host; p.ready = !!q.ready; }
  for (const [id, p] of Z.peers) if (!ids.has(id)) { drop(id); if (P.on) say(p.name + ' left'); }
  if (Z.host) { if (held) S.holdWeather = held = false; if (fresh) { sky(); lastCar = undefined; } } else if (!held) S.holdWeather = held = true; sendT = 0; renew(); show();
}
function drop(id) { const p = Z.peers.get(id); if (!p) return; Z.peers.delete(id); Pit.gone(id); if (p.car) scrap(p); if (p.body) p.body = Folk.standIn(p.body, null); p.chute?.free(); p.tag?.remove(); for (const d of p.map.values()) d.nid = 0; if (N.lead0 === id) { N.follow = false; N.lead0 = -1; } }
// the worker closes a room 45 minutes after the last "start", which is meant for a race: the host asks for one now and then and ends it at once
function renew() { if (!Z.host || !Z.peers.size || now() - renewed < 720000 && renewed || Z.ws?.readyState !== 1 || [...Z.peers.values()].some(p => !p.ready)) return; renewed = now(); Z.ws.send('{"t":"start","seed":0,"laps":0}'); Z.ws.send('{"t":"end"}'); }
// ---- clock, weather, traffic lights
export function sky(mine) { if (!N.on) return; if (mine) tod = { v: S.tod, at: Date.now() }; weather = W.now; all({ k: 'w', set: mine ? 1 : 0, tod: +todNow().toFixed(4), w: W.now, dy: S.day, ...(W.storm ? { st: [W.storm.x, W.storm.z, +W.storm.age.toFixed(2), W.storm.seed] } : {}), sig: N.sig ? +(N.sig() % 56000).toFixed(2) : 0 }); }
const todNow = () => tod ? (tod.v + (Date.now() - tod.at) / 180000) % 24 : S.tod;
// a storm as another player tells of it: where it was called, how old it is, its seed
const stormOf = a => Array.isArray(a) && a.length === 4 && a.every(num) && Math.abs(a[0]) < 4e4 && Math.abs(a[1]) < 4e4 && a[2] >= 0 && a[2] < 900 && a[3] >= 0 && a[3] < 1e6 ? { x: a[0], z: a[1], age: a[2], seed: a[3] | 0 } : null;
function sky0(p, d) { if (!d.set && !p.host) return; if (num(d.tod)) tod = { v: ((d.tod % 24) + 24) % 24, at: Date.now() }; if (d.w === 'storm') { const st = stormOf(d.st); if (st && st.seed !== W.storm?.seed) W.set('storm', st); else if (st && Math.abs(st.age - W.storm.age) > .15) W.storm.age = st.age; } else if (typeof d.w === 'string' && ['fair', 'clear', 'broken', 'overcast', 'rain'].includes(d.w) && d.w !== W.now) W.set(d.w); if (Number.isInteger(d.dy) && d.dy >= 0 && d.dy < 7) { S.day = d.dy; S.dayFix = true; } weather = W.now; if (num(d.sig) && !d.set) sig = { v: d.sig, at: Date.now() }; }
// ---- what is sent
const num = Number.isFinite, r2 = x => Math.round(x * 100) / 100, r4 = x => Math.round(x * 1e4) / 1e4;
const pack = (c, me) => [Z.cid, c.h.n, c.b.color.getHex(), r2(c.p.x), r2(c.p.y), r2(c.p.z), r4(c.q.x), r4(c.q.y), r4(c.q.z), r4(c.q.w), r2(c.v.x), r2(c.v.y), r2(c.v.z), r4(c.w.y), r4(c.b.steer), c.b.lit, c.on | 0, ...c.b.sus.map(r2), r2(c.jet ? c.b.prop : c.b.rps), r2(c.jet ? c.b.spin : 0), r2(c.plane ? c.power || 0 : c.load || 0), c.surf | 0, r2(c.b.dirt), me ? 1 : 0, ...(c.h.paddle ? Paddle.C.mod?.tell(c) || [] : Cut.tell(c))];
function mine() {
  const c = P.car, o = c || Paddle.held(); if (o !== lastCar) { if (o) { if (!(o.h.paddle && o === left)) Z.cid++; left = o; } lastCar = o; } if (left && left !== c && (!Tr.loose.includes(left) || left.b.dead)) left = null; const a = c || left;
  return { k: 's', t: Math.round(now()), l: Math.round(Z.rtt / 2), m: c ? 1 : N.ride ? 2 : P.air ? 3 : 0, z: P.paused ? 1 : 0, p: [r2(P.pos.x), r2(P.pos.y), r2(P.pos.z), r2(c || N.ride ? 0 : P.air?.open ? P.air.yaw : P.yaw), r2(c || N.ride ? 0 : Math.hypot(P.v.x, P.v.z))], c: a ? pack(a, !!c) : 0, a: P.air ? [P.air.open ? 1 : 0, r2(P.air.k), r2(P.air.bank), r2(P.air.surge), ['cessna', 'piper', 'tutor'].indexOf(P.air.n)] : 0, h: c && P.honk ? 1 : 0, r: N.ride ? N.ride.peer.id : -1, f: N.follow ? N.lead0 : -1 };
}
function beat() {      // once a second also while the game rests: the room has to know that one is still there
  clearInterval(timer); let n = 0; timer = setInterval(() => { if (Z.state === 'off') return clearInterval(timer); n++; if (Z.ws?.readyState === 1) { if (P.paused || !P.on) { all(mine()); if (P.on) for (const p of Z.peers.values()) lead(p); } if (n % 5 === 1) Z.ws.send(JSON.stringify({ t: 'pp', ts: now() })); if (n % 10 === 5 && Z.host) sky(); if (now() - pongAt > 14000) Z.ws.close(); renew(); } if (el?.classList.contains('on')) show(); if (Big.open) redraw(); }, 1000);
}
addEventListener('visibilitychange', () => { if (!document.hidden && Z.state === 'again') { Z.tries = 0; clearTimeout(retry); join(Z.code); } });
// ---- what arrives
function placed(p, d) {
  if (!num(d.t) || !Array.isArray(d.p) || d.p.length < 5 || !d.p.every(num)) return; const t = now(), o = t - d.t; p.off = p.off == null || o < p.off || o > p.off + 3000 ? o : p.off + Math.min(.4, o - p.off); p.lag = clamp((num(d.l) ? d.l : 40) + Z.rtt / 2, 5, 400); p.at = t; p.when = d.t + p.off - p.lag; p.s = d;
  const c = Array.isArray(d.c) && d.c.length >= 27 && Object.hasOwn(SPEC, d.c[1]) && d.c.every((x, i) => i === 1 || num(x)) ? d.c : null; p.c = c; if (!c) { if (p.car) scrap(p); return; } if (p.taken === c[0]) { if (p.car) scrap(p); return; } if (p.car?.cid === c[0] && p.car.kind === c[1] || p.wait === c[0]) return;
  if (p.car) scrap(p); const first = p.cid !== c[0]; p.wait = p.cid = c[0]; const n = LESS && !M.get(c[1])?.h && !/^(cessna|piper|tutor|canoe)$/.test(c[1]) ? 'corolla' : c[1];
  loadModel(n).then(m => { if (p.wait !== c[0] || !Z.peers.has(p.id)) return; p.wait = null; const b = new Body(n, c[2]); b.pos.set(c[3], 0, c[5]); const g = new Car(b, m.h, 0); g.kind = c[1]; g.cid = c[0]; g.peer = p; g.ghost = true; g.solid = false; g.fresh = true; p.car = g; for (const w of g.W) { w.n = w.st; w.skid = 0; } p.snd = { b, v: 0, a: 0, name: n, big: g.s.m > 5000 }; steer(p, 0, true); if (first && (c[26] || g.h.paddle && (c[27] === 1 || c[27] === 2))) took(g); N.ghosts.push(g); }).catch(() => { p.wait = null; });
}
// Someone got into a vehicle that also stands, or drives, in this game: there is only one of it
function took(g) {
  const at = b => Math.hypot(b.pos.x - g.b.pos.x, b.pos.z - g.b.pos.z);
  for (let i = Tr.loose.length - 1; i >= 0; i--) { const c = Tr.loose[i]; if (c === g || at(c.b) > 1.8) continue; Tr.loose.splice(i, 1); g.stand = c.stand; if (c.keep) away.push({ n: c.h.n, color: c.b.color.getHex(), at: c.stand || [c.b.pos.x, c.b.pos.z, Math.atan2(-c.f.x, -c.f.z)], stand: c.stand, home: P.home === c, peer: g.peer, cid: g.cid }); c.b.free(); if (left === c) left = null; if (P.home === c) P.home = Tr.loose.find(o => o.keep && !o.plane) || null; }
  for (const [k, q] of Tr.parked) if (q && at(q.b) < 1.8) { q.b.free(); Tr.parked.set(k, null); }
  for (let i = Tr.cars.length - 1; i >= 0; i--) { const d = Tr.cars[i]; if (!d.crash && at(d.b) < 4) { if (d.nid) gone(d); d.b.free(); Tr.cars.splice(i, 1); } }
}
// it stands where it was again once its driver has left it for another, or has gone, and nobody is there to see it come
const away = []; function comeBack(now1) {
  for (let i = away.length - 1; i >= 0; i--) { const o = away[i], [x, z, yaw] = o.at; if (!now1 && (Z.peers.get(o.peer.id) === o.peer && o.peer.cid === o.cid && o.peer.c || Math.hypot(x - P.pos.x, z - P.pos.z) < 320)) continue; if ([...Tr.loose, ...N.ghosts, ...(P.car ? [P.car] : [])].some(c => Math.hypot(c.p.x - x, c.p.z - z) < 7)) { if (now1) away.splice(i, 1); continue; } away.splice(i, 1); const c = add(o.n, x, z, yaw, o.color); c.keep = true; c.stand = o.stand; if (o.home && !P.home) P.home = c; }
}
function scrap(p) { const g = p.car, i = N.ghosts.indexOf(g); if (N.ride === g) alight(); if (i >= 0) N.ghosts.splice(i, 1); g.b.free(); p.car = null; }
// where a vehicle is now, from where it was a moment ago: on along its speed and its turn. What was guessed wrong is taken back softly
function steer(p, dt, snap) {
  const g = p.car, c = p.c; if (!g || !c) return; const age = clamp((now() - p.when) / 1000, 0, .45), a = p.s.z ? 0 : age, yr = c[13], v = t1.set(c[10], c[11], c[12]), h = yr * a / 2, vx = v.x * Math.cos(h) + v.z * Math.sin(h), vz = v.z * Math.cos(h) - v.x * Math.sin(h); t2.set(c[3] + vx * a, c[4] + (g.plane || c[16] < 1 ? v.y * a : v.y * a * .8), c[5] + vz * a);
  q1.set(c[6], c[7], c[8], c[9]).normalize(); if (!(q1.lengthSq() > .5)) q1.set(0, 0, 0, 1); q1.premultiply(steer.y.setFromAxisAngle(steer.up, yr * a));
  const still = !!p.s.z || age >= .45; g.v.copy(still ? steer.o : v); if (snap || g.p.distanceToSquared(t2) > 200) { g.p.copy(t2); g.q.copy(q1); g.b.fresh = true; } else { g.p.addScaledVector(g.v, dt); const k = 1 - Math.exp(-dt * 9); g.p.lerp(t2, k); g.q.slerp(q1, 1 - Math.exp(-dt * 11)); }
  const b = g.b; b.quat.copy(g.q); b.pos.copy(t1.copy(g.cg).negate().applyQuaternion(g.q)).add(g.p); g.f.set(0, 0, -1).applyQuaternion(g.q); g.u.set(0, 1, 0).applyQuaternion(g.q); g.r.set(1, 0, 0).applyQuaternion(g.q); g.fwd = g.v.dot(g.f); g.w.set(0, still ? 0 : yr, 0); if (!g.h.paddle) { const tail = c.slice(27), r = Cut.heard(tail, g); g.rigIn = r || (g.rigIn?.length > 5 && (!tail.length || tail[0] === -77) ? null : g.rigIn); } if (g.h.paddle) Paddle.C.mod?.heard(g, c); g.on = c[16]; g.surf = c[24]; g.power = g.load = c[23]; b.dirt = clamp(c[25], 0, 1); b.lit = c[15] & 63; b.driver = !!c[26]; g.hit = 0; g.rest = 0;
  const e = 1 - Math.exp(-dt * 14); b.steer = snap ? c[14] : b.steer + (c[14] - b.steer) * e; for (let i = 0; i < 4; i++) b.sus[i] = snap ? c[17 + i] : b.sus[i] + (c[17 + i] - b.sus[i]) * e; if (g.jet) { b.prop = c[21]; b.spin = c[22]; } else if (g.plane) { b.rps = c[21]; b.prop = (b.prop + c[21] * 20 * dt * 6.2832) % 6.2832; } else { b.spin -= g.fwd * dt; if (g.quad) b.rps = clamp(c[21] || 0, 0, 1); b.prop = (b.prop + (c[21] || 0) * 20 * dt * 6.2832) % 6.2832; } for (const w of g.W) w.om = g.fwd / w.r;
  g.who = c[26] ? p.name : ''; const s = p.snd, v1 = Math.hypot(g.v.x, g.v.z); s.a = dt ? s.a + ((v1 - s.v) / dt - s.a) * Math.min(1, dt * 5) : 0; s.v = v1;
}
steer.y = new THREE.Quaternion(); steer.up = v3(0, 1, 0); steer.o = v3();
// ---- once a picture, before the driving
export function step(dt) {
  if (Z.state !== 'on' && Z.state !== 'again') return; S.tod = todNow(); if (Z.host && W.now !== weather) sky(); const t = now(); N.feet.length = N.snd.length = 0; N.horn = 0; N.plane = null; let first = Z.id, fd = 0;
  for (const p of Z.peers.values()) {
    const s = p.s; p.lost = !s || t - p.at > 8000; if (!s) continue; const x = p.car && s.m === 1 ? p.car.b.pos.x : s.p[0], z = p.car && s.m === 1 ? p.car.b.pos.z : s.p[2], d = Math.hypot(x - P.pos.x, z - P.pos.z); p.d = d; if (p.car) { steer(p, dt); p.car.b.hidden = p.lost && p.car !== N.ride; }
    if (!p.lost && !s.z && p.id < first && d < (N.lead0 === p.id ? 850 : 600) && t - p.at < 2500 && !P.air && !(P.car?.plane && P.car.on < 1) && s.m !== 3) { first = p.id; fd = d; }
    // on foot: seen from close by as a person, always the same one
    const a = s.p; if ((s.m === 0 || s.m === 3) && !(p.rides > t)) { const q = p.pos ||= v3(a[0], a[1], a[2]), age = s.z ? 0 : clamp((t - p.when) / 1000, 0, .4); t2.set(a[0], a[1], a[2]); if (age && p.a0 && a !== p.a0) { p.vx = (a[0] - p.a0[0]) / Math.max(.02, (s.t - p.t0) / 1000); p.vz = (a[2] - p.a0[2]) / Math.max(.02, (s.t - p.t0) / 1000); p.vy = s.m === 3 ? (a[1] - p.a0[1]) / Math.max(.02, (s.t - p.t0) / 1000) : 0; if (Math.hypot(p.vx, p.vz) > 9 && s.m === 0) p.vx = p.vz = 0; } if (a !== p.a0) { p.a0 = a; p.t0 = s.t; } t2.x += (p.vx || 0) * age; t2.z += (p.vz || 0) * age; t2.y += (p.vy || 0) * age; if (s.m === 3 && age && age < .4) q.addScaledVector(t1.set(p.vx || 0, p.vy || 0, p.vz || 0), dt); if (q.distanceToSquared(t2) > 400) q.copy(t2); else q.lerp(t2, 1 - Math.exp(-dt * 10)); p.yaw = p.yaw == null ? a[3] : p.yaw + Math.atan2(Math.sin(a[3] - p.yaw), Math.cos(a[3] - p.yaw)) * Math.min(1, dt * 10); if (!p.lost && d < (s.m === 3 ? 250 : 140)) { p.body = Folk.standIn(p.body, q, p.yaw + PIO, s.z ? 0 : a[4], dt, p.name); if (s.m === 0) N.feet.push(p.foot ||= { foot: true, calm: true, b: { pos: q }, hw: .5, zf: -.5, zb: .5 }); } else if (p.body) p.body = Folk.standIn(p.body, null); }
    else { p.pos = null; p.foot = null; p.a0 = null; if (p.body) p.body = Folk.standIn(p.body, null); }
    sail(p, s, dt); if (!p.lost && p.car?.plane && !N.plane && p.car.power > .02) N.plane = p.car;
    if (!p.lost && p.car && s.m === 1) { if (!p.car.plane) N.snd.push(p.snd); if (s.h) N.horn = Math.max(N.horn, .5 / (1 + (d / 28) ** 2)); }
  }
  // the traffic of the first player in the list near here, or one's own
  const f = first !== Z.id; if (f && N.lead0 !== first) { for (const d of Tr.cars) d.nid = 0; Z.peers.get(first).map.clear(); } N.follow = f; N.lead0 = f ? first : -1; if (f) thin(Z.peers.get(first));
  // contact: this side moves only its own vehicle, the other game does the same for theirs
  for (const g of N.ghosts) { const c = P.car, all0 = c ? [c, ...Tr.loose] : Tr.loose; if (!g.solid) { if (!all0.some(o => Math.hypot(o.p.x - g.p.x, o.p.z - g.p.z) < 12 && overlap(o, g))) g.solid = true; continue; } if (c && !g.b.hidden) { const h = overlap(c, g); if (h) bump(c, g, h); } }
  if ((sendT -= dt) <= 0 && Z.peers.size) { const n = Z.peers.size, idle = !P.car && P.v.length() < .05 || P.car && P.car.v.length() < .05 && !P.honk; sendT = Math.max(n > 2 ? RATE * n / 2 : RATE, 0) - .004; if (!idle || (step.n = (step.n || 0) + 1) % 3 === 0 || P.honk !== step.h) all(mine()); step.h = P.honk; }
  if ((trafT -= dt) <= 0) { trafT = .4; for (const p of Z.peers.values()) lead(p); comeBack(); }
}
// the canopy over another player, and where it was dropped. It is made while they still fall, as small as nothing: the first picture of a new material takes a moment
function sail(p, s, dt) {
  const a = s.m === 3 && Array.isArray(s.a) && s.a.length === 5 && s.a.every(num) ? s.a : null; if (a && !p.chute) { p.chute = canopy(); p.chute.M1.value.makeScale(0, 0, 0); } const o = p.chute; if (!o) return; if (p.lost) { o.mesh.visible = false; return; }
  if (a && p.pos) { p.lay = null; if (!a[0]) { p.sail = null; o.mesh.visible = true; o.M1.value.makeScale(0, 0, 0).setPosition(p.pos); o.M0.value.copy(o.M1.value); return; } const e = 1 - Math.exp(-dt * 10), w = p.sail ||= { open: true, k: 0, yaw: p.yaw, bank: 0, surge: a[3], new: true }; if (w.new) o.tint(['cessna', 'piper', 'tutor'][a[4]]); w.k = Math.min(1, Math.max(w.k + dt / 1.7, clamp(a[1], 0, 1) - .1)); w.yaw = p.yaw; w.bank += (clamp(a[2], -1, 1) - w.bank) * e; w.surge += (clamp(a[3], -1, 1) - w.surge) * e; spread(o, w, null, p.pos, P.pos, dt); return; }
  if (p.sail) { p.lay = { t: 0, yaw: p.sail.yaw, surge: p.sail.surge, pos: v3(s.p[0], s.p[1], s.p[2]), far: 400 }; p.sail = null; } if (p.lay) { spread(o, null, p.lay, p.pos || P.pos, P.pos, dt); if (p.lay.t > 180) p.lay = null; } else o.mesh.visible = false;
}
// ---- traffic. A driver is a real one in every game (traffic.js); the leader says which roads it takes and where it is on them, and between two such words each game drives it on by the same rules
const seg = s => s.e.i * 4 + (s.dir > 0 ? 2 : 0) + (s.lane ? 1 : 0), unseg = k => { const e = R.edges[k >> 2]; return e && k >= 0 ? [e, k & 2 ? 1 : -1, k & 1] : null; }; let tag = 0;
function lead(p) {
  if (p.s?.f !== Z.id || p.lost) return; const x = p.s.c && p.s.m === 1 ? p.s.c[3] : p.s.p[0], z = p.s.c && p.s.m === 1 ? p.s.c[5] : p.s.p[2], L = []; for (const d of Tr.cars) { if (d.crash || d.thru || !d.path[d.i]) continue; const q = Math.hypot(d.b.pos.x - x, d.b.pos.z - z); if (q < 900) L.push([q, d]); } L.sort((a, b) => a[0] - b[0]);
  const c = L.slice(0, 44).map(([, d]) => { const s = d.path[d.i], K = []; if (s.turn) K.push(seg(s.a)); for (let i = d.i; i < d.path.length && K.length < 4; i++) if (!d.path[i].turn) K.push(seg(d.path[i])); return [d.tag ||= ++tag, d.name, d.b.color.getHex(), s.turn ? 1 : 0, r2(d.u), P.paused ? 0 : r2(d.v), d.ride ? 1 : 0, r2(d.f), ...K]; });
  tell(p.id, { k: 't', l: Math.round(Z.rtt / 2), z: P.paused ? 1 : 0, c });
}
const gone = d => { const p = Z.peers.get(N.lead0); if (p) { p.gone.add(d.nid); p.map.delete(d.nid); } d.nid = 0; };
function cars(p, m) {
  if (!N.follow || N.lead0 !== p.id || !Array.isArray(m.c)) return; const age = m.z ? 0 : clamp(((num(m.l) ? m.l : 40) + Z.rtt / 2) / 1000, 0, .5), seen = new Set(); p.traf = now();
  for (const [id, d] of p.map) if (d.crash || !Tr.cars.includes(d)) { if (d.crash) p.gone.add(id); d.nid = 0; p.map.delete(id); }
  for (const a of m.c.slice(0, 60)) { if (!Array.isArray(a) || a.length < 9 || !a.every((x, i) => i === 1 ? typeof x === 'string' : num(x)) || !Object.hasOwn(SPEC, a[1]) || p.gone.has(a[0])) continue; const K = a.slice(8, 12).map(unseg); if (K.some(k => !k) || a[3] && K.length < 2) continue; seen.add(a[0]); const d = p.map.get(a[0]), v = clamp(a[5], 0, 60), e = Tr.replay(d, { name: a[1], color: a[2], turn: !!a[3], u: a[4] + v * age, v, ride: !!a[6], f: clamp(a[7], .5, 1.5), K }); if (e && e !== d) { e.nid = a[0]; p.map.set(a[0], e); } }
  for (const [id, d] of p.map) if (!seen.has(id) && (d.miss = (d.miss || 0) + 1) > 1) { d.nid = 0; p.map.delete(id); } else if (seen.has(id)) d.miss = 0; if (p.gone.size > 400) p.gone.clear();
}
// what one's own game had on the road goes once it is out of sight
let thinN = 0; function thin(p) {
  if (!p.traf || now() - p.traf > 3000 || ++thinN % 10) return; for (let i = Tr.cars.length - 1; i >= 0; i--) { const d = Tr.cars[i]; if (d.nid || d.crash) continue; const x = d.b.pos.x - P.pos.x, z = d.b.pos.z - P.pos.z, q = Math.hypot(x, z), yaw = lastCam ? Math.atan2(-lastCam.e[8], -lastCam.e[10]) : 0; const ahead = lastCam ? (-x * lastCam.e[8] - z * lastCam.e[10]) / (q || 1) : 1; if (q > 220 || q > 25 && ahead < .3 || [...p.map.values()].some(o => Math.hypot(o.b.pos.x - d.b.pos.x, o.b.pos.z - d.b.pos.z) < 6)) { d.b.free(); Tr.cars.splice(i, 1); } }
}
// ---- riding along, and taking over a vehicle that was left
export function board(g) { N.ride = g; P.view = 0; P.ox = P.oy = 0; P.cy = Math.atan2(-g.f.x, -g.f.z); P.fresh = true; P.v.copy(g.v); sendT = 0; say('Riding with ' + g.peer.name); }
export function alight(asked) { const g = N.ride; if (!g) return; if (g.plane && highUp(g)) { if (jumpOut(P, g, (x, z) => inEdge(x, z) > 60, asked ? say : () => {})) { g.empty = null; N.ride = null; g.b.hidden = false; sendT = 0; return; } if (asked) return; } N.ride = null; g.b.hidden = false; P.view = 0; P.pos.copy(g.b.pos).addScaledVector(g.r, g.hw + .7); if (g.h.paddle) Paddle.C.mod?.ashore(g, P.pos); P.pos.y = Math.max(P.pos.y, groundY(P.pos.x, P.pos.z, P.pos.y + 1)); P.v.set(0, 0, 0); P.yaw = Math.atan2(-g.f.x, -g.f.z); P.pitch = 0; sendT = 0; }
export function riding() { const g = N.ride; P.pos.copy(g.b.pos); P.v.copy(g.v); P.step = 0; P.indoor = false; if (!g.who) alight(); }
export function take(g) { const p = g.peer, b = new Body(g.b.name, g.b.color.getHex()), c = new Car(b, g.h, 0); b.dirt = g.b.dirt; c.p.copy(g.p); c.q.copy(g.q); c.sync(); c.v.copy(g.v); c.stand = g.stand; c.rigIn = g.rigIn; c.keep = true; p.taken = g.cid; scrap(p); return c; }
export function visit(id) { const p = Z.peers.get(id), s = p?.s; if (!s) return; if (N.ride) alight(); const c = p.car && s.m === 1 ? p.car.p : { x: s.p[0], z: s.p[2] }; close(); if (Big.open) return; goTo(c.x + 2.5, c.z + 1); back(); }
const back = () => { if (P.paused) pause(false); if (!PHONE && P.mode === 'key' && !Q.has('test')) document.querySelector('#view canvas').requestPointerLock?.()?.catch?.(() => {}); };
// ---- on the screen: a name over each, a mark on the maps
let lastCam = null; const at3 = p => p.car && p.s.m === 1 ? t1.copy(p.car.b.pos).setY(p.car.b.pos.y + p.car.top + .45) : p.s.m === 2 ? null : t1.set((p.pos || { x: p.s.p[0] }).x, (p.pos ? p.pos.y : p.s.p[1]) + 2.05, (p.pos || { z: p.s.p[2] }).z);
export function draw(cam) {
  if (!tags) { tags = document.createElement('div'); tags.id = 'tags'; document.querySelector('#hud').append(tags); } cam.updateMatrixWorld(); lastCam ||= { e: null }; lastCam.e = cam.matrixWorld.elements; const [w, h] = viewSize();
  for (const p of Z.peers.values()) { if (!p.tag) { p.tag = document.createElement('div'); p.tag.innerHTML = '<b></b><i></i>'; p.tag.style.color = p.color; p.tag.firstChild.textContent = p.name; tags.append(p.tag); } const v = p.s && !(N.ride && p.car === N.ride) && now() - p.at < 25000 ? at3(p) : null, d = v ? v.distanceTo(cam.position) : 0; let on = !!v; if (on) { v.project(cam); on = v.z < 1 && v.z > 0 && Math.abs(v.x) < 1.05 && Math.abs(v.y) < 1.05; } if (p.vis !== on) { p.vis = on; p.tag.style.opacity = on ? 1 : 0; } if (!on) continue; p.tag.style.transform = `translate(${((v.x + 1) / 2 * w).toFixed(1)}px,${((1 - v.y) / 2 * h).toFixed(1)}px)`; const t = p.lost ? 'no connection' : p.s.z ? 'paused' : d < 60 ? '' : d < 950 ? Math.round(d / 10) * 10 + ' m' : (d / 1000).toFixed(1) + ' km'; if (p.txt !== t) p.tag.lastChild.textContent = p.txt = t; }
}
const spot = p => p.s && (p.car && p.s.m === 1 ? [p.car.p.x, p.car.p.z] : [p.s.p[0], p.s.p[2]]);
export const marks = () => [...Z.peers.values()].filter(p => p.s && !p.lost).map(p => { const s = p.s.c && p.s.m === 1 ? [p.s.c[3], p.s.c[5]] : [p.s.p[0], p.s.p[2]]; return { x: s[0], z: s[1], name: p.name, color: p.color }; });
export function mini(g, size, k, yaw, px) { const c = Math.cos(yaw), s = Math.sin(yaw), cy = size * .58, R0 = size / 2; for (const p of Z.peers.values()) { const q = spot(p); if (!q || p.lost || N.ride && p.car === N.ride) continue; const x = (q[0] - P.pos.x) * k, z = (q[1] - P.pos.z) * k; let X = R0 + x * c - z * s, Y = cy + x * s + z * c; const dx = X - R0, dy = Y - R0, l = Math.hypot(dx, dy), m = R0 - 8 * px; if (l > m) { X = R0 + dx / l * m; Y = R0 + dy / l * m; } g.beginPath(); g.arc(X, Y, (l > m ? 4 : 5) * px, 0, 7); g.fillStyle = p.color; g.strokeStyle = '#0b0d0c'; g.lineWidth = 1.5 * px; g.fill(); g.stroke(); } }
// ---- the panel
let text = ''; const status = (s, t) => { Z.state = s; text = t; show(); dispatchEvent(new Event('hanover-net')); };
export const label = () => Z.state === 'off' ? '' : Z.state === 'on' ? Z.peers.size ? [...Z.peers.values()].map(p => p.name).join(', ') : 'Room ' + Z.code : 'Connecting';
export function init() {
  el = document.createElement('div'); el.id = 'net'; el.className = 'ui'; el.innerHTML = `<div class="nb"><h2>Play together</h2><p class="nt"></p><div class="n0"><label>Your name<input id="nname" maxlength="12" autocomplete="off" autocorrect="off" spellcheck="false" enterkeyhint="done"></label><div class="nr"><button data-n="start">Start a room</button></div><label>Or join with a code<input id="ncode" maxlength="5" autocomplete="off" autocorrect="off" autocapitalize="characters" spellcheck="false" enterkeyhint="go"></label><div class="nr"><button data-n="join">Join</button></div></div><div class="n1"><p>Room code</p><strong id="nbig"></strong><div class="nr"><button data-n="share">Copy invite link</button></div><div id="nlist"></div><div class="nr"><button data-n="leave">Leave the room</button></div></div><div class="nr"><button data-n="close">Back to the game</button></div></div>`; document.body.append(el);
  const q = s => el.querySelector(s); q('#nname').value = clean(get('hanover-name')); q('#ncode').value = get('hanover-room'); for (const i of el.querySelectorAll('input')) for (const t of ['keydown', 'keyup']) i.addEventListener(t, e => { e.stopPropagation(); if (t === 'keydown' && e.key === 'Enter') { i.blur(); if (i.id === 'ncode') act('join'); } if (t === 'keydown' && e.key === 'Escape') i.blur(); }); q('#nname').addEventListener('input', e => put('hanover-name', clean(e.target.value)));
  el.addEventListener('click', e => { const b = e.target.closest('button'); if (b) act(b.dataset.n, b); });
}
async function act(a, b) {
  if (a === 'start') { Z.tries = 0; start(); } else if (a === 'join') { Z.tries = 0; Z.was = ''; join(el.querySelector('#ncode').value); } else if (a === 'leave') leave(); else if (a === 'close') { close(); back(); } else if (a.startsWith('go')) visit(+a.slice(2));
  else if (a === 'share') { const url = `${location.origin}${location.pathname}?join=${Z.code}`; try { if (PHONE && navigator.share) await navigator.share({ title: 'Hanover', text: 'Drive around Hanover with me. Room ' + Z.code, url }); else { await navigator.clipboard.writeText(url); b.textContent = 'Copied'; setTimeout(() => { b.textContent = 'Copy invite link'; }, 1500); } } catch (e) { if (e.name !== 'AbortError') text = url, show(); } }
}
export function invited(code) { const i = el.querySelector('#ncode'), n = el.querySelector('#nname'); i.value = code; if (clean(n.value)) { Z.tries = 0; join(code); } else { status('off', 'Type your name, then press Join.'); if (!PHONE) n.focus(); } }
export const open = () => { el.classList.add('on'); show(); }, close = () => { el?.classList.remove('on'); document.activeElement?.blur?.(); }, isOpen = () => !!el?.classList.contains('on');
function show() {
  if (!el) return; const q = s => el.querySelector(s), on = Z.state === 'on' || Z.state === 'again'; el.classList.toggle('in', on); el.classList.toggle('busy', Z.state === 'joining'); q('.nt').textContent = text || (on ? Z.peers.size ? '' : 'Give the code to someone, or send them the link.' : 'Drive around the same Hanover with someone else. Up to eight can join.'); q('#nbig').textContent = Z.code; if (b0.v !== !!(PHONE && navigator.share)) { b0.v = !!(PHONE && navigator.share); q('[data-n=share]').textContent = b0.v ? 'Send invite link' : 'Copy invite link'; }
  const L = [...Z.peers.values()].map(p => { const m = p.s && Math.hypot((spot(p)?.[0] ?? 0) - P.pos.x, (spot(p)?.[1] ?? 0) - P.pos.z); return [p.id, p.name, p.color, !p.s ? 'loading' : now() - p.at > 8000 ? 'no connection' : m < 950 ? Math.round(m) + ' m away' : (m / 1000).toFixed(1) + ' km away', !!p.s]; }), k = JSON.stringify(L); if (k === show.k) return; show.k = k; const box = q('#nlist'); box.textContent = ''; for (const [id, name, color, where, ok] of L) { const r = document.createElement('div'), n = document.createElement('b'), w = document.createElement('i'), g = document.createElement('button'); n.textContent = name; n.style.color = color; w.textContent = where; g.dataset.n = 'go' + id; g.textContent = 'Go there'; g.hidden = !ok; r.append(n, w, g); box.append(r); }
}
const b0 = { v: null };
