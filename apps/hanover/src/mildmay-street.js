// What stands round the hand-made street in Mildmay: the kinds of its trees, the hydro line, drives and lawns, parked cars, and walls to bump into. Positions: lidar and aerial photo; kinds: seen from the road.
import { HALF, WEST, CELL, HN } from './core.js';
import { height, COVER } from './ground.js';
import { K, C } from './city.js';
import { House, rgb } from './homekit.js';
import { HOMES } from './homes.js';
import { LOTS } from './mildmay-homes.js';
import { LINE, off, dir, at, toKerb } from './mildmay-line.js';
import { SCHOOL } from './mildmay-school.js';
import { addYard, ASPHALT, CONCRETE, OFF } from './farmlanes.js';
import { GREEN } from './field.js';
import { STALLS } from './strip.js';
const lot = id => LOTS.find(l => l.id === id);

// ---- trees: [x, z, model + tint * 256, height]. 256: dark red leaves (Crimson King), 528: blue spruce
const TREES = [[-6948.4, 12473, 257, 16.4], [-6941.5, 12466.5, 8, 14.9], [-6927.5, 12505.5, 22, 17.4], [-6926.5, 12458.5, 0, 18.4], [-6954.5, 12431.5, 1, 17.4], [-6896.5, 12505.5, 0, 17.9], [-6902.2, 12519.6, 257, 8], [-6894.5, 12527.5, 8, 14.3], [-6880.5, 12535.5, 278, 13.5], [-6865.5, 12549.5, 257, 11.6], [-6859.5, 12553.5, 278, 8.5], [-6851.5, 12552.5, 11, 5], [-6843.5, 12565.5, 11, 8.6], [-6834.5, 12570.5, 11, 7.2], [-6820.5, 12582.5, 16, 14.5], [-6816.5, 12586, 257, 8], [-6817.5, 12562.5, 528, 9.6], [-6799.5, 12597.5, 257, 9.1], [-6790.5, 12604.5, 278, 8.3], [-6764.5, 12600.5, 22, 6.3], [-6809.5, 12546.5, 0, 15.7], [-6780.5, 12550.5, 1, 15.4],
  [-6967.5, 12503.5, 4, 19.5], [-6957.5, 12512.5, 4, 18.6], [-6950.5, 12522.5, 4, 18.1], [-6937.5, 12526.5, 4, 20.4], [-6928.5, 12532.5, 4, 19.2], [-6935.5, 12534.5, 4, 19.7], [-6969.5, 12531.5, 22, 15.2], [-6954.5, 12543.5, 22, 13.2], [-6943.5, 12551.5, 1, 14], [-6918.5, 12562.5, 16, 20.6], [-6940.5, 12559.5, 528, 8], [-6926, 12573, 528, 8], [-6932.5, 12548.5, 14, 4.8], [-6927.5, 12552.5, 528, 3.8], [-6870.5, 12574.5, 4, 16.3], [-6877.5, 12583.5, 4, 12], [-6859.5, 12583.5, 4, 15.3], [-6850.5, 12591.5, 4, 14], [-6845.5, 12593.5, 4, 13.9]];
// the survey's trees are moved onto the list; what it saw besides near the street (mostly the poles) goes, and its places are used for what it missed
const IN = (x, z) => x > -7030 && x < -6750 && z > 12405 && z < 12640;
export function mildmayTrees(T) {
  const own = T.own; T.own = (x, z, H, sd) => { if (IN(x, z)) for (const t of TREES) if (Math.hypot(t[0] - x, t[1] - z) < 3.4) return t[2]; return own?.(x, z, H, sd); };
  const cx = (x, o = WEST) => Math.floor((x + o) / 256), ox = (x, o = WEST) => cx(x, o) * 256 - o, set = (i, t, H) => { const a = Math.max(0, Math.min(255.9, t[0] - ox(t[0]))), b = Math.max(0, Math.min(255.9, t[1] - ox(t[1], HALF))); T.X[i] = a; T.Z[i] = b; T.sd[i] = (a % 1 * 16 | 0) | (b % 1 * 16 | 0) << 4; T.ty[i] = 0; if (H) { T.H[i] = H * 5; T.R[i] = H * .3 * 20; } }, left = new Set(TREES), free = [];
  for (const q of new Set([[-7030, 12405], [-6750, 12405], [-7030, 12640], [-6750, 12640], [-6900, 12405], [-6900, 12640]].map(([x, z]) => cx(z, HALF) * T.CN + cx(x)))) { const x0 = q % T.CN * 256 - WEST, z0 = (q / T.CN | 0) * 256 - HALF, near = []; for (let i = T.cells[q]; i < T.cells[q + 1]; i++) { const s = T.sd[i], x = x0 + T.X[i] + (s & 15) / 16, z = z0 + T.Z[i] + (s >> 4) / 16; if (T.H[i] && IN(x, z)) near.push([i, x, z]); }
    for (const t of TREES) { if (cx(t[1], HALF) * T.CN + cx(t[0]) !== q) continue; let b = 4.5, m = -1; near.forEach((n, k) => { const d = Math.hypot(n[1] - t[0], n[2] - t[1]); if (n[0] >= 0 && d < b) { b = d; m = k; } }); if (m >= 0) { set(near[m][0], t, t[3]); near[m][0] = -1; left.delete(t); } }
    for (const [i, x, z] of near) if (i >= 0 && (off(x, z) < 34 || SITE(x, z) || POLES.some(p => Math.hypot(p[0] - x, p[1] - z) < 3))) { T.H[i] = T.R[i] = 0; free.push([i, q]); } }
  for (const t of left) { const k = free.findIndex(f => f[1] === cx(t[1], HALF) * T.CN + cx(t[0])); if (k >= 0) { set(free[k][0], t, t[3]); free.splice(k, 1); left.delete(t); } }
}

// ---- ground: the drives keep grass away, the lots are lawn. Outlines [X, Z] in the house's own frame
const DRIVES = [[1, ASPHALT, [[2.1, .05], [6.7, .05], [6.7, -8.8], [10.5, -8.8], [10.5, 15.4], [1.8, 13.1], [2.35, 4]]], [2, CONCRETE, [[.6, 0], [8.9, 0], [8.9, 6.6], [.6, 6.6]]], [3, ASPHALT, [[5.7, -.2], [11.6, -.2], [12.3, 11], [5, 12.6]]], [4, CONCRETE, [[.1, 0], [6.2, 0], [6.4, 14], [7.5, 15.9], [-1.4, 15.9], [-.1, 14]]], [5, ASPHALT, [[-10.9, 0], [-3.7, 0], [-3.4, 13.6], [-2.6, 15.6], [-11.8, 15.6], [-10.4, 13.6]]], [6, CONCRETE, [[-11.3, -.6], [-5.2, -.6], [-5.1, 13], [-4, 15.6], [-12.7, 15.6], [-11.4, 13]]], [7, CONCRETE, [[1.4, -.6], [8.5, -.6], [8.6, 13.4], [9.7, 15.6], [-.2, 15.6], [1.3, 13.4]]], [8, CONCRETE, [[5, -.8], [13.3, -.8], [13.6, 13.4], [14.4, 14.8], [4.2, 15.5], [4.8, 13.4]]]];
for (const [id, m, P] of DRIVES) { const L = lot(id); addYard(P.map(([X, Z]) => at(L, X, toKerb(L, X, Z, .5))), m).lot = 1; }      // on past the kerb, so that no grass stands at the end
addYard([[-6967.7, 12545.2], [-6964.9, 12547.1], [-6942.2, 12513.8], [-6944.4, 12512.6]], CONCRETE).lot = 1; addYard([[-7027, 12567], [-7005, 12561], [-6989, 12560.5], [-6972.5, 12573], [-6981.5, 12588], [-6968, 12599], [-6974, 12608]], ASPHALT).lot = 1;
for (const L of LOTS) { const o = at(L, 0, 0), [c, s] = dir(L); GREEN.push([o[0], o[1], c, s, -18, 18, -17, 13]); } GREEN.push([-6958.24, 12553.04, -.8261, -.5635, -36, 50, -46, 34]);
// big trees over a lawn count as forest in the land map: mown grass here
const crops = COVER.crops; COVER.crops = (KL, crop) => { crops?.(KL, crop); for (let z = 12402; z < 12640; z += CELL) for (let x = -7030; x < -6750; x += CELL) { const k = Math.floor((z + HALF) / CELL) * HN + Math.floor((x + WEST) / CELL), c = KL[k]; if (c === 1 || c === 3 || x > -7008 && x < -6900 && z > 12490 && z < 12600 && c > 2 && c < 13) KL[k] = 9; if (KL[k] === 9) crop[k] = 0; } };
const SITE = (x, z) => x > -7030 && x < -6930 && z > 12488 && z < 12612 && !(x < -6985 && z < 12514); OFF.push(SITE);      // today's parking lot, laid where the school stood

// ---- cars that are always there: [house, X, Z, nose towards the road or the house, model, paint]
for (const [id, X, Z, f, m, c] of [[1, 4.45, 3.4, 1, 'rav4', 0xeceeee], [1, 8.75, 1.9, 1, 'f150', 0x1b2432], [3, 11.4, 3.4, -1, 'f150', 0xb9bfc4], [3, 14, 4, -1, 'corolla', 0xe4e4e1], [4, 4.7, 3, -1, 'compass', 0xe8e8e4], [4, 4.8, 8.6, -1, 'suburban', 0x857b69], [6, -10.35, 2.4, 1, 'ram', 0x20252d], [7, 4.4, 3.4, -1, 'passat', 0xececea]]) { const L = lot(id), [x, z] = at(L, X, Z), [cs, sn] = dir(L); STALLS.push({ x, z, yaw: Math.atan2(sn * f, -cs * f), m: [m], c, sale: 1, h: [-1, 25], i: STALLS.length }); }

// ---- the surveyed boxes give way; people and cars go on bumping into walls
const BODY = { 1: [[-10.95, 10.5, -9.2, 0]], 2: [[-14.3, -6.2, -8.4, 0], [-6.2, 10.75, -10.1, 0]], 3: [[-7.1, 5.65, -15, 2], [5.65, 10.2, -9.6, -.3]], 4: [[-14, -6.4, -8.4, .5], [-6.4, 6.15, -8.7, 0]], 5: [[-11.4, 11.2, -10.45, 0]], 6: [[-9.1, 9.3, -8.1, 0]], 7: [[-13.2, 6.1, -9, 0]], 8: [[-10, 9.9, -9.05, 0]] };
export function claimMildmay(C) {
  const B = LOTS.flatMap(L => BODY[L.id].map(([x0, x1, z0, z1]) => { const [x, z] = at(L, (x0 + x1) / 2, (z0 + z1) / 2); return { x, z, w: x1 - x0, d: z1 - z0, a: L.a * Math.PI / 180, e: 3.2, r: L.id === 3 ? 7.4 : 5 }; })).concat([[-6970.5, 12554, 19, 13, 34.3], [-6985, 12543, 17, 22, 67.3], [-6960, 12576, 38, 17, 128.9]].map(([x, z, w, d, a]) => ({ x, z, w, d, a: a * Math.PI / 180, e: 3.2, r: 3.4 })));
  C.list = C.list.filter(b => b.k === 'dt' || Math.abs(b.x + 6900) > 160 || Math.abs(b.z - 12520) > 160 || !(SITE(b.x, b.z) || B.some(q => Math.hypot(b.x - q.x, b.z - q.z) < 8)));
  for (const q of B) { const c = Math.cos(q.a), s = Math.sin(q.a), w = { ...q, c, s, t: 0 }; C.list.push({ i: 1e6, k: 'dt', x: q.x, z: q.z, y: 0, lo: 0, top: q.r, u: 1, p: [[-1, -1], [1, -1], [1, 1], [-1, 1]].map(([i, j]) => [q.x + i * q.w / 2 * c - j * q.d / 2 * s, q.z + i * q.w / 2 * s + j * q.d / 2 * c]), W: [w] }); }
  const n0 = C.noPost; C.noPost = (x, z) => x > -7015 && x < -6750 && z > 12420 && z < 12640 && off(x, z) < 9 || n0?.(x, z);      // this street's poles are its own
}

// ---- the hydro line on the house side, read off the aerial photo: position, what hangs on it (t transformer, l street light, y yellow guard on the guy wire)
const POLES = [[-6968, 12459, 'y'], [-6937, 12502, 'tly'], [-6911.5, 12520.5, ''], [-6884.9, 12541, 'l'], [-6858.5, 12559.7, 't'], [-6828.6, 12582, 'tt'], [-6807.4, 12597.6, 'tl']], TOPH = 9.6;
const wood = rgb(146, 134, 118), steel = rgb(168, 172, 174), hang = (h, a, b, sag, r) => { let p = a; for (let i = 1; i <= 8; i++) { const t = i / 8, q = [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t - 4 * sag * t * (1 - t), a[2] + (b[2] - a[2]) * t]; h.bar(p, q, r, K.plastic, rgb(30, 30, 32), 3); p = q; } };
POLES.forEach(([x, z, what], i) => HOMES.push({ x, z, r: 22, far: 700, seed: 7300 + i, L: { id: 7300 + i }, draw: (far, near) => {
  const h = new House(far, near, { x, z, nx: 0, nz: 1, y: height(x, z), seed: 7300 + i }), next = POLES[i + 1], prev = POLES[i - 1], a = next || POLES[i], b = prev || POLES[i], l = Math.hypot(a[0] - b[0], a[1] - b[1]), t = [(a[0] - b[0]) / l, (a[1] - b[1]) / l], n = [-t[1], t[0]];      // n: towards the road
  h.bar([0, -.5, 0], [0, TOPH, 0], .165, K.log, wood, 10, .11, 2); h.bar([-n[0] * 1.15, TOPH - .5, -n[1] * 1.15], [n[0] * 1.15, TOPH - .5, n[1] * 1.15], .06, K.board, wood, 4, .06, 2); for (const o of [-1.05, -.45, 1.05]) h.bar([n[0] * o, TOPH - .46, n[1] * o], [n[0] * o, TOPH - .26, n[1] * o], .045, K.plastic, rgb(120, 96, 80), 6, .03, 2);
  [...what].filter(c => c === 't').forEach((_, k) => { const s = k ? -1 : 1, X = t[0] * .42 * s, Z = t[1] * .42 * s; h.bar([X, TOPH - 2.6, Z], [X, TOPH - 1.65, Z], .24, K.steel, rgb(176, 180, 180), 12, .24, 2); h.bar([X, TOPH - 1.65, Z], [X, TOPH - 1.45, Z], .05, K.plastic, rgb(110, 90, 78), 6, .03, 2); h.nr(() => h.pipe([[X, TOPH - 1.45, Z], [X * .6 + n[0] * .3, TOPH - 1, Z * .6 + n[1] * .3], [n[0] * .45, TOPH - .5, n[1] * .45]], .012, K.plastic, rgb(30, 30, 32), 4)); });
  if (what.includes('l')) { h.pipe([[0, 6.6, 0], [n[0] * .9, 7.25, n[1] * .9], [n[0] * 1.9, 7.6, n[1] * 1.9], [n[0] * 2.7, 7.62, n[1] * 2.7]], .03, K.steel, steel, 6); h.bar([n[0] * 2.65, 7.62, n[1] * 2.65], [n[0] * 3.3, 7.58, n[1] * 3.3], .12, K.steel, steel, 8, .07, 2); h.bar([n[0] * 2.9, 7.54, n[1] * 2.9], [n[0] * 2.9, 7.49, n[1] * 2.9], .1, K.lamp, [.5, .46, .36, 1], 8, .07, 2); }
  if (what.includes('y')) { const g = [t[0] * 3.2, t[1] * 3.2], y = h.gy(...g); h.bar([g[0], y - .1, g[1]], [t[0] * .1, 7.6, t[1] * .1], .012, K.steel, steel, 4); const f = 2.3 / 7.6; h.bar([g[0], y, g[1]], [g[0] + (t[0] * .1 - g[0]) * f, y + (7.6 - y) * f, g[1] + (t[1] * .1 - g[1]) * f], .05, K.plastic, rgb(232, 188, 40), 8, .05, 2); }
  if (next) { const y = height(next[0], next[1]) - h.y, X = next[0] - x, Z = next[1] - z; for (const o of [-1.05, -.45, 1.05]) hang(h, [n[0] * o, TOPH - .26, n[1] * o], [X + n[0] * o, y + TOPH - .26, Z + n[1] * o], .35, .009); hang(h, [n[0] * .12, 7, n[1] * .12], [X + n[0] * .12, y + 7, Z + n[1] * .12], .45, .016); hang(h, [n[0] * .13, 6.1, n[1] * .13], [X + n[0] * .13, y + 6.1, Z + n[1] * .13], .55, .02); }
  if (i === 1) { const [mx, mz] = at(lot(1), .3, -.75); hang(h, [n[0] * -.1, 6.9, n[1] * -.1], [mx - x, height(...at(lot(1), 4.5, .4)) + 5.2 - h.y, mz - z], .5, .012); }      // service wire to the mast on the roof
} }));
(C.lotPosts ||= []).push(...POLES.map(([x, z]) => [x, z, .17]), [-6950.6, 12519.9, .1]); (C.lotLamps ||= []).push(...POLES.filter(p => p[2].includes('l')).map(([x, z]) => [x - 1.8, z + 2.3, 19, 190]), [-6950.6, 12519.9, 11, 120]);
