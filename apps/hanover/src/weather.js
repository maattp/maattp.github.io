// Weather drifts between fair, broken cloud, overcast and rain. Everything reads the shared uniforms: cloud, wet, haze, rain, wind.
import { THREE, U, S, clamp } from './core.js';
import { skyLookup } from './sky.js';
import { Fn, vec2, vec3, vec4, float, attribute, positionGeometry, instanceIndex, fract, sin, mix, normalize, cross, length, ivec2, textureLoad, screenUV, positionView, varying, smoothstep, max, floor } from 'three/tsl';
import { uniform } from './fast.js';
U.rain = U.rain || uniform(0);
const KIND = { fair: [.2, 1, 0, 1], clear: [.02, .8, 0, .7], broken: [.42, 1.25, 0, 1.4], overcast: [.86, 2, 0, 1.5], rain: [.95, 3.6, 1, 2.4] }, NAMES = ['fair', 'clear', 'broken', 'overcast', 'rain']; let mesh, left = 420;
export const W = { now: 'fair', set(n) { W.now = n; left = 300 + Math.random() * 500; }, next() { W.set(NAMES[(NAMES.indexOf(W.now) + 1) % 5]); return W.now; } };
export function initWeather(post) {
  const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute([-1, 0, 0, 1, 0, 0, 1, 1, 0, -1, 1, 0], 3)); g.setIndex([0, 1, 2, 0, 2, 3]); g.instanceCount = 14000;
  const m = new THREE.MeshBasicNodeMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide }), i = instanceIndex.toFloat(), h = k => fract(sin(i.mul(12.9898 + k * 7.13)).mul(43758.5453)), B = vec3(26, 17, 26), v = vec3(1.4, -8.6, .8), s = vec3(h(0), h(1), h(2)).mul(B).add(v.mul(U.time)), rel = fract(s.sub(U.cam).div(B)).sub(.5).mul(B), p = rel.add(U.cam), d = length(rel), dir = normalize(v), sd = normalize(cross(dir, rel)), hw = max(float(.0022), d.mul(.0007));
  m.positionNode = p.add(sd.mul(positionGeometry.x).mul(hw)).add(dir.mul(positionGeometry.y).mul(.42)); m.colorNode = varying(skyLookup(vec3(0, 1, 0)).mul(1.5).add(vec3(.006))); m.opacityNode = varying(smoothstep(.6, 2, d).mul(smoothstep(13, 7, d)).mul(.30)).mul(U.rain).mul(textureLoad(post.main.depthTexture, ivec2(floor(screenUV.mul(post.u.res)))).x.lessThan(float(.12).div(positionView.z.negate())).select(1, 0)); m.depthTest = false; m.toneMapped = false;
  mesh = new THREE.Mesh(g, m); mesh.frustumCulled = false; mesh.visible = false; post.over = new THREE.Scene(); post.over.add(mesh);   // drawn after the temporal pass, tested against the scene depth by hand
}
export function stepWeather(dt) {
  left -= dt; if (left < 0 && !S.holdWeather) W.set(Math.random() < .55 ? 'fair' : NAMES[1 + Math.random() * 4 | 0]); const k = KIND[W.now], e = (u, v, r) => { u.value += clamp(v - u.value, -dt * r, dt * r); }; const q = S.fastWeather ? 60 : 1;
  e(U.cloud, k[0], .02 * q); e(U.haze, k[1], .05 * q); e(U.wind, k[3], .05 * q); e(U.rain, U.cloud.value > .6 ? k[2] : 0, .05 * q); e(U.wet, U.rain.value > .3 ? 1 : 0, (U.rain.value > .3 ? .03 : .006) * q); mesh.visible = U.rain.value > .01 && !W.roof;
}
