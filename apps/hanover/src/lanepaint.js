// Paint that a road's lane count alone does not give: 10th Street and Grey Road 4 east of downtown, read off the aerial photo. s and v as in strip.js, frame E.
const O = [950, -234], L = Math.hypot(1600, -351), ux = 1600 / L, uz = -351 / L, P = (s, v) => [O[0] + ux * s - uz * v, O[1] + uz * s + ux * v];
const MID = [[1040, -1.1], [1180, -1.35], [1230, -2.3], [1300, -4], [1600, -3.9], [1700, -2.2], [1781, 0]], mid = s => { for (let i = 1; i < MID.length; i++) if (s <= MID[i][0]) { const [a, b] = [MID[i - 1], MID[i]]; return a[1] + (b[1] - a[1]) * Math.max(0, (s - a[0]) / (b[0] - a[0])); } return 0; };
// arrow outlines, metres: x to the right, y ahead
const SH = { r: [[.09, -1.6], [.09, .28], [.35, .38], [.35, .1], [1, .55], [.35, 1.05], [.35, .75], [-.09, .55], [-.09, -1.6]], sr: [[-.09, -1.6], [.09, -1.6], [.09, -.5], [.4, -.3], [.4, -.58], [1, -.1], [.4, .38], [.4, .08], [.09, -.1], [.09, .7], [.32, .7], [0, 1.7], [-.32, .7], [-.09, .7]] };
SH.sl = SH.sr.map(([a, b]) => [-a, b]).reverse();
export const OWN = (e, name) => e.l === 3 && (e.c === 1 && name.startsWith('Grey') || e.w > 14.2 && name === '');       // no automatic paint at all
export const ours = (x, z) => { const a = x - O[0], b = z - O[1], s = a * ux + b * uz, v = b * ux - a * uz; if (s > -160 && s < 1680 && v > -345 && v < 110) return true; const p = (x + 200) * .986 - (z - 735) * .1668, q = (x + 200) * .1668 + (z - 735) * .986; return p > -62 && p < 150 && q > -84 && q < (p < 80 ? 112 : 58) || p > 56 && p < 162 && q > 57 && q < 252 || x > -592 && x < -528 && z > -2031 && z < -1993 || p > 168 && p < 505 && q > (p < 345 ? -64 : -204) && q < 275; };      // lots painted by strip.js
export function lanePaint(R, { line, spot, tri }) {
  const at = (s, v, dir, k, z = 1.15) => { const [x, y] = P(s, v), fx = ux * dir, fz = uz * dir, pts = SH[k] || k; tri(pts, ([a, b]) => [x - fz * a * z + fx * b * z, y + fx * a * z + fz * b * z]); }, seg = (a, b, w, c) => line(...P(...a), ...P(...b), w, c), run = (s0, s1, f, w, c, dash) => { const st = dash ? 9 : 6; for (let s = s0; s < s1 - .1; s += st) { const e = Math.min(s1, s + (dash ? 3 : 6)); seg([s, f(s)], [e, f(e)], w, c); } };
  const S = [[-.09, -1.6], [.09, -1.6], [.09, .3], [.32, .3], [0, 1.5], [-.32, .3], [-.09, .3]], Lf = [[.09, -1.6], [.09, .55], [-.35, .75], [-.35, 1.05], [-1, .55], [-.35, .1], [-.35, .38], [-.09, .28], [-.09, -1.6]];
  // the four lanes: which way each may go, as painted before the lights
  for (const [s, dir, two] of [[-29, 1, 1], [-17, 1, 1], [31, -1, 1], [540, 1, 1], [556, 1, 1], [715, 1, 1], [730, 1, 1], [813, 1, 0], [843, 1, 0]]) { const m = s < 100 ? .2 : s < 600 ? -.5 : -.8; at(s, m + dir * 1.75, dir, two && s < 100 || s < 600 ? 'sl' : Lf); at(s, m + dir * 5.2, dir, 'sr'); }
  // left turn into Walmart: double yellow, a dashed white line that turns solid near the bar
  const w = 1.75, open = s => Math.min(1, Math.max(0, (s - 1296) / 34));
  run(1300, 1493, s => mid(s) - w * open(s) - .11, .11, 2); run(1300, 1493, s => mid(s) - w * open(s) + .11, .11, 2); run(1326, 1462, s => mid(s) + w, .11, 1, 1); run(1462, 1494, s => mid(s) + w, .11, 1);
  for (const s of [1433, 1478]) { at(s, mid(s), 1, Lf); at(s, mid(s) + 3.5, 1, S); }
  for (const [a, b] of [[1300, 1494], [1536, 1778]]) { run(a, b, s => mid(s) + 5.05, .11, 1); if (a < 1500) run(a, b, s => mid(s) - 5.05, .11, 1); else run(1656, b, s => mid(s) - 5.05, .11, 1); }
  // beyond the lights: hatched middle, right turn lane for cars from the country
  const g = s => 1 - Math.min(1, Math.max(0, (s - 1690) / 84)); for (const o of [-1, 1]) run(1536, 1774, s => mid(s) + o * (w * g(s) + .11), .11, 2); for (let s = 1540; s < 1735; s += 5) { const h = w * g(s) - .1; if (h > .4) seg([s, mid(s) - h], [s + h * 1.8, mid(s) + h], .2, 2); }
  run(1536, 1600, s => mid(s) - 5.15, .11, 1); run(1600, 1655, s => mid(s) - 5.15, .11, 1, 1); for (const s of [1549, 1579]) { at(s, mid(s) - 3.5, -1, S); at(s, mid(s) - 6.9, -1, 'r'); }
  seg([1533.4, mid(1533) - w], [1533.4, -12.4], .5, 1);
  // Walmart's own street: two lanes out, one in
  for (const e of R.edges) if (OWN(e, R.names[e.name] || '') && e.c === 3) { const A = R.nodes[e.a].sig, o = A ? -1 : 1, s0 = A ? e.sa : e.L - e.sb, F = (d, u) => { const p = spot(e, A ? s0 + d : s0 - d); return [p.x + p.nx * u, p.z + p.nz * u]; }, e1 = e.L - s0 > s0 ? e.L - s0 - 4 : s0 - 4, r2 = (u, c, dash) => { for (let d = 0; d < e1; d += dash ? 9 : 6) line(...F(d, u), ...F(Math.min(e1, d + (dash ? 3 : 6)), u), .11, c); };
    r2(-o * (e.w / 6 - .11), 2); r2(-o * (e.w / 6 + .11), 2); r2(o * e.w / 6, 1, 1); for (const d of [9, 32]) for (const [u, k] of [[0, 'l'], [o * e.w / 3, 'r']]) { const p = F(d, u), q = F(d - 1, u), fx = q[0] - p[0], fz = q[1] - p[1]; tri(k === 'l' ? Lf : SH.r, ([a, b]) => [p[0] - fz * a * 1.15 + fx * b * 1.15, p[1] + fx * a * 1.15 + fz * b * 1.15]); } }
}
