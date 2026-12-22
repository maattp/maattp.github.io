// Raised floors that are not part of the land: store floors and the walks in front of them. Rectangles in the world, each at one height.
const S = [];
export const slab = (a, r, n, t0, t1, o0, o1, y) => S.push({ a, r, n, t0, t1, o0, o1, y, x: a[0] + r[0] * (t0 + t1) / 2 + n[0] * (o0 + o1) / 2, z: a[1] + r[1] * (t0 + t1) / 2 + n[1] * (o0 + o1) / 2, q: Math.hypot(t1 - t0, o1 - o0) / 2 });
export function slabY(x, z) { for (const s of S) { if (Math.abs(x - s.x) > s.q || Math.abs(z - s.z) > s.q) continue; const a = x - s.a[0], b = z - s.a[1], t = a * s.r[0] + b * s.r[1], o = a * s.n[0] + b * s.n[1]; if (t > s.t0 && t < s.t1 && o > s.o0 && o < s.o1) return s.y; } }
