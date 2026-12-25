// The dam on the Saugeen beside the Town Park: a broad concrete sill in three steps, the overflow slab at its north end, a second, dry overflow beyond it with its pool, and on the south bank the place to look from, with the trail,
// benches and stones. Lines from the aerial photo, levels from the laser (dams.js has the water). The rail on the wall and the warning board are guesses: no picture shows that side.
import { K } from './city.js';
import { BLK, CON } from './downtown.js';
import { solid, RAIL } from './strip.js';
import { bar, tri3, quad3, mow } from './places.js';
import { GRAVEL, CONCRETE } from './farmlanes.js';
import { yard, lane, facing, two } from './neustadt.js';
import { clearTrees as trees } from './mildmay.js';
import { deckAt, slab } from './slabs.js';
import { height, COVER } from './ground.js';
import { LANDS } from './dams.js';
import { plot, face, seat, danger, GAL } from './durham-dams.js';
export const PALE = [.47, .45, .40], WETC = [.20, .18, .145], GREY = [.37, .355, .32];
const h1 = (a, b = 0) => { const q = Math.sin(a * 127.1 + b * 311.7) * 43758.5453; return q - Math.floor(q); };
export const inside = (P, x, z) => { let on = false; for (let i = 0, j = P.length - 1; i < P.length; j = i++) if (P[i][1] > z !== P[j][1] > z && x < (P[j][0] - P[i][0]) * (z - P[i][1]) / (P[j][1] - P[i][1]) + P[i][0]) on = !on; return on; };
// a stone: two uneven rings and a cap. t, o: place in the frame, y: the ground there, R: half its length
export const rock = (F, t, o, y, R, c = .40, tone = [1, .96, .88]) => { const q = [0, 1, 2, 3, 4, 5].map(i => { const a = i / 6 * 6.283 + h1(t, o) * 3, r = R * (.78 + h1(i + t, o) * .4); return [Math.cos(a) * r, Math.sin(a) * r * (.62 + h1(o, t) * .3), h1(i, t + o)]; }), H = R * (.5 + h1(t + 3, o) * .4), col = k => tone.map(v => v * c * k), B = q.map(p => F.p(t + p[0], y - R * .4, o + p[1])), M = q.map(p => F.p(t + p[0] * .86, y + H * (.55 + p[2] * .3), o + p[1] * .86)), T = F.p(t, y + H, o);
  for (let i = 0; i < 6; i++) { const j = (i + 1) % 6; quad3(F.B, B[j], B[i], M[i], M[j], K.concrete, col(.8 + q[i][2] * .25)); tri3(F.B, M[j], M[i], T, K.concrete, col(.95 + q[i][2] * .15)); } };
// a wall along [s, v, top, foot] (heights over the sea), d thick, solid, and one can walk on it. o.walk: metres of its top that carry feet
export const wall = (f, P, d = .5, c = GREY, o = {}) => { for (let i = 1; i < P.length; i++) { const a = P[i - 1], b = P[i], L = Math.hypot(b[0] - a[0], b[1] - a[1]), u = [(b[0] - a[0]) / L, (b[1] - a[1]) / L], e = o.e ?? d * .4, h = d / 2;
  facing(0, 0, 'S', F => { const Q = (k, side, y) => { const p = k ? b : a, x = k ? e : -e; return [p[0] + u[0] * x - u[1] * h * side, y - F.y0, p[1] + u[1] * x + u[0] * h * side]; }, U = 1.15, wet = c.map(v => v * .55), up = (k, y) => Math.min(y, (k ? b : a)[3] + (o.wet ?? 0));
    for (const s of [1, -1]) { const n = [-u[1] * s, 0, u[0] * s]; face(F, [Q(0, s, up(0, a[2] - .1)), Q(1, s, up(1, b[2] - .1)), Q(1, s, b[2]), Q(0, s, a[2])], n, K.concrete, c); if (o.wet) face(F, [Q(0, s, a[3] - 1.2), Q(1, s, b[3] - 1.2), Q(1, s, up(1, b[2] - .1)), Q(0, s, up(0, a[2] - .1))], n, K.concrete, wet); else face(F, [Q(0, s, a[3] - 1.2), Q(1, s, b[3] - 1.2), Q(1, s, b[3]), Q(0, s, a[3])], n, K.concrete, wet); }
    face(F, [Q(0, 1, a[2]), Q(1, 1, b[2]), Q(1, -1, b[2]), Q(0, -1, a[2])], [0, 1, 0], K.concrete, c.map(v => v * U)); face(F, [Q(0, 1, a[3] - 1), Q(0, -1, a[3] - 1), Q(0, -1, a[2]), Q(0, 1, a[2])], [-u[0], 0, -u[1]], K.concrete, c); face(F, [Q(1, 1, b[3] - 1), Q(1, -1, b[3] - 1), Q(1, -1, b[2]), Q(1, 1, b[2])], [u[0], 0, u[1]], K.concrete, c);
    if (o.deck !== 0) { const [x0, , z0] = F.p(0, 0, 0), n = Math.max(1, Math.ceil(Math.max(L / 6, Math.abs(b[2] - a[2]) / .25))); for (let k = 0; k < n; k++) { const m = (k + .5) / n; deckAt(x0 + (a[0] + (b[0] - a[0]) * m) * F.r[0] + (a[1] + (b[1] - a[1]) * m) * F.n[0], z0 + (a[0] + (b[0] - a[0]) * m) * F.r[1] + (a[1] + (b[1] - a[1]) * m) * F.n[1], F.r[0] * u[0] + F.n[0] * u[1], F.r[1] * u[0] + F.n[1] * u[1], L / n + .05, d, a[2] + (b[2] - a[2]) * m); } } });
  if (o.solid !== 0) RAIL.push([f, a[0], a[1], b[0], b[1], o.solid || 1.2, d]); } };
const X0 = -245, Z0 = -1000, W = P => P.map(([x, z, ...r]) => [x - X0, z - Z0, ...r]);
// ---- the overflow slab: a low ridge along the pond, then a gentle fall to the lower steps
const R1 = [-232.8, -1031.4], RU = [-.5087, .8609], slabY = (x, z) => { const d = -(x - R1[0]) * RU[1] + (z - R1[1]) * RU[0]; return d < 0 ? 264.15 + d * .5 : 264.15 - d * .115; };
const SLAB = [[-242.4, -1035], [-231.2, -1033.4], [-232.6, -1028.6], [-235.2, -1024.2], [-239.2, -1020.2], [-244.2, -1020], [-246.6, -1024.6]], RIDGE = [[-232.2, -1033.5], [-239.6, -1020.2]];
// ---- the second overflow, dry but in a flood: flat along the grass, then down to its pool
const C0 = [-220.6, -1048.5], CU = [-.7270, -.6866], CL = 15, CD = 15.2, chuteY = d => d < 3.6 ? 264.3 - d * .02 : Math.max(259.7, 264.23 - (d - 3.6) * .39);
const CV = [-.838, -.546].map((v, i, a) => v / Math.hypot(...a)), CHUTE = [[-231.4, -1058.7], [-220.6, -1048.5], [-225.4, -1041.5], [-238.1, -1049.8]];
const POOL = [[-232.5, -1057], [-238, -1049.6], [-242, -1048.4], [-249, -1053], [-256, -1057], [-262, -1060], [-260.5, -1065], [-257, -1069], [-251.5, -1073.5], [-246, -1071.5], [-239, -1066]];
const fall2 = (x, z) => (x - (-223)) * CV[0] + (z - (-1045)) * CV[1];
/* a corner of the river that the map had for a lawn */
const BAY = [[-302, -1018], [-268, -1018], [-268, -993.5], [-284, -992.5], [-302, -994]];
LANDS.push(put => { put(-304, -1020, -266, -990, (x, z, y, water) => { if (inside(BAY, x, z)) { water(260.1); return Math.min(y, z > -998 ? 259.75 : 259.2); } }); put(-268, -1080, -214, -1014, (x, z, y, water) => { if (inside(SLAB, x, z)) return slabY(x, z) - .12; if (inside(CHUTE, x, z)) return chuteY(fall2(x, z)) - .15; if (inside(POOL, x, z)) { water(260.15); return Math.min(y, 259.1); } }); put(-262, -996, -236, -984, (x, z, y) => inside(FLOOR, x, z) || inside(FLOOR, x - 1, z + .5) ? Math.max(y, 265.38) : null); });
const FLOOR = [[-249.4, -993.4], [-245.7, -992], [-243.9, -988.5], [-242.8, -980.6], [-242.2, -976.2], [-244.8, -976], [-245.6, -980.6], [-246.9, -987.2], [-248.4, -989.2], [-251, -990.4]];
for (const [x0, z0, x1, z1, w] of [[-250.4, -992, -246.4, -990.4, 2.6], [-245.9, -990.6, -244.6, -986.8, 2.6], [-245.1, -987.6, -243.8, -976.1, 2.6]]) { const L = Math.hypot(x1 - x0, z1 - z0), r = [(x1 - x0) / L, (z1 - z0) / L]; slab([x0, z0], r, [-r[1], r[0]], 0, L, -w / 2, w / 2, 265.43); }
// the map of the paving had shadows and bare earth here for asphalt
const fix = COVER.fix; COVER.fix = D => { fix?.(D); const N = COVER.n; for (let z = -1080; z < -957; z++) D.fill(0, (z + N / 2) * N + N / 2 - 330, (z + N / 2) * N + N / 2 - 196); };
plot('HD', X0, Z0, 0, f => {
  const C = K.concrete; trees(-14, 15, -36, -18); trees(4, 27, -60, -40); trees(-13, 5, -12, 27); trees(-30, 2, -13, 9); trees(-78, 4, 17, 25); trees(-20, 4, 6, 16);
  facing(0, 0, 'S', F => { const p = (x, z, y) => [x - X0, y - F.y0, z - Z0], P = (x, z) => p(x, z, slabY(x, z)), up = [0, 1, 0];
    /* the slab in bays, as it was poured: each a shade of its own */
    const [r0, r1] = RIDGE, lo0 = SLAB[0], lo1 = SLAB[6], mix = (a, b, k) => [a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k], N = 4; for (let i = 0; i < N; i++) { const a = mix(r0, r1, i / N), b = mix(r0, r1, (i + 1) / N), c = mix(lo0, lo1, (i + 1) / N), d = mix(lo0, lo1, i / N); for (let j = 0; j < 2; j++) { const q = [mix(a, d, j / 2), mix(b, c, j / 2), mix(b, c, (j + 1) / 2), mix(a, d, (j + 1) / 2)], k = 1 - h1(i, j) * .10 - j * .05; face(F, q.map(v => P(...v)), up, C, PALE.map(v => v * k)); } }
    face(F, [P(...r1), P(-244.2, -1020), P(...lo1)], up, C, PALE.map(v => v * .86)); const U = [SLAB[1], SLAB[2], SLAB[3], SLAB[4]]; for (let i = 0; i < 3; i++) face(F, [P(...mix(r0, r1, i / 3)), P(...U[i]), P(...U[i + 1]), P(...mix(r0, r1, (i + 1) / 3))], up, C, GREY);
    const rim = [SLAB[4], SLAB[5], SLAB[6], SLAB[0]], mid = [(-238 - X0), 0, (-1027 - Z0)]; for (let i = 1; i < rim.length; i++) { const a = rim[i - 1], b = rim[i], n = [b[1] - a[1], 0, a[0] - b[0]], s = n[0] * ((a[0] + b[0]) / 2 + 238) + n[2] * ((a[1] + b[1]) / 2 + 1027) < 0 ? -1 : 1, w = n.map(v => v * s), ya = slabY(...a), yb = slabY(...b); face(F, [p(...a, ya - .35), p(...b, yb - .35), p(...b, yb), p(...a, ya)], w, C, GREY); face(F, [p(...a, 260.5), p(...b, 260.5), p(...b, yb - .35), p(...a, ya - .35)], w, C, WETC); }
    /* the second overflow and its curbs */
    const [n0, e0, e1, n1] = CHUTE, D = [0, .24, .5, .76, 1]; for (let j = 0; j < 4; j++) for (let i = 0; i < 3; i++) { const q = (u, v) => { const a = mix(e0, e1, u), b = mix(n0, n1, u), m = mix(a, b, D[v]); return p(m[0], m[1], chuteY(fall2(...m))); }, k = 1 - h1(i + 5, j) * .10; face(F, [q(i / 3, j), q((i + 1) / 3, j), q((i + 1) / 3, j + 1), q(i / 3, j + 1)], up, C, (j === 1 ? GREY : PALE).map(v => v * k)); }
    /* the floor of the lookout along its wall */
    face(F, FLOOR.map(q => p(...q, 265.43)), up, C, PALE);
    /* stones along the shore under the lookout, on the point between the pools */
    for (let i = 0; i < 46; i++) { const x = -259 - h1(i) * 34, z = -990.6 - h1(i, 2) * 3.4, y = height(x, z); rock(F, x - X0, z - Z0, Math.max(y, 259.7) - F.y0, .3 + h1(i, 3) * .5, .26 + h1(i, 4) * .14); }
    for (let i = 0; i < 16; i++) { const x = -243.5 + h1(i, 5) * 8, z = -985 + h1(i, 6) * 9; if (height(x, z) < 264.9 && x > -242.6) rock(F, x - X0, z - Z0, height(x, z) - F.y0, .25 + h1(i, 7) * .4, .30 + h1(i, 8) * .12); }
    [[-243, -971.9], [-240.4, -971], [-238, -969.9], [-235.4, -968.6], [-232.9, -967.3], [-230.5, -966.6]].forEach(([x, z], i) => { rock(F, x - X0, z - Z0, height(x, z) - F.y0, .48 + h1(i, 9) * .14, .50); solid(F, x - X0, z - Z0, .5); }); });
  // the walls: between the overflows and the river, and the wing of the south bank
  wall(f, W([[-254.8, -1040.6, 261.5, 260], [-249, -1038, 262.9, 260.4], [-242.4, -1035, 264.45, 261.2], [-231.6, -1033.4, 264.5, 263.4], [-225.6, -1037, 264.55, 263.6], [-226, -1041.8, 264.55, 263.6]]), .55, GREY, { wet: .9 });
  wall(f, W([[-249, -1038, 262.9, 260.4], [-254.8, -1040.6, 261.5, 260]]), .5, GREY, { deck: 0, solid: 0 });
  wall(f, W([[-232, -1059.2, 260.8, 259.6], [-222.6, -1050.3, 264.55, 263.6], [-220.8, -1048.6, 264.6, 264]]), .35, PALE, { deck: 0, solid: .3 }); wall(f, W([[-238.4, -1049.4, 260.9, 259.6], [-226, -1041.8, 264.55, 264]]), .35, PALE, { deck: 0, solid: .3 });
  wall(f, W([[-258.6, -995.3, 261.4, 260], [-255.6, -994.7, 262.9, 260.6], [-249.4, -993.6, 265.35, 262.4], [-245.6, -992.2, 265.8, 262.6], [-243.7, -988.6, 265.8, 263], [-242.6, -980.6, 265.8, 263.4], [-242, -976.2, 265.75, 264.6]]), .45, GREY, { wet: .75 });
  facing(0, 0, 'S', F => { const L = W([[-249.2, -993.5], [-245.6, -992.2], [-243.7, -988.6], [-242.6, -980.6], [-242, -976.2]]), y = 265.75 - F.y0; for (let i = 1; i < L.length; i++) { const a = L[i - 1], b = L[i], n = Math.max(1, Math.round(Math.hypot(b[0] - a[0], b[1] - a[1]) / 2.2)); for (const q of [.32, .66]) bar(F, [a[0], y + q, a[1]], [b[0], y + q, b[1]], .024, GAL, K.metal); for (let k = i > 1 ? 1 : 0; k <= n; k++) { const t = a[0] + (b[0] - a[0]) * k / n, o = a[1] + (b[1] - a[1]) * k / n; F.box(t - .028, t + .028, y - .1, y + .69, o - .028, o + .028, K.metal, GAL); } } });
  // the place itself, the trail along the river, the winding path behind it
  yard(f, W([[-249.4, -992.9], [-245.8, -991.8], [-244.1, -988.6], [-242.9, -980.6], [-242.2, -975.6], [-243, -972.8], [-249, -974.2], [-257.4, -977], [-262, -978.6], [-262, -981.8], [-257, -982.6], [-252.4, -985.6]]), GRAVEL);
  const way = (P, w) => lane(f, W(P), w, GRAVEL); way([[-318, -978.7], [-300, -980.3], [-283, -981.4], [-268, -980.4], [-257, -978.6], [-248, -976]], 4.2); way([[-250, -976.4], [-242, -974], [-233.6, -970.2], [-225.2, -966.5], [-210.5, -961.2], [-193, -955], [-179, -951]], 2.8); way([[-318, -960], [-306, -963.6], [-293, -965.6], [-284, -964.6], [-276.7, -963], [-270.6, -962.7], [-265.5, -963.7], [-259.6, -968.4], [-255.5, -975], [-254, -978]], 2.4); way([[-318, -979], [-317.4, -976], [-316.7, -972.5]], 2.2);
  mow(f, -40, -5, 6, 18, 9, 1); mow(f, -14, 21, -54, -35, 9, 1); mow(f, 12, 24, -36, -24, 9, 1); mow(f, -74, 3, 24, 44, 11); mow(f, 3, 40, 32, 50, 11);
  seat(-24.5, 28.6, 'N'); seat(-29.9, 35.2, 'S'); seat(-4.4, 27.2, 'N'); seat(-1.6, 14.8, 'E');
  // the bed of mulch with its shrubs
  facing(-64.5, 31, 'S', F => { const E = []; for (let i = 0; i < 14; i++) { const a = i / 14 * 6.283; E.push([Math.cos(a) * 3.9, .06 + height(X0 - 64.5 + Math.cos(a) * 3.9, Z0 + 31 + Math.sin(a) * 1.9) - F.y0, Math.sin(a) * 1.9]); } face(F, E, [0, 1, 0], K.concrete, [.16, .075, .045]); for (let i = 0; i < 9; i++) F.flora(-3 + i * .75, (i % 3 - 1) * .8, .1, .8, .6, i % 4, 2); });
  facing(-6.6, 9.4, 'S', F => { for (const t of [-.5, .5]) { F.box(t - .04, t + .04, -.4, 2.1, -.04, .04, K.metal, GAL); solid(F, t, 0, .12); } two(F, -.62, .62, 1.05, 2.05, .03, danger(['DANGER', 'Dam', 'Fast Water', 'Keep Off']), { lit: .2, c: [.5, .5, .5] }); });
});
