// On the nights of 24 and 25 December (the real date) a sleigh crosses the sky: nine reindeer, the first with a red nose, a trail of gold and sleigh bells. On every other day nothing of this is built. ?sleigh=1 for a look on other days.
// The time of each pass comes from the real clock, so players in one room see it at the same moment.
import { THREE, U, Q, rng } from './core.js';
import { height } from './ground.js';
import { uniform } from './fast.js';
import { bells } from './audio.js';
import { vec3, vec4, float, attribute, positionGeometry, varying, fract, sin, floor, smoothstep, mix, length, select, textureLoad, ivec2, screenUV, positionView, dot, normalize, cross, abs, max } from 'three/tsl';
const day = new Date(), ON = Q.has('sleigh') || !Q.has('test') && day.getMonth() === 11 && (day.getDate() === 24 || day.getDate() === 25);
const EVERY = 110, FLIGHT = 74, V = 46, SPARK = 150, SIZE = 1.9;      // seconds from pass to pass, seconds in the sky, m/s, sparks, how much larger than life
const base = uniform(new THREE.Vector3()), fwd = uniform(new THREE.Vector3(1, 0, 0)), now = uniform(0), fade = uniform(0); let grp = null, ring = 0; export const Sleigh = { on: false, d: 0 };
// one mesh: metres, x forward, y up; col: colour, how much it shines by itself; leg: swing of the lower end
function shape() {
  const P = [], C = [], L = [], I = [], M = new THREE.Matrix4(), E = new THREE.Euler(), q = new THREE.Quaternion(), v = new THREE.Vector3();
  const put = (g, x, y, z, rx, ry, rz, c, glow = 0, leg = 0, sx = 1, sy = 1, sz = 1) => { M.compose(new THREE.Vector3(x, y, z), q.setFromEuler(E.set(rx, ry, rz)), new THREE.Vector3(sx, sy, sz)); const a = g.attributes.position, o = P.length / 3; for (let i = 0; i < a.count; i++) { v.fromBufferAttribute(a, i); const low = leg ? Math.max(0, .5 - v.y) : 0; v.applyMatrix4(M); P.push(v.x, v.y, v.z); C.push(...c, glow); L.push(leg * low); } const ix = g.index; for (let i = 0; i < ix.count; i++) I.push(o + ix.getX(i)); };
  const ball = new THREE.SphereGeometry(.5, 10, 7), rod = new THREE.CylinderGeometry(.5, .35, 1, 6), box = new THREE.BoxGeometry(1, 1, 1), bow = new THREE.TorusGeometry(.5, .05, 4, 10, Math.PI);
  const FUR = [.20, .115, .06], DARK = [.10, .06, .035], RED = [.42, .02, .02], GOLD = [.75, .46, .10], WHITE = [.72, .72, .74], SKIN = [.6, .36, .26];
  const deer = (x, z, first, k) => {
    put(ball, x, 1.15, z, 0, 0, .06, FUR, 0, 0, 1.5, .62, .5); put(rod, x + .78, 1.52, z, 0, 0, -.75, FUR, 0, 0, .30, .72, .26); put(ball, x + 1.14, 1.84, z, 0, 0, -.3, FUR, 0, 0, .52, .27, .24); put(ball, x - .76, 1.32, z, 0, 0, .7, WHITE, 0, 0, .22, .15, .12);
    if (first) put(ball, x + 1.42, 1.78, z, 0, 0, 0, [1, .010, .008], .13, 0, .19, .19, .19);
    for (const s of [-1, 1]) { put(rod, x + .98, 2.18, z + s * .15, s * .45, 0, .35, GOLD, .02, 0, .06, .62, .06); put(rod, x + 1.12, 2.38, z + s * .27, s * .5, 0, -.6, GOLD, .02, 0, .05, .36, .05); put(rod, x + .78, 2.50, z + s * .27, s * .4, 0, .9, GOLD, .02, 0, .05, .34, .05);
      put(rod, x + .52, .62, z + s * .15, 0, 0, .55, DARK, 0, (k + (s > 0)) % 2 ? 1 : -1, .15, .95, .13); put(rod, x - .55, .62, z + s * .15, 0, 0, -.55, DARK, 0, (k + (s > 0)) % 2 ? -1 : 1, .16, .95, .14); }
    put(bow, x + .30, 1.15, z, 0, Math.PI / 2, 0, RED, .05, 0, .62, .72, 1.6); put(ball, x + .30, 1.52, z, 0, 0, 0, GOLD, .9, 0, .10, .10, .10); };
  deer(13.6, 0, true, 0); for (let i = 0; i < 4; i++) for (const s of [-1, 1]) deer(11 - i * 2.5, s * .62, false, i + (s > 0));
  for (const s of [-1, 1]) put(rod, 6.3, 1.22, s * .1, 0, 0, Math.PI / 2, GOLD, .03, 0, .05, 12.2, .05);      // traces
  // sleigh: body, high back, curled front, runners, sack, driver
  put(box, -1.15, 1.02, 0, 0, 0, 0, RED, .05, 0, 2.3, .62, 1.25); put(box, -2.25, 1.55, 0, 0, 0, .22, RED, .05, 0, .16, 1.15, 1.25); put(ball, .12, 1.15, 0, 0, 0, 0, RED, .05, 0, .95, 1.0, 1.22);
  for (const s of [-1, 1]) { put(box, -.95, .38, s * .55, 0, 0, 0, GOLD, .10, 0, 3.1, .08, .08); put(bow, .62, .76, s * .55, 0, 0, -Math.PI / 2, GOLD, .10, 0, .78, .78, 1); for (const x of [-1.9, -.2]) put(rod, x, .56, s * .55, 0, 0, 0, GOLD, .10, 0, .07, .38, .07); put(box, -1.1, 1.34, s * .64, 0, 0, 0, GOLD, .14, 0, 2.4, .07, .05); put(ball, .42, 1.62, s * .6, 0, 0, 0, [1, .50, .14], 1.8, 0, .2, .26, .2); }
  put(ball, -1.75, 1.95, 0, 0, 0, .15, [.20, .12, .06], .02, 0, 1.15, 1.3, 1.1); for (const [x, y, z, c] of [[-1.55, 2.55, .22, [.08, .30, .10]], [-1.95, 2.60, -.15, [.10, .16, .5]], [-1.6, 2.42, -.35, RED]]) put(box, x, y, z, .3, .4, .2, c, .06, 0, .36, .36, .36);
  put(ball, -.55, 1.72, 0, 0, 0, 0, RED, .06, 0, .80, .95, .84); put(ball, -.50, 2.33, 0, 0, 0, 0, SKIN, .05, 0, .36, .38, .36); put(ball, -.36, 2.20, 0, 0, 0, 0, WHITE, .06, 0, .34, .40, .36); put(rod, -.60, 2.62, 0, 0, 0, .35, RED, .06, 0, -.30, -.5, .30); put(ball, -.80, 2.84, 0, 0, 0, 0, WHITE, .08, 0, .15, .15, .15); put(ball, -.53, 2.47, 0, 0, 0, 0, WHITE, .06, 0, .44, .13, .44);
  for (const s of [-1, 1]) put(rod, -.12, 1.80, s * .36, 0, 0, 1.25, RED, .06, 0, .20, .75, .20);
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('col', new THREE.Float32BufferAttribute(C, 4)); g.setAttribute('leg', new THREE.Float32BufferAttribute(L, 1)); g.setIndex(I); g.computeVertexNormals(); return g;
}
export function initSleigh(post) {
  if (!ON) return; const g = shape(), m = new THREE.MeshBasicNodeMaterial({ transparent: true, depthWrite: false }), up = vec3(0, 1, 0), right = normalize(cross(fwd, up)), p = positionGeometry, tilt = U.time.mul(.9).sin().mul(.05), bob = sin(U.time.mul(2.1).sub(p.x.mul(.35))).mul(.16);
  const place = (x, y, z) => base.add(fwd.mul(x)).add(right.mul(z)).add(up.mul(y)), swing = sin(U.time.mul(9).add(floor(p.x.div(2.5)).mul(1.7))).mul(attribute('leg', 'float')).mul(.42);
  m.positionNode = place(p.x.add(swing).mul(SIZE), p.y.add(bob).add(p.z.mul(tilt)).mul(SIZE), p.z.mul(SIZE)); m.depthTest = false; m.toneMapped = false;
  const see = textureLoad(post.main.depthTexture, ivec2(floor(screenUV.mul(post.u.res)))).x.lessThan(float(.12).div(positionView.z.negate())).select(1, 0), c = varying(attribute('col', 'vec4')), n = varying(attribute('normal', 'vec3')), N = normalize(fwd.mul(n.x).add(up.mul(n.y)).add(right.mul(n.z)));
  m.colorNode = c.rgb.mul(max(N.y, 0).mul(.20).add(max(N.y.negate(), 0).mul(.10)).add(.09)).mul(.42).add(c.rgb.mul(c.a).mul(.6)); m.opacityNode = see.mul(fade);
  const o = new THREE.Mesh(g, m);
  // sparks: born behind the sleigh, left hanging in the air
  const s = new THREE.InstancedBufferGeometry(); s.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3)); s.setIndex([0, 1, 2, 0, 2, 3]); s.setAttribute('ix', new THREE.InstancedBufferAttribute(Float32Array.from({ length: SPARK }, (_, i) => i), 1)); s.instanceCount = SPARK;
  const k = new THREE.MeshBasicNodeMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending }), i = attribute('ix', 'float'), h = a => fract(sin(i.mul(12.9898).add(a)).mul(43758.5453)), age = fract(now.mul(.16).add(i.div(SPARK))), at = place(age.mul(-V / .16).sub(5).add(h(9).mul(3)), h(1).sub(.5).mul(4).sub(age.mul(age).mul(16)).add(2), h(5).sub(.5).mul(4).mul(age.mul(2).add(1)));
  const to = U.cam.sub(at), D = length(to), sd = normalize(cross(up, to)), uu = normalize(cross(to, sd)), z = max(float(.16), D.mul(U.pix).mul(1.1)), dim = float(.16).div(z).pow(.6); k.positionNode = at.add(sd.mul(positionGeometry.x.mul(z))).add(uu.mul(positionGeometry.y.mul(z))); const e = varying(positionGeometry.xy), w = varying(sin(now.mul(h(3).mul(7).add(3)).add(i)).mul(.35).add(.65).mul(age.oneMinus().pow(1.6)).mul(dim).mul(smoothstep(0, .02, age)));
  k.colorNode = vec3(1, .52, .13).mul(smoothstep(1, .1, length(e))).mul(w).mul(.8); k.opacityNode = see.mul(fade); k.depthTest = false; k.toneMapped = false; const t = new THREE.Mesh(s, k);
  grp = [t, o]; for (const q of grp) { q.frustumCulled = false; q.visible = false; post.over.add(q); }
}
// every pass has its own direction and comes by the camera at some distance to one side; its line is fixed when it begins
let pass = -1, R = null;
export function stepSleigh(dt, cam) {
  if (!grp) return; const T = Date.now() / 1000, n = Math.floor(T / EVERY), t = T - n * EVERY, on = t < FLIGHT && U.night.value > .5 && !!R | n !== pass && t < FLIGHT - 20 && U.night.value > .5; Sleigh.on = !!on; for (const q of grp) q.visible = !!on; if (!on) return; const c = cam.position;
  if (pass !== n) { pass = n; const r = rng(n % 100000 + 7), a = r() * 6.283, side = (r() < .5 ? -1 : 1) * (45 + r() * 60), f = [Math.cos(a), Math.sin(a)]; R = { f, x: c.x - f[1] * side, z: c.z + f[0] * side, y: Math.max(height(c.x, c.z), c.y - 20) + 75 + r() * 45 }; }
  const s = (t - FLIGHT / 2) * V, x = R.x + R.f[0] * s, z = R.z + R.f[1] * s, y = R.y + (s / 1000) ** 2 * 45; base.value.set(x, y, z); Sleigh.at = [x, y, z, R.f[0], R.f[1]]; fwd.value.set(R.f[0], s / 1000 * .09, R.f[1]).normalize(); now.value = T % 3600; fade.value = Math.min(1, t / 4, (FLIGHT - t) / 4) * Math.min(1, (U.night.value - .5) * 4);
  const d = Sleigh.d = Math.hypot(x - c.x, y - c.y, z - c.z); if (d < 700 && (ring -= dt) < 0) { ring = .27; bells((1 - d / 700) ** 2); }
}
