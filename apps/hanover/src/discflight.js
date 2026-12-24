// The disc golf course in the Town Park and how a disc flies. Plain numbers, no imports: civic.js builds the baskets from HOLES, discgolf.js plays them, and node can run the flight by itself.
// [par, feet on the sign, tee x, z, basket x, z]
export const HOLES = [[3, 342, -577.5, -889, -609, -792.5], [4, 461, -594.4, -775.7, -451.6, -835.9], [3, 212, -500.8, -873, -555.4, -887.7], [3, 312, -595.5, -958, -661, -1022], [4, 456, -657, -1036, -520, -1030.8], [3, 301, -498.6, -1033.3, -403.5, -1027.7], [3, 235, -410.9, -1003.6, -392.5, -931], [3, 295, -450.2, -916.5, -440, -1003.4], [4, 585, -453.4, -1015.7, -620.3, -999.7]];
// top: fastest throw in m/s; lift, drag; vs: the speed above which a right-hander's backhand rolls to the right, and below which it falls off to the left; k: how willingly; loft: thrown this much above where one looks
export const DISCS = [
  { name: 'Driver', top: 27.5, cl: .105, ca: 2.0, cd: .050, cq: 1.9, vs: 20.5, k: .30, loft: .15 },
  { name: 'Midrange', top: 23.5, cl: .135, ca: 2.1, cd: .068, cq: 2.0, vs: 17, k: .24, loft: .14 },
  { name: 'Putter', top: 18.5, cl: .165, ca: 2.3, cd: .090, cq: 2.1, vs: 12.5, k: .17, loft: .10 }];
const AIR = .5 * 1.2 * .0353 / .175;             // half the density of air, by area, by mass
export const speed = (d, p) => d.top * (.22 + .78 * p);
// a disc leaving the hand: yaw as the camera has it, pitch up, tilt to the right in radians
export function release(d, x, y, z, yaw, pitch, tilt, p) {
  const a = pitch + d.loft, v = speed(d, p), s = Math.sin(yaw), c = Math.cos(yaw), ca = Math.cos(a), sa = Math.sin(a), ct = Math.cos(tilt), st = Math.sin(tilt);
  return { d, x, y, z, vx: -s * ca * v, vy: sa * v, vz: -c * ca * v, nx: s * sa * ct + c * st, ny: ca * ct, nz: c * sa * ct - s * st, spin: 0 };
}
export function fly(o, dt) {
  const d = o.d, v = Math.hypot(o.vx, o.vy, o.vz) || 1e-6, ex = o.vx / v, ey = o.vy / v, ez = o.vz / v, en = ex * o.nx + ey * o.ny + ez * o.nz, al = Math.asin(Math.max(-1, Math.min(1, -en))), a = Math.max(-.6, Math.min(.6, al)), q = AIR * v * v, L = q * (d.cl + d.ca * a), D = q * (d.cd + d.cq * (a + .05) ** 2 + (Math.abs(al) > .6 ? .6 : 0));
  let lx = o.nx - en * ex, ly = o.ny - en * ey, lz = o.nz - en * ez; const l = Math.hypot(lx, ly, lz) || 1; lx /= l; ly /= l; lz /= l;
  o.vx += (lx * L - ex * D) * dt; o.vy += (ly * L - ey * D - 9.81) * dt; o.vz += (lz * L - ez * D) * dt; o.x += o.vx * dt; o.y += o.vy * dt; o.z += o.vz * dt;
  const r = d.k * Math.max(-1.1, Math.min(.5, v / d.vs - 1)) * dt, rx = ey * o.nz - ez * o.ny, ry = ez * o.nx - ex * o.nz, rz = ex * o.ny - ey * o.nx; o.nx += rx * r; o.ny += ry * r; o.nz += rz * r; const n = Math.hypot(o.nx, o.ny, o.nz); o.nx /= n; o.ny /= n; o.nz /= n;      // e x n points to the right
  o.spin += dt * 60; return v;
}
// how far each strength carries over level ground until the disc has come down to the height of the chains: [strength, metres, metres to the right]
export function table(d) { const T = []; for (let p = 0; p <= 1.0001; p += .05) { const o = release(d, 0, 1.25, 0, 0, 0, 0, p); let h = 1.25; for (let i = 0; i < 1200; i++) { fly(o, 1 / 60); h = Math.max(h, o.y); if (o.y < 1.05 && o.vy < 0) break; } T.push([p, -o.z, o.x, h]); } return T; }
export function strength(T, m) { for (let i = 1; i < T.length; i++) if (T[i][1] >= m) { const [a, b] = [T[i - 1], T[i]]; return a[0] + (b[0] - a[0]) * Math.max(0, (m - a[1]) / (b[1] - a[1] || 1)); } return 1; }
