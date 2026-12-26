// The off-road challenge in the gravel pit: two minutes for points from air, length and height of jumps, slides, hills and ten pairs of flags; tricks close together count for more. Alone or with everybody in the room (net.js passes the messages, kind 'p').
// It only watches the vehicle: nothing here changes how anything drives, except that it stands still during the countdown and while the result is shown.
import { THREE, PHONE, clamp } from './core.js';
import { groundY } from './physics.js'; import { waterY } from './water.js'; import { N } from './link.js'; import { VP } from './cars.js'; import { pitSound } from './audio.js'; import { height } from './ground.js';
import { BOARD, CENTRE, GATES, inPit } from './pitplace.js';
import { attribute, positionGeometry, normalGeometry, varying, vec2, vec3, vec4, float, uint, mix, mrt, normalize, cameraViewMatrix, sin, uniform } from 'three/tsl';
export const DUR = 120, RUN = { air: .5, chain: 6, most: 5 };
// phase: '' none, seat (alone, no vehicle yet), lobby (waiting for the others), count, run, card. hold: the vehicle stands
export const G = { phase: '', hold: false, t: 0, score: 0, air: 0, len: 0, high: 0, combo: 0, flags: 0, mask: 0, mult: 0, chain: 0, sum: 0, cls: '', rec: null, note: null, noteT: -9, count: 0, land: null };
let say = () => {}, el = null, clock = 0, calls = [], stopAsk = -9, still = 0;
const now = () => performance.now() / 1000;
// ---- the vehicle: what it does in the air and on the ground
const CLASS = { quad: 'ATV', sportquad: 'ATV', sxs: 'Side-by-side', buggy: 'Dune buggy', fj: '4x4', bronco: '4x4', f150: '4x4', ram: '4x4', c10: '4x4', pickup90: '4x4', compass: '4x4', suburban: '4x4' };
export const HANDICAP = { ATV: 1, 'Side-by-side': 1, 'Dune buggy': .7, '4x4': 1.25, Car: 1.2 };      // what flies and turns less gets more for it (tools/hanover/pit.mjs measures all of them)
const J = { on: false, x: 0, z: 0, t: 0, top: 0, v: 0, roof: false }, L = { on: false, s: 0, up: 1, hit: 0, t: 0, d: 0, h: 0, v: 0, x: 0, z: 0, v1: 0 }, D = { t: 0, gap: 0, pts: 0 }, UP = { t: 0, d: 0, gap: 0 }, H = { low: 1e9, top: -1e9, x: 0, z: 0, far: 0, px: 0, pz: 0, flat: 0 }, GOOD = [0, 0, 0, 0, 0, 0], last = { c: null, x: 0, y: 0, z: 0, vy: 0 };
let goodT = 0, rolled = 0, held = 0, spots = [], kind = '';
const drop = () => { J.on = L.on = false; D.t = D.pts = D.gap = UP.t = UP.d = UP.gap = 0; H.low = 1e9; H.top = -1e9; H.far = 0; };
const label = t => t >= 2.15 ? 'HUGE AIR' : t >= 1.45 ? 'BIG AIR' : t >= .85 ? 'NICE AIR' : 'AIR';
export const airPoints = (t, d, h) => 110 * t * t + 5 * d + 12 * Math.max(0, h - 1);
function watch(dt, c) {
  const p = c.p, dx = p.x - last.x, dz = p.z - last.z, v = c.v, sp = Math.sqrt(v.x * v.x + v.z * v.z), fall = (v.y - last.vy) / dt, moved = last.c !== c || dx * dx + dz * dz > (sp * dt * 2 + 2) ** 2; last.c = c; last.x = p.x; last.y = p.y; last.z = p.z; last.vy = v.y; if (moved || !inPit(p.x, p.z)) { drop(); return; }
  const run = G.phase === 'run' && !held, scale = HANDICAP[G.cls] || 1;
  // in the air: no wheel down and nothing but gravity at work. Lying on its back, scraping along or sitting on a roof something else pushes
  if (c.on === 0 && fall < -7 && fall > -13 && !c.wet) { if (!J.on) { J.on = true; J.x = p.x; J.z = p.z; J.t = J.top = 0; J.v = sp; J.roof = c.sink > .5; } J.t += dt; const h = c.b.pos.y - groundY(p.x, p.z, p.y + 1); if (h > J.top) J.top = h; }
  else if (J.on) { J.on = false; const ex = p.x - J.x, ez = p.z - J.z, d = Math.sqrt(ex * ex + ez * ez); if (J.t >= RUN.air && d >= 3 && !J.roof && J.top > .25 && !c.wet) { if (L.on) landed(run, scale); L.on = true; L.s = .55; L.up = c.u.y; L.hit = 0; L.t = J.t; L.d = d; L.h = J.top; L.v = J.v; L.x = J.x; L.z = J.z; if (run) { G.air = Math.max(G.air, L.t); G.len = Math.max(G.len, d); G.high = Math.max(G.high, L.h); } } }
  if (L.on) { L.s -= dt; L.up = Math.min(L.up, c.u.y); L.hit = Math.max(L.hit, c.hit); L.v1 = sp; if (L.s <= 0) landed(run, scale); }
  if (!run) return;
  // sliding: the nose at an angle to the way it goes, on the wheels
  const side = Math.abs(v.x * c.r.x + v.z * c.r.z), on = c.on >= 3 && sp > 6 && c.u.y > .75 && side > sp * .34; if (on) { D.t += dt; D.gap = 0; D.pts += dt * Math.min(sp, 20) * (3 + 5 * Math.min(1, side / sp)) * (D.t > 4 ? .3 : 1); } else if (D.t > 0) { D.gap += dt; if (D.gap > .4 || J.on) { if (D.t >= .7) award('slide', D.pts * scale, D.t > 2.2 ? 'LONG SLIDE' : 'SLIDE', `${D.t.toFixed(1)} s`, p.x, p.z); D.t = D.pts = D.gap = 0; } }
  // a quad on its back wheels
  if (c.up && c.fwd > 3) { UP.t += dt; UP.d += sp * dt; UP.gap = 0; } else if (UP.t > 0 && (UP.gap += dt) > .3) { if (UP.t >= 1) award('wheelie', (40 * Math.min(UP.t, 5) + 2.5 * Math.min(UP.d, 60)) * scale, UP.t > 3 ? 'LONG WHEELIE' : 'WHEELIE', `${UP.t.toFixed(1)} s, ${UP.d.toFixed(0)} m`, p.x, p.z); UP.t = UP.d = UP.gap = 0; }
  // hills: metres gained in one go, steep on average; paid where it ends, also by flying off the top
  if (c.on >= 2) { const hx = p.x - H.px, hz = p.z - H.pz, e = Math.sqrt(hx * hx + hz * hz); if (H.low > 1e8) { H.low = H.top = p.y; H.far = 0; H.px = p.x; H.pz = p.z; } else if (e > 2) { H.far += e; H.px = p.x; H.pz = p.z; if (p.y > H.top) { H.top = p.y; H.flat = 0; } else H.flat += e; if (H.top - H.low < 1.5 && (p.y < H.low || H.far > 14)) { H.low = H.top = p.y; H.far = H.flat = 0; } } }
  if (H.low < 1e8 && H.top - H.low > .5 && (H.flat > 8 || H.top - p.y > .8 || J.on && J.t > .4)) { const g = H.top - H.low, far = H.far - H.flat; if (g >= 6 && g / Math.max(far, 1) > .14) award('hill', (g * 18 + 20) * scale, 'HILL CLIMB', `${g.toFixed(0)} m up`, p.x, p.z); H.low = 1e9; H.top = -1e9; }
  // flags
  for (let i = 0; i < GATES.length; i++) { if (G.mask >> i & 1) continue; const g = GATES[i], s = Math.sin(g[2]), k = Math.cos(g[2]), a = -(p.x - g[0]) * s - (p.z - g[1]) * k, b = a + dx * s + dz * k; if (a * b > 0 || Math.abs(a) > 6) continue; const o = (p.x - g[0]) * k - (p.z - g[1]) * s; if (Math.abs(o) > 5.4) continue; G.mask |= 1 << i; TAKEN.value = G.mask; G.flags++; award('flag', 200, `FLAG ${G.flags} of ${GATES.length}`, '', g[0], g[1]); if (G.flags === GATES.length) award('all', 2000, 'ALL THE FLAGS', '', g[0], g[1]); }
}
function landed(run, scale) {
  L.on = false; if (!run) { if (L.t >= .6) { G.note = `${L.t.toFixed(1)} s in the air, ${L.d.toFixed(0)} m`; G.noteT = now(); } return; }
  /* hit: how hard the underbody met the ground, m/s. Coming down along a slope it is 0; 5 to 10 is an ordinary landing on the flat */ const crash = L.up < .45 || L.v1 < L.v * .3, clean = !crash && L.up > .8 && L.hit < 5 && L.v1 > L.v * .55, hard = L.hit > 13, how = crash ? 'crash landing' : clean ? 'clean landing' : hard ? 'hard landing' : ''; if (crash) broken(); G.land = [how, L.t, L.up, L.hit, L.v1 / Math.max(L.v, 1)];
  award('air', airPoints(L.t, L.d, L.h) * scale * (crash ? .4 : clean ? 1.35 : hard ? .85 : 1), `${label(L.t)} ${L.t.toFixed(1)} s`, `${L.d.toFixed(0)} m${how && ', ' + how}`, L.x, L.z);
}
const broken = () => { if (G.chain > 1) pitSound('lost'); G.chain = 0; G.mult = 0; G.sum = 0; kind = ''; };
// one trick: worth more in a row of different ones, less when the same place is used again and again
function award(k, base, name, sub, x, z) {
  let same = 0; if (k !== 'flag' && k !== 'all') { for (const s of spots) if (s[0] === k && (s[1] - x) ** 2 + (s[2] - z) ** 2 < 196) same++; spots.push([k, x, z]); } const again = .55 ** Math.min(same, 4);
  if (!G.mult) { G.mult = 1; G.sum = 0; } else if (k !== kind || k === 'air' && !same || k === 'flag') G.mult = Math.min(RUN.most, G.mult + 1); kind = k; G.chain = RUN.chain; const pts = Math.round(base * again * G.mult / 5) * 5; G.score += pts; G.sum += pts; G.combo = Math.max(G.combo, G.sum);
  calls.push({ name, sub: sub + (same ? (sub ? ', ' : '') + 'same place again' : ''), pts: `+${num(pts)}${G.mult > 1 ? '  ×' + G.mult : ''}`, big: k === 'air' || k === 'all' }); if (calls.length > 3) calls.splice(0, calls.length - 3); pitSound('point', G.mult); send(false);
}
// ---- the run
const members = new Map();      // the others in it: id -> row
let run = null, offers = null, seq = 0, sendT = 0, sentT = 0, talk = 0;      // run: { r, at, end, mine }  offers: { r, name, at, end }
const Z = () => N.on ? N.mod.Z : null, peers = () => Z()?.peers.size || 0;
const zero = () => { Object.assign(G, { score: 0, air: 0, len: 0, high: 0, combo: 0, flags: 0, mask: 0, mult: 0, chain: 0, sum: 0 }); TAKEN.value = 0; spots = []; calls = []; kind = ''; held = rolled = 0; drop(); last.c = null; };
function into(phase) { G.phase = phase; G.t = 0; G.hold = phase === 'count' || phase === 'card'; beep = 9; }
let beep = 9; const online = () => !!run?.r;
export function start(P, tell) {
  say = tell || say; if (G.phase && G.phase !== 'card') return; if (fresh()) return join(); zero(); members.clear(); G.rec = null; offers = null;
  if (peers()) { run = { r: `${Z().id}.${++seq}.${Math.random() * 1e6 | 0}`, at: now() + 14, end: now() + 14 + DUR, mine: true }; into('lobby'); sendT = 0; } else { run = { r: null }; into(P.car ? 'count' : 'seat'); clock = DUR; }
}
function join() { const o = offers; offers = null; zero(); members.clear(); for (const [id, m] of o.rows || []) members.set(id, m); G.rec = null; run = { r: o.r, at: Math.max(o.at, now() + 3.2), end: o.end, mine: false }; into('lobby'); all({ k: 'p', a: 'j', r: run.r }); }
export function quit(why) { if (!G.phase) return; if (online()) all({ k: 'p', a: 'q', r: run.r }); into(''); run = null; members.clear(); zero(); if (why) say(why); }
function finish() {
  into('card'); send(true); pitSound('end'); const cls = G.cls || 'Car', b = load(), n = {}; for (const [k, v] of [['score', G.score], ['air', G.air], ['len', G.len], ['high', G.high], ['combo', G.combo], ['flags', G.flags]]) { n[k] = v > (b[k] || 0) + 1e-3; if (n[k]) b[k] = +v.toFixed(2); } n.cls = G.score > (b.cls[cls] || 0); if (n.cls) b.cls[cls] = G.score; b.runs = (b.runs || 0) + 1; try { localStorage.setItem('hanover-pit', JSON.stringify(b)); } catch { /* private mode */ } G.rec = { best: b, fresh: n, cls };
}
const load = () => { let b; try { b = JSON.parse(localStorage.getItem('hanover-pit')); } catch { /* none */ } b = b && typeof b === 'object' ? b : {}; if (!b.cls || typeof b.cls !== 'object') b.cls = {}; for (const k of ['score', 'air', 'len', 'high', 'combo', 'flags']) b[k] = +b[k] || 0; return b; };
// once per step of the game, after the vehicle has moved
export function step(dt, P) {
  const c = P.car && !P.car.plane && !P.car.s.boat ? P.car : null; if (N.ride || P.air || P.car?.plane) { if (G.phase) quit(); return; } if (offers && now() > offers.end - 12) offers = null;
  const at = c ? c.p : P.pos, close = inPit(at.x, at.z, 60); if (!G.phase) { if (c && close) watch(dt, c); return; } G.t += dt;
  if (G.phase === 'seat') { if (c) into('count'); else if (!close) quit('Challenge stopped'); return; }
  if (G.phase === 'lobby') { if (now() > run.at - 3) into('count'); }
  if (G.phase === 'count') { const left = online() ? run.at - now() : 3 - G.t; G.count = Math.ceil(left); if (G.count < beep && G.count > 0) { beep = G.count; pitSound('tick'); } if (left <= 0) { into('run'); pitSound('go'); G.cls = c ? CLASS[c.b.name] || 'Car' : ''; if (!online()) clock = DUR; still = 0; last.c = null; drop(); } return; }
  if (G.phase === 'card') { if (!close && G.t > 1) quit(); return; }
  // running
  clock = online() ? run.end - now() : clock - dt; if (G.mult && !J.on && !L.on && !D.t) { G.chain -= dt; if (G.chain <= 0) { G.mult = G.sum = 0; kind = ''; } }
  if (c) { if (!G.cls) G.cls = CLASS[c.b.name] || 'Car'; if (!inPit(at.x, at.z)) { out += dt; if (out > 15) return quit('Out of the pit: challenge stopped'); } else out = 0; upright(dt, c, P); watch(dt, c); still = c.v.x * c.v.x + c.v.z * c.v.z < .3 ? still + dt : 0; } else { drop(); still = 0; if (!close) return quit('Out of the pit: challenge stopped'); }
  const s = Math.ceil(clock); if (s <= 5 && s < beep && s > 0) { beep = s; pitSound('tick'); }
  if (clock <= 0 && (!(J.on && J.t > .2) && !L.on || clock < -4)) { if (D.t >= .7) award('slide', D.pts * (HANDICAP[G.cls] || 1), 'SLIDE', `${D.t.toFixed(1)} s`, at.x, at.z); finish(); }      // the jump one is in still counts
}
let out = 0;
// upside down, on its side, or in the water: set on its wheels again after a moment, where it was last standing well
function upright(dt, c, P) {
  if (held > 0) { held -= dt; if (held <= 0) { held = 0; G.hold = false; last.c = null; } return; } const wet = c.wet && waterY(c.p.x, c.p.z) > c.p.y, sp = c.v.length(); goodT += dt; if (goodT > .7 && c.on >= 3 && c.u.y > .85 && !c.wet && inPit(c.p.x, c.p.z)) { goodT = 0; GOOD.copyWithin(0, 3); GOOD[3] = c.p.x; GOOD[4] = c.p.z; GOOD[5] = Math.atan2(-c.f.x, -c.f.z); }
  rolled = wet || c.u.y < .4 && sp < 3 ? rolled + dt : 0; if (rolled > 1.1) reset(c, P, wet);
}
export function reset(c, P, back = false) { if (G.phase !== 'run' || held > 0) return; if (back || c.jam > 1.5) { const g = GOOD[0] || GOOD[1] ? 0 : 3; if (GOOD[g] || GOOD[g + 1]) c.place(GOOD[g], GOOD[g + 1], GOOD[g + 2]); else c.place(c.p.x, c.p.z, Math.atan2(-c.f.x, -c.f.z)); } else c.place(c.p.x, c.p.z, Math.atan2(-c.f.x, -c.f.z)); c.jam = 0; P.sunk = 0; P.fresh = true; rolled = 0; held = 1.4; G.hold = true; broken(); drop(); calls.push({ name: 'ON THE WHEELS AGAIN', sub: '', pts: '', big: false }); }
// ---- offering it, and its buttons
const nearBoard = (x, z, r) => (x - BOARD[0]) ** 2 + (z - BOARD[1]) ** 2 < r * r, fresh = () => offers && offers.end > now() + 12 && (offers.live || offers.at > now()) ? offers : null, title = o => o.live ? `${o.name}’s challenge, ${Math.floor(o.end - now())} s left` : `${o.name}’s challenge`;
export function offer(P) { if (G.phase && G.phase !== 'card' || P.air || P.swim) return null; const o = fresh(); if (o && inPit(P.pos.x, P.pos.z, 150)) return { pit: 1, join: 1, name: title(o) }; return nearBoard(P.pos.x, P.pos.z, 5) ? { pit: 1, name: 'the off-road challenge' } : null; }
// what the extra buttons do now: [first, second] or null (also read by the frame, so nothing is made here unless it applies)
export function buttons(P) {
  const c = P.car; if (G.phase === 'card') { const o = fresh(); return G.t < .8 ? null : [o ? 'Join ' + o.name : 'Again', 'Leave']; } if (G.phase === 'lobby' || G.phase === 'seat') return [null, 'Leave']; if (G.phase === 'run') return !c || still > 2 && !held ? [null, 'Stop'] : null; if (G.phase || !c || c.plane || c.s.boat || N.ride) return null;
  const o = fresh(); if (o && inPit(c.p.x, c.p.z, 150)) return ['Join ' + title(o), null]; return nearBoard(c.p.x, c.p.z, 13) && c.v.x * c.v.x + c.v.z * c.v.z < 9 ? ['Start the challenge', null] : null;
}
export const wants = P => G.phase === 'card' || !!P.car && (G.phase === 'run' || G.phase === 'lobby' || !!buttons(P));
export function press(P, tell, second) { say = tell; const b = buttons(P); if (second || G.phase === 'lobby' || G.phase === 'seat') { if (G.phase === 'card' && G.t < .8) return; return quit(G.phase === 'card' ? '' : 'Challenge stopped'); } if (G.phase === 'run') { if (now() - stopAsk < 3) return quit('Challenge stopped'); stopAsk = now(); return say('Once more to stop the challenge'); } if (b?.[0]) start(P, tell); }
// ---- with others: o a start is planned, j somebody joins, s how somebody stands, q somebody leaves
const all = d => { if (N.on) N.mod.toAll(d); };
function send(end) { if (!online() || !N.on) return; const t = now(); if (!end && t - sentT < .4) { sendT = Math.min(sendT, .4); return; } sentT = t; sendT = 1; all({ k: 'p', a: 's', r: run.r, p: G.score, t: +G.air.toFixed(2), l: +G.len.toFixed(1), h: +G.high.toFixed(1), c: G.combo, g: G.flags, ms: Math.round(Math.max(0, run.end - t) * 1000), f: end ? 1 : 0 }); }
const num1 = (x, m) => typeof x === 'number' && isFinite(x) ? clamp(x, 0, m) : 0;
export function hear(p, id, d) {
  if (typeof d.r !== 'string' || d.r.length > 40) return; const t = now(), ms = num1(d.ms, 2e5) / 1000;
  if (d.a === 'o') {
    if (run?.r === d.r) return; const o = { r: d.r, name: p.name, at: t + ms, end: t + ms + DUR, live: false, from: id }; if (G.phase === 'lobby' && run.mine && id < Z().id) { offers = o; run.mine = false; const m = [...members]; join(); for (const [k, v] of m) if (!members.has(k)) members.set(k, v); return; }      // two started at once: the one with the lower seat counts
    if (G.phase && G.phase !== 'card' || offers && offers.r !== o.r && !offers.live && offers.from < id) return; if (offers?.r !== o.r) talk = 1; offers = o; return;
  }
  if (run?.r !== d.r) { if (d.a === 's' && !d.f && ms > 20 && (!G.phase || G.phase === 'card') && !(offers && !offers.live && offers.at > t)) { const o = offers?.r === d.r ? offers : { r: d.r, rows: new Map() }; o.name = o.name || p.name; o.at = t; o.end = t + ms; o.live = true; o.rows ||= new Map(); o.rows.set(id, row(p, d)); offers = o; } if (d.a === 'q' && offers?.r === d.r && (offers.from === id && !offers.live)) offers = null; return; }
  if (d.a === 'q') { const m = members.get(id); if (m) m.left = true; if (G.phase === 'lobby') members.delete(id); return; } if (d.a === 'j') { if (!members.has(id)) members.set(id, row(p, {})); return; } if (d.a === 's') members.set(id, row(p, d));
}
const row = (p, d) => ({ name: p.name, color: p.color, p: num1(d.p, 1e7) | 0, t: num1(d.t, 60), l: num1(d.l, 999), h: num1(d.h, 200), c: num1(d.c, 1e7) | 0, g: num1(d.g, GATES.length) | 0, f: !!d.f, left: false });
export function gone(id) { const m = members.get(id); if (m) { if (G.phase === 'lobby') members.delete(id); else m.left = true; } if (offers && (offers.from === id || offers.rows?.size === 1 && offers.rows.has(id))) offers = null; }
function stepNet(dt) { if (talk && offers) { talk = 0; if (!inPit(here.x, here.z, 150)) say(`${offers.name} starts a challenge in the gravel pit`); } if (!online() || !N.on) return; sendT -= dt; if (sendT > 0) return; sendT = 1; if (G.phase === 'lobby' && run.mine || G.phase === 'count' && run.mine) all({ k: 'p', a: 'o', r: run.r, ms: Math.max(0, Math.round((run.at - now()) * 1000)) }); else if (G.phase === 'run') send(false); else if (G.phase === 'card' && G.t < 6) send(true); }
const here = { x: 0, z: 0 };
// ---- the flags one drives between: one small mesh, there only while somebody is around
const TAKEN = uniform(0, 'uint'), WAVE = uniform(new THREE.Vector2()); let mesh = null, scene = null;
export function initPit(s) { scene = s; }
function flags() {
  const P = [], Nn = [], C = [], A = [], I = [], v = (x, y, z, nx, ny, nz, g, w) => { P.push(x, y, z); Nn.push(nx, ny, nz); A.push(g, w); return P.length / 3 - 1; }, H1 = 3.5;
  GATES.forEach(([x, z, a], g) => { for (const s of [-1, 1]) { const X = x + Math.cos(a) * 4.6 * s, Z1 = z - Math.sin(a) * 4.6 * s, y = height(X, Z1) - .3, b = []; for (let i = 0; i < 5; i++) { const q = i / 5 * 6.2832, c = Math.cos(q), k = Math.sin(q); b.push(v(X + c * .035, y, Z1 + k * .035, c, 0, k, g, 0), v(X + c * .022, y + H1 + .3, Z1 + k * .022, c, 0, k, g, 0)); } for (let i = 0; i < 5; i++) { const j = (i + 1) % 5; I.push(b[i * 2], b[i * 2 + 1], b[j * 2], b[j * 2], b[i * 2 + 1], b[j * 2 + 1]); }
    const top = y + H1 + .28, n = 5, r = []; for (let i = 0; i <= n; i++) { const u = i / n; r.push(v(X + u * 1.5, top - u * .16, Z1, 0, 0, 1, g, .02 + u), v(X + u * 1.5, top - .95 + u * .16, Z1, 0, 0, 1, g, .02 + u)); } for (let i = 0; i < n; i++) I.push(r[i * 2], r[i * 2 + 1], r[i * 2 + 2], r[i * 2 + 2], r[i * 2 + 1], r[i * 2 + 3]); } });
  const geo = new THREE.BufferGeometry(); geo.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); geo.setAttribute('normal', new THREE.Float32BufferAttribute(Nn, 3)); geo.setAttribute('gA', new THREE.Float32BufferAttribute(A, 2)); geo.setIndex(I);
  const m = new THREE.MeshStandardNodeMaterial({ side: THREE.DoubleSide }), at = attribute('gA', 'vec2'), q = positionGeometry, w = at.y, wave = t => q.add(vec3(sin(t.mul(3.1)).mul(.10), 0, sin(w.mul(5).sub(t.mul(7)).add(at.x)).mul(.16).add(sin(t.mul(2.3).add(at.x.mul(2))).mul(.2))).mul(w)), p = wave(WAVE.x), was = wave(WAVE.y), n = normalize(varying(normalGeometry)), N1 = cameraViewMatrix.mul(vec4(n, 0)).xyz.normalize(), a = varying(VP.cur.mul(vec4(p, 1))), b = varying(VP.prev.mul(vec4(was, 1))), got = varying(TAKEN.shiftRight(uint(at.x.add(.5))).bitAnd(uint(1)).toFloat());
  m.positionNode = p; m.normalNode = N1; m.colorNode = vec4(mix(vec3(.50, .42, .27), mix(vec3(.95, .17, .01), vec3(.62, .62, .58), got), varying(w).greaterThan(.01).toFloat()), 1); m.roughnessNode = float(.8); m.metalnessNode = float(0); m.mrtNode = mrt({ normal: vec4(N1.mul(.5).add(.5), .8), velocity: vec4(a.xy.div(a.w).sub(b.xy.div(b.w)).mul(vec2(.5, -.5)), 0, 1) });
  mesh = new THREE.Mesh(geo, m); mesh.name = 'pit flags'; mesh.frustumCulled = false; mesh.matrixAutoUpdate = false; mesh.castShadow = !PHONE; mesh.receiveShadow = false; scene.add(mesh);
}
// ---- on the screen
const E = {}, was = {}, num = v => String(Math.round(v)).replace(/\B(?=(\d{3})+$)/g, ' '), put = (k, v) => { if (was[k] === v) return; was[k] = v; E[k].textContent = v; }, set = (k, v) => { if (was[k] === v) return false; was[k] = v; return true; };
let hudT = 0, waveT = 0, callT = 0, aim = -1;
function build() {
  el = document.createElement('div'); el.id = 'pit'; el.innerHTML = '<div class="ps"><b data-k="clock"></b><b data-k="score"></b><span data-k="mult"></span><u><i data-k="bar"></i></u><small data-k="best"></small></div><div class="pf"><svg viewBox="0 0 24 24" data-k="arrow"><path d="M12 2l7 18-7-4.5L5 20z"/></svg><span data-k="flag"></span></div><div class="pc" data-k="call"><b data-k="c1"></b><span data-k="c2"></span><em data-k="c3"></em></div><div class="pn" data-k="note"></div><div class="pl" data-k="list"></div><div class="pk" data-k="count"></div><div class="pr" data-k="card"></div><div class="pp" data-k="ask"></div>'; for (const e of el.querySelectorAll('[data-k]')) E[e.dataset.k] = e; document.querySelector('#hud').append(el);
}
const mmss = t => { const s = Math.max(0, Math.ceil(t)); return (s / 60 | 0) + ':' + String(s % 60).padStart(2, '0'); };
const safe = s => String(s).replace(/[<>&"'`]/g, '');
function rows() { const me = Z(), L = [...members.values()]; L.push({ name: 'You', color: '#fff', p: G.score, t: G.air, l: G.len, h: G.high, c: G.combo, g: G.flags, f: G.phase === 'card', left: false, me: !!me }); return L.sort((a, b) => b.p - a.p); }
export function frame(dt, cam, P) {
  here.x = P.pos.x; here.z = P.pos.z; stepNet(dt); const dx = here.x - CENTRE[0], dz = here.z - CENTRE[1], by = dx * dx + dz * dz < 1.44e6; if (by && !mesh && scene) flags(); if (mesh) { mesh.visible = by; waveT += dt; WAVE.value.y = WAVE.value.x; WAVE.value.x = waveT; }
  if (!by && !G.phase && !offers && !el) return; hudT -= dt; if (hudT > 0) return; hudT = PHONE ? 1 / 15 : 1 / 24; const t = now(), ph = G.phase, b = buttons(P); if (!el) { if (!ph && !b && t - G.noteT > 3) return; build(); }
  const cls = (ph ? 'on ' + ph : '') + (members.size ? ' many' : ''); if (set('cls', cls)) el.className = cls;
  // jumps for fun, outside a run
  const nt = !ph && t - G.noteT < 2.6 ? G.note : ''; if (set('nt', nt)) { if (nt) E.note.textContent = nt; E.note.classList.toggle('on', !!nt); }
  const key = P.mode === 'pad' ? ['A', 'Y'] : ['Enter', ph === 'card' ? 'E' : 'Enter'], q = b && P.mode !== 'touch' && ph !== 'card' ? `${ph === 'lobby' || ph === 'seat' || ph === 'run' ? P.mode === 'pad' ? 'A' : 'Enter' : key[0]}|${b[0] || b[1]}` : ''; if (set('ask', q)) { const [k, v] = q.split('|'); E.ask.innerHTML = q ? `<kbd>${k}</kbd>${safe(v)}` : ''; E.ask.classList.toggle('on', !!q); }
  if (!ph) { show(false); return; } if (ph === 'lobby') { const n = run ? Math.max(0, Math.ceil(run.at - t)) : 0, w = [...members.values()].map(m => m.name).join(', '), v = `Starts in ${n} s`, z = w ? 'With ' + w : 'Waiting for the others. They have to be in the pit'; put('c1', v); put('c2', z); put('c3', P.car ? '' : 'Take a machine'); show(true); return; } if (ph === 'seat') { put('c1', 'Take a machine'); put('c2', 'It starts when you sit in it'); put('c3', ''); show(true); return; }
  if (ph === 'count') { put('count', String(G.count || '')); show(false); return; }
  if (ph === 'run') {
    put('clock', mmss(clock)); if (set('hurry', clock < 10)) E.clock.classList.toggle('hurry', clock < 10); put('score', num(G.score)); put('mult', G.mult > 1 ? '×' + G.mult : ''); const w = G.mult ? Math.max(0, G.chain / RUN.chain).toFixed(2) : '0'; if (set('w', w)) E.bar.style.transform = `scaleX(${w})`; put('best', G.air ? `Best jump ${G.air.toFixed(1)} s, ${G.len.toFixed(0)} m` : 'No jump yet');
    const e = cam.matrixWorld.elements, fx = -e[8], fz = -e[10]; let bi = -1, bd = 1e9, ba = 0, bq = 0; for (let i = 0; i < GATES.length; i++) { if (G.mask >> i & 1) continue; const x = GATES[i][0] - here.x, z = GATES[i][1] - here.z, d = Math.sqrt(x * x + z * z), a = Math.atan2(fx * z - fz * x, fx * x + fz * z), w = d * (1.35 - .35 * Math.cos(a)) * (i === aim ? .75 : 1); if (w < bd) { bd = w; bi = i; ba = a; bq = d; } } aim = bi; put('flag', bi < 0 ? 'All flags' : `${Math.round(bq / 5) * 5} m   ${G.flags}/${GATES.length}`); const r = bi < 0 ? 'x' : (ba * 57.3 | 0); if (set('r', r)) { E.arrow.style.display = bi < 0 ? 'none' : ''; if (bi >= 0) E.arrow.style.transform = `rotate(${r}deg)`; }
    if (set('count', '')) E.count.textContent = ''; if (G.t < .9) { put('count', 'Go'); }
    callT -= hudT; if (calls.length && (callT < 1 || callT < 1.5 && calls[0].big)) { const c = calls.shift(); put('c1', c.name); put('c2', c.sub); put('c3', c.pts); callT = 2.4; E.call.classList.toggle('big', c.big); E.call.classList.remove('pop'); void E.call.offsetWidth; E.call.classList.add('pop'); } show(callT > 0);
    if (members.size) { const L = rows().map(m => `<div${m.me ? ' class="me"' : ''} style="color:${m.color}"><span>${safe(m.name)}${m.left ? ' (left)' : ''}</span><b>${num(m.p)}</b></div>`).join(''); if (set('list', L)) E.list.innerHTML = L; } return;
  }
  if (ph === 'card') { show(false); card(P, b); }
}
const show = v => { if (set('call', v)) E.call.classList.toggle('on', v); };
function card(P, b) {
  const R = G.rec, B = R.best, f = R.fresh, k = P.mode === 'pad' ? ['A', 'Y'] : ['Enter', 'E'], foot = P.mode === 'touch' || !b ? '' : `<p class="keys"><kbd>${k[0]}</kbd>${safe(b[0])}<kbd>${k[1]}</kbd>${b[1]}</p>`; let h;
  if (members.size) {
    const L = rows(), done = L.every(m => m.f || m.left) || G.t > 6, top = (q, min) => { const m = Math.max(...L.map(r => r[q])); return m > min ? m : 1e9; }, bp = top('p', 0), bt = top('t', 0), bl = top('l', 0), c = (v, w, txt) => `<td${v === w && done ? ' class="win"' : ''}>${txt}</td>`, first = L[0];
    h = `<h3>${!done ? 'Waiting for the others' : first.name === 'You' ? 'You win' : safe(first.name) + ' wins'}</h3><table><tr><th></th><td>Points</td><td>Most air</td><td>Longest</td><td>Flags</td></tr>${L.map(m => `<tr><th style="color:${m.color}">${safe(m.name)}${m.left ? ' (left)' : ''}</th>${c(m.p, bp, num(m.p))}${c(m.t, bt, m.t.toFixed(1) + ' s')}${c(m.l, bl, m.l.toFixed(0) + ' m')}<td>${m.g}</td></tr>`).join('')}</table><p>${f.score && G.score ? 'A new record of your own' : 'Your record: ' + num(B.score)}</p>`;
  } else { const r = (n, v, z, k) => `<tr><th>${n}</th><td>${v}</td><td${f[k] && B.runs > 1 ? ' class="win"' : ''}>${B.runs < 2 ? '' : f[k] ? 'New record' : 'best ' + z}</td></tr>`; h = `<h3>${num(G.score)}<small> points</small></h3><table>${r('Most air', G.air.toFixed(1) + ' s', B.air.toFixed(1) + ' s', 'air')}${r('Longest jump', G.len.toFixed(0) + ' m', B.len.toFixed(0) + ' m', 'len')}${r('Highest', G.high.toFixed(1) + ' m', B.high.toFixed(1) + ' m', 'high')}${r('Best combo', num(G.combo), num(B.combo), 'combo')}${r('Flags', G.flags + ' of ' + GATES.length, B.flags, 'flags')}</table><p>${f.score && G.score ? B.runs < 2 ? 'Your first run' : 'Your best run so far' : 'Your best run: ' + num(B.score)}${R.cls && B.cls[R.cls] ? `  ·  ${R.cls}: ${num(B.cls[R.cls])}` : ''}</p>`; }
  h += foot; if (set('card', h)) E.card.innerHTML = h;
}
