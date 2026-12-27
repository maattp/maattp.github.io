// White display smoke: soft round puffs left along the way, growing and thinning for a quarter of a minute. Drawn after the temporal pass like the rain, tested against the scene's depth by hand.
import { THREE, U, PHONE, clamp } from './core.js';
import { skyLookup } from './sky.js';
import { vec3, float, positionGeometry, ivec2, textureLoad, screenUV, positionView, varying, smoothstep, max, floor, attribute, normalize, cross, length, dot, sqrt, fract, sin } from 'three/tsl';
import { uniform } from './fast.js';
const JET = PHONE ? 12 : 22, NEAR = 15, N = PHONE ? 420 : 900, LIFE = 15, GAP = PHONE ? 3.6 : 2.2, now = uniform(0), sun = uniform(new THREE.Vector3(0, 1, 0)), str = uniform(1);
let mesh, at, k = 0, t = 0, last = null, until = -1, lit = false; const p = new THREE.Vector3(), d = new THREE.Vector3();
export function initSmoke(post) {
  const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3)); g.setIndex([0, 1, 2, 0, 2, 3]); at = new THREE.InstancedBufferAttribute(new Float32Array((N + JET) * 4).fill(-1e3), 4); at.setUsage(THREE.DynamicDrawUsage); g.setAttribute('puff', at); g.instanceCount = N + JET;
  const m = new THREE.MeshBasicNodeMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, forceSinglePass: true }), a = attribute('puff', 'vec4'), age = now.sub(a.w), u = age.div(LIFE).clamp(0, 1), seed = fract(sin(a.x.mul(12.9).add(a.z.mul(78.2))).mul(4375.5)), dead = age.lessThan(0).or(age.greaterThan(LIFE)), r = float(.42).add(sqrt(max(age, 0)).mul(1.15).mul(seed.mul(.5).add(.75)));
  const c = a.xyz.add(vec3(1.1, .12, .5).mul(age)).add(vec3(seed.sub(.5), fract(seed.mul(7.3)).sub(.5), fract(seed.mul(13.7)).sub(.5)).mul(r).mul(.55)), to = U.cam.sub(c), dist = length(to), f = to.div(max(dist, .1)), x = normalize(cross(vec3(0, 1, .001), f)), y = cross(f, x), q = positionGeometry.xy;
  m.positionNode = dead.select(vec3(0, -99, 0), c.add(x.mul(q.x).mul(r)).add(y.mul(q.y).mul(r))); const uv = varying(q), rr = dot(uv, uv), fx = varying(x), fy = varying(y), fz = varying(f), n = normalize(fx.mul(uv.x).add(fy.mul(uv.y)).add(fz.mul(sqrt(max(float(1).sub(rr), .02))))), lit = dot(n, sun).mul(.5).add(.5);
  m.colorNode = varying(skyLookup(vec3(0, 1, 0)).mul(1.1).add(vec3(.004))).add(U.sunCol.mul(.27).mul(str).mul(lit.mul(lit)));
  const body = max(float(1).sub(rr), 0); m.opacityNode = body.mul(body).mul(varying(float(1).sub(u).pow(1.6).mul(.72).mul(smoothstep(1.5, 8, dist)).mul(smoothstep(0, .03, age)))).mul(textureLoad(post.main.depthTexture, ivec2(floor(screenUV.mul(post.u.res)))).x.lessThan(float(.12).div(positionView.z.negate())).select(1, 0));
  m.depthTest = false; m.toneMapped = false; mesh = new THREE.Mesh(g, m); mesh.frustumCulled = false; mesh.visible = false; post.over.add(mesh); return mesh;
}
// The first metres behind the tail are laid again every picture, close together, or the trail starts as separate balls.
function near(from, v) {
  const sp = from ? v.length() : 0; lit = sp > 5;
  for (let i = 0; i < JET; i++) { const s = (i / JET) ** 1.3 * NEAR; if (lit) { p.copy(from).addScaledVector(v, -s / sp); at.array.set([p.x, p.y, p.z, t - .012 - s / sp], (N + i) * 4); } else at.array[(N + i) * 4 + 3] = -1e3; }
  at.addUpdateRange(N * 4, JET * 4); at.needsUpdate = true; if (lit) until = Math.max(until, t + .1);
}
// from: where the smoke leaves the aircraft (world), or null when it is off; v: its speed
export function stepSmoke(dt, from, v) {
  t += dt; now.value = t; sun.value.copy(U.sunDir.value); str.value = 1 - .75 * U.cloud.value;
  at.clearUpdateRanges(); if (from || lit) near(from, v);
  if (!from) last = null; else if (!last) last = from.clone(); else { const L = d.subVectors(from, last).length(); if (L > 80) last.copy(from); else if (L >= GAP) { const n = Math.min(24, Math.floor(L / GAP)); for (let i = 1; i <= n; i++) { p.copy(last).addScaledVector(d, i * GAP / L); at.array.set([p.x, p.y, p.z, t - dt * (1 - i * GAP / L)], k * 4); at.addUpdateRange(k * 4, 4); k = (k + 1) % N; } last.addScaledVector(d, n * GAP / L); at.needsUpdate = true; until = t + LIFE; } }
  mesh.visible = t < until;
}
