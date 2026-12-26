// The gravel pit south of Concession 2 NDR: where the off-road challenge (pit.js) starts and which way it goes round. The ground is the surveyed one, piles, faces and all; nothing was added to jump from. Board, drums and tyres are made up.
import { WEST, HALF } from './core.js';
import { K } from './city.js'; import { txt, bg } from './facade.js';
import { site, mow, bar } from './places.js';
import { within, it, two, solid } from './strip.js';
export const BOARD = [3428, -2757], CENTRE = [3630, -2440], BOX = [3040, 4220, -2830, -2060];
export const inPit = (x, z, m = 0) => x > BOX[0] - m && x < BOX[1] + m && z > BOX[2] - m && z < BOX[3] + m;
// pairs of flags [x, z, heading]: each stands just before a place where the ground throws one into the air (found by driving straight over the whole pit in 8 directions, FJ and quad), in an order that makes a round of about 1.6 km
export const GATES = [[3486, -2523, 1.77], [3321, -2475, 3.34], [3345, -2361, 2.56], [3367, -2196, 3.34], [3456, -2249, .2], [3677, -2308, .2], [3737, -2259, 4.91], [3820, -2256, 4.91], [3766, -2482, .99], [3530, -2592, .75]];
// what stands ready, noses to the drive [model, x, z, yaw, colour]
export const STAND = [['quad', 3437, -2750, 0x9c1010], ['sportquad', 3437, -2746, 0xc9a400], ['buggy', 3437.3, -2741.8, 0xd2480a], ['sxs', 3437.4, -2737.4, 0x1f5a2a], ['fj', 3438, -2732, 0xf0f0ec], ['pickup90', 3438.6, -2727, 0x8a1c18]];
const PLY = '#e6dcc0', RED = '#b3271c', DARK = '#26231f', FONT = 'Marker Felt';
const board = (g, w, h) => { bg(g, w, h, PLY); g.globalAlpha = .10; g.fillStyle = '#7a5c30'; for (let i = 0; i < 26; i++) g.fillRect(0, h * ((i * 37 % 26) / 26), w, h * .006 * (1 + i % 3)); g.globalAlpha = 1; g.strokeStyle = RED; g.lineWidth = h * .022; g.strokeRect(w * .025, h * .04, w * .95, h * .92);
  txt(g, 'GRAVEL PIT', w / 2, h * .21, h * .23, FONT, DARK, { w: 700, max: w * .84 }); txt(g, 'CHALLENGE', w / 2, h * .43, h * .23, FONT, RED, { w: 700, max: w * .84 }); txt(g, '2 minutes. Jumps, slides, hills, 10 flags', w / 2, h * .64, h * .095, FONT, DARK, { w: 400, max: w * .86 }); txt(g, 'Take any machine. Bring it back (or not)', w / 2, h * .79, h * .085, FONT, DARK, { w: 400, max: w * .86 }); };
site('PT', 0, 0, 0, 170);
// corn on the map between the drive and the first pile; the photo shows rough grass there
mow('PT', 3496, 3610, -2690, -2400, 14);
within('PT', 'PTq', () => {
  it(...BOARD, 'N', F => { for (const t of [-1.12, 1.12]) { F.box(t - .05, t + .05, -.5, 2.25, -.05, .05, K.board2, [.34, .25, .16]); solid(F, t, 0, .14); } F.box(-1.25, 1.25, .82, 2.12, -.035, .035, K.board2, [.52, .43, .29]); two(F, -1.22, 1.22, .85, 2.09, .09, board, { lit: 0 }); for (const s of [-1, 1]) bar(F, [s * 1.12, 1.3, .05], [s * 1.12, -.1, .9], .035, [.34, .25, .16], K.board2); });
  const lid = (F, y, r, k, c, x = 0, z = 0) => { for (let i = 0; i < 12; i++) { const P = a => F.p(x + Math.cos(a / 12 * 6.2832) * r, y, z + Math.sin(a / 12 * 6.2832) * r); F.D.quad(F.p(x, y, z), P(i + 1), P(i + .5), P(i), [0, 1, 0], [0, 0, r, r], k, c); } };
  const drum = (x, z, c) => it(x, z, 'S', F => { F.col(0, 0, -.05, .88, .29, K.trim, c, 12); for (const y of [.28, .57]) F.col(0, 0, y, y + .03, .305, K.trim, c, 12); lid(F, .87, .285, K.trim, c.map(v => v * .8)); solid(F, 0, 0, .32); });
  drum(3441.6, -2755.2, [.05, .12, .30]); drum(3442.3, -2754.5, [.32, .13, .06]); drum(3441.5, -2754.4, [.05, .12, .30]); drum(3443, -2721.6, [.32, .13, .06]);
  const tyres = (x, z, n, r) => it(x, z, 'S', F => { const c = [.045, .045, .048]; for (let i = 0; i < n; i++) { const o = (i * 7 % 5 - 2) * .035, y = i * .24; F.col(o, -o, y, y + .05, r * .92, K.trim, c, 12); F.col(o, -o, y + .05, y + .18, r, K.trim, c, 12); F.col(o, -o, y + .18, y + .235, r * .92, K.trim, c, 12); lid(F, y + .18, r, K.trim, [.018, .018, .02], o, -o); lid(F, y + .235, r * .92, K.trim, [.018, .018, .02], o, -o); lid(F, y + .24, r * .55, K.trim, [.012, .012, .012], o, -o); } solid(F, 0, 0, r); });
  tyres(3424.4, -2758.2, 3, .42); tyres(3431.8, -2758, 2, .42); tyres(3442.4, -2722.8, 4, .40);
});
// scrub that lidar saw on ground dug over since (the newer aerial photo shows it bare); what stands on the old slopes stays
const DUG = [[3290, 3440, -2690, -2165], [3225, 3290, -2690, -2460], [3225, 3290, -2415, -2165], [3440, 3500, -2690, -2470], [3500, 3576, -2300, -2165], [3440, 3500, -2290, -2165], [3600, 3725, -2660, -2180], [3725, 3990, -2475, -2180], [3990, 4125, -2480, -2180], [3404, 3450, -2790, -2690], [3496, 3610, -2690, -2400, 15]];
export function clearPit(T) { for (let q = 0; q < T.CN * T.CZ; q++) { const x0 = q % T.CN * 256 - WEST, z0 = (q / T.CN | 0) * 256 - HALF; if (x0 > 4200 || x0 < 2900 || z0 > -2100 || z0 < -3050) continue; for (let i = T.cells[q]; i < T.cells[q + 1]; i++) { const x = x0 + T.X[i] + .5, z = z0 + T.Z[i] + .5; for (const [a, b, c, d, m = 50] of DUG) if (x > a && x < b && z > c && z < d && T.H[i] < m) { T.H[i] = 0; T.R[i] = 0; } } } }
