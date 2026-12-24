// A round of disc golf in the Hanover Town Park. On foot at a tee the player is asked to play; then the look aims, a held button builds up strength, letting go throws. The course and the flight: discflight.js.
import { THREE, U, clamp, lerp } from './core.js';
import { HOLES, DISCS, release, fly, table, strength } from './discflight.js';
import { height } from './ground.js'; import { groundY } from './physics.js'; import { waterY } from './water.js'; import { roadAt } from './roads.js';
import { trunks } from './trees.js'; import { buildingsNear } from './city.js'; import { VP } from './cars.js'; import { discSound } from './audio.js';
import { uniform } from './fast.js';
import { varying, vec2, vec4, float, mrt, normalize, positionGeometry, normalGeometry, cameraViewMatrix } from 'three/tsl';
const v3 = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), COLOR = [[.95, .20, .03], [.02, .32, .85], [.90, .80, .05]], TAB = [], MOST = 10, FULL = 1.15;
export const G = { on: false, hole: 0, disc: 0, throws: 0, card: [], phase: '', t: 0, p: 0, tilt: 0, want: 0, left: 0 };
let o = null, armed = false, charge = -1, say = () => {}, base = v3(), cp = v3(), near = { T: [], W: [] }, el = null, shown = {};
const toBasket = (x, z) => Math.hypot(base.x - x, base.z - z), par = () => HOLES[G.hole][0];
export function offer(P) { if (G.on || P.air || P.swim) return null; for (let i = 0; i < 9; i++) { const h = HOLES[i]; if (Math.hypot(P.pos.x - h[2], P.pos.z - h[3]) < 3.2) return { golf: i, name: 'hole ' + (i + 1) }; } return null; }
export function start(i, P, tell) { say = tell; G.on = true; G.card = Array(9).fill(0); G.disc = 0; tee(i, P); const m = P.mode; say(m === 'touch' ? 'Look to aim. Hold Throw, let go to release' : m === 'pad' ? 'Look to aim. Hold A, let go to throw' : 'Look to aim. Hold Space, let go to throw'); }
export function quit() { G.on = false; G.phase = ''; o = null; charge = -1; if (el) el.className = ''; }
function tee(i, P) { G.hole = i; G.throws = 0; const h = HOLES[i]; base.set(h[4], height(h[4], h[5]) + .1, h[5]); lie(P, h[2], h[3]); }
// stand where the disc lies, turned to the basket, with the disc one would take for the distance
function lie(P, x, z) {
  for (let n = 0; n < 3; n++) trunks(x, z, 2, (a, b, r) => { const dx = x - a, dz = z - b, d = Math.hypot(dx, dz) || 1, q = r + .5 - d; if (q > 0) { x += dx / d * q; z += dz / d * q; } });
  const d = toBasket(x, z); if (d < .8) { const k = .8 / (d || 1); x = base.x + (d ? (x - base.x) * k : .8); z = base.z + (z - base.z) * k; }
  P.pos.set(x, groundY(x, z), z); P.v.set(0, 0, 0); P.step = 0; P.swim = false; P.wade = 0; P.indoor = false; P.yaw = Math.atan2(x - base.x, z - base.z); G.left = toBasket(x, z); P.pitch = Math.atan2(base.y - P.pos.y - .2, Math.max(G.left, 1)); G.tilt = 0; G.phase = 'aim'; G.t = 0; o = null; armed = false; charge = -1; G.p = 0; take(G.left > 66 ? 0 : G.left > 26 ? 1 : 2);
}
function take(i) { G.disc = i; G.want = strength(TAB[i] ||= table(DISCS[i]), G.left); }
export function swap() { if (G.phase === 'aim' && charge < 0) take((G.disc + 1) % 3); }
export function use() { if (G.phase === 'card' && G.t > .6) quit(); else if (G.phase === 'aim' && charge < 0) { quit(); say('Round stopped'); } }
const NAMES = { [-3]: 'Albatross', [-2]: 'Eagle', [-1]: 'Birdie', 0: 'Par', 1: 'Bogey', 2: 'Double bogey' };
function holed(n) { G.card[G.hole] = n; G.phase = 'in'; G.t = 0; const d = n - par(); say(n === 1 ? 'Hole in one!' : (NAMES[d] || `${d} over par`) + (d < 0 ? '!' : '')); }
function throwIt(P) { const p = G.p; G.throws++; o = release(DISCS[G.disc], P.pos.x, P.pos.y + 1.25, P.pos.z, P.yaw, P.pitch, G.tilt, p); o.dry = [P.pos.x, P.pos.z]; o.t = 0; o.hits = 0; o.tap = G.left < 1.8 && Math.cos(P.yaw - Math.atan2(P.pos.x - base.x, P.pos.z - base.z)) > .9; charge = -1; G.phase = 'fly'; G.t = 0; cp.set(P.pos.x, P.pos.y + 1.68, P.pos.z); discSound('throw', .5 + p * .5); }
// one small step of the flight, with everything it can meet. True when it is over
function bump(nx, nz, keep) { const k = o.vx * nx + o.vz * nz; if (k < 0) { o.vx -= 1.5 * k * nx; o.vz -= 1.5 * k * nz; } o.vx *= keep; o.vz *= keep; o.vy *= .5; o.nx *= .6; o.nz *= .6; o.d = { ...o.d, cl: .02, ca: .5, k: 0 }; }
function flight(dt) {
  const v = fly(o, dt); o.t += dt; const g = groundY(o.x, o.z, o.y + .4), w = waterY(o.x, o.z), wet = w > g + .12;
  if (wet) { if (o.y <= w) { o.ob = 'In the river: one more throw'; discSound('water'); return true; } } else if (!(o.k = (o.k || 0) + 1 & 7)) o.dry = [o.x, o.z];
  const dx = o.x - base.x, dz = o.z - base.z, r = Math.hypot(dx, dz) || 1e-6, h = o.y - base.y;
  if (o.tap && r < .3) { o.home = true; discSound('chain', .6); return true; }      // from beside the basket, on whatever slope, it is dropped in
  if (r < .45 && h > .5 && h < 1.5) {
    if (h > .82 && h < 1.28 && r < .27) { if (v < 17 || o.rang) { o.home = true; discSound('chain', 1); return true; } o.rang = true; discSound('chain', .8); o.vx *= .3; o.vz *= .3; o.vy *= .3; }
    else if (h >= 1.27 && h < 1.42 && r < .3) { if (!o.band) discSound('chain', .4); o.band = true; bump(dx / r, dz / r, .35); }
    else if (h > .6 && h <= .84 && r < .43) { if (r < .32 && o.vy < 0) { o.home = true; discSound('chain', .5); return true; } if (o.vx * dx + o.vz * dz < 0) { discSound('chain', .35); bump(dx / r, dz / r, .3); } }
  }
  if (o.y < g + 7) for (const [x, z, q] of near.T) { const a = o.x - x, b = o.z - z, d = Math.hypot(a, b) || 1e-6; if (d < q + .08 && o.vx * a + o.vz * b < 0) { discSound('tree', clamp(v / 20, .3, 1)); bump(a / d, b / d, .4); } }
  for (const [b, W] of near.W) { if (o.y > b.y + W.r) continue; const a = o.x - W.x, c = o.z - W.z, u = a * W.c + c * W.s, t = -a * W.s + c * W.c, pu = W.w / 2 + .1 - Math.abs(u), pv = W.d / 2 + .1 - Math.abs(t); if (pu <= 0 || pv <= 0) continue; const s = pu < pv ? Math.sign(u) : Math.sign(t), nx = pu < pv ? W.c * s : -W.s * s, nz = pu < pv ? W.s * s : W.c * s, q = Math.min(pu, pv); o.x += nx * q; o.z += nz * q; discSound('tree', .5); bump(nx, nz, .4); }
  if (o.y < g + .02) { o.y = g + .02; const s = Math.hypot(o.vx, o.vz); if (o.hits++ < 3) discSound('ground', clamp(s / 14, .2, 1)); const down = Math.max(0, -o.vy); if (s < 2.4 || o.hits > 9) return true; o.vy = Math.min(down * .32, 2.2); o.vx *= .62; o.vz *= .62; o.nx *= .4; o.nz *= .4; o.d = { ...o.d, cl: .03, ca: .4, k: 0 }; }
  return o.t > 16;
}
export function step(dt, P, I) {
  G.t += dt; if (G.phase === 'aim') {
    G.tilt = clamp(G.tilt + I.mx * dt * .9, -.6, .6); if (!I.fire) armed = true;
    if (I.fire && armed) { charge = charge < 0 ? 0 : charge + dt / FULL; const c = charge % 2; G.p = c < 1 ? c : 2 - c; } else if (charge >= 0) throwIt(P);      // held too long, the strength ebbs again
  } else if (G.phase === 'fly') {
    near.T.length = near.W.length = 0; const m = Math.hypot(o.vx, o.vz) * dt + 1; trunks(o.x, o.z, m + 1, (x, z, r) => near.T.push([x, z, r])); for (const b of buildingsNear(o.x, o.z)) for (const w of b.W) near.W.push([b, w]);
    const n = Math.max(1, Math.ceil(dt * 240)); for (let i = 0; i < n; i++) if (flight(dt / n)) {
      if (o.home) { holed(G.throws); break; } if (!o.ob && roadAt(o.x, o.z, e => e.c < 5, .2)) o.ob = 'Out on the road: one more throw'; if (o.ob) G.throws++; else o.dry = [o.x, o.z];
      if (G.throws >= MOST) { holed(MOST); say('Picked up after ten'); break; } G.phase = 'rest'; G.t = 0; say(o.ob || `${Math.round(toBasket(o.x, o.z))} m left`); break; }
  } else if (G.phase === 'rest') { if (G.t > (o.ob ? 2 : 1.3)) lie(P, ...o.dry); }
  else if (G.phase === 'in' && G.t > 2.8) { let i = -1; for (let k = 1; k < 9 && i < 0; k++) if (!G.card[(G.hole + k) % 9]) i = (G.hole + k) % 9; if (i >= 0) tee(i, P); else { G.phase = 'card'; G.t = 0; const s = G.card.reduce((a, b) => a + b, 0); try { const b = +localStorage.getItem('hanover-golf') || 0; G.best = b && b <= s ? b : 0; if (!b || s < b) localStorage.setItem('hanover-golf', s); } catch { G.best = 0; } } }
}
// after the camera has been put at the player's eyes: behind the disc while it flies
const look = v3();
export function camera(dt, cam) {
  if (!o || G.phase === 'aim' || G.phase === 'card') return; const s = Math.hypot(o.vx, o.vz) || 1, b = G.phase === 'fly' ? 4.2 : 0; if (b) { const k = 1 - Math.exp(-dt * (3 + s * .25)); cp.x += (o.x - o.vx / s * b - cp.x) * k; cp.z += (o.z - o.vz / s * b - cp.z) * k; cp.y += (o.y + 1.1 - cp.y) * k; const g = Math.max(groundY(cp.x, cp.z, cp.y), waterY(cp.x, cp.z)) + .7; if (cp.y < g) cp.y = g; }
  cam.position.copy(cp); cam.lookAt(look.set(o.x, o.y + (b ? .55 : 0), o.z));
}
// ---- the disc itself: in the hand, in the air, in the basket
const M1 = uniform(new THREE.Matrix4()), M0 = uniform(new THREE.Matrix4()), TINT = uniform(new THREE.Vector3(1, 1, 1)); let mesh = null, hidden = true; const X = v3(), Y = v3(), Z = v3(), SC = v3(), A = new THREE.Matrix4();
export function initDisc(scene) {
  const m = new THREE.MeshStandardNodeMaterial({ side: THREE.DoubleSide }), wp = M1.mul(vec4(positionGeometry, 1)).xyz, n = normalize(varying(M1.mul(vec4(normalGeometry, 0)).xyz)), a = varying(VP.cur.mul(vec4(wp, 1))), b = varying(VP.prev.mul(M0.mul(vec4(positionGeometry, 1)))), N = cameraViewMatrix.mul(vec4(n, 0)).xyz.normalize();
  m.positionNode = wp; m.normalNode = N; m.colorNode = vec4(TINT, 1); m.roughnessNode = float(.42); m.metalnessNode = float(0); m.mrtNode = mrt({ normal: vec4(N.mul(.5).add(.5), .42), velocity: vec4(a.xy.div(a.w).sub(b.xy.div(b.w)).mul(vec2(.5, -.5)), 0, 1) });
  mesh = new THREE.Mesh(new THREE.LatheGeometry([[0, .010], [.055, .0092], [.088, .005], [.103, -.002], [.106, -.007], [.100, -.013], [.089, -.013], [.087, 0], [.05, .004], [0, .005]].reverse().map(p => new THREE.Vector2(...p)), 32), m); mesh.name = 'disc'; mesh.frustumCulled = false; mesh.matrixAutoUpdate = false; mesh.castShadow = true; mesh.receiveShadow = false; mesh.visible = false; scene.add(mesh);
}
export function draw(cam) {
  if (!mesh) return; if (G.on) cam.updateMatrixWorld(); if (G.size) hud(cam, ...G.size);      // every frame, or the mark over the basket stutters
  const on = G.on && G.phase !== 'card'; mesh.visible = on; if (!on) { hidden = true; return; } M0.value.copy(M1.value); TINT.value.set(...COLOR[G.disc]);
  if (o) { const home = G.phase === 'in' && o.home; Y.set(home ? .12 : o.nx, home ? 1 : o.ny, home ? .05 : o.nz).normalize(); X.set(Math.cos(o.spin), 0, Math.sin(o.spin)); Z.crossVectors(X, Y).normalize(); X.crossVectors(Y, Z); const k = clamp(cam.position.distanceTo(look.set(o.x, o.y, o.z)) / 3.2, 1, 2.4); if (home) look.set(base.x + .1, base.y + .66, base.z + .06); M1.value.makeBasis(X, Y, Z).scale(SC.set(k, k, k)).setPosition(look); }
  else { const c = Math.cos(G.tilt), s = Math.sin(G.tilt), p = G.p; look.set(.27 - .10 * p, -.29 + .03 * p, -.66 + .16 * p); X.set(c, -s, 0); Y.set(s * .97, c * .97, .24).normalize(); Z.crossVectors(X, Y).normalize(); X.crossVectors(Y, Z); M1.value.copy(cam.matrixWorld).multiply(A.makeBasis(X, Y, Z).setPosition(look)); }
  if (hidden) { M0.value.copy(M1.value); hidden = false; }
}
// ---- on the screen
const put = (k, v) => { if (shown[k] === v) return false; shown[k] = v; return true; }, sign = d => d ? (d > 0 ? '+' : '−') + Math.abs(d) : 'even';
function hud(cam, w, h) {
  if (!el) { if (!G.on) return; el = document.createElement('div'); el.id = 'golf'; el.innerHTML = '<div class="gi"></div><div class="gf"><b></b><i></i></div><div class="gp"><i></i><s></s></div><div class="gc"></div>'; document.querySelector('#hud').append(el); }
  const q = s => el.querySelector(s), c = !G.on ? '' : G.phase === 'card' ? 'on card' : G.phase === 'aim' ? 'on aim' : 'on'; if (put('c', c)) el.className = c; if (!G.on) return;
  const done = G.card.reduce((a, s, i) => a + (s ? s - HOLES[i][0] : 0), 0), m = o ? toBasket(o.x, o.z) : G.left, t = `Hole ${G.hole + 1}  ·  Par ${par()}  ·  Throw ${G.phase === 'aim' ? G.throws + 1 : G.throws}  ·  ${DISCS[G.disc].name}  ·  Round ${sign(done)}`; if (put('t', t)) q('.gi').textContent = t;
  if (G.phase === 'aim') { const p = G.p.toFixed(3) + '|' + G.want.toFixed(3); if (put('p', p)) { q('.gp i').style.transform = `scaleX(${G.p.toFixed(3)})`; q('.gp s').style.left = (G.want * 100).toFixed(1) + '%'; } }
  if (G.phase === 'card') { const s = G.card.reduce((a, b) => a + b, 0), k = 'card' + s + G.best; if (put('k', k)) { const row = (n, f, z) => `<tr><th>${n}</th>${HOLES.map((_, i) => `<td>${f(i)}</td>`).join('')}<td>${z}</td></tr>`, P = HOLES.reduce((a, b) => a + b[0], 0); q('.gc').innerHTML = `<h3>${sign(s - P) === 'even' ? 'Even par' : sign(s - P)}</h3><table>${row('Hole', i => i + 1, 'Total')}${row('Par', i => HOLES[i][0], P)}${row('You', i => G.card[i], s)}</table><p>${G.best ? 'Your best round: ' + G.best : 'Your best round so far'}</p>`; } return; }
  look.set(base.x, base.y + (G.phase === 'aim' ? 1.9 : 2.6), base.z).project(cam); const f = q('.gf'), vis = G.phase !== 'in' && look.z < 1 && Math.abs(look.x) < 1.1 && Math.abs(look.y) < 1.1; if (put('v', vis)) f.style.opacity = vis ? 1 : 0; if (vis) { f.style.transform = `translate(${((look.x + 1) / 2 * w).toFixed(1)}px,${((1 - look.y) / 2 * h).toFixed(1)}px)`; const d = (m < 10 ? m.toFixed(1) : Math.round(m)) + ' m'; if (put('d', d)) q('.gf b').textContent = d; }
}
