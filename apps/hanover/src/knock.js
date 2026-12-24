// Fences give way to a vehicle that hits them hard enough: the stretch it goes through is pushed flat, the ends stay up, posts and mesh lean between.
// Nothing is rebuilt. Every wall and fence passes through nearer() (city.js) on its way to the screen, and lay() there turns whatever stands in the line of a fallen fence about its foot. A few stretches are remembered; the oldest stands up again when one more is needed, or when the player is far away.
import { THREE } from './core.js';
import { uniform } from './fast.js';
import { Fn, If, vec2, vec3, float, abs, cos, sin, smoothstep, dot, int } from 'three/tsl';
const N = 6, any = uniform(0), A = [...Array(N)].map(() => uniform(new THREE.Vector4(1e6, 1e6, 1, 0))), B = [...Array(N)].map(() => uniform(new THREE.Vector4()));      // x, z, direction along the fence | ground, half length, lean, -
export const DOWN = [];
// p: a TSL position in world metres
export const lay = Fn(([p0]) => { const p = vec3(p0).toVar(); If(any.greaterThan(.5), () => { for (let i = 0; i < N; i++) { const a = A[i], b = B[i], d = p.xz.sub(a.xy), u = dot(d, a.zw), v = d.y.mul(a.z).sub(d.x.mul(a.w)), h = p.y.sub(b.x); If(abs(v).lessThan(.17).and(abs(u).lessThan(b.y)).and(h.greaterThan(-.25)).and(h.lessThan(3.4)), () => { const t = b.z.mul(smoothstep(b.y, b.y.mul(.42), abs(u))).toVar(), H = h.max(0).toVar(), V = v.toVar(), U_ = u.toVar(), c = cos(t), s = sin(t), v1 = V.mul(c).add(H.mul(s)), y = b.x.add(H.mul(c)).add(abs(t).mul(.05)).add(h.min(0)); p.assign(vec3(a.x.add(U_.mul(a.z)).sub(v1.mul(a.w)), y, a.y.add(U_.mul(a.w)).add(v1.mul(a.z)))); }); } }); return p; });
// a wall one can knock over: thin, not high, and long enough to be a fence
export const flimsy = (b, w) => b.k === 'yard' && w.d < .125 && w.w > .5 && w.e > .5;
const into = (o, x, z, m = 0) => { const u = (x - o.x) * o.c + (z - o.z) * o.s, v = (z - o.z) * o.c - (x - o.x) * o.s; return Math.abs(v) < .4 && Math.abs(u) < o.l * .72 + m; };
export const isDown = (x, z) => DOWN.some(o => into(o, x, z));
// side: which way it falls (+1 or -1 along the fence's left), hard: closing speed
export function knock(w, x, z, y, side, half, hard) { const o = { x: w.x + ((x - w.x) * w.c + (z - w.z) * w.s) * w.c, z: w.z + ((x - w.x) * w.c + (z - w.z) * w.s) * w.s, c: w.c, s: w.s, y, l: half + 1.7, side, t: 0, v: 2 + hard * .5, wood: w.d > .115 }; if (DOWN.length === N) DOWN.shift(); DOWN.push(o); return o; }
const FLAT = 1.44; export function stepDown(dt, P) { if (!DOWN.length && !any.value) return; const p = P.pos; for (let i = DOWN.length - 1; i >= 0; i--) if (Math.hypot(DOWN[i].x - p.x, DOWN[i].z - p.z) > 420) DOWN.splice(i, 1);
  any.value = DOWN.length ? 1 : 0; for (let i = 0; i < N; i++) { const o = DOWN[i]; if (!o) { A[i].value.set(1e6, 1e6, 1, 0); continue; } if (o.t < FLAT || Math.abs(o.v) > .05) { o.v += 16 * dt; o.t += o.v * dt; if (o.t > FLAT) { o.t = FLAT; o.v = o.v > 1.2 ? -o.v * .22 : 0; } } A[i].value.set(o.x, o.z, o.c, o.s); B[i].value.set(o.y, o.l, o.t * o.side, 0); } }
