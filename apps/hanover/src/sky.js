// Single-scattering atmosphere baked to a small equirect whenever the sun moves; used as backdrop, fog colour and image-based light.
import { THREE, U, S, clamp } from './core.js'; import { X } from './skies.js';
import { Fn, vec2, vec3, vec4, float, uv, texture, exp, sqrt, max, min, dot, sin, cos, atan, asin, abs, sign, mix, smoothstep, Loop, pow, length, normalize, positionWorld, cameraPosition, select, clamp as tclamp, fract } from 'three/tsl';
const PI = Math.PI, Rg = 6360e3, Rt = 6440e3, HR = 8000, HM = 1200, BR = [5.8e-6, 13.5e-6, 33.1e-6], BM = 4.2e-6, BO = [0.65e-6, 1.88e-6, 0.085e-6];
export const SUN = 22;                       // top-of-atmosphere sun, scene units
const optical = (y, mu) => {                 // CPU transmittance, for the sun light's colour
  let r = 0, m = 0, o = 0; const R = Rg + y, b = R * mu, L = -b + Math.sqrt(Math.max(0, b * b - R * R + Rt * Rt)), n = 40;
  for (let i = 0; i < n; i++) { const t = L * ((i + .5) / n) ** 2, dt = L * (((i + 1) / n) ** 2 - (i / n) ** 2), h = Math.sqrt(R * R + t * t + 2 * t * b) - Rg; r += Math.exp(-h / HR) * dt; m += Math.exp(-h / HM) * dt; o += Math.max(0, 1 - Math.abs(h - 25000) / 15000) * dt; }
  return BR.map((v, i) => Math.exp(-(v * r + BM * 1.1 * m + BO[i] * o)));
};
export const skyRT = new THREE.RenderTarget(512, 256, { type: THREE.HalfFloatType, depthBuffer: false });
export const envRT = new THREE.RenderTarget(256, 128, { type: THREE.HalfFloatType, depthBuffer: false });
skyRT.texture.wrapS = envRT.texture.wrapS = THREE.RepeatWrapping; envRT.texture.mapping = THREE.EquirectangularReflectionMapping;
// v is stretched around the horizon, where all the detail is
const dirToUV = Fn(([d]) => { const el = asin(tclamp(d.y, -1, 1)).div(PI / 2); return vec2(atan(d.z, d.x).div(2 * PI).add(.5), float(.5).sub(sign(el).mul(sqrt(abs(el))).mul(.5))); });
export const skyLookup = Fn(([d]) => texture(skyRT.texture, dirToUV(d)).level(0).rgb);
const density = h => vec3(exp(h.div(-HR)), exp(h.div(-HM)), max(0, float(1).sub(abs(h.sub(25000)).div(15000))));
const bR = vec3(...BR), bO = vec3(...BO);
const scatter = Fn(([d, sun]) => {
  const o = vec3(0, Rg + 350, 0), b = dot(o, d), disc = b.mul(b).sub(dot(o, o)).add(Rt * Rt), L0 = b.negate().add(sqrt(max(disc, 0)));
  const g = b.mul(b).sub(dot(o, o)).add(Rg * Rg), hit = g.greaterThan(0).and(b.lessThan(0)), L = select(hit, b.negate().sub(sqrt(max(g, 0))), L0).toVar();
  const N = 24, od = vec3(0).toVar(), R = vec3(0).toVar(), M = vec3(0).toVar(), ms = vec3(0).toVar();
  Loop(N, ({ i }) => {
    const a = float(i).div(N), c = float(i).add(1).div(N), t = L.mul(a.add(c).mul(.5).pow(2)), dt = L.mul(c.mul(c).sub(a.mul(a))), p = o.add(d.mul(t)), h = length(p).sub(Rg), den = density(h).mul(dt).toVar(); od.addAssign(den.mul(.5));
    const q = normalize(p), mu = dot(q, sun), so = vec3(0).toVar(), r = length(p), sb = r.mul(mu), sl = sb.negate().add(sqrt(max(sb.mul(sb).sub(r.mul(r)).add(Rt * Rt), 0)));
    Loop(8, ({ i: j }) => { const u = float(j).div(8), w = float(j).add(1).div(8), s = sl.mul(u.add(w).mul(.5).pow(2)), hh = sqrt(r.mul(r).add(s.mul(s)).add(s.mul(sb).mul(2))).sub(Rg); so.addAssign(density(max(hh, 0)).mul(sl.mul(w.mul(w).sub(u.mul(u))))); });
    const vis = smoothstep(-.045, .02, mu.add(sqrt(max(h, 0).mul(2 / Rg)))), T = exp(bR.mul(od.x.add(so.x)).add(od.y.add(so.y).mul(BM * 1.1)).add(bO.mul(od.z.add(so.z))).negate()).mul(vis);
    R.addAssign(T.mul(den.x)); M.addAssign(T.mul(den.y)); ms.addAssign(exp(bR.mul(od.x).negate().sub(od.y.mul(BM * 1.1))).mul(den.x.add(den.y.mul(.3))).mul(smoothstep(-.16, .3, sun.y))); od.addAssign(den.mul(.5));
  });
  const mu = dot(d, sun), gg = .78, pr = mu.mul(mu).add(1).mul(3 / (16 * PI)), pm = mu.mul(mu).add(1).mul(3 / (8 * PI) * (1 - gg * gg) / (2 + gg * gg)).div(pow(float(1 + gg * gg).sub(mu.mul(2 * gg)), 1.5));
  return R.mul(bR).mul(pr).add(M.mul(BM).mul(pm)).add(ms.mul(bR).mul(.05)).mul(SUN).add(vec3(.0042, .0062, .0105).mul(U.night));
});
const quad = (fn) => { const m = new THREE.NodeMaterial(); m.fragmentNode = fn; m.depthTest = m.depthWrite = false; return new THREE.QuadMesh(m); };
export const overcast = () => smoothstep(.45, .92, U.cloud);            // 0 fair, 1 a closed grey sky
const bakeSky = quad(Fn(() => { const p = uv(), e = p.y.oneMinus().sub(.5).mul(2), el = sign(e).mul(e.mul(e)).mul(PI / 2), az = p.x.sub(.5).mul(2 * PI); const c = scatter(vec3(cos(el).mul(cos(az)), sin(max(el, .0)), cos(el).mul(sin(az))).normalize(), U.sunDir), o = overcast(), g = vec3(.94, .99, 1.06).mul(dot(U.sunCol, vec3(.2, .7, .1)).mul(max(U.sunDir.y, 0)).mul(.085).add(dot(c, vec3(.33)).mul(.35)).add(U.night.mul(.0035))).mul(sin(max(el, 0)).mul(.45).add(.75)).mul(mix(vec3(1), vec3(.40, .47, .46), X.gloom)); return vec4(mix(c, g, o), 1); })());
const bakeEnv = quad(Fn(() => {
  const p = uv(), el = p.y.sub(.5).mul(PI), az = p.x.sub(.5).mul(2 * PI), d = vec3(cos(el).mul(cos(az)), sin(el), cos(el).mul(sin(az))), sky = skyLookup(vec3(d.x, max(d.y, .004), d.z).normalize());
  const lit = U.sunCol.mul(max(U.sunDir.y, 0)).mul(1 / PI).add(skyLookup(vec3(0, 1, 0))), g = vec3(.062, .066, .046).mul(lit), cl = mix(sky, vec3(dot(lit, vec3(.33))).mul(.62), U.cloud.mul(.6).min(.5).mul(smoothstep(0, .25, d.y)));
  return vec4(mix(g, cl, smoothstep(-.03, .02, d.y)), 1);
})());
let last = null, lastT = -1e9, lastC = 0, lastG = 0;
export const sunLight = new THREE.DirectionalLight(0xffffff, 1);
export function setSun(tod) {                // mid-July at 44.15 N; tod is local daylight time
  const dec = 21.5 * PI / 180, lat = 44.15 * PI / 180, H = (tod - 13.48) / 12 * PI, sy = Math.sin(lat) * Math.sin(dec) + Math.cos(lat) * Math.cos(dec) * Math.cos(H), x = -Math.cos(dec) * Math.sin(H), n = Math.cos(lat) * Math.sin(dec) - Math.sin(lat) * Math.cos(dec) * Math.cos(H);
  const d = U.sunDir.value.set(x, sy, -n).normalize();
  const t = optical(350, Math.max(d.y, -.02)), up = clamp((d.y + .012) / .035, 0, 1); U.night.value = clamp((-d.y + .02) / .16, 0, 1);
  U.sunCol.value.setRGB(t[0] * SUN * up, t[1] * SUN * up, t[2] * SUN * up); sunLight.color.copy(U.sunCol.value); sunLight.intensity = 1;
  if (d.y < 0) { sunLight.color.setRGB(.085, .105, .15).multiplyScalar(U.night.value * 1.3); }
}
export const lightDir = new THREE.Vector3();
// Blurring the reflections takes 36 passes (6 faces, 6 levels). Done in one picture, every three seconds as the sun moved on, that picture took twice as long and the game stuttered. Now a second map is made, one face a picture, and copied over when it is whole.
// Everything at once only at the start and after a leap in time or weather.
let G = null, A = null, B = null, job = -1;
function bake(renderer) { const rt = renderer.getRenderTarget(); renderer.setRenderTarget(skyRT); bakeSky.render(renderer); renderer.setRenderTarget(envRT); bakeEnv.render(renderer); renderer.setRenderTarget(rt); }
// behind the loading screen: the whole round once, or its shaders and second map are made on the first drive (0.3 s, v61)
export function warmSky(renderer) { if (!A) return; bake(renderer); job = 0; while (job >= 0) blurStep(renderer); }
function blurStep(renderer) {
  const k = job++, top = A.texture.mipmaps.length - 1, C = G._cubeMapGenerator;
  if (k === 0) { G._setSize(envRT.width / 4); if (!B) { B = G._allocateTarget(); B.texture.name = 'PMREM next'; } C.fromTexture(envRT.texture, G._getSourceTarget()); return; }
  const n = k - 1, lod = Math.floor(n / 6); if (lod <= top) { const rt = renderer.getRenderTarget(); C._boxMesh.material = G.HANOVER_material(lod, top); renderer.setRenderTarget(B, n % 6, lod); renderer.render(C._boxMesh, C._cubeCamera.children[n % 6]); renderer.setRenderTarget(rt); return; }
  const b = renderer.backend, src = b.get(B.texture).texture, dst = b.get(A.texture).texture, e = b.device.createCommandEncoder(); A.texture.mipmaps.forEach((m, l) => e.copyTextureToTexture({ texture: src, mipLevel: l }, { texture: dst, mipLevel: l }, [m.width, m.height, 6])); b.device.queue.submit([e.finish()]); job = -1;
}
export function updateSky(renderer, scene, now, force) {
  setSun(S.tod); const d = U.sunDir.value; lightDir.copy(d); if (d.y < -.02) lightDir.set(-.4, .75, .35).normalize(); else lightDir.y = Math.max(lightDir.y, .03);
  if (!G) { G = renderer.getPMREMGenerator(); const f = G.fromEquirectangular; G.fromEquirectangular = function (t, r) { const o = f.call(this, t, r); if (t === envRT.texture) A = o; return o; }; }
  const leap = force || !last || !A || last.angleTo(d) > .06 || Math.abs(U.cloud.value - lastC) > .12 && !X.storm.value;      /* a storm comes over slowly: in steps, like the sun */
  if (!leap && job >= 0) return blurStep(renderer);
  if (!leap && (last.angleTo(d) < .004 && Math.abs(U.cloud.value - lastC) < .01 && Math.abs(X.gloom.value - lastG) < .01 || now - lastT < .25)) return; last = d.clone(); lastT = now; lastC = U.cloud.value; lastG = X.gloom.value; bake(renderer);
  if (leap) { job = -1; envRT.texture.needsPMREMUpdate = true; } else job = 0; if (scene.environment !== envRT.texture) scene.environment = envRT.texture;
}
