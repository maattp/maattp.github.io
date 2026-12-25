// Where a grain wagon is emptied: two pits with a scale at the grain elevators, and four farms with bins that an auger on wheels fills. Built like the elevators, while the game runs: nothing here is in the baked files.
// The scales, the pit at the second place, the augers and two of the bins are guessed; no farm or company is named.
import { works, GALV, BLACK, YELLOW, STONE, DARK, TONE } from './steelwork.js';
const rad = d => d * Math.PI / 180, RED = [.36, .045, .035], frame = (x, z, deg) => { const c = Math.cos(rad(deg)), q = Math.sin(rad(deg)); return (s, v) => [x + s * c - v * q, z + s * q + v * c]; };
// x, z, deg: the middle of the grate or hopper and the way one drives over or past it; l, w: half length and half width of what catches the grain. scale: the same for the deck
export const POINTS = [
  { kind: 'pit', x: -15113, z: -5323.4, deg: -9.1, l: 3, w: 2.15, scale: { x: -15152, z: -5356.6, deg: -9.1, l: 9, w: 1.75 } },
  { kind: 'pit', x: -16089.4, z: -9102.6, deg: 79, l: 2.6, w: 2.15, scale: { x: -16093.1, z: -9121.6, deg: 79, l: 9, w: 1.75 } },
  { kind: 'bin', x: 1495, z: -123, deg: -90, l: 1.05, w: .78, bin: [1509.5, -116.5, 4.1, 6.4, 8.6], own: 1 },
  { kind: 'bin', x: -1057.4, z: -3216.2, deg: 192, l: 1.05, w: .78, bin: [-1058.3, -3228.9, 2.8, 5, 6] },
  { kind: 'bin', x: 6096.2, z: -394.5, deg: 90, l: 1.05, w: .78, bin: [6089.7, -379.8, 3.9, 6.9, 8.4] },
  { kind: 'bin', x: -1599.6, z: 2533.5, deg: -90, l: 1.05, w: .78, bin: [-1587.6, 2536.2, 4, 6.2, 8.3], own: 1 },
];
// a deck of steel plates between two yellow kerbs, level with the ground, and a post at each corner
function deck(W, { x, z, deg, l, w }) {
  const f = frame(x, z, deg), a = rad(deg), n = 9; for (let i = 0; i < n; i++) { const p = [], s0 = -l + 2 * l * i / n + .02, s1 = -l + 2 * l * (i + 1) / n - .02; for (const [s, v] of [[s0, -w], [s1, -w], [s1, w], [s0, w]]) { const [X, Z] = f(s, v); p.push([X, W.g(X, Z) + .045, Z]); } W.quad(...p, [0, 1, 0], i & 1 ? [.19, .19, .185] : [.215, .21, .20]); }
  for (const s of [-1, 1]) { const [X, Z] = f(s * (l + .75), 0), e = []; for (const [u, v, h] of [[l, -w, .045], [l, w, .045], [l + 1.5, w, .0], [l + 1.5, -w, .0]]) { const [A, B] = f(s * u, v); e.push([A, W.g(A, B) + h + .012, B]); } W.quad(...e, [0, 1, 0], TONE[STONE]); void X; void Z; }
  for (const v of [-w - .1, w + .1]) for (let i = 0; i < 6; i++) { const A = f(-l + 2 * l * i / 6, v), B = f(-l + 2 * l * (i + 1) / 6, v); W.bar([A[0], W.g(...A) + .08, A[1]], [B[0], W.g(...B) + .08, B[1]], .06, YELLOW, { see: 420 }); }
  for (const s of [-l, l]) for (const v of [-w - .75, w + .75]) { const [X, Z] = f(s, v), y = W.g(X, Z); W.cone(X, y - .1, Z, .10, .10, 1.1, TONE[YELLOW]); W.post(X, Z, .13); }
  /* the read-out on its post beside the way in */ const [X, Z] = f(-l * .15, -w - 1.7), y = W.g(X, Z); W.bar([X, y, Z], [X, y + 1.7, Z], .05, GALV, { see: 420 }); W.box(X, y + 1.6, Z, deg, .62, .34, .2, TONE[BLACK]); W.post(X, Z, .16);
}
function grate(W, { x, z, deg, l, w }) {
  /* laid over the ground in small pieces: the yard of the second elevator falls one metre in seven across the lane */ const f = frame(x, z, deg), up = (s, v, h) => { const [X, Z] = f(s, v); return [X, W.g(X, Z) + h, Z]; };
  const lay = (L, B, h, col) => { for (let i = 0; i < 6; i++) for (let k = 0; k < 6; k++) { const a = -L + L * i / 3, b = a + L / 3, c = -B + B * k / 3, d = c + B / 3; W.quad(up(a, c, h), up(b, c, h), up(b, d, h), up(a, d, h), [0, 1, 0], col); } }; lay(l + .25, w + .25, .02, TONE[STONE]); lay(l, w, .034, [.02, .02, .021]);
  for (let i = 0; i <= 20; i++) { const s = -l + 2 * l * i / 20; for (let k = 0; k < 4; k++) W.bar(up(s, -w + w * k / 2, .045), up(s, -w + w * (k + 1) / 2, .045), .022, GALV, { see: 90 }); } for (const v of [-w, 0, w]) for (let k = 0; k < 4; k++) W.bar(up(-l + l * k / 2, v, .055), up(-l + l * (k + 1) / 2, v, .055), .03, GALV, { see: 200 });
}
// hopper on the ground, a long tube up to the lid of the bin on an axle of its own, electric motor
function auger(W, p) {
  const [bx, bz, r, eave, peak] = p.bin, g = W.g(p.x, p.z), y1 = W.g(bx, bz) + peak + .75, D = Math.hypot(bx - p.x, bz - p.z), ux = (bx - p.x) / D, uz = (bz - p.z) / D, a0 = Math.atan2(uz, ux) * 180 / Math.PI, A = [p.x + ux * .1, g + .22, p.z + uz * .1], B = [bx, y1, bz], at = t => A.map((v, i) => v + (B[i] - v) * t);
  if (p.own) { W.disc(bx, W.g(bx, bz) - .5, bz, r + .35, .62, TONE[STONE]); W.bin(bx, bz, r, eave, peak, { ladder: a0 + 100, face: a0 + 60, y: W.g(bx, bz) + .1 }); }
  { const f = frame(p.x, p.z, p.deg), P = (s, v, h) => { const [X, Z] = f(s, v); return [X, g + h, Z]; }, q = [[-1, -1], [1, -1], [1, 1], [-1, 1]], hi = q.map(([s, v]) => P(s * p.l, v * p.w, .58)), lo = q.map(([s, v]) => P(s * .42, v * .3, .06)), c = Math.cos(rad(p.deg)), d = Math.sin(rad(p.deg)); /* funnel, seen from both sides */ for (let i = 0; i < 4; i++) { const j = (i + 1) % 4, N = [[d, -.6, -c], [c, -.6, d], [-d, -.6, c], [-c, -.6, -d]][i]; W.quad(lo[i], lo[j], hi[j], hi[i], N, RED); { const k = (q, h, d) => q.map((v, a) => a === 1 ? v + d : v + (([p.x, 0, p.z][a] - v) * h)); W.quad(k(lo[j], .06, .03), k(lo[i], .06, .03), k(hi[i], .03, 0), k(hi[j], .03, 0), N.map(v => -v), [.30, .30, .29]); } W.bar(hi[i], hi[j], .025, GALV, { see: 260 }); } W.quad(...lo.map(q => [q[0], q[1] + .035, q[2]]), [0, 1, 0], [.05, .05, .05]); W.post(...f(-.5, 0), .45); W.post(...f(.5, 0), .45); }
  W.bar(A, B, .135, GALV); const e = at(1), s = [bx, y1 - .75, bz]; W.bar(e, s, .12, GALV); /* the axle under its frame, wheels and the two long struts */ const m = at(.42), k = [m[0], W.g(m[0], m[2]), m[2]], vx = -uz, vz = ux; for (const s of [-1, 1]) { const w = [k[0] + vx * s * 1.15, W.g(k[0] + vx * s * 1.15, k[2] + vz * s * 1.15) + .36, k[2] + vz * s * 1.15]; W.bar(w, [m[0], m[1] - .12, m[2]], .045, GALV, { see: 420 }); W.bar(w, at(.12).map((v, i) => i === 1 ? v - .05 : v), .035, GALV, { see: 420 }); if (m[1] - k[1] > 2.5) W.bar(w, at(.68).map((v, i) => i === 1 ? v - .12 : v), .03, GALV, { see: 420 }); W.wheel(w, [vx, 0, vz], .36, .2); W.post(w[0], w[2], .4); } W.bar([k[0] - vx * 1.15, k[1] + .36, k[2] - vz * 1.15], [k[0] + vx * 1.15, k[1] + .36, k[2] + vz * 1.15], .05, DARK, { see: 260 });
  const o = at(.085); W.box(o[0] + vx * .24, o[1] - .02, o[2] + vz * .24, a0, .40, .22, .22, [.05, .12, .30]); W.box(o[0], o[1] + .1, o[2], a0, .62, .22, .24, TONE[YELLOW]);
}
POINTS.forEach((p, i) => { const q = p.scale; if (q) works('scale' + i, (p.x + q.x) / 2, (p.z + q.z) / 2, 34, W => { deck(W, q); if (i === 1) grate(W, p); }, 500); else works('auger' + i, p.x, p.z, 26, W => auger(W, p), 900); });
