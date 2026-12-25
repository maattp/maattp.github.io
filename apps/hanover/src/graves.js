// The gravestones of the cemeteries: Hanover, Walkerton, Durham, Neustadt, Ayton, Mildmay and the small ones by the country roads. Where each stone stands is read off the aerial photo
// (tools/hanover/build_graves.py, data/graves.bin); what it looks like is guessed from its brightness there. All of them are blank. farms.js draws them, as instances, one call for each form.
// Formosa's is built by hand (formosa-church.js).
import { WEST, HALF, SIZE, rng } from './core.js';
const G = [], R = 7, BASE = [.40, .39, .37], ONE = [1, 1, 1];
export async function loadGraves() {
  const r = await fetch('data/graves.bin'); if (!r.ok) return; const b = await r.arrayBuffer(), d = new DataView(b), n = d.getUint32(0, true); let o = 4, p = 4 + n * 12;
  for (let i = 0; i < n; i++, o += 12) { const cx = d.getInt32(o, true) / 100, cz = d.getInt32(o + 4, true) / 100, a = d.getInt16(o + 8, true) / 1e4, m = d.getUint16(o + 10, true), yaw = Math.atan2(Math.cos(a), -Math.sin(a)); for (let k = 0; k < m; k++, p += 4) { const x = d.getInt16(p, true); G.push([cx + (x & ~1) / 50, cz + d.getInt16(p + 2, true) / 50, yaw, x & 1]); } }
}
// a slab with a curved head: half width w, from y0 to y1 at the shoulder and y2 in the middle, thickness d
function slab(b, w, y0, y1, y2, d, c, N = 6) { const top = []; for (let i = 0; i <= N; i++) { const t = i / N * 2 - 1; top.push([t * w, y1 + (y2 - y1) * Math.sqrt(Math.max(0, 1 - t * t))]); } for (const s of [1, -1]) { const n = [0, 0, s], a = b.v([-w, y0, s * d / 2], n, c, R), e = b.v([w, y0, s * d / 2], n, c, R), q = top.map(([x, y]) => b.v([x, y, s * d / 2], n, c, R)); for (let i = 0; i < N; i++) b.i.push(...(s > 0 ? [a, q[i + 1], q[i]] : [a, q[i], q[i + 1]])); b.i.push(...(s > 0 ? [a, e, q[N]] : [a, q[N], e])); }
  for (let i = 0; i < N; i++) { const [x0, h0] = top[i], [x1, h1] = top[i + 1], l = Math.hypot(x1 - x0, h1 - h0); b.quad([[x0, h0, d / 2], [x1, h1, d / 2], [x1, h1, -d / 2], [x0, h0, -d / 2]], [(h0 - h1) / l, (x1 - x0) / l, 0], c, R); } for (const s of [1, -1]) b.quad([[s * w, y0, s * d / 2], [s * w, y0, -s * d / 2], [s * w, y1, -s * d / 2], [s * w, y1, s * d / 2]], [s, 0, 0], c, R); }
/* the feet go deep: near the ground a shadow starts a little late, and a stone without a foot seems to float */
export const FORMS = {
  gslab: [b => { b.box(0, -.39, 0, .78, 1.02, .3, BASE, R); slab(b, .27, .12, .76, .98, .085, ONE); }, 400, .6],
  gblock: [b => { b.box(0, -.37, 0, 1.12, 1.06, .42, BASE, R); slab(b, .44, .16, .72, .82, .2, ONE, 5); }, 560, .6],
  gtall: [b => { b.box(0, -.3, 0, .8, 1.2, .8, BASE, R); b.box(0, .6, 0, .56, .62, .56, ONE, R); b.box(0, .95, 0, .7, .09, .7, ONE, R); b.rod([0, .99, 0], [0, 2.15, 0], .27, ONE, R, 4, .17); b.rod([0, 2.15, 0], [0, 2.36, 0], .17, ONE, R, 4, .01); }, 160, .8],
  gcross: [b => { b.box(0, -.31, 0, .5, 1.18, .4, BASE, R); b.box(0, .78, 0, .13, 1.02, .1, ONE, R); b.box(0, .95, 0, .52, .13, .098, ONE, R); }, 120, .6],
  gposy: [b => { b.rod([0, -.05, 0], [0, .16, 0], .075, [.20, .19, .18], R, 7, .095); for (let i = 0; i < 9; i++) { const a = i * 2.4, r = i ? .05 + (i % 3) * .035 : 0, x = Math.cos(a) * r, z = Math.sin(a) * r, y = .27 - r * .5 + (i % 2) * .04; b.box(x, y, z, .075, .06, .075, i % 3 ? ONE : [.05, .13, .03], R, a); } }, 120, .3],
};
const PALE = [[.55, .54, .50], [.48, .47, .42], [.42, .41, .36], [.50, .50, .48]], DARK = [[.13, .13, .135], [.27, .27, .27], [.20, .19, .19], [.31, .225, .195], [.07, .07, .075]], BLOOM = [[.62, .06, .08], [.70, .30, .42], [.72, .68, .60], [.72, .48, .05], [.34, .14, .46]];
let cells = null;
export function gravesIn(cx, cz, sq, open, put, post) {
  if (!cells) { cells = new Map(); const n = SIZE / sq; for (const g of G) { const k = Math.floor((g[1] + HALF) / sq) * n + Math.floor((g[0] + WEST) / sq); let l = cells.get(k); if (!l) cells.set(k, l = []); l.push(g); } }
  for (const [x, z, yaw, pale] of cells.get(cz * (SIZE / sq) + cx) || []) { const r = rng(Math.imul(Math.round(x * 50), 73856093) ^ Math.imul(Math.round(z * 50), 19349663)), f = r(), t = r(), w = r(), s = r(), q = r(), c = r(); if (!open(x, z, .4, .5)) continue;
    const k = f < (pale ? .06 : .10) ? 'gtall' : pale ? f < .13 ? 'gcross' : f < .55 ? 'gslab' : 'gblock' : f < .16 ? 'gslab' : 'gblock', T = pale ? PALE : DARK, col = T[t * T.length | 0].map(v => v * (.88 + w * .24)); put(k, x, z, yaw + (w - .5) * .1, col, undefined, 0, -s * (k === 'gtall' ? .26 : .13)); post(x, z, k === 'gtall' ? .4 : .32);
    if (q < .09) put('gposy', x + Math.sin(yaw) * .42 + (c - .5) * .5 * Math.cos(yaw), z + Math.cos(yaw) * .42 - (c - .5) * .5 * Math.sin(yaw), c * 6, BLOOM[c * 5 | 0]); }
}
