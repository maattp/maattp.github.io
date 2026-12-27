// Frame pipeline: lit scene (jittered, scaled) -> ambient occlusion -> atmosphere -> temporal upscale -> bloom -> tone map.
import { THREE, U, S, PHONE, Q } from './core.js'; import { N } from './link.js';
import { makeOcc } from './occ.js';
import { QL } from './quality.js';
import { skyLookup } from './sky.js'; import { X } from './skies.js'; import { starry, stormSky, flashSky, flashLand, bowed, misty } from './heaven.js';
import { lampAt } from './props.js';
import { march, marchFew, CU } from './clouds.js';
import { heightAt } from './terrain.js';
import { VP } from './cars.js';
import { Fn, vec2, vec3, vec4, float, int, ivec2, uv, texture, textureLoad, mrt, output, normalView, screenCoordinate, If, Break, Loop, mix, clamp, max, min, dot, exp, pow, sqrt, abs, normalize, length, smoothstep, cos, sin, fract, floor, select, interleavedGradientNoise, cross, sign, roughness } from 'three/tsl';
import { uniform, uniformArray, still } from './fast.js';
const seen = o => o.visible;
const V3 = THREE.Vector3, HFT = THREE.HalfFloatType;
const rt = (o = {}) => new THREE.RenderTarget(8, 8, { type: HFT, depthBuffer: false, ...o });
const quad = f => { const m = new THREE.NodeMaterial(); m.fragmentNode = f; m.depthTest = m.depthWrite = false; m.toneMapped = false; const q = new THREE.QuadMesh(m); q.frustumCulled = false; q.camera.matrixWorldAutoUpdate = false; return q; };
const step2 = (a, b) => b.greaterThan(a).select(float(1), float(0));
const lum = c => dot(c, vec3(.2126, .7152, .0722));
const halton = (i, b) => { let f = 1, r = 0; while (i > 0) { f /= b; r += f * (i % b); i = i / b | 0; } return r; };
export function makePost(renderer, scene, camera) {
  const main = new THREE.RenderTarget(8, 8, { count: 3, type: HFT, depthBuffer: true, samples: 0 }); main.textures[0].name = 'output'; main.textures[1].name = 'normal'; main.textures[2].name = 'velocity';
  main.textures[1].type = THREE.UnsignedByteType; main.textures[2].type = HFT; main.textures.slice(1).forEach(t => t.minFilter = t.magFilter = THREE.NearestFilter);
  main.depthTexture = new THREE.DepthTexture(8, 8, THREE.FloatType); main.depthTexture.format = THREE.DepthFormat;
  const cloudRT = [rt(), rt()], cloudLo = rt({ minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter }), aoRT = rt({ type: THREE.UnsignedByteType }), PK = renderer.backend.device?.features.has('rg11b10ufloat-renderable') ? +(Q.get('pack') ?? 0) : 0, small = on => on ? { type: THREE.UnsignedInt101111Type, format: THREE.RGBFormat } : {}, comp = rt(small(PK)), hist = [rt(small(PK > 1)), rt(small(PK > 1))], bl = [0, 1, 2, 3, 4, 5].map(() => rt(small(PK))), up = [0, 1, 2, 3, 4].map(() => rt(small(PK)));
  const sceneMRT = mrt({ output, normal: vec4(normalView.mul(.5).add(.5), select(roughness.lessThan(.001), float(1), roughness)), velocity: vec4(0, 0, 0, 0) });
  const u = { res: uniform(new THREE.Vector2()), out: uniform(new THREE.Vector2()), jit: uniform(new THREE.Vector2()), inv: uniform(new THREE.Matrix4()), prev: uniform(new THREE.Matrix4()), pinv: uniform(new THREE.Matrix4()), view: uniform(new THREE.Matrix4()), proj: uniform(new THREE.Matrix4()), near: uniform(.12), ssr: uniform(1), reset: uniform(1), young: uniform(1), expo: uniform(1), fogY: uniform(280), blend: uniform(.1), shutter: uniform(.45), dbg: uniform(0) };
  // night lamps and headlights: light is added in proportion to what the dim ambient already shows of the surface
  const HL = 28, hlP = uniformArray([...Array(HL)].map(() => new THREE.Vector4(0, -1e5, 0, 0)), 'vec4'), hlD = uniformArray([...Array(HL)].map(() => new THREE.Vector4(0, 0, 1, 0)), 'vec4'), hlN = uniform(0, 'int'), SG = 10, sgP = uniformArray([...Array(SG)].map(() => new THREE.Vector4(0, -1e5, 0, 0)), 'vec4'), sgD = uniformArray([...Array(SG)].map(() => new THREE.Vector4(0, 0, 1, 0)), 'vec4'), sgN = uniform(0, 'int');
  const col = texture(main.textures[0]), nrm = texture(main.textures[1]), vel = texture(main.textures[2]), dep = texture(main.depthTexture);
  const LAMPY = p => heightAt(p), D = p => textureLoad(main.depthTexture, p).x;
  const worldAt = (p, d) => { const n = vec4(p.x.mul(2).sub(1), p.y.oneMinus().mul(2).sub(1), d, 1), w = u.inv.mul(n); return w.xyz.div(w.w); };
  const viewAt = (p, d) => { const w = u.pinv.mul(vec4(p.x.mul(2).sub(1), p.y.oneMinus().mul(2).sub(1), d, 1)); return w.xyz.div(w.w); };
  // --- horizon AO: 3 slices, 2 x 5 steps, noise resolved by the temporal pass
  const ao = quad(Fn(() => {
    const at = q => floor(clamp(q, 0, .9999).mul(u.res)).add(.5).div(u.res), p = at(uv()).toVar(), px = ivec2(floor(p.mul(u.res))), d = D(px), r = float(1).toVar();      // always the middle of a pixel: depth belongs there, beside it slanted walls shade themselves
    If(d.greaterThan(.00004), () => {
      const v = viewAt(p, d), n = textureLoad(main.textures[1], px).xyz.mul(2).sub(1).normalize(), V = normalize(v.negate()), rad = float(1.6).add(v.z.negate().mul(.012)), sp = u.proj.element(1).element(1).mul(rad).div(v.z.negate()).mul(.5).min(.22), ns = interleavedGradientNoise(screenCoordinate.xy.add(U.frame.mul(5.588238))), ns2 = interleavedGradientNoise(screenCoordinate.yx.add(U.frame.mul(3.19)).add(37)), sum = float(0).toVar();
      Loop(PHONE ? 2 : 3, ({ i }) => {
        const a = float(i).add(ns).mul(Math.PI / (PHONE ? 2 : 3)), dir = vec2(cos(a).mul(u.res.y.div(u.res.x)), sin(a)).mul(sp);
        Loop({ start: int(0), end: int(2), name: 'k', type: 'int' }, ({ k }) => {
          const sg = float(k).mul(2).sub(1), h = float(0).toVar();
          Loop({ start: int(0), end: int(PHONE ? 4 : 5), name: 'j', type: 'int' }, ({ j }) => {
            const q = at(p.add(dir.mul(sg).mul(float(j).add(ns2).add(.15).div(PHONE ? 4 : 5).pow(1.7)))).toVar(), qd = D(ivec2(floor(q.mul(u.res)))), dv = viewAt(q, qd).sub(v), l = length(dv), c = dot(dv, n).div(max(l, 1e-3)).sub(.06), f = clamp(float(1).sub(l.div(rad)), 0, 1); h.assign(max(h, c.mul(f)));
          }); sum.addAssign(h);
        });
      }); r.assign(clamp(float(1).sub(sum.div(PHONE ? 4 : 6).mul(1.35)), 0, 1));
    }); return vec4(r, r, r, 1);
  })());
  // worked out at half size (at full size it was a sixth of the frame on a computer). Phones blur it up; computers weigh the points round a pixel by how near their depth is, so that no shade leaks over an edge
  const aoT = texture(aoRT.texture), aoSize = uniform(new THREE.Vector2(1, 1)), aoUp = (p, d) => {
    const z0 = u.near.div(max(d, 1e-7)).toVar(), q = p.mul(aoSize).sub(.5).toVar(), b = floor(q).toVar(), f = q.sub(b).toVar(), sum = float(0).toVar(), ws = float(0).toVar();
    for (const [x, y] of [[0, 0], [1, 0], [0, 1], [1, 1]]) { const c = clamp(b.add(vec2(x, y)), vec2(0), aoSize.sub(1)).toVar(), z = u.near.div(max(D(ivec2(floor(c.add(.5).div(aoSize).mul(u.res)))), 1e-7)), w = (x ? f.x : f.x.oneMinus()).mul(y ? f.y : f.y.oneMinus()).add(.08).div(abs(z.sub(z0)).div(z0).mul(60).add(.02)).toVar(); sum.addAssign(textureLoad(aoRT.texture, ivec2(c)).x.mul(w)); ws.addAssign(w); }
    return sum.div(ws); };
  // --- clouds at half the internal resolution, resolved by the temporal pass
  const cloudQ = quad(Fn(() => { const p = uv(), d = D(ivec2(floor(p.mul(u.res)))), w = worldAt(p, max(d, 1e-7)), ray = w.sub(U.cam), under = U.cam.y.lessThan(CU.base); const o = vec4(0, 0, 0, 1).toVar(); If(d.lessThan(1e-7).or(under.not()), () => { o.assign(march(U.cam, normalize(ray), select(d.lessThan(1e-7), float(1e6), length(ray)), interleavedGradientNoise(screenCoordinate.xy.add(U.frame.mul(5.588238))))); }); return o; })()), cloudT = texture(cloudRT[0].texture), cloudH = texture(cloudRT[1].texture), cSize = uniform(new THREE.Vector2()), cOff = uniform(new THREE.Vector2());
  // From below, a quarter of them is marched each frame and the rest comes from the frames before, turned with the camera (they are too far away for anything else to matter).
  // An alpha of 2 marks what has never been looked at: places well behind the ground and the houses.
  const cloudFew = quad(Fn(() => {
    const p = floor(screenCoordinate.xy).mul(2).add(cOff).add(.5).div(cSize).toVar(), at = (x, y) => D(ivec2(floor(clamp(p.add(vec2(x, y).div(cSize)), 0, .9999).mul(u.res)))), d = min(min(min(at(0, 0), at(-4, -4)), min(at(4, -4), at(-4, 4))), at(4, 4)), o = vec4(0, 0, 0, 2).toVar();
    If(d.lessThan(1e-7), () => { o.assign(marchFew(U.cam, normalize(worldAt(p, float(1e-7)).sub(U.cam)), float(1e6), interleavedGradientNoise(floor(screenCoordinate.xy).add(U.frame.mul(5.588238))))); }); return o;
  })());
  const cloudFill = quad(Fn(() => {
    const hp = floor(screenCoordinate.xy).toVar(), p = hp.add(.5).div(cSize), q = floor(hp.div(2)).toVar(), top = ivec2(cSize.add(1).div(2)).sub(1), few = (x, y) => textureLoad(cloudLo.texture, clamp(ivec2(q).add(ivec2(x, y)), ivec2(0), top)), own = few(0, 0).toVar(), mine = q.mul(2).add(cOff).equal(hp).all().and(own.a.lessThan(1.5));
    const c = u.prev.mul(vec4(worldAt(p, float(1e-7)), 1)), b = vec2(c.x.div(c.w).mul(.5).add(.5), c.y.div(c.w).mul(-.5).add(.5)), old = cloudH.sample(b).level(0).toVar(), ok = u.reset.lessThan(.5).and(b.x.greaterThan(0)).and(b.y.greaterThan(0)).and(b.x.lessThan(1)).and(b.y.lessThan(1)).and(old.a.lessThan(1.001)).toVar(), o = vec4(0, 0, 0, 2).toVar();
    If(ok, () => { o.assign(select(mine, mix(old, own, .35), old)); }).ElseIf(mine, () => { o.assign(own); }).Else(() => {
      const sum = vec4(0).toVar(), n = float(0).toVar(), side = hp.sub(q.mul(2)).sub(cOff), g = ivec2(select(side.x.lessThan(0), -1, 1), select(side.y.lessThan(0), -1, 1)).toVar(); for (const [x, y, w] of [[0, 0, 1], [1, 0, .5], [0, 1, .5], [1, 1, .25]]) { const v = textureLoad(cloudLo.texture, clamp(ivec2(q).add(g.mul(ivec2(x, y))), ivec2(0), top)).toVar(), k = select(v.a.lessThan(1.5), float(w), float(0)); sum.addAssign(v.mul(k)); n.addAssign(k); } If(n.greaterThan(0), () => { o.assign(sum.div(n)); });
    }); return o;
  })());
  // --- atmosphere: exponential height haze, coloured by the sky behind it
  const comb = quad(Fn(() => {
    const p = uv(), px = ivec2(floor(p.mul(u.res))), d = D(px), w = worldAt(p, max(d, 1e-7)), ray = w.sub(U.cam), dir = normalize(ray), c = textureLoad(main.textures[0], px).rgb.toVar();
    If(d.lessThan(1e-7), () => {
      const s = skyLookup(dir), mu = dot(dir, U.sunDir), disc = smoothstep(.99996, .999975, mu).mul(400).add(pow(max(mu, 0), 900).mul(1.2)); c.assign(s.add(U.sunCol.mul(disc).mul(smoothstep(-.01, .0, dir.y))));
      If(U.night.greaterThan(.05).and(dir.y.greaterThan(0)), () => {     // stars (heaven.js), the moon where its light comes from
        starry(c, dir);
        const md = normalize(vec3(-.4, .75, .35)), mc = dot(dir, md), on = smoothstep(.999962, .999972, mc), ph = smoothstep(-.35, .5, dot(normalize(dir.sub(md).add(vec3(0, 1e-7, 0))), normalize(vec3(.8, .2, -.5))).mul(length(dir.sub(md)).div(.0088))); c.addAssign(vec3(1, .97, .9).mul(on.mul(ph).mul(.9).add(pow(max(mc, 0), 1800).mul(.012))).mul(U.night));
      });
    }).Else(() => {
      const a = PHONE ? (() => { const a1 = aoT.sample(p).x, q = vec2(1).div(u.res).mul(1.5); return a1.mul(2).add(aoT.sample(p.add(q)).x).add(aoT.sample(p.sub(q)).x).add(aoT.sample(p.add(vec2(q.x, q.y.negate()))).x).add(aoT.sample(p.add(vec2(q.x.negate(), q.y))).x).div(6); })() : aoUp(p, d); c.mulAssign(mix(vec3(a), vec3(1), c.mul(.06).min(.35)));
      If(U.night.greaterThan(.04), () => {
        const n = textureLoad(main.textures[1], px).xyz.mul(2).sub(1), wn = u.view.transpose().mul(vec4(n, 0)).xyz, gy = LAMPY(w.xz), E = vec3(1, .80, .52).mul(lampAt(w.xz).mul(5.2)).mul(smoothstep(9.5, 5.5, w.y.sub(gy))).mul(wn.y.mul(.55).add(.45).max(.20)).toVar(), tag = textureLoad(main.textures[1], px).a, room = select(U.cabin.greaterThan(.5).and(abs(tag.sub(.9)).lessThan(.02)).and(length(ray).lessThan(3)), float(.05), float(1));
        // traffic signals wash the wet road, poles and walls before them with their colour
        Loop({ start: int(0), end: sgN, name: 'g', type: 'int' }, ({ g }) => { const p0 = sgP.element(g), dv = sgD.element(g), L = w.sub(p0.xyz), l2 = dot(L, L), D2 = L.div(max(l2.sqrt(), .01)), f = max(smoothstep(-.05, .75, dot(D2, vec3(dv.x, -.25, dv.z))), dv.w), col = select(p0.w.lessThan(.5), vec3(.03, 1, .5), select(p0.w.lessThan(1.5), vec3(1, .42, .015), select(p0.w.lessThan(2.5), vec3(1, .035, .02), vec3(1, .40, .09)))); E.addAssign(col.mul(f.mul(14).div(l2.add(5))).mul(max(dot(wn, D2.negate()), 0).mul(.8).add(.2))); });
        Loop({ start: int(0), end: hlN, name: 'h', type: 'int' }, ({ h }) => { const p0 = hlP.element(h), dv = hlD.element(h), L = w.sub(p0.xyz), l = length(L), D2 = L.div(max(l, .01)), c0 = dot(D2, dv.xyz), side = abs(dot(D2, vec3(dv.z.negate(), 0, dv.x))), up2 = D2.y.add(.012), beam = select(dv.w.greaterThan(.5), smoothstep(1.1, .2, side).mul(smoothstep(.10, -.15, up2)).mul(smoothstep(-.15, .45, c0)).mul(select(dv.w.greaterThan(1.5), .32, .05)), smoothstep(.55, .0, side).mul(smoothstep(.02, -.03, up2)).mul(smoothstep(.72, .9, c0)));      // w 1: reverse lamps, wide and weak
          E.addAssign(vec3(1, .93, .82).mul(beam.mul(p0.w).mul(620).div(l.mul(l).add(16))).mul(max(dot(wn, D2.negate()), 0).mul(.75).add(.25))); });
        c.addAssign(c.mul(vec3(1.45, 1, .62)).mul(E).mul(room).mul(U.night).mul(4.6));      // street lamps do not light the inside of a car
      });
      // --- reflections: march the depth buffer, swapping the sky already reflected there for what is really in the way
      const nr = textureLoad(main.textures[1], px).toVar(), rg = nr.w; If(rg.lessThan(.42).and(d.greaterThan(.0004)).and(u.ssr.greaterThan(.5)), () => {
        const v = viewAt(p, d), n = nr.xyz.mul(2).sub(1).normalize(), V = normalize(v), R = V.sub(n.mul(dot(V, n).mul(2))).toVar(), F = pow(clamp(float(1).add(dot(V, n)), 0, 1), 5).mul(.94).add(.045).mul(smoothstep(.42, .16, rg)), z0 = v.z.negate(), ns = interleavedGradientNoise(screenCoordinate.xy.add(U.frame.mul(5.588238))), hit = float(0).toVar(), huv = vec2(0).toVar(), t = z0.mul(.012).add(.06).mul(ns.add(.6)).toVar(), pt = float(0).toVar(), o = v.add(n.mul(z0.mul(.002).add(.01)));
        const pj = q => { const c4 = u.proj.mul(vec4(q, 1)), s = c4.xy.div(c4.w); return vec2(s.x.mul(.5).add(.5), s.y.mul(-.5).add(.5)); };
        If(F.greaterThan(.012), () => { Loop({ start: int(0), end: int(26), name: 'i', type: 'int' }, () => {
          const q = o.add(R.mul(t)), s = pj(q); If(q.z.greaterThan(-.15).or(s.x.lessThan(0)).or(s.x.greaterThan(1)).or(s.y.lessThan(0)).or(s.y.greaterThan(1)), () => { Break(); });
          const sd = D(ivec2(floor(s.mul(u.res)))), sz = u.near.div(max(sd, 1e-7)), dz = q.z.negate().sub(sz); If(dz.greaterThan(0).and(dz.lessThan(t.sub(pt).mul(1.4).add(.25))), () => {
            const a = pt.toVar(), b = t.toVar(); Loop({ start: int(0), end: int(5), name: 'k', type: 'int' }, () => { const m = a.add(b).mul(.5), qm = o.add(R.mul(m)), sm = pj(qm), zm = u.near.div(max(D(ivec2(floor(sm.mul(u.res)))), 1e-7)); If(qm.z.negate().greaterThan(zm), () => { b.assign(m); }).Else(() => { a.assign(m); }); }); huv.assign(pj(o.add(R.mul(b)))); hit.assign(1); Break(); });
          pt.assign(t); t.mulAssign(1.27); });
          If(hit.greaterThan(.5), () => { const e = huv.sub(.5).abs(), fd = smoothstep(.5, .42, max(e.x, e.y)), wr = u.view.transpose().mul(vec4(R, 0)).xyz, hc = min(textureLoad(main.textures[0], ivec2(floor(huv.mul(u.res)))).rgb, vec3(12)); c.assign(max(c.add(hc.sub(skyLookup(normalize(vec3(wr.x, max(wr.y, .02), wr.z)))).mul(F).mul(fd)), c.mul(.25))); });
        });
      });
      If(X.flash.w.greaterThan(1), () => { flashLand(c, w, u.view.transpose().mul(vec4(nr.xyz.mul(2).sub(1), 0)).xyz); });
      const dist = length(ray), H = 900, k = ray.y.div(H), dens = exp(U.cam.y.sub(u.fogY).max(-50).div(-H)).mul(select(abs(k).lessThan(.001), float(1), float(1).sub(exp(k.negate())).div(k))), od = dist.mul(dens).mul(U.haze);
      const T = exp(vec3(1.15e-5, 2.0e-5, 4.1e-5).mul(1.35).add(1.9e-5).mul(od).negate()), hz = vec3(dir.x, max(dir.y, .015), dir.z).normalize(), S1 = skyLookup(hz), g = pow(max(dot(dir, U.sunDir), 0), 8).mul(.25).add(.92); c.assign(c.mul(T).add(S1.mul(g).mul(vec3(1).sub(T))));
    }); If(d.lessThan(1e-7).or(U.cam.y.greaterThan(CU.base)), () => { const k = cloudT.sample(p); c.assign(c.mul(k.a.min(1)).add(k.rgb)); });
    If(d.lessThan(1e-7), () => { stormSky(c, dir); flashSky(c, dir); }); { const dist = select(d.lessThan(1e-7), float(1e5), length(ray)); misty(c, dir, dist, interleavedGradientNoise(screenCoordinate.xy.add(U.frame.mul(5.588238)))); bowed(c, dir, dist); }
    /* wires, dust, smoke and rain write no depth: against the sky they are all there is in the picture, and they hang in front of the clouds */
    If(d.lessThan(1e-7), () => { const o = textureLoad(main.textures[0], px); c.assign(c.mul(o.a.oneMinus()).add(o.rgb)); }); return vec4(max(c, 0), 1);
  })());
  const STEADY = Q.get('steady') !== '0', CROSS = (Q.get('taps') || (PHONE ? '5' : '9')) === '5', TAPS = CROSS ? 5 : 9;
  // --- temporal upscale
  const ci = texture(comp.texture), hi = texture(hist[0].texture), YC = c => vec3(dot(c, vec3(.25, .5, .25)), dot(c, vec3(.5, 0, -.5)), dot(c, vec3(-.25, .5, -.25))), RGB = c => vec3(c.x.add(c.y).sub(c.z), c.x.add(c.z), c.x.sub(c.y).sub(c.z)), tm = c => c.div(lum(c).add(1)), itm = c => c.div(max(float(1).sub(lum(c)), .002));
  const taa = quad(Fn(() => {
    const p = uv(), pos = p.mul(u.res), base = floor(pos), m1 = vec3(0).toVar(), m2 = vec3(0).toVar(), acc = vec3(0).toVar(), ws = float(0).toVar(), wm = float(0).toVar(), bd = float(-1).toVar(), bp = ivec2(base).toVar();
    // the pixel and its neighbours: all nine, or on phones the five that form a cross
    const tap = (x, y) => { const q = clamp(ivec2(base).add(ivec2(x, y)), ivec2(0), ivec2(u.res).sub(1)), c = YC(tm(textureLoad(comp.texture, q).rgb)), o = vec2(q).add(.5).sub(u.jit).sub(pos), w = exp(dot(o, o).mul(-2.6)); acc.addAssign(c.mul(w)); ws.addAssign(w); wm.assign(max(wm, w)); m1.addAssign(c); m2.addAssign(c.mul(c));
      const d = D(q); If(d.greaterThan(bd), () => { bd.assign(d); bp.assign(q); }); };
    if (CROSS) for (const [x, y] of [[0, 0], [1, 0], [-1, 0], [0, 1], [0, -1]]) tap(int(x), int(y)); else Loop({ start: int(-1), end: int(1), name: 'y', type: 'int', condition: '<=' }, ({ y }) => Loop({ start: int(-1), end: int(1), name: 'x', type: 'int', condition: '<=' }, ({ x }) => tap(x, y)));
    const cur = acc.div(max(ws, 1e-4)), mu = m1.div(TAPS), sd = sqrt(max(m2.div(TAPS).sub(mu.mul(mu)), 0)), vv = textureLoad(main.textures[2], bp), wp = worldAt(p, max(bd, 1e-7)), pc = u.prev.mul(vec4(wp, 1)), puv0 = vec2(pc.x.div(pc.w).mul(.5).add(.5), pc.y.div(pc.w).mul(-.5).add(.5)), puv = select(vv.a.greaterThan(.5), p.sub(vv.xy), puv0);
    // 5-tap Catmull-Rom history
    const sp = puv.mul(u.out), t1 = floor(sp.sub(.5)).add(.5), f = sp.sub(t1), w0 = f.mul(f.mul(f.mul(-.5).add(1)).sub(.5)), w1 = f.mul(f).mul(f.mul(1.5).sub(2.5)).add(1), w2 = f.mul(f.mul(f.mul(-1.5).add(2)).add(.5)), w3 = f.mul(f).mul(f.mul(.5).sub(.5)), w12 = w1.add(w2), t0 = t1.sub(1).div(u.out), t3 = t1.add(2).div(u.out), t12 = t1.add(w2.div(w12)).div(u.out), hs = (x, y) => hi.sample(vec2(x, y)).level(0);
    const a = w12.x.mul(w0.y), b = w0.x.mul(w12.y), c = w12.x.mul(w12.y), d = w3.x.mul(w12.y), e = w12.x.mul(w3.y), h = hs(t12.x, t0.y).mul(a).add(hs(t0.x, t12.y).mul(b)).add(hs(t12.x, t12.y).mul(c)).add(hs(t3.x, t12.y).mul(d)).add(hs(t12.x, t3.y).mul(e)).div(a.add(b).add(c).add(d).add(e));
    const hc = YC(tm(max(h.rgb, 0))), mv = length(puv.sub(p).mul(u.out)), gm = mix(float(1.35), float(.9), smoothstep(0, 12, mv)), dlt = hc.sub(mu), r = abs(dlt).div(max(sd.mul(gm), 1e-4)), r0 = max(r.x, max(r.y, r.z));
    // Bars and leaves finer than a pixel come and go with the jitter: the neighbours are now all dark, now all bright, and clipping to them made the picture flash. The history's alpha remembers it: its size says how often the
    // clipping changed direction lately, its sign says which way it went last. There the box is opened. A real change pushes one way only, so nothing is held back and nothing trails. Not on things that move by themselves: digits changing on a dashboard look like flicker too
    const old = textureLoad(hi, ivec2(clamp(floor(sp), vec2(0), u.out.sub(1)))).a, was = abs(old), way = select(dlt.x.lessThan(0), float(-1), float(1)), hit = r0.greaterThan(1).and(abs(dlt.x).greaterThan(.012)).and(X.calm.greaterThan(.5))      /* a flash of lightning goes up and down again: no flicker to be remembered */, flip = hit.and(way.mul(old).lessThan(0)), ev = clamp(was.mul(.94).add(select(flip, float(STEADY ? .3 : 0), float(0))), .001, 1), mark = select(hit, way, select(old.lessThan(0), float(-1), float(1))).mul(ev),
      mr = r0.div(ev.mul(select(vv.a.greaterThan(.5), float(0), smoothstep(24, 6, mv))).mul(5).add(1)), cl = select(mr.greaterThan(1), mu.add(dlt.div(mr)), hc);
    const off = puv.x.lessThan(0).or(puv.y.lessThan(0)).or(puv.x.greaterThan(1)).or(puv.y.greaterThan(1)), al = clamp(u.blend.mul(wm).add(smoothstep(0, 40, mv).mul(.08)).add(.012).add(X.calm.oneMinus().mul(.16)), 0, 1), k = select(off.or(u.reset.greaterThan(.5)), float(1), al);
    return vec4(max(itm(RGB(mix(cl, cur, k))), 0), select(k.greaterThan(.99).or(vv.a.greaterThan(.5)), float(.001), mark)      /* what moves leaves no opened box behind: over glittering water a fishing rod trailed copies of itself */);
  })());
  // --- motion blur: half-shutter along the screen velocity
  const mbRT = rt(), mbSrc = texture(hist[0].texture), mblur = quad(Fn(() => {
    const p = uv(), q = ivec2(floor(p.mul(u.res))), d = D(q), vv = textureLoad(main.textures[2], q), pc = u.prev.mul(vec4(worldAt(p, max(d, 1e-7)), 1)), v = select(vv.a.greaterThan(.5), vv.xy, p.sub(vec2(pc.x.div(pc.w).mul(.5).add(.5), pc.y.div(pc.w).mul(-.5).add(.5)))).mul(u.shutter).toVar(), l = length(v.mul(u.out)).toVar(); v.mulAssign(min(float(1), float(42).div(max(l, 1)))); const c = mbSrc.sample(p).level(0).rgb.toVar(), w = float(1).toVar(), ns = interleavedGradientNoise(screenCoordinate.xy.add(U.frame.mul(3.7)));
    If(l.greaterThan(1.2), () => { Loop({ start: int(0), end: int(10), name: 'i', type: 'int' }, ({ i }) => { const t = float(i).add(ns).div(10).sub(.5), s = clamp(p.add(v.mul(t)), .001, .999), sv = textureLoad(main.textures[2], ivec2(floor(s.mul(u.res)))).a, k = select(sv.greaterThan(.5).equal(vv.a.greaterThan(.5)), float(1), float(.05)); c.addAssign(mbSrc.sample(s).level(0).rgb.mul(k)); w.addAssign(k); }); }); return vec4(c.div(w), 1);
  })());
  const exRT = [0, 1].map(() => { const t = new THREE.RenderTarget(1, 1, { type: HFT, depthBuffer: false }); t.texture.minFilter = t.texture.magFilter = THREE.NearestFilter; return t; }), exPrev = texture(exRT[0].texture), exSrc = texture(bl[4].texture), expo = quad(Fn(() => {
    const s = float(0).toVar(), w = float(0).toVar(); Loop({ start: int(0), end: int(12), name: 'y', type: 'int' }, ({ y }) => Loop({ start: int(0), end: int(12), name: 'x', type: 'int' }, ({ x }) => { const p = vec2(float(x), float(y)).add(.5).div(12), k = exp(dot(p.sub(vec2(.5, .58)), p.sub(vec2(.5, .58))).mul(-5)); s.addAssign(clamp(lum(exSrc.sample(p).level(0).rgb).mul(u.expo).max(1e-4).log2(), -9, 3).mul(k)); w.addAssign(k); }));
    const avg = s.div(w), want = clamp(float(-1.9).sub(avg).mul(.55), -.7, 1.9), pr = exPrev.sample(vec2(.5)).x, k = select(u.reset.add(u.young).greaterThan(.5), float(1), U.dt.mul(select(want.greaterThan(pr), float(1.1), float(2.4))).mul(X.calm).min(1));      /* and the exposure waits until a flash is over */ return vec4(mix(pr, want, k), avg, 0, 1);
  })()), exT = texture(exRT[0].texture);
  // --- bloom pyramid
  const src = texture(hist[0].texture), tx = uniform(new THREE.Vector2()), down = quad(Fn(() => { const p = uv(), s = (x, y) => src.sample(p.add(vec2(x, y).mul(tx))).level(0).rgb, k = c => c.div(lum(c).mul(.04).add(1)); return vec4(k(s(0, 0)).mul(.5).add(k(s(-1, -1)).add(k(s(1, -1))).add(k(s(-1, 1))).add(k(s(1, 1))).mul(.125)), 1); })());
  const lo = texture(bl[0].texture), hi2 = texture(bl[0].texture), upq = quad(Fn(() => { const p = uv(), s = (x, y) => lo.sample(p.add(vec2(x, y).mul(tx))).level(0).rgb; return vec4(hi2.sample(p).level(0).rgb.add(s(0, 0).mul(4).add(s(1, 0).add(s(-1, 0)).add(s(0, 1)).add(s(0, -1)).mul(2)).add(s(1, 1)).add(s(-1, 1)).add(s(1, -1)).add(s(-1, -1)).div(16)).mul(.5), 1); })());
  // --- exposure is measured on the CPU side from sun height; grade + sharpen + encode
  const fi = texture(hist[0].texture), bt = texture(up[0].texture), fin = quad(Fn(() => {
    const p = uv(), t = vec2(1).div(u.out), s = (x, y) => tm(fi.sample(p.add(vec2(x, y).mul(t))).level(0).rgb), c0 = s(0, 0), n = s(0, -1), e = s(1, 0), w = s(-1, 0), so = s(0, 1), mn = min(c0, min(min(n, e), min(w, so))), mx = max(c0, max(max(n, e), max(w, so))), sh = clamp(c0.add(c0.mul(4).sub(n).sub(e).sub(w).sub(so).mul(.22)), mn.mul(.92), mx.mul(1.06));
    const c = itm(clamp(sh, 0, .998)).mul(.95).add(bt.sample(p).level(0).rgb.mul(.028)).mul(u.expo).mul(exp(exT.sample(vec2(.5)).x.mul(.6931))).toVar(), v = p.sub(.5); c.mulAssign(float(1).sub(dot(v, v).mul(.32)));
    // ACES fit (Hill), then a touch of saturation
    const a = vec3(dot(c, vec3(.59719, .35458, .04823)), dot(c, vec3(.076, .90834, .01566)), dot(c, vec3(.0284, .13383, .83777))), b = a.mul(a.add(.0245786)).sub(.000090537).div(a.mul(a.mul(.983729).add(.432951)).add(.238081)), r = vec3(dot(b, vec3(1.60475, -.53108, -.07367)), dot(b, vec3(-.10208, 1.10813, -.00605)), dot(b, vec3(-.00327, -.07276, 1.07602))), g = clamp(mix(vec3(lum(r)), r, 1.06), 0, 1);
    const enc = select(g.lessThanEqual(.0031308), g.mul(12.92), pow(g, 1 / 2.4).mul(1.055).sub(.055)), dn = interleavedGradientNoise(screenCoordinate.xy.add(U.frame)).sub(.5).div(255); return vec4(enc.add(dn), 1);
  })());
  const occ = makeOcc(renderer, main.depthTexture, u.res, u.near); let i = 0, aoW = 0, first = true; const vp = new THREE.Matrix4(), PJ = new THREE.Matrix4(), size = new THREE.Vector2();
  const post = { target: () => hist[0], cloudsNow: cloudT, fires: [], quads: { ao, clouds: cloudFew, cloudFill, cloudsAll: cloudQ, combine: comb, upscale: taa, blur: mblur, bloomDown: down, bloomUp: upq, final: fin }, scale: PHONE ? .7 : .67, main, u, sceneMRT, maxOut: PHONE ? 1748 * 804 : 2560 * 1600,
    resize(w, h, force) {
      const key = [w, h, this.scale, this.maxOut, devicePixelRatio] + ''; if (key === this.key && !force) return false; this.key = key;      // phones send the same size several times, and every setSize empties the canvas
      const pr = Math.min(devicePixelRatio, Math.sqrt(this.maxOut / (w * h))); renderer.setPixelRatio(pr); renderer.setSize(w, h); renderer.getDrawingBufferSize(size); const o = size, r = [Math.round(o.x * this.scale), Math.round(o.y * this.scale)];
      main.setSize(...r); comp.setSize(...r); aoRT.setSize(...r.map(v => Math.ceil(v / 2))); aoSize.value.set(aoRT.width, aoRT.height); { const h = r.map(v => Math.ceil(v / 2)); cloudRT.forEach(t => t.setSize(...h)); cloudLo.setSize(...h.map(v => Math.ceil(v / 2))); cSize.value.set(...h); } hist.forEach(t => t.setSize(o.x, o.y)); mbRT.setSize(o.x, o.y); bl.forEach((t, k) => t.setSize(Math.max(2, o.x >> k + 1), Math.max(2, o.y >> k + 1))); up.forEach((t, k) => t.setSize(Math.max(2, o.x >> k + 1), Math.max(2, o.y >> k + 1)));
      u.res.value.set(...r); u.out.value.copy(o); u.reset.value = 1; first = true; camera.aspect = w / h; camera.updateProjectionMatrix(); return true;
    },
    lights(Tr, P, cam) {
      let n = 0; if (U.night.value > .04) { const a = []; const add = (b, h, own) => { const d = b.pos.distanceTo(cam.position); if (d < 420 && b.lit & 1) a.push([own ? -1 : d, b, h]); if (d < 90 && b.lit & 32 && h.lamp?.r?.length) a.push([own ? -2 : d, b, h, 1]); }; if (P?.car) add(P.car.b, P.car.h, 1); for (const d of Tr.cars) if (!d.crash && d.b.model) add(d.b, d.b.model.h); for (const c of Tr.loose) add(c.b, c.h); for (const g of N.ghosts) if (!g.b.hidden) add(g.b, g.h); a.sort((x, y) => x[0] - y[0]);
        for (const [, b, h, r = 0] of a) { if (n >= HL) break; const w = h.rs ? 2 : 0;      /* the work lamps of a combine: on its roof, a wide light over the head */ const q = hlD.array[n], v = new V3(0, w ? -.12 : 0, r ? 1 : -1).applyQuaternion(b.quat), o = new V3(0, r ? Math.min(h.lamp.r[0][1], 1.2) : w ? 3.7 : .72, r ? h.hi[2] - .1 : h.lo[2] + .1).applyQuaternion(b.quat).add(b.pos); q.set(v.x, v.y, v.z, r || w); hlP.array[n].set(o.x, o.y, o.z, 1); n++; } } hlN.value = n; let m = 0; if (U.night.value > .04) for (const f of post.fires) if (Math.hypot(f[0] - cam.position.x, f[2] - cam.position.z) < 150) { sgP.array[m].set(f[0], f[1], f[2], 3); sgD.array[m++].set(0, 0, 0, f[3]); } const gl = post.glow; if (gl && U.night.value > .04) { const near = []; for (const q of gl.heads) { const d = (q[0] - cam.position.x) ** 2 + (q[2] - cam.position.z) ** 2; if (d < 22500) near.push([d, q]); } near.sort((x, y) => x[0] - y[0]); for (const [, q] of near) { if (m >= SG) break; sgP.array[m].set(q[0], q[1], q[2], gl.states.array[q[5]]); sgD.array[m++].set(q[3], 0, q[4], 0); } } sgN.value = m; },
    begin() {                                // call before anything reads the camera this frame
      camera.updateMatrixWorld(); camera.updateProjectionMatrix(); PJ.copy(camera.projectionMatrix); const n = 32, k = i % n + 1; u.jit.value.set(halton(k, 2) - .5, halton(k, 3) - .5); if (S.nojit) u.jit.value.set(0, 0);
    },
    render(pre) {
      const r = u.res.value; if (!first) u.prev.value.copy(vp); vp.multiplyMatrices(PJ, camera.matrixWorldInverse); U.pix.value = 2 / (PJ.elements[5] * r.y); if (first) u.prev.value.copy(vp); VP.cur.value.copy(vp); VP.prev.value.copy(u.prev.value); pre?.();
      camera.projectionMatrix.copy(PJ); camera.projectionMatrix.elements[8] -= u.jit.value.x * 2 / r.x; camera.projectionMatrix.elements[9] += u.jit.value.y * 2 / r.y; camera.projectionMatrixInverse.copy(camera.projectionMatrix).invert();
      u.inv.value.copy(vp).invert(); u.pinv.value.copy(PJ).invert(); u.proj.value.copy(PJ); u.view.value.copy(camera.matrixWorldInverse); U.cam.value.copy(camera.position);
      renderer.setMRT(sceneMRT); renderer.setRenderTarget(main); renderer.setClearColor(0x000000, 0); const ctx = renderer.contextNode; renderer.contextNode = still; renderer.render(scene, camera); renderer.contextNode = ctx; renderer.setMRT(null);
      camera.projectionMatrix.copy(PJ); camera.projectionMatrixInverse.copy(PJ).invert();
      const go = (q, t) => { renderer.setRenderTarget(t); q.render(renderer); };
      occ(vp, PJ); if (QL.ao) go(ao, aoRT); else if (post.shaded !== false || aoW !== r.x) { renderer.setRenderTarget(aoRT); renderer.setClearColor(0xffffff, 1); renderer.clear(); renderer.setClearColor(0x000000, 0); aoW = r.x; } post.shaded = !!QL.ao; const cN = cloudRT[i & 1]; cloudH.value = cloudRT[i + 1 & 1].texture; if (camera.position.y < CU.base.value - 20 && !post.fullClouds) { cOff.value.set(...[[0, 0], [1, 1], [1, 0], [0, 1]][i & 3]); go(cloudFew, cloudLo); go(cloudFill, cN); } else go(cloudQ, cN); cloudT.value = cN.texture; go(comb, comp); const a = hist[i & 1], b = hist[i + 1 & 1]; hi.value = a.texture; go(taa, b); const sm = QL.blur ? mbRT : b; if (QL.blur) { mbSrc.value = b.texture; go(mblur, mbRT); } if (post.over?.children.some(seen)) { renderer.autoClear = false; renderer.setRenderTarget(sm); renderer.render(post.over, camera); renderer.autoClear = true; }
      const top = post.glowTop ?? (PHONE ? 3 : 5); src.value = sm.texture; tx.value.set(1 / u.out.value.x, 1 / u.out.value.y); go(down, bl[0]); if (i % (QL.glow || 1) === 0 || first) {      // at Low the glow is made for every second picture
      for (let k = 1; k <= top; k++) { src.value = bl[k - 1].texture; tx.value.set(1 / bl[k - 1].width, 1 / bl[k - 1].height); go(down, bl[k]); }
      for (let k = top - 1; k >= 0; k--) { lo.value = k === top - 1 ? bl[top].texture : up[k + 1].texture; hi2.value = bl[k].texture; tx.value.set(1 / lo.value.image.width, 1 / lo.value.image.height); go(upq, up[k]); } }
      const e0 = exRT[i & 1], e1 = exRT[i + 1 & 1]; exPrev.value = e0.texture; exSrc.value = bl[Math.min(top, 4)].texture; go(expo, e1); exT.value = e1.texture; u.reset.value = 0; fi.value = sm.texture; go(fin, null); i++; first = false; U.frame.value = i % 64; u.young.value = i < 2 ? 1 : 0;      /* U.frame starts again at 0 every 64 pictures: the exposure jumped to its goal each time, a flash when something dark or bright was passing */
    } };
  return post;
}
