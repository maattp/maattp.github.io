// Raised floors that are not part of the land: store floors and the walks in front of them. Rectangles in the world, each at one height.
const S = [];
export const slab = (a, r, n, t0, t1, o0, o1, y) => S.push({ a, r, n, t0, t1, o0, o1, y, x: a[0] + r[0] * (t0 + t1) / 2 + n[0] * (o0 + o1) / 2, z: a[1] + r[1] * (t0 + t1) / 2 + n[1] * (o0 + o1) / 2, q: Math.hypot(t1 - t0, o1 - o0) / 2 });
// round mounds: [x, z, height of the land there (a function), [radius, height above the land] from the middle outwards]. Solid: one drives up and over
const M = []; export const mound = (x, z, land, P) => M.push({ x, z, land, P, r: P[P.length - 1][0] });
export const moundAt = (x, z) => { for (const m of M) { const r = Math.hypot(x - m.x, z - m.z); if (r < m.r) return r; } };
export function slabY(x, z) {
  for (const m of M) { const a = x - m.x, b = z - m.z; if (Math.abs(a) > m.r || Math.abs(b) > m.r) continue; const r = Math.hypot(a, b), P = m.P; if (r >= m.r) continue; let i = 1; while (P[i][0] < r) i++; const [r0, y0] = P[i - 1], [r1, y1] = P[i]; return m.land(x, z) + y0 + (y1 - y0) * (r - r0) / (r1 - r0); }
  for (const s of S) { if (Math.abs(x - s.x) > s.q || Math.abs(z - s.z) > s.q) continue; const a = x - s.a[0], b = z - s.a[1], t = a * s.r[0] + b * s.r[1], o = a * s.n[0] + b * s.n[1]; if (t > s.t0 && t < s.t1 && o > s.o0 && o < s.o1) return s.y; } }
