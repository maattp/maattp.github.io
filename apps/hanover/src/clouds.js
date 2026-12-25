// Fair-weather cumulus: one density field shared by the ray-marched view and the shadows it throws on the land.
import { PHONE, THREE, U, gz, free } from './core.js';
import { skyLookup, overcast } from './sky.js';
import { Fn, vec2, vec3, vec4, float, texture3D, mix, smoothstep, clamp, max, min, exp, pow, dot, Loop, If, Break, length, abs, select } from 'three/tsl';
import { uniform } from './fast.js'; import { X } from './skies.js';
export const CU = { base: uniform(1420), thick: uniform(1050), wind: uniform(new THREE.Vector2()) };
let ct; export async function loadClouds() { const t = ct = free(new THREE.Data3DTexture(new Uint8Array(await gz('data/cloud.bin')), 128, 128, 128), true); t.format = THREE.RGFormat; t.type = THREE.UnsignedByteType; t.wrapS = t.wrapT = t.wrapR = THREE.RepeatWrapping; t.minFilter = t.magFilter = THREE.LinearFilter; t.unpackAlignment = 1; t.needsUpdate = true; }
export const tx = p => texture3D(ct, p, 0);
// how far a place (x, metres) lies under a thunderstorm: 0 before its edge and behind its end
export const under = x => smoothstep(X.front.add(900), X.front.sub(1300), x).mul(smoothstep(X.tail.sub(900), X.tail.add(1300), x)).mul(X.storm);
const cover = Fn(([xz]) => { const a = tx(vec3(xz.x.div(15500), .37, xz.y.div(15500))).x, b = tx(vec3(xz.x.div(5100), .81, xz.y.div(5100))).x; return clamp(a.mul(.55).add(b.mul(.45)).sub(.5).mul(2.6).add(U.cloud), 0, 1).max(under(xz.x.sub(CU.wind.x))); });      // a thunderstorm closes the sky behind its edge
const dens = Fn(([p, fine]) => {
  const h = p.y.sub(CU.base).div(CU.thick), xz = p.xz.add(CU.wind), c = cover(xz).toVar(), out = float(0).toVar();
  If(c.greaterThan(.02).and(h.greaterThan(0)).and(h.lessThan(1)), () => {
    const top = c.mul(.85).add(.12), prof = smoothstep(0, .07, h).mul(float(1).sub(smoothstep(top.mul(.35), top, h))), s = tx(vec3(xz.x, p.y.mul(1.15), xz.y).div(2300)).x, d = s.add(prof.mul(.62)).add(c.mul(.42)).sub(1.02).mul(prof).toVar();
    If(d.greaterThan(0).and(fine.greaterThan(.5)), () => { const e = tx(vec3(xz.x, p.y, xz.y).div(520)).y; d.subAssign(e.oneMinus().mul(.20).mul(smoothstep(.35, .0, d))); });
    out.assign(clamp(d.mul(3.2), 0, 1));
  }); return out;
});
export const cloudShadow = Fn(([w]) => { const s = max(U.sunDir.y, .12), p = w.add(U.sunDir.mul(CU.base.add(CU.thick.mul(.16)).sub(w.y).div(s))); const o = overcast(); return mix(float(1), float(.24), smoothstep(.0, .5, dens(p, float(0)))).mul(mix(float(1), float(.12), o)).mul(X.shut.mul(-.995).add(1)); });
// rgb = light scattered in, a = transmittance
const marcher = (N, far) => Fn(([o, dir, tMax, ns]) => {
  const col = vec3(0).toVar(), T = float(1).toVar(), y0 = CU.base.sub(o.y), y1 = y0.add(CU.thick), dy = select(abs(dir.y).lessThan(.0005), float(.0005), dir.y), a = y0.div(dy), b = y1.div(dy), t0 = max(min(a, b), 0).toVar(), t1 = min(min(max(a, b), tMax), 42000).toVar(), dep = float(0).toVar();
  If(t1.greaterThan(t0), () => {
    const st = min(t1.sub(t0).div(N), far).toVar(), mu = dot(dir, U.sunDir), hg = g => float((1 - g * g) / (4 * Math.PI)).div(pow(float(1 + g * g).sub(mu.mul(2 * g)), 1.5)), ph = hg(.72).mul(.55).add(hg(-.18).mul(.6)), zen = skyLookup(vec3(0, 1, 0)), hor = skyLookup(vec3(U.sunDir.z, .12, U.sunDir.x.negate()).normalize()), t = t0.add(st.mul(ns)).toVar();
    Loop(N, () => {
      If(T.lessThan(.015).or(t.greaterThan(t1)), () => { Break(); });
      const p = o.add(dir.mul(t)), d = dens(p, float(1)).toVar();
      If(d.greaterThan(.004), () => {
        const od = float(0).toVar(); Loop({ start: 0, end: PHONE ? 3 : 5, name: 'q', type: 'int' }, ({ q }) => { const l = float(q).add(.6).pow(PHONE ? 2.1 : 1.6).mul(38); od.addAssign(dens(p.add(U.sunDir.mul(l)), float(0)).mul(float(q).add(1).mul(PHONE ? 52 : 24))); });
        const h = clamp(p.y.sub(CU.base).div(CU.thick), 0, 1), k = .034, S = od.mul(k), L = exp(S.negate()).mul(ph).add(exp(S.mul(-.22)).mul(.075)).add(exp(S.mul(-.06)).mul(.022)), amb = mix(hor.mul(.55), zen.mul(.8).add(hor.mul(.55)), h.mul(1.6).min(1)).mul(.42), src = U.sunCol.mul(L).mul(2.1).mul(overcast().mul(.8).oneMinus()).add(amb), dT = exp(d.mul(st).mul(-k));
        col.addAssign(src.mul(T).mul(dT.oneMinus())); dep.addAssign(t.mul(T).mul(dT.oneMinus())); T.mulAssign(dT);
      }); t.addAssign(st);
    });
    const A = T.oneMinus(), m = dep.div(max(A, 1e-3)), f = exp(m.mul(-1 / 21000).mul(U.haze)), hz = skyLookup(vec3(dir.x, max(dir.y, .015), dir.z).normalize()); col.assign(mix(hz.mul(A), col, f));
  }); return vec4(col, T);
});
export const march = marcher(PHONE ? 44 : 56, PHONE ? 460 : 420), marchFew = marcher(PHONE ? 24 : 40, PHONE ? 800 : 560);      // the second one is averaged over many frames
