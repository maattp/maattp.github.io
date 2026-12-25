// Raised floors that are not part of the land: store floors and the walks in front of them. Rectangles in the world, each at one height.
const S = [];
export const slab = (a, r, n, t0, t1, o0, o1, y) => S.push({ a, r, n, t0, t1, o0, o1, y, x: a[0] + r[0] * (t0 + t1) / 2 + n[0] * (o0 + o1) / 2, z: a[1] + r[1] * (t0 + t1) / 2 + n[1] * (o0 + o1) / 2, q: Math.hypot(t1 - t0, o1 - o0) / 2 });
// round mounds: [x, z, height of the land there (a function), [radius, height above the land] from the middle outwards]. Solid: one drives up and over
const M = []; export const mound = (x, z, land, P) => M.push({ x, z, land, P, r: P[P.length - 1][0] });
export const moundAt = (x, z) => { for (const m of M) { const r = Math.hypot(x - m.x, z - m.z); if (r < m.r) return r; } };
// what lies in each square of 32 m, mounds first: every wheel, foot and shadow patch asks for its floor many times a picture, nearly always where there is none
const BIN = new Map(); let binned = -1; const bin = () => { binned = S.length + M.length; BIN.clear(); for (const [L, w] of [[M, 'r'], [S, 'q']]) for (const o of L) { const r = o[w] + .01; for (let i = Math.floor((o.x - r) / 32); i <= Math.floor((o.x + r) / 32); i++) for (let j = Math.floor((o.z - r) / 32); j <= Math.floor((o.z + r) / 32); j++) { const k = i * 65536 + j; let b = BIN.get(k); if (!b) BIN.set(k, b = { M: [], S: [] }); b[L === M ? 'M' : 'S'].push(o); } } };
export function slabY(x, z) {
  if (binned !== S.length + M.length) bin(); const b = BIN.get(Math.floor(x / 32) * 65536 + Math.floor(z / 32)); if (!b) return;
  for (const m of b.M) { const a = x - m.x, b = z - m.z; if (Math.abs(a) > m.r || Math.abs(b) > m.r) continue; const r = Math.hypot(a, b), P = m.P; if (r >= m.r) continue; let i = 1; while (P[i][0] < r) i++; const [r0, y0] = P[i - 1], [r1, y1] = P[i]; return m.land(x, z) + y0 + (y1 - y0) * (r - r0) / (r1 - r0); }
  for (const s of b.S) { if (Math.abs(x - s.x) > s.q || Math.abs(z - s.z) > s.q) continue; const a = x - s.a[0], b = z - s.a[1], t = a * s.r[0] + b * s.r[1], o = a * s.n[0] + b * s.n[1]; if (t > s.t0 && t < s.t1 && o > s.o0 && o < s.o1) return s.y; } }

// Decks and stairs for people on foot: rectangles too high or too narrow for a wheel. One stands on the highest that is no more than a step above the feet, so the ground under a deck stays open.
const D = new Map(); export const deckAt = (x, z, ux, uz, w, d, y, own, soft) => D.set(Math.round(x * 20) + ',' + Math.round(z * 20) + ',' + Math.round(y * 20), { x, z, ux, uz, w: w / 2, d: d / 2, y, own, soft, q: Math.hypot(w, d) / 2 });      // u: along w
export const decks = () => [...D.values()];
export function deckOn(x, z, y, e = 0) { let m; for (const s of D.values()) { const a = x - s.x, b = z - s.z; if (Math.abs(a) > s.q + e || Math.abs(b) > s.q + e || s.y > y + .42 || m?.y > s.y) continue; if (Math.abs(a * s.ux + b * s.uz) < s.w + e && Math.abs(a * s.uz - b * s.ux) < s.d + e) m = s; } return m; }
