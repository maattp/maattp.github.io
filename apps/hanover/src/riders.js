// The people who sit in the vehicles near the eye: the figures of people.js, dressed by folk.js, with their hands on the wheel. Farther off the plain figure of the vehicle's own model does.
// They are set after drawCars, from the same places the vehicles are drawn at.
import { THREE, U, PHONE, clamp, rng } from './core.js';
import { bodies } from './cars.js';
import { dress, record } from './folk.js';
import { MAXP, SEATS, DREC, D, info } from './people.js';
export const riders = [], X = { off: false }; const places = new Array(SEATS).fill(null), OUT = PHONE ? 24 : 48, v = new THREE.Vector3(), f = new THREE.Vector3(), u = new THREE.Vector3(), L = []; let n = 0, drive, ride, last = 0, seed = 1;
// The top of the floor under the feet, metres above the road, where the seat is so low that a tall driver's shoes would come out below it
const FLOOR = { camaro69: .27, corvette: .21, camaro: .23, amphicar: .31, corolla: .23, mustang: .2, sedan10: .24, civic: .25, rav4: .32, passat: .16, model3: .19, crownvic: .23, suvgen: .3, cruze: .22, cessna: .69, piper: .73 };
const fits = b => { const h = b.model?.h; return h && h.eye && !h.bar && !h.hinge && h.n !== 'harley' && h.n !== 'tractor'; };
const drop = r => { places[r.i - MAXP] = null; riders.splice(riders.indexOf(r), 1); D[(r.i * DREC + 3) * 4 + 3] = 0; if (r.side > 0) r.car.real = false; else r.car.beside = null; };
function sit(b, side) {
  const i = places.indexOf(null); if (i < 0) return; const s = b.soul ||= b.mine ? 11 : 100 + seed++, r = { i: MAXP + i, car: b, side, seat: true, fresh: true, k: 1, x: 0, y: 0, z: 0, yaw: 0, kit: null, sx: 0, sz: 0, t: 0, ty: 0 }, old = Math.random; Math.random = rng(s * 7 + (side < 0 ? 3 : 0));      // the same person every time
  try { dress(r, { seat: side > 0 ? 'drive' : 'ride', kind: b.mine && side > 0 ? 'm' : undefined, age: b.mine ? 1 : undefined }); } finally { Math.random = old; }
  r.a = r.b = side > 0 ? drive : ride; r.fa = r.fb = 15.5; places[i] = r; riders.push(r); if (side > 0) b.real = true; else b.beside = r; return r;
}
export function stepRiders(cam, P) {
  const H = info(); drive ??= H.clips.drive[0]; ride ??= H.clips.ride[0]; const now = U.time.value, dt = clamp(now - last, 0, .1); last = now; const c = cam.position, z = cam.zoomK || 1, me = P?.on !== false && P?.car?.b;
  const far = b => X.off || b.dead || b.hidden || !b.driver || b.cockpit || !b.model ? 1e9 : b.pos.distanceTo(c) * z;
  for (let k = riders.length - 1; k >= 0; k--) { const r = riders[k]; if (far(r.car) > OUT * 1.2 || r.car.quat.x ** 2 + r.car.quat.z ** 2 > .3 || r.side < 0 && !wants(r.car)) drop(r); }
  if (n++ % 6 === 0) {
    L.length = 0; for (const b of bodies()) if (b && b.driver && far(b) < OUT && fits(b) && b.quat.x ** 2 + b.quat.z ** 2 < .3) { b.near = far(b); b.mine = b === me; L.push(b); } L.sort((a, b) => a.near - b.near);
    for (let k = 0; k < L.length; k++) { const b = L[k]; if (b.real) continue; if (riders.length >= SEATS) { let w = null; for (const r of riders) if (!w || (r.side < 0) > (w.side < 0) || (r.side < 0) === (w.side < 0) && r.car.near > w.car.near) w = r; if (w.side > 0 && w.car.near < b.near * 1.25 + 2) break; drop(w); } sit(b, 1); }
    for (const b of L) if (!b.beside && wants(b) && riders.length < SEATS - 2) sit(b, -1);
  }
  for (const r of riders) {
    const b = r.car, h = b.model.h, e = h.eye, s = r.scale, E = H.seat, S = H.size[r.kind] * s; v.set(r.side * e[0], e[1] - .01, e[2] + .03).applyQuaternion(b.quat).add(b.pos); f.set(0, 0, -1).applyQuaternion(b.quat); u.set(0, 1, 0).applyQuaternion(b.quat);
    r.yaw = Math.atan2(f.x, f.z); r.sx = -u.x / u.y; r.sz = -u.z / u.y; const ez = E[2] * S, rx = Math.sin(r.yaw) * ez, rz = Math.cos(r.yaw) * ez; r.x = v.x - rx; r.z = v.z - rz; r.y = v.y - E[1] * S - rx * r.sx - rz * r.sz;
    if (r.side > 0) { const a = 15.5 + 15 * Math.tanh(b.steer * 3.2); r.fa += (a - r.fa) * Math.min(1, dt * 9); r.fb = r.fa; } else r.fa = r.fb = r.fa + dt * 5;
    // eyes on the road, a glance aside now and then, into the bend when turning
    if ((r.t -= dt) < 0) { const q = Math.random(); r.t = .6 + Math.random() * (q < .7 ? 3.5 : 1); r.ty = q < .7 ? 0 : (Math.random() - .5) * (r.side < 0 ? 1.7 : 1.2); } const ty = clamp(r.ty + (r.side > 0 ? b.steer * 1.1 : 0), -1, 1); r.look[0] += (ty - r.look[0]) * Math.min(1, dt * 5);
    r.wink -= dt; if (r.wink < -.16) r.wink = 1.5 + Math.random() * 4; r.eye[0] = clamp(ty - r.look[0], -.5, .5) * .006; r.eye[2] = r.wink < 0 ? .95 : 0; r.eye[3] = FLOOR[b.model.name] ? Math.min(-.001, e[1] - .01 - FLOOR[b.model.name] - E[1] * S) : 0;
    record(r);
  }
}
const wants = b => b.guest || !b.mine && b.guest !== false && b.soul && b.soul % 10 < 3 && b.model.h.ws;      // guest: another player rides along (net.js)
