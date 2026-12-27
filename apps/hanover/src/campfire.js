// A small fire in the ring of stones at the clearing, lit from dusk to dawn: three sheets of flame turned to the eye, embers going up, a warm flickering light on what stands about (post.fires), and its crackle.
import { THREE, U } from './core.js';
import { height } from './ground.js';
import { uniform } from './fast.js';
import { crackle } from './audio.js';
import { vec2, vec3, vec4, float, attribute, positionGeometry, varying, fract, sin, cos, floor, smoothstep, mix, max, min, abs, length, normalize, cross, select, textureLoad, ivec2, screenUV, positionView, mx_noise_float } from 'three/tsl';
const AT = [5942.5, 2093], EMB = 26, now = uniform(0), base = uniform(new THREE.Vector3()); let mesh, post, t = 0, next = 0, y0 = null;
export function initCampfire(p) {
  post = p; const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute([-1, 0, 0, 1, 0, 0, 1, 1, 0, -1, 1, 0], 3)); g.setIndex([0, 1, 2, 0, 2, 3]); g.setAttribute('ix', new THREE.InstancedBufferAttribute(Float32Array.from({ length: 3 + EMB }, (_, i) => i), 1)); g.instanceCount = 3 + EMB;
  const m = new THREE.MeshBasicNodeMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, forceSinglePass: true, blending: THREE.AdditiveBlending }), i = attribute('ix', 'float'), q = positionGeometry.xy, em = i.greaterThan(2.5), h = k => fract(sin(i.mul(12.9898).add(k)).mul(43758.5453)), to = U.cam.sub(base), side = normalize(cross(vec3(0, 1, 0), to));
  const life = now.mul(h(1.3).mul(.35).add(.3)).add(h(4.1)), a = fract(life), n = floor(life), h2 = k => fract(sin(i.mul(7.13).add(n.mul(3.77)).add(k)).mul(9341.7)), sway = sin(now.mul(2.3).add(i.mul(5))).mul(.12).mul(a), e = base.add(vec3(h2(.5).sub(.5).mul(.35).add(sway).add(a.mul(.5)), a.mul(h2(2.2).mul(1.6).add(1.2)).add(.25), h2(3.9).sub(.5).mul(.35).add(sway.mul(.6)))), sz = float(.011).mul(a.oneMinus().mul(.7).add(.3)).max(length(to).mul(.0011));
  const flame = base.add(side.mul(q.x.mul(.46).add(i.sub(1).mul(.10)))).add(vec3(0, q.y.mul(select(i.equal(1), 1.18, .82)).add(.03), 0)).add(normalize(to).mul(i.sub(1).mul(.07))); m.positionNode = select(em, e.add(side.mul(q.x.mul(sz))).add(vec3(0, q.y.sub(.5).mul(sz.mul(2)), 0)), flame);
  const u = varying(q), k = varying(i), el = varying(vec2(a, h(8.8))), s = k.mul(17.3), x = u.x, y = u.y, w1 = mx_noise_float(vec3(x.mul(1.7).add(s), y.mul(1.8).sub(now.mul(2.1)), now.mul(.5))), w2 = mx_noise_float(vec3(x.mul(4.2).sub(s), y.mul(4).sub(now.mul(3.6)), now.mul(.8))), X = x.add(w1.mul(y.mul(.75).add(.08))), W = mix(float(.62), float(.05), y.pow(.85)).mul(w1.mul(.35).add(1)), body = smoothstep(W, W.mul(.12), abs(X)), top = smoothstep(.95, .35, y.add(w2.mul(.30)).add(abs(X).mul(.35))), f = body.mul(top).mul(smoothstep(0, .07, y)), heat = f.mul(y.mul(-.65).add(1.1)).clamp(0, 1), hot = mix(vec3(.75, .07, .004), mix(vec3(1, .33, .03), vec3(1, .74, .30), smoothstep(.45, .95, heat)), smoothstep(.05, .5, heat));
  const see = textureLoad(post.main.depthTexture, ivec2(floor(screenUV.mul(post.u.res)))).x.lessThan(float(.12).div(positionView.z.negate())).select(1, 0), spark = smoothstep(1, .2, length(vec2(x, y.mul(2).sub(1)))).mul(el.x.oneMinus()).mul(sin(now.mul(19).add(el.y.mul(40))).mul(.3).add(.7));
  m.colorNode = select(k.greaterThan(2.5), vec3(1, .36, .06).mul(spark).mul(1.5), hot.mul(f).mul(.85)); m.opacityNode = see; m.depthTest = false; m.toneMapped = false; mesh = new THREE.Mesh(g, m); mesh.frustumCulled = false; mesh.visible = false; post.over.add(mesh);
}
export function stepCampfire(dt, cam) {
  const d = Math.hypot(cam.position.x - AT[0], cam.position.z - AT[1]), on = d < 700 && U.night.value > .25; mesh.visible = on; post.fires.length = 0; if (!on) return; if (y0 === null) { y0 = height(...AT); base.value.set(AT[0], y0, AT[1]); }
  t += dt; now.value = t % 3600; const f = 1 + .16 * Math.sin(t * 11.3) + .12 * Math.sin(t * 17.9 + 1) + .10 * Math.sin(t * 5.1); post.fires.push([AT[0] + .05 * Math.sin(t * 7), y0 + .75, AT[1] + .05 * Math.cos(t * 9), .95 * f * Math.min(1, (U.night.value - .25) * 3)]);
  if (d < 32 && t > next) { next = t + .03 + Math.random() ** 2 * .4; crackle((1 - d / 32) ** 2); }
}
