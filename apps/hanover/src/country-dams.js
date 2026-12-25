// The smaller dams of the country round about: Maple Hill between Hanover and Walkerton, the mill dam at Ayton, two on the Rocky Saugeen. Crests and levels from the laser and the aerial photo (dams.js has the water); the concrete is plain and partly a guess.
import { K } from './city.js'; import { addLane, GRAVEL } from './farmlanes.js';
import { solid } from './strip.js';
import { quad3 } from './places.js';
import { facing } from './neustadt.js';
import { clearTrees as trees } from './mildmay.js';
import { height } from './ground.js';
import { at } from './downtown.js';
import { FAR, along } from './dams.js';
import { plot, prism } from './durham-dams.js';
import { rock, wall, GREY, PALE } from './hanover-dam.js';
const far = n => FAR.find(d => d.n === n), h1 = (a, b = 0) => { const q = Math.sin(a * 127.1 + b * 311.7) * 43758.5453; return q - Math.floor(q); }, OLD = [.30, .285, .245];
// frame along the crest from its right end (looking up at it), v downstream
const dam = (f, n, fn) => { const d = far(n), a = d.line[0], b = d.line[d.line.length - 1]; plot(f, ...a, Math.atan2(b[1] - a[1], b[0] - a[0]) * 180 / Math.PI, f => fn(f, d)); };
// broken stone strewn over s0..s1, v0..v1
const strew = (f, n, s0, s1, v0, v1, r0, r1, c, low = -1e9) => facing((s0 + s1) / 2, (v0 + v1) / 2, 'S', F => { for (let i = 0; i < n; i++) { const t = (h1(i, s0) - .5) * (s1 - s0), o = (h1(i, v0 + 7) - .5) * (v1 - v0), y = Math.max(low, height(...at(f, (s0 + s1) / 2 + t, (v0 + v1) / 2 + o))) - F.y0, R = r0 + h1(i, 3) * (r1 - r0); rock(F, t, o, y, R, c * (.8 + h1(i, 5) * .4)); if (R > .55) solid(F, t, o, R * .8); } });
// solid concrete beside the falls, from s0 to s1: a back upright in the pond, a front that leans
const block = (f, s0, s1, top, foot, w = 1.2, lean = 2.4, c = OLD) => { facing(0, 0, 'S', F => { const y = v => v - F.y0; prism(F, s0, s1, [[-w / 2, y(foot - 2)], [-w / 2, y(top)], [w / 2, y(top)], [w / 2 + lean, y(foot + .2)], [w / 2 + lean, y(foot - 2)]], K.concrete, c, c.map(v => v * 1.2)); }); wall(f, [[s0, 0, top, top - .4], [s1, 0, top, top - .4]], w, c, { e: 0, solid: .3 }); };
dam('MHD', 'maple hill', (f, d) => { trees(-4, 92, -14, 22); const P = (t, o) => along(d.line, t, o);
  facing(0, 0, 'S', F => { const loc = (x, z) => { const [X, , Z] = F.p(0, 0, 0), a = x - X, b = z - Z; return [a * F.r[0] + b * F.r[1], a * F.n[0] + b * F.n[1]]; }; for (const [t0, t1, top] of [[1.5, 9.4, 259.9], [87.4, 93, 259.8]]) { const q = [P(t0, -1.4), P(t1, -1.4), P(t1, 5.4), P(t0, 5.4)].map(p => loc(p[0], p[1])), y = [top, top, top - 1.7, top - 1.7], b = 254.4; for (let i = 0; i < 4; i++) { const j = (i + 1) % 4; quad3(F.B, F.p(q[j][0], b - F.y0, q[j][1]), F.p(q[i][0], b - F.y0, q[i][1]), F.p(q[i][0], y[i] - F.y0, q[i][1]), F.p(q[j][0], y[j] - F.y0, q[j][1]), K.concrete, OLD); } quad3(F.B, F.p(q[3][0], y[3] - F.y0, q[3][1]), F.p(q[2][0], y[2] - F.y0, q[2][1]), F.p(q[1][0], y[1] - F.y0, q[1][1]), F.p(q[0][0], y[0] - F.y0, q[0][1]), K.concrete, PALE); for (const [x, z] of q) solid(F, x, z, .8); }
    for (let i = 0; i < 54; i++) { const s = i % 2, p = P(s ? 89 + h1(i) * 5 : 1 + h1(i) * 7, 5 + h1(i, 2) * 18), y = height(p[0], p[1]); const [a, b] = loc(p[0], p[1]); rock(F, a, b, Math.max(y, 255) - F.y0, .25 + h1(i, 3) * .55, .28 + h1(i, 4) * .12); } }); });
dam('AYD', 'ayton', (f, d) => { trees(-6, 58, -5, 14); block(f, -3, 6.8, 314.5, 307.2, 1.4, 1.6); block(f, 46.8, 57, 314.5, 307.2, 1.4, 1.6); strew(f, 9, 7.5, 13, 8.5, 14, .5, 1.2, .46, 306.95); strew(f, 9, 40, 46, 8.5, 14, .5, 1.2, .46, 306.95); strew(f, 9, 14, 39, 10, 13, .3, .52, .46, 306.95); strew(f, 14, -2, 6, 3, 13, .4, .9, .36); strew(f, 14, 47, 55, 3, 13, .4, .9, .36); });
dam('RSU', 'rocky, upper', (f, d) => { trees(-4, 52, -6, 18); block(f, -3, 13.8, 331.7, 324, 1.4, 4.5, GREY); block(f, 29.2, 50, 331.7, 324, 1.4, 4.5, GREY); wall(f, [[13.6, .6, 331.7, 330], [13.6, 5, 327.4, 325.6], [13.6, 12.5, 325, 323.6]], .5, GREY, { deck: 0 }); wall(f, [[29.4, .6, 331.7, 330], [29.4, 5, 327.4, 325.6], [29.4, 12.5, 325, 323.6]], .5, GREY, { deck: 0 });
  strew(f, 12, 14, 29, 13, 20, .3, .54, .34, 323.45); strew(f, 18, 30, 46, 6, 14, .3, .8, .34);
  /* the small powerhouse at the foot */
  facing(8.2, 9.2, 'S', F => { F.box(-3, 3, -1.5, 3.3, -3, 3, K.concrete, PALE); F.box(-3.25, 3.25, 3.3, 3.55, -3.25, 3.25, K.trim, [.16, .165, .17]); F.box(-.5, .5, 0, 2.05, 3, 3.05, K.metal, [.20, .23, .22]); for (const t of [-2, 2]) F.box(t - .45, t + .45, 1.3, 2.2, 3, 3.04, K.shut, [.05, .06, .065]); for (const t of [-2, 0, 2]) for (const o of [-2, 0, 2]) solid(F, t, o, 1.25); }); });
dam('RSL', 'rocky, lower', (f, d) => { trees(-3, 57, -5, 13); block(f, -3, 6.4, 314.5, 311.3, 1, 1.2); block(f, 47.6, 57, 314.5, 311.3, 1, 1.2); strew(f, 12, 8, 46, 6, 12, .3, .7, .34, 310.8); strew(f, 12, -2, 6, 2, 9, .3, .7, .34); strew(f, 12, 48, 55, 2, 9, .3, .7, .34); });
// Sideroad 5 goes on south of its bridge to the edge of the map
addLane({ t: 0, m: GRAVEL, w: 7.2, g: 0, r0: 0, r1: 0, p: [[4498.6, 14309], [4500.2, 14321], [4503, 14339]] });
