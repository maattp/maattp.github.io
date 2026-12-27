// Weather drifts between fair, broken cloud, overcast and rain, and now and then on a warm late afternoon a thunderstorm comes over from the west. Everything reads the shared uniforms: cloud, wet, haze, rain, wind.
import { THREE, U, S, Q, clamp } from './core.js';
import { skyLookup } from './sky.js'; import { X } from './skies.js';
import { Fn, vec2, vec3, vec4, float, attribute, positionGeometry, instanceIndex, fract, sin, mix, normalize, cross, length, ivec2, textureLoad, screenUV, positionView, varying, smoothstep, max, floor } from 'three/tsl';
import { uniform } from './fast.js';
U.rain = U.rain || uniform(0);
const KIND = { fair: [.2, 1, 0, 1], clear: [.02, .8, 0, .7], broken: [.42, 1.25, 0, 1.4], overcast: [.86, 2, 0, 1.5], rain: [.95, 3.6, 1, 2.4], storm: [.42, 1.25, 0, 1.3] }, NAMES = ['fair', 'clear', 'broken', 'overcast', 'rain', 'storm']; let mesh, left = 420, post = null, mod = null, fading = null;
// A storm is a band of cloud V fast (much faster than life, as the game's day is), DEEP metres deep, with rain under all but its first part. Everything one feels of it hangs on how far its edge has gone past the camera, so two players in different places each get their own
// moment of it, and both the same storm: st = where it was called, how old it is, the seed of its lightning
const V = 110, LEAD = 8500, DEEP = 21000, OVER = DEEP + 15500, up = (a, b, v) => { const t = clamp((v - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
export const W = { now: 'fair', storm: null, V, LEAD, DEEP, set(n, st) { if (!KIND[n]) return; if (W.storm && n !== 'storm') { fading = W.storm; W.storm = null; } W.now = n; left = 300 + Math.random() * 500; if (n === 'storm') { fading = null; W.storm = st || { x: Math.round(U.cam.value.x), z: Math.round(U.cam.value.z), age: 0, seed: Math.random() * 1e6 | 0 }; left = 1e9; load(); } }, next() { W.set(NAMES[(NAMES.indexOf(W.now) + 1) % 6]); return W.now === 'storm' ? 'Storm coming up in the west' : W.now; }, mod: () => mod,
  // metres its edge has gone past a place
  past: (x, st = W.storm) => st ? st.x - LEAD + V * st.age - x : -1e9 };
const load = () => { if (!mod) import('./storm.js').then(m => m.ready(post)).then(m => { mod = m; }, e => console.error('storm', e)); };
const big = uniform(0), blown = uniform(new THREE.Vector3()), lean = uniform(0);
export function initWeather(p0) {
  post = p0; const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute([-1, 0, 0, 1, 0, 0, 1, 1, 0, -1, 1, 0], 3)); g.setIndex([0, 1, 2, 0, 2, 3]); g.instanceCount = 14000;
  const m = new THREE.MeshBasicNodeMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, forceSinglePass: true }), i = instanceIndex.toFloat(), h = k => fract(sin(i.mul(12.9898 + k * 7.13)).mul(43758.5453)), B = vec3(26, 17, 26), v = vec3(1.4, -8.6, .8), s = vec3(h(0), h(1), h(2)).mul(B).add(v.mul(U.time)).add(blown), rel = fract(s.sub(U.cam).div(B)).sub(.5).mul(B), p = rel.add(U.cam), d = length(rel), dir = normalize(v.add(vec3(lean, 0, 0))), sd = normalize(cross(dir, rel)), hw = max(float(.0022), d.mul(.0007)).mul(big.mul(1.3).add(1));
  m.positionNode = p.add(sd.mul(positionGeometry.x).mul(hw)).add(dir.mul(positionGeometry.y).mul(X.pour.mul(.09).add(.42))); m.colorNode = varying(skyLookup(vec3(0, 1, 0)).mul(1.5).add(vec3(.006))); m.opacityNode = varying(smoothstep(.6, 2, d).mul(smoothstep(13, 7, d)).mul(.30)).mul(U.rain).mul(big.mul(4).add(X.pour.mul(.15)).add(1)).mul(textureLoad(post.main.depthTexture, ivec2(floor(screenUV.mul(post.u.res)))).x.lessThan(float(.12).div(positionView.z.negate())).select(1, 0)); m.depthTest = false; m.toneMapped = false;
  mesh = new THREE.Mesh(g, m); mesh.frustumCulled = false; mesh.visible = false; post.over = new THREE.Scene(); post.over.add(mesh);   // drawn after the temporal pass, tested against the scene depth by hand
}
export function stepWeather(dt) {
  left -= dt; if (left < 0 && !S.holdWeather) { if (!Q.has('test') && S.tod > 14.5 && S.tod < 19.5 && Math.random() < .24) W.set('storm'); else W.set(Math.random() < .55 ? 'fair' : NAMES[1 + Math.random() * 4 | 0]); }
  let k = KIND[W.now]; const e = (u, v, r) => { u.value += clamp(v - u.value, -dt * r, dt * r); }, q = S.fastWeather ? 60 : 1, st = W.storm;
  if (st) {
    const s = W.past(U.cam.value.x); st.age += dt; X.storm.value = Math.min(1, X.storm.value + dt * .5 * q); X.front.value = st.x - LEAD + V * st.age; X.tail.value = X.front.value - DEEP; X.z0.value = st.z;
    const gale = up(-2600, -900, s) * (1 - .8 * up(8000, 17000, s)), pour = up(2200, 3800, s) * (1 - up(16500, 20000, s)), drops = up(-300, 300, s), wetly = Math.max(pour, .13 * drops * (1 - up(20000, 20800, s))), shut = up(-1500, 700, s) * (1 - up(DEEP - 2200, DEEP - 600, s)), after = up(DEEP - 4000, DEEP, s); st.gale = gale; st.s = s;
    k = [Math.max(shut * .97, after > 0 ? .26 : .42), 1.25 + 2.9 * pour + .5 * shut * (1 - pour), 0, 1.3 + 2.0 * gale - .4 * after]; e(U.cloud, k[0], .05 * q); e(U.haze, k[1], .10 * q); e(U.wind, k[3], .22 * q); e(U.rain, wetly, .09 * q); e(X.pour, pour, .1 * q); e(X.gloom, up(-2600, 300, s) * (1 - up(DEEP - 5000, DEEP - 500, s)) * (.3 + .7 * up(-.02, .35, U.sunDir.value.y)), .05 * q); e(U.wet, U.rain.value > .3 ? 1 : drops * (1 - after) * .18, (U.rain.value > .3 ? .035 : .006) * q); big.value = drops * (1 - up(2200, 3000, s));
    { const y = U.sunDir.value.y, west = clamp(-U.sunDir.value.x * 2.5, 0, 1), el = y / Math.sqrt(Math.max(.01, 1 - y * y)); e(X.shut, Math.max(shut, s < 900 ? west * up(.6, 1.3, 2300 / Math.max(300, -s) / Math.max(.02, el)) * (y > 0 ? 1 : 0) : 0), .2 * q); }      /* the cloud stands in front of a low sun long before it is overhead */
    mesh.geometry.instanceCount = 14000 * Math.max(.05, up(1900, 3400, s) * (1 - up(18500, 20500, s))) | 0; const x = 3.4 * Math.max(pour, .3 * gale); lean.value += (x - lean.value) * Math.min(1, dt * .8); blown.value.x = (blown.value.x + lean.value * dt) % 26000;
    // the sun comes in under the cloud from behind while it still rains farther on: a bow stands opposite to it, if the sun is not too high for one
    const y = U.sunDir.value.y; e(X.bow, up(DEEP + 300, DEEP + 2400, s) * (1 - up(DEEP + 8500, DEEP + 14500, s)) * up(0, .05, y) * (1 - up(.60, .67, y)) * clamp(-U.sunDir.value.x * 3, 0, 1) * (1 - up(.5, .8, U.cloud.value)), .12 * q);
    if (s > OVER && !S.holdWeather || st.age > (LEAD + OVER) / V + 240) W.set('fair');
  } else {
    if (fading) { fading.age += dt; X.front.value = fading.x - LEAD + V * fading.age; X.tail.value = X.front.value - DEEP; X.storm.value = Math.max(0, X.storm.value - dt * .06 * q); if (!X.storm.value) { fading = null; X.front.value = -1e6; X.tail.value = -2e6; } }
    e(U.cloud, k[0], (fading ? .05 : .02) * q); e(U.haze, k[1], .05 * q); e(U.wind, k[3], (U.wind.value > 2.45 ? .2 : .05) * q); e(U.rain, U.cloud.value > .6 ? k[2] : 0, .05 * q); e(U.wet, U.rain.value > .3 ? 1 : 0, (U.rain.value > .3 ? .03 : .006) * q); if (X.shut.value) e(X.shut, 0, .1 * q); if (X.pour.value) e(X.pour, 0, .1 * q); if (X.gloom.value) e(X.gloom, 0, .05 * q); if (X.bow.value) e(X.bow, 0, .12 * q); if (big.value || lean.value) { big.value = lean.value = 0; mesh.geometry.instanceCount = 14000; }
  }
  mesh.visible = U.rain.value > .01 && !W.roof;
}
