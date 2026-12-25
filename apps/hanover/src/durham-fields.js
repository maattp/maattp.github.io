// Durham, the lots that stood empty: the Legion on the corner of Bruce and Chester Street, the soccer fields on College Street, the play corner by the river diamonds, the old burying ground's sign.
// Places from the aerial photo (0.2 m), forms and colours from street pictures of 2024. Guessed: the back of the Legion, the play gear.
import { K } from './city.js';
import { txt, bg, lin } from './facade.js';
import { DK, WH, CON, HN, GE } from './downtown.js';
import { stalls, solid, gone, line } from './strip.js';
import { bar, patch, mow, exit, pole, flags, goal, swings, climber, CHIPS } from './places.js';
import { GRAVEL, ASPHALT } from './farmlanes.js';
import { blk, gab, it0, yard, fence, facing, two, picnic, GY } from './neustadt.js';
import { clearTrees as trees } from './mildmay.js';
import { plot } from './durham-dams.js';
const TAN = [.62, .56, .42], BR = [.36, .135, .075];
const seat = (s, v) => facing(s, v, 'E', F => { for (let i = 0; i < 4; i++) { F.box(-3, 3, .38 + i * .38, .43 + i * .38, -i * .62 - .14, -i * .62 + .14, K.board2, [.33, .25, .17]); if (i) F.box(-3, 3, .02 + i * .38, .06 + i * .38, -i * .62 + .2, -i * .62 + .44, K.board2, [.30, .23, .16]); } for (const t of [-2.7, 0, 2.7]) { bar(F, [t, 0, .1], [t, 1.55, -2], .035, GY); bar(F, [t, 0, -2], [t, 1.55, -2], .035, GY); solid(F, t, -.9, .9); } });

// ==== the soccer fields and their storehouse
plot('DFS', 16149.3, -2553.3, -8, f => {
  const Y = 338.05, bk = [.27, .19, .135], rf = [.17, .10, .07]; gone(-17, -.4, -10, 14); trees(-6, 64, -3, 104);
  const roll = (G, v, w = 1.5) => { const t = G.t(v); G.box(t - w - .1, t + w + .1, 0, 2.3, 0, .04, K.trim, [.20, .14, .11]); G.box(t - w, t + w, 0, 2.2, .04, .07, K.garage, [.66, .66, .64]); G.op = (G.op || 0) + 1; };
  gab(f, Y, -14, -1.6, -7.6, 7.4, 2.75, 4.3, K.redBrick, bk, { W: G => { roll(G, -5.4); roll(G, .4); exit(G, 6.2, [.16, .34, .62], { hood: 0 }); two(G, G.t(3.6) - .45, G.t(3.6) + .45, 1.4, 2.3, .04, (g, w, h) => { bg(g, w, h, '#f4f4f0'); g.fillStyle = '#1d3f86'; g.beginPath(); g.arc(w / 2, h / 2, w * .42, 0, 7); g.fill(); txt(g, 'SOCCER', w / 2, h * .54, h * .22, HN, '#fff', { max: w * .7 }); }, { c: WH }); }, S: G => { G.box(1.4, 3.2, .9, 2.1, 0, .05, K.trim, [.3, .22, .15]); G.box(G.L - 3, G.L - 2, 0, 2.1, 0, .05, K.trim, [.22, .15, .10]); G.op = 1; }, E: G => { roll(G, 1, 1.2); }, N: G => { G.op = 1; } }, { al: 'v', metal: 1, rc: rf, sk: K.metal, sc: [.28, .19, .13] });
  /* the open end of the roof on its posts */
  facing(-7.8, 9.6, 'S', F => { const y = Y - F.y0; F.box(-6.2, 6.2, y - .5, y, -2.2, 2.4, K.concrete, CON); for (const t of [-5.9, 0, 5.9]) { F.box(t - .09, t + .09, y, y + 2.75, 1.9, 2.08, K.board2, [.22, .14, .09]); solid(F, t, 2, .15); } F.box(-6.2, 6.2, y + 2.6, y + 2.8, 1.85, 2.13, K.board2, [.22, .14, .09]);
    for (const e of [-1, 1]) { const A = [e * 6.5, y + 2.72], B = [0, y + 4.42], n = [e * 1.7, 6.5].map(v => v / 6.72), N = [F.r[0] * n[0], n[1], F.r[1] * n[0]], q = (o, d) => [F.p(A[0], A[1] + d, o), F.p(B[0], B[1] + d, o)], [a, b] = q(-2.25, .1), [c, d] = q(2.5, .1), [a1, b1] = q(-2.25, 0), [c1, d1] = q(2.5, 0), M = N.map(v => -v); const T = (P, m, k, col) => e > 0 ? F.B.quad(...P, m, [0, 0, 4.7, 6.7], k, col) : F.B.quad(...[...P].reverse(), m, [0, 0, 4.7, 6.7], k, col); T([c, a, b, d], N, K.metalRoof, rf); T([c1, d1, b1, a1], M, K.trim, [.3, .24, .18]); T([c, d, d1, c1], [F.n[0], 0, F.n[1]], K.trim, rf); }
    F.B.tri(F.p(-6.3, y + 2.75, 2.2), F.p(6.3, y + 2.75, 2.2), F.p(0, y + 4.35, 2.2), [F.n[0], 0, F.n[1]], [0, 0, 12.6, 0, 6.3, 1.6], K.metal, [.28, .19, .13]); });
  for (const s of [-11.6, -8.6]) it0(f, s, -10, F => { F.col(0, 0, -.2, 1.9, 1.2, K.trim, [.66, .65, .60], 14); F.col(0, 0, 1.9, 2.15, .5, K.trim, [.6, .59, .55], 10); solid(F, 0, 0, 1.25); });
  yard(f, [[-13.5, 12.3], [-2.2, 12.3], [-4.6, 24], [-7, 38], [-15, 44], [-19, 30], [-17, 18]], GRAVEL);
  // white lines, 101 by 60 metres
  const W = .11, L = (a, b, c, d) => { const n = Math.max(1, Math.round(Math.hypot(c - a, d - b) / 3)); for (let i = 0; i < n; i++) line(f, a + (c - a) * i / n, b + (d - b) * i / n, a + (c - a) * (i + 1) / n, b + (d - b) * (i + 1) / n, W, [.62, .63, .58]); }, arc = (s, v, r, a0, a1) => { const n = Math.ceil((a1 - a0) * r / 1.6); for (let i = 0; i < n; i++) { const a = a0 + (a1 - a0) * i / n, b = a0 + (a1 - a0) * (i + 1) / n; L(s + Math.cos(a) * r, v + Math.sin(a) * r, s + Math.cos(b) * r, v + Math.sin(b) * r); } }, H = 101, M = 30.3, P = Math.PI;
  L(0, 0, 60.6, 0); L(0, H, 60.6, H); L(0, 0, 0, H); L(60.6, 0, 60.6, H); L(0, H / 2, 60.6, H / 2); arc(M, H / 2, 9.15, 0, 2 * P); for (const [v, e] of [[0, 1], [H, -1]]) { for (const [w, d] of [[16.5, 15], [9.2, 5.5]]) { L(M - w, v, M - w, v + e * d); L(M + w, v, M + w, v + e * d); L(M - w, v + e * d, M + w, v + e * d); } arc(M, v + e * 11, 9.15, e > 0 ? P * .144 : -P * .856, e > 0 ? P * .856 : -P * .144); }
  goal(M, -.6, 'S', 7.3, 2.44, [.7, .7, .68]); goal(M, H + .6, 'N', 7.3, 2.44, [.7, .7, .68]); goal(-2.6, 34, 'E', 5, 2); goal(63.4, 33, 'E', 5, 2); goal(86, 1, 'S', 5.4, 2.1); goal(86.4, 76, 'N', 5.4, 2.1); for (const v of [20, 38, 43.4, 53]) goal(111, v, 'W', 4.6, 2); goal(95.6, 38, 'W', 2.4, 1.5);
  for (const v of [43.6, 54.6]) seat(-4.2, v); fence(f, -6.4, 19, -6, 104.4, 1.2); fence(f, -6, 104.4, 62, 104.2, 1.2); for (const [a, b] of [[70, 82.4], [72.4, 82.4], [70, 85], [72.4, 85]]) patch(f, a, a + 2.4, b, b + 2.6, K.concrete, CHIPS, { y: .06 });
  mow(f, -20, 116, -14, 110, 11);
});

// ==== the play corner between the river and the first diamond
plot('DFP', 16226.8, -2192.7, -21.7, f => { patch(f, -9.6, 9.6, -3.4, 3.4, K.concrete, CHIPS, { y: .06 }); climber(4.6, .2, 'S', lin('#2f5fa8'), lin('#c8a020')); swings(-5.2, .3, 'S', 4, lin('#2f5fa8')); it0(f, -13, -3, picnic()); trees(-12, 11, -5, 5); mow(f, -26, 22, -18, 16, 11); });

// ==== the Legion on the corner of Bruce and Chester Street: a low brick front to the west, cream sheet on the other sides
plot('DFL', 16366.8, -3126.3, -9, f => {
  const Y = 347.5, RK = K.redBrick, gr = [.42, .43, .43], ap = [.40, .42, .43]; gone(-2, 44, -2, 29); mow(f, -15, 0, -14, 76, 11); trees(-9, 50, -13, 62);
  blk(f, Y, 0, 42.7, 0, 22, 4.3, K.metal, TAN, {
    W: G => { G.box(0, G.L, 0, 4.32, 0, .13, RK, BR); G.box(-.05, G.L + .05, 4.2, 4.42, 0, .2, K.trim, TAN);
      const a = G.t(16.5), b = G.t(4.5), lo = Math.min(a, b), hi = Math.max(a, b); for (let i = 0; i < 6; i++) { const t = lo + 1 + i * (hi - lo - 2) / 5; G.box(t - .42, t + .42, .7, 2.5, .13, .17, K.trim, DK); G.D.quad(G.p(t - .36, .76, .18), G.p(t + .36, .76, .18), G.p(t + .36, 2.44, .18), G.p(t - .36, 2.44, .18), G.N, [0, 0, .72, 1.7], K.glass, [.4, .5, 1.7], .72); G.op = (G.op || 0) + 1; } G.awn(lo - .3, hi + .3, 2.7, 3.5, 1.5, ap, null, { k: K.metalRoof, v: .12 });
      G.box(lo + .4, hi - .4, -.4, .45, .5, 1.5, K.stone, [.34, .32, .29]); },
    S: G => { exit(G, 13.4, [.12, .26, .52], { hood: 0 }); exit(G, 30, DK, { hood: 0 }); const t = G.t(17.8); G.sign(t - 2.3, t + 2.3, 2.5, 3.7, .06, (g, w, h) => { bg(g, w, h, '#f2f1ea'); g.strokeStyle = '#20306c'; g.lineWidth = h * .04; g.strokeRect(h * .05, h * .05, w - h * .1, h - h * .1); g.fillStyle = '#b01c24'; g.beginPath(); g.arc(h * .55, h * .5, h * .27, 0, 7); g.fill(); g.fillStyle = '#e8c33a'; g.beginPath(); g.arc(h * .55, h * .5, h * .16, 0, 7); g.fill(); txt(g, 'ROYAL CANADIAN LEGION', w * .6, h * .4, h * .22, HN, '#20306c', { max: w * .7, w: 700 }); txt(g, 'LADIES AUXILIARY  ·  HALL', w * .6, h * .68, h * .15, HN, '#20306c', { max: w * .66 }); }, { th: .05, lit: .5 }); },
    N: G => { for (const s of [8, 24, 36]) G.box(G.t(s) - .3, G.t(s) + .3, 3.1, 3.6, 0, .25, K.metal, gr); }, E: G => { exit(G, 6, DK, { hood: 0 }); } }, { rc: [.27, .265, .25], cap: TAN });
  blk(f, Y, 0, 11.4, 22, 27, 3.9, K.metal, TAN, { W: G => { G.box(0, G.L, 0, 3.92, 0, .13, RK, BR); G.box(-.05, G.L + .05, 3.8, 4.02, 0, .2, K.trim, TAN); G.box(1.5, 2.6, 0, 2.2, .13, .18, K.trim, DK); G.box(1.62, 2.48, .3, 2.05, .18, .2, K.trim, [.10, .12, .14]); G.box(3.2, 4.3, .9, 2.1, .13, .18, K.trim, WH); G.box(3.3, 4.2, 1, 2, .18, .2, K.trim, [.08, .10, .12]); G.box(1.1, 3, 2.35, 2.5, 0, 1.2, K.trim, gr); G.op = 2; }, S: G => { exit(G, 5, [.12, .26, .52], { hood: 0 }); } }, { rc: [.27, .265, .25], cap: TAN });
  blk(f, Y, .4, 42.3, -4.2, 0, 3.5, K.metal, TAN, { N: G => { for (const s of [6, 27]) { G.op = (G.op || 0) + 1; } }, W: G => { G.op = 1; } }, { rc: [.24, .235, .225], cap: TAN });
  /* two sheds with a slanting back over the stairs down, on the Chester Street side */
  for (const s of [10, 31]) facing(s, -4.2, 'N', F => { const y = -.1, q = (a, b, c, d, n) => F.B.quad(F.p(...a), F.p(...b), F.p(...c), F.p(...d), n, [0, 0, 5, 2.5], K.metal, TAN); F.box(-2.6, 2.6, y - .6, y + 1.0, 0, 1.7, K.metal, TAN); q([-2.6, y + 1, 1.7], [1.5, y + 1, 1.7], [1.5, y + 2.5, 1.7], [-2.6, y + 1.02, 1.7], [F.n[0], 0, F.n[1]]); q([-2.6, y + 1.02, 1.7], [1.5, y + 2.5, 1.7], [1.5, y + 2.5, 0], [-2.6, y + 1.02, 0], [-F.r[0] * .34, .94, -F.r[1] * .34]); F.box(1.5, 2.6, y + 1, y + 2.5, 0, 1.7, K.metal, TAN); F.box(1.6, 2.5, y, y + 2.05, 1.7, 1.75, K.trim, [.28, .27, .24]); });
  pole(-3.6, 10.4, 8, flags.can); yard(f, [[-12, 2], [-6, -11], [43, -10.4], [50, -7], [47, 8], [48, 27], [52, 33], [46, 52], [33, 64], [-12, 67], [-12, 40], [-12, 20]], ASPHALT); stalls(f, 4, 36, 34, 36, 5.4, { c: 0, fill: .55 }); stalls(f, 4, 47, 34, 47, -5.4, { c: 0, fill: .5 }); stalls(f, 46, 16, 46, 27, -5.2, { c: 0, fill: .3 });
  /* the board at the corner under its own little roof */
  facing(-5.8, -2.2, 'W', F => { for (const t of [-1.3, 1.3]) { F.box(t - .08, t + .08, -.4, 2.7, -.08, .08, K.board2, [.24, .17, .11]); solid(F, t, 0, .15); } F.box(-1.7, 1.7, 2.7, 2.82, -.55, .55, K.board2, [.16, .17, .17]); F.box(-1.45, 1.45, 2.82, 3.0, -.3, .3, K.board2, [.16, .17, .17]); two(F, -1.2, 1.2, 1.2, 2.5, .06, (g, w, h) => { bg(g, w, h, '#f6f5ee'); ['FISH FRY FRIDAY', 'EUCHRE TUESDAY 7 PM', 'ALL WELCOME'].forEach((s, i) => txt(g, s, w / 2, h * (.24 + i * .27), h * .17, HN, '#1b1b1b', { max: w * .9, w: 700 })); }, { lit: .5, c: WH }); });
});

// ==== the cemetery west of town: its stones are in graves.js, here the board under a steep shingle roof and the cairn in the loop of the drive
plot('DFC', 15395, -3255, -8, f => {
  mow(f, -52, 51, -52, 26, 11); facing(31.4, 11, 'E', F => { const w = [.17, .115, .08], sh = [.17, .15, .125]; for (const e of [-.68, .68]) { F.box(e - .09, e + .09, -.5, 2.9, -.09, .09, K.board2, w); solid(F, e, 0, .18); } F.box(-.68, .68, 2.5, 2.62, -.06, .06, K.board2, w); two(F, -.55, .55, .95, 2.4, .05, (g, W, h) => { bg(g, W, h, '#1f4a34'); g.strokeStyle = '#d9cf9e'; g.lineWidth = W * .03; g.strokeRect(W * .05, W * .05, W * .9, h - W * .1); txt(g, 'CEMETERY', W / 2, h / 2, h * .13, GE, '#e6dcae', { max: W * .8 }); }, { c: [.06, .15, .10] });
    for (const e of [-1, 1]) { const N = [F.r[0] * e * .93, .37, F.r[1] * e * .93], P = [F.p(e * .98, 2.15, .6), F.p(e * .98, 2.15, -.6), F.p(0, 4.1, -.6), F.p(0, 4.1, .6)]; F.B.quad(...(e > 0 ? P : [...P].reverse()), N, [0, 0, 1.2, 2.2], K.board2, sh); const Q = P.map(p => [p[0] - F.r[0] * e * .05, p[1] - .04, p[2] - F.r[1] * e * .05]); F.B.quad(...(e > 0 ? [...Q].reverse() : Q), N.map(v => -v), [0, 0, 1.2, 2.2], K.board2, w); }
    for (const o of [-.5, .5]) F.B.tri(F.p(-.86, 2.3, o), F.p(.86, 2.3, o), F.p(0, 3.98, o), [F.n[0] * Math.sign(o), 0, F.n[1] * Math.sign(o)], [0, 0, 1.7, 0, .85, 1.7], K.board2, w); });
  it0(f, -28, -22.5, F => { F.box(-.9, .9, -.4, .35, -.9, .9, K.stone, [.36, .34, .31]); F.box(-.55, .55, .35, 1.3, -.4, .4, K.stone, [.42, .40, .36]); solid(F, 0, 0, 1); });
});

// ==== the pioneers' burying ground on Queen Street North: a lawn with big spruces, the old slabs that were saved stand in one row under the trees
plot('DFB', 16520, -3347, -10, f => { mow(f, -16, 26, -24, 56, 11, 1); gone(-14, 22, -16, 50); trees(-6, 6, -3, 3); facing(0, 0, 'S', F => { F.box(-4.6, 4.6, -.6, .07, -.3, .3, K.concrete, CON); const h = i => { const q = Math.sin(i * 91.7) * 4375.5; return q - Math.floor(q); }; for (let i = 0; i < 10; i++) { const t = -4.1 + i * .91, w = .24 + h(i) * .09, H = .85 + h(i + 20) * .55, c = .40 + h(i + 40) * .14; F.box(t - w, t + w, 0, H, -.045, .045, K.concrete, [c, c * .98, c * .92]); F.box(t - w * .66, t + w * .66, H, H + .1, -.045, .045, K.concrete, [c, c * .98, c * .92]); solid(F, t, 0, .4); } }); });
