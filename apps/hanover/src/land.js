// What the open ground looks like: grass, soil, litter, gravel, mud and straw blended by height along natural borders, worked fields, and the paved yards of the town.
// groundColour(w) is the plain colour of the land at a point (no fine grain), for grass and anything else that has to match it.
import { THREE, U, HALF, SIZE, HN, CELL, texMean, gz } from './core.js';
import { COVER } from './ground.js';
import { texC, texN } from './core.js';
import { gMean, gC, gN, nz, raw, crack, sc, sn, gc, gn, hash1, hash2 } from './gtex.js';
import { gravelTint } from './roadmat.js';
import { Fn, vec2, vec3, vec4, float, int, ivec2, texture, textureLoad, floor, fract, mix, smoothstep, clamp, max, min, abs, dot, sin, cos, select, step, length, pow, If, uniformArray, exp, dFdx, dFdy } from 'three/tsl';
import { kTex, macroTex } from './terrain.js';
import { cropGround } from './crops.js';
let covT, fldT, FLD; const FN = HN / 2;
export const NORR = { x0: 1500, x1: 2400, z0: -1400, z1: -700 };       // a new subdivision, sodded since the photo
export async function loadLand() {
  const a = new Uint8Array(await gz('data/field.bin')), n = FN * FN, d = new Uint8Array(n * 4); for (let c = 0, i = 0; c < 4; c++) for (let z = 0; z < FN; z++) { let v = 0; for (let x = 0; x < FN; x++, i++) d[(z * FN + x) * 4 + c] = v = v + a[i] & 255; }
  const mk = (d, n, f, lin) => { const t = new THREE.DataTexture(d, n, n, f, THREE.UnsignedByteType); t.unpackAlignment = 1; t.minFilter = t.magFilter = lin ? THREE.LinearFilter : THREE.NearestFilter; if (lin) { t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; t.anisotropy = 4; } t.needsUpdate = true; return t; };
  FLD = d; fldT = mk(d, FN, THREE.RGBAFormat, false); const m = COVER.n * COVER.n, c = new Uint8Array(m * 2); for (let i = 0; i < m; i++) { c[i * 2] = COVER.data[i]; c[i * 2 + 1] = COVER.data[i + m]; } covT = mk(c, COVER.n, THREE.RGFormat, true);
}
// how a field is worked at a point: [row direction in radians from +x towards +z, metres to its edge, field number]
export const rows = (x, z) => { const i = Math.min(FN - 1, Math.max(0, (x + HALF) / 8 | 0)), j = Math.min(FN - 1, Math.max(0, (z + HALF) / 8 | 0)), k = (j * FN + i) * 4; return [FLD[k] / 255 * Math.PI, FLD[k + 1], FLD[k + 2]]; };
// per class: tint of its growth, share of the satellite colour kept; then the mix of materials (grass soil litter gravel | mud straw, _, _)
const T = [[.074, .098, .030, .45], [.060, .066, .026, .55], [.045, .050, .024, .3], [.056, .078, .024, .45], [.062, .088, .026, .7], [.072, .105, .028, .7], [.21, .160, .078, .5], [.070, .112, .030, .6], [.078, .104, .032, .5], [.070, .116, .026, .10], [.12, .11, .07, .5], [.066, .120, .025, .12], [.05, .06, .025, .3], [.10, .105, .05, .4], [.080, .092, .032, .45]];
const W = [[.86, 0, 0, 0], [.34, .04, .62, 0], [.06, 0, 0, .34], [.62, 0, .1, 0], [.04, .96, 0, 0], [.12, .88, 0, 0], [.03, .35, 0, 0], [1, 0, 0, 0], [.92, .03, 0, 0], [1, 0, 0, 0], [.03, .22, 0, .75], [1, 0, 0, 0], [.1, 0, 0, .3], [.42, .08, 0, .5], [.72, .03, .1, 0]];
const V = [[0, .14, 0, .5], [0, 0, 0, 0], [.75, 0, 0, 0], [.28, 0, 0, .2], [0, 0, 1, 0], [0, 0, 1, 0], [0, .62, 1, 0], [0, 0, 2, 0], [0, .05, 0, .5], [0, 0, 0, 1], [0, 0, 0, 0], [0, 0, 0, 1.4], [.6, 0, 0, 0], [0, 0, 0, .3], [0, .15, 0, .5]];
const uT = uniformArray(T.map(a => new THREE.Vector4(...a))), uW = uniformArray(W.map(a => new THREE.Vector4(...a))), uV = uniformArray(V.map(a => new THREE.Vector4(...a)));
const M = i => vec3(...texMean[i]), GM = i => vec3(...gMean[i]);
const kAt = i => textureLoad(kTex, clamp(i, ivec2(0), ivec2(HN - 1))).x.mul(255).add(.5).toInt();
// the land without its grain. Call inside an Fn. dx, dy: derivatives of w, or nothing in a vertex shader
function land(w, dx, dy) {
  const D = s => dx ? [dx.mul(s), dy.mul(s)] : [], px = dx ? max(length(dx), length(dy)).toVar() : float(.3), n0 = nz(w.div(420), ...D(1 / 420)).toVar(), n1 = nz(w.div(47).add(.21), ...D(1 / 47)).toVar(), n2 = nz(w.div(7.3).add(.6), ...D(1 / 7.3)).toVar();
  const q = w.add(HALF).div(CELL).sub(.5).add(vec2(n2.x.add(n2.w.mul(.5)), n2.y.add(n1.w.mul(.5))).sub(.75).mul(1.5)).toVar(), b = floor(q).toVar(), f = q.sub(b).toVar(), g = f.mul(f).mul(f.mul(-2).add(3)).toVar(), i = ivec2(b).toVar();
  const t = vec4(0).toVar(), wt = vec4(0).toVar(), v = vec4(0).toVar(), add = (o, a) => { const k = kAt(i.add(ivec2(...o))).toVar(); t.addAssign(uT.element(k).mul(a)); wt.addAssign(uW.element(k).mul(a)); v.addAssign(uV.element(k).mul(a)); };
  const c0 = kAt(i).toVar(), same = kAt(i.add(ivec2(1, 1))).equal(c0).and(kAt(i.add(ivec2(1, 0))).equal(c0)).and(kAt(i.add(ivec2(0, 1))).equal(c0));
  If(same, () => { t.assign(uT.element(c0)); wt.assign(uW.element(c0)); v.assign(uV.element(c0)); }).Else(() => { add([0, 0], g.x.oneMinus().mul(g.y.oneMinus())); add([1, 0], g.x.mul(g.y.oneMinus())); add([0, 1], g.x.oneMinus().mul(g.y)); add([1, 1], g.x.mul(g.y)); });
  const mu = w.add(HALF).div(SIZE), macro = (dx ? texture(macroTex, mu).grad(dx.div(SIZE), dy.div(SIZE)) : texture(macroTex, mu).level(0)).rgb.mul(.5).toVar(), tint = mix(t.rgb, macro, t.w).toVar(), lawn = v.w.toVar();
  // soft tone drift, thin and lush places; lawns get their own by plot
  const lush = n1.x.sub(.5).mul(1.3).add(n0.y.sub(.5)).add(n2.y.sub(.5).mul(.5)).toVar(); tint.mulAssign(mix(vec3(1.16, 1.03, .92), vec3(.84, .97, 1.0), smoothstep(-.45, .45, lush)));
  const dry = smoothstep(.12, .5, n1.y.sub(.5).add(n2.x.sub(.5).mul(.6)).sub(lush.mul(.35))).mul(wt.x).toVar(); tint.assign(mix(tint, vec3(.145, .125, .055), dry.mul(.55)));
  If(lawn.greaterThan(.9), () => { const p = w.div(vec2(19, 31)).add(n0.xy.mul(3)), h = hash2(floor(p)), h2 = hash2(floor(p).add(7.7)), e = smoothstep(0, .04, abs(fract(p).sub(.5)).x.sub(.5).abs()); tint.mulAssign(mix(vec3(1), mix(vec3(.80, .92, .9), vec3(1.22, 1.06, 1.05), h), .8)); const a = h2.mul(3.14), st = step(0, sin(dot(w, vec2(cos(a), sin(a))).mul(select(v.w.greaterThan(1.2), float(1.9), float(4.6))))); tint.mulAssign(st.sub(.5).mul(.12).mul(step(.55, h)).mul(smoothstep(.42, .1, px)).add(1)); });
  // worked fields: rows, tramlines, headlands, hollows
  const farm = v.z.toVar(), rl = float(0).toVar(), grassEdge = float(0).toVar();
  If(farm.greaterThan(.4), () => {
    const fp = w.add(HALF).div(8), fl = textureLoad(fldT, clamp(ivec2(floor(fp)), ivec2(0), ivec2(FN - 1))).toVar(), gq = fp.sub(.5), gb = floor(gq), gf = gq.sub(gb), L = (x, y) => textureLoad(fldT, clamp(ivec2(gb).add(ivec2(x, y)), ivec2(0), ivec2(FN - 1))).yw, dw = mix(mix(L(0, 0), L(1, 0), gf.x), mix(L(0, 1), L(1, 1), gf.x), gf.y).mul(255).toVar(), a = fl.x.mul(Math.PI), h = fl.z, c = cos(a), s = sin(a), al = w.x.mul(c).add(w.y.mul(s)), ac = w.y.mul(c).sub(w.x.mul(s)).toVar();
    const wet = dw.y.sub(128).div(127).clamp(-1, 1), ed = dw.x.add(n2.x.sub(.5).mul(3)), hay = step(1.5, farm), head = smoothstep(17, 15.5, ed), wob = nz(vec2(al.div(180), h)).x.sub(.5).mul(1.2);
    tint.mulAssign(mix(vec3(1.22, 1.10, 1.0), vec3(.76, .90, .92), smoothstep(-.6, .6, wet.add(n1.x.sub(.5).mul(.5))))); tint.mulAssign(h.sub(.5).mul(.22).add(1));
    const line = (P, hw, x) => { const q = abs(fract(x.div(P)).sub(.5)).sub(.5).abs().mul(P); return smoothstep(px.mul(.8).add(hw), hw * .5, q).mul(min(float(1), float(hw * 2).div(px))); }, sp = 27, tm = max(line(sp, .32, ac.add(wob).add(.95)), line(sp, .32, ac.add(wob).sub(.95))).mul(head.oneMinus()), crop = hay.oneMinus();
    tint.mulAssign(tm.mul(.45).mul(crop).oneMinus()); tint.mulAssign(smoothstep(1.4, .1, abs(ed.sub(16))).mul(.22).mul(crop).oneMinus()); tint.mulAssign(head.mul(crop).mul(.10).oneMinus());
    const pass = fract(ac.add(wob).div(9.1)), sw = select(h.greaterThan(.55), step(.5, pass).sub(.5).mul(.16), smoothstep(.22, .1, abs(pass.sub(.5))).mul(.30)); tint.mulAssign(sw.mul(hay).mul(smoothstep(6, 1.5, px)).mul(head.oneMinus()).add(1));
    rl.assign(sin(ac.mul(6.2832 / .76)).mul(smoothstep(.5, .12, px)).mul(crop)); grassEdge.assign(smoothstep(3.2, 1.6, ed)); tint.assign(mix(tint, vec3(.078, .094, .032), grassEdge.mul(.8))); wt.assign(mix(wt, vec4(.9, .05, 0, 0), grassEdge)); v.y.mulAssign(grassEdge.oneMinus());
  });
  return { tint, wt, v, macro, n0, n1, n2, px, dry, rl, lush, lawn, farm, grassEdge };
}
export const groundColour = Fn(([w]) => { const L = land(w.toVar()); const s = L.wt, soil = vec3(.098, .068, .042); const o = L.tint.mul(s.x.add(L.v.y)).add(soil.mul(s.y)).add(vec3(.060, .046, .026).mul(s.z)).add(gravelTint.mul(s.w)).add(vec3(.045, .040, .026).mul(L.v.x)); return o.div(dot(s, vec4(1)).add(L.v.x).add(L.v.y).max(.01)); });
const cov = (w, dx, dy) => { const u = w.add(2560).div(5120), on = u.x.greaterThan(.001).and(u.y.greaterThan(.001)).and(u.x.lessThan(.999)).and(u.y.lessThan(.999)), t = texture(covT, u).grad(dx.div(5120), dy.div(5120)); return select(on, vec2(t.x.mul(255).sub(128).div(16), t.y), vec2(-8, 0)); };
// everything together. out: { bump: vec3 (x, z tilt and roughness) }. fg = fineAt(w)
export function landSurface(w, dist, fg, out) {
  const dx = dFdx(w).toVar(), dy = dFdy(w).toVar(), L = land(w, dx, dy), { tint, wt, v, n0, n1, n2, px } = L, near = smoothstep(190, 16, dist).toVar(), mid = smoothstep(700, 90, dist).toVar(), k0 = n0.y.mul(.6).add(n1.x.mul(.4)).toVar(), c = vec3(0).toVar(), nx = vec2(0).toVar(), r = float(.94).toVar(), D = s => [w.mul(s), dx.mul(s), dy.mul(s), k0];
  const d = fg.y, ld = fg.z, kind = fg.w, town = cov(w, dx, dy).toVar(), jag = n2.w.sub(.5).mul(.9).add(n2.x.sub(.5).mul(.9)).toVar();
  // beside a road: gravel shoulder, then a damp ditch; near a kerb only a dusty lip
  const inTile = select(d.lessThan(40), float(1), float(0)), sw = select(kind.equal(1), float(1.9), select(kind.equal(2), float(.7), select(kind.equal(3), float(1.3), float(0)))).toVar(), sh = smoothstep(.30, -.45, d.sub(sw).add(jag.mul(1.1)).add(n1.x.sub(.5).mul(1.2))).mul(step(.1, sw)).mul(inTile).toVar(), ditch = smoothstep(1.6, .2, abs(d.sub(sw).sub(2.1))).mul(step(.1, sw)).mul(inTile).toVar();
  wt.assign(mix(wt, vec4(.12, 0, 0, .95), sh)); v.assign(mix(v, vec4(0, .05, 0, 0), sh)); tint.assign(mix(tint, tint.mul(vec3(.74, .92, .82)), ditch)); v.x.addAssign(ditch.mul(smoothstep(.5, .75, n1.z)).mul(.5)); const verge = smoothstep(8, 3, d).mul(inTile).mul(step(.1, sw)).mul(sh.oneMinus()); wt.x.addAssign(verge.mul(.5)); tint.assign(mix(tint, vec3(.080, .100, .034), verge.mul(.5)));
  const soilMap = town.y.mul(select(w.x.greaterThan(NORR.x0).and(w.x.lessThan(NORR.x1)).and(w.y.greaterThan(NORR.z0)).and(w.y.lessThan(NORR.z1)), float(0), float(1))), bare = smoothstep(.35, .8, soilMap.add(jag.mul(.25))).mul(smoothstep(.5, 2.5, d.add(select(inTile.greaterThan(.5), float(0), float(9))))).toVar(); wt.assign(mix(wt, vec4(.12, .55, 0, .35), bare.mul(mix(float(.5), float(.85), L.farm.min(1))).mul(smoothstep(.2, .6, n1.z.add(L.farm.min(1))))));
  // materials, each with its own relief; the taller one wins where they meet
  const W = [wt.x, wt.y, wt.z, wt.w, v.x, v.y], acc = float(0).toVar(), one = (s, fn) => { If(s.greaterThan(.03), () => { const [col, n, h, rr] = fn(), a = pow(s.mul(h.mul(near).add(.55)), 2.2).toVar(); c.addAssign(col.mul(a)); nx.addAssign(n.mul(a)); r.addAssign(rr.sub(.94).mul(a)); acc.addAssign(a); }); }, det = (a, m, sat) => { const q = a.div(m), l = dot(q, vec3(.3, .55, .15)); return mix(vec3(1), mix(vec3(l), q, sat), near.mul(.8).add(mid.mul(.12))); };
  If(dist.lessThan(700), () => {
    one(W[0], () => { const a = raw(texC, 0, w.mul(.41), dx.mul(.41), dy.mul(.41)).rgb, b = gc(3, ...D(.23)), m = gn(3, ...D(.23)), e = nz(w.div(1.7), dx.div(1.7), dy.div(1.7)); const q = det(a, M(0), .22).mul(.55).add(det(b.rgb, GM(3), .18).mul(.45)), cl = mix(float(1), e.y.mul(.5).add(e.w.mul(.4)).add(.55), near.mul(.55)); return [tint.mul(q).mul(cl), m.xy.mul(2).sub(1).mul(.75), m.z, float(.93)]; });
    one(W[1], () => { const b = sc(2, ...D(.36)), m = sn(2, ...D(.36)), g = gc(6, ...D(.17)), lum = dot(b.rgb.div(M(2)), vec3(.33)), clod = L.rl.mul(.5).add(.5); const damp = smoothstep(.2, -.3, L.lush), col = mix(vec3(.078, .053, .033), vec3(.128, .092, .058), damp).mul(det(b.rgb, M(2), .35)).mul(det(g.rgb, GM(6), .2)).mul(clod.mul(.22).mul(L.farm.min(1)).oneMinus()); const canopy = mid.oneMinus().max(smoothstep(140, 420, dist)).mul(L.farm.min(1)); return [mix(col, tint, canopy), m.xy.mul(2).sub(1).mul(.9), lum.mul(.5).min(1), float(.96)]; });
    one(W[2], () => { const b = sc(1, ...D(.4)), m = sn(1, ...D(.4)); return [mix(mix(vec3(.060, .046, .026), tint, .25), tint, mid.oneMinus()).mul(det(b.rgb, M(1), .7)), m.xy.mul(2).sub(1).mul(.8), dot(b.rgb.div(M(1)), vec3(.2)).min(1), float(.92)]; });
    one(W[3], () => { const b = gc(0, ...D(.62)), m = gn(0, ...D(.62)), g = gc(1, ...D(.21)); return [gravelTint.mul(.92).mul(det(b.rgb, GM(0), .7)).mul(det(g.rgb, GM(1), .4).mul(.4).add(.6)).mul(n2.y.sub(.5).mul(.4).add(1)), m.xy.mul(2).sub(1), m.z, float(.95)]; });
    one(W[4], () => { const b = gc(5, ...D(.3)), m = gn(5, ...D(.3)); return [vec3(.050, .042, .029).mul(det(b.rgb, GM(5), .5)), m.xy.mul(2).sub(1).mul(.8), m.z, float(.55)]; });
    one(W[5], () => { const b = gc(2, ...D(.45)), m = gn(2, ...D(.45)); return [mix(vec3(.19, .150, .078), tint, .45).mul(det(b.rgb, GM(2), .6)), m.xy.mul(2).sub(1).mul(.8), m.z, float(.95)]; });
  }).Else(() => { const a = dot(wt, vec4(1)).add(v.x).add(v.y).max(.01); c.assign(tint.mul(wt.x.add(v.y)).add(mix(vec3(.098, .068, .042), tint, L.farm.min(1)).mul(wt.y)).add(tint.mul(wt.z)).add(gravelTint.mul(wt.w)).add(vec3(.045, .040, .026).mul(v.x))); acc.assign(a); });
  acc.assign(max(acc, 1e-3)); c.divAssign(acc); c.mulAssign(sh.mul(select(kind.equal(2), float(.04), float(.26))).oneMinus()); c.mulAssign(mix(vec3(1), vec3(.50, .45, .36), v.x.min(1))); nx.divAssign(acc); r.assign(r.sub(.94).div(acc).add(.94)); c.assign(mix(c, mix(c, tint, .75), smoothstep(200, 900, dist).mul(wt.w.oneMinus().clamp(0, 1)).mul(bare.oneMinus())));
  // standing crops seen from afar: the canopy closes over the soil
  const crop = cropGround(w.add(n2.xy.sub(.5).mul(1.6)), L.macro, dist).toVar(); c.assign(mix(c, crop.rgb, crop.a.mul(smoothstep(12, 130, dist).mul(.55).add(.45)).mul(sh.oneMinus()).mul(L.grassEdge.oneMinus())));
  // paved yards, driveways, parking
  const pv = max(town.x.sub(select(d.lessThan(6), float(.15), float(0))), select(inTile.greaterThan(.5).and(ld.lessThan(3.7)), ld.negate(), float(-8))).toVar(), core = w.x.greaterThan(-330).and(w.x.lessThan(620)).and(kind.equal(0)).and(d.lessThan(4.6)).and(abs(w.y.sub(w.x.mul(-.217).sub(28).min(16))).lessThan(12.5)), flat = float(0).toVar();
  const pe = smoothstep(px.mul(-.6).sub(.05), px.mul(.6).add(.05), pv.add(n2.w.sub(.5).mul(.22).add(jag.mul(.10)))).toVar();
  If(pe.greaterThan(.004).and(dist.greaterThan(900)), () => { const h = hash2(floor(vec2(w.x.mul(.95).sub(w.y.mul(.31)), w.x.mul(.31).add(w.y.mul(.95))).div(vec2(38, 29))).add(3.7)); c.assign(mix(c, mix(vec3(.060), vec3(.185, .18, .17), h.mul(.7).add(.2)).mul(n1.y.sub(.5).mul(.4).add(1)), pe)); }).ElseIf(pe.greaterThan(.004), () => {
    const cell = vec2(w.x.mul(.95).sub(w.y.mul(.31)), w.x.mul(.31).add(w.y.mul(.95))).div(vec2(38, 29)).add(n1.w.sub(.5).mul(.012)).toVar(), h = hash2(floor(cell)).toVar(), hb = hash2(floor(cell).add(3.7)), age = hb.mul(.7).add(.2).toVar(), g1 = sc(14, ...D(.3)).rgb.div(M(14)), g2 = sc(4, ...D(.45)).rgb.div(M(4)), g3 = gc(4, ...D(.083)).rgb.div(GM(4)), con = select(h.greaterThan(.92).and(pv.lessThan(3.5)).and(v.w.greaterThan(.5)).or(core).or(kind.equal(0).and(d.lessThan(.5))), float(1), float(0)), gr = select(h.lessThan(.09).or(v.w.lessThan(.4)).or(kind.greaterThan(0)).or(abs(w.x).greaterThan(2550)).or(abs(w.y).greaterThan(2550)), float(1), float(0));
    const pc = mix(vec3(.95, .98, 1.03), vec3(1.03, .99, .93), age).mul(mix(float(.060), float(.185), age)).mul(mix(vec3(1), mix(g1, g2, hb), near.mul(.7))).mul(dot(g3, vec3(.14)).add(.58)).mul(n1.y.sub(.5).mul(.4).add(1)).toVar(), pr = float(.87).toVar(), pn = sn(4, ...D(.45)).xy.mul(2).sub(1).mul(near).mul(.4).toVar();
    const ck = crack(w.div(9), dx.div(9), dy.div(9)).rgb, cm = smoothstep(.62, .35, n0.x).mul(age), tar = ck.g.mul(smoothstep(.5, .7, n0.z)); pc.mulAssign(ck.r.mul(cm).mul(.65).oneMinus()); pc.assign(mix(pc, vec3(.022), tar.mul(.8))); pr.assign(mix(pr, float(.45), tar.mul(.8)));
    const st = nz(w.div(5.3).add(.13), dx.div(5.3), dy.div(5.3)); pc.mulAssign(smoothstep(.72, .84, st.x).mul(.25).oneMinus()); pc.assign(mix(pc, vec3(.115, .10, .076), smoothstep(1.1, .1, pv).mul(n1.z).mul(.55)));
    const cb = sc(5, ...D(.4)).rgb.div(M(5)), sq = w.div(select(core, float(1.5), float(3))), sf = abs(fract(sq).sub(.5)).sub(.5).abs(), jn = min(sf.x, sf.y).mul(select(core, float(1.5), float(3))), cc = vec3(.325, .312, .278).mul(mix(vec3(1), cb, near.mul(.6))).mul(hash2(floor(sq)).sub(.5).mul(.18).add(1)).mul(n1.y.sub(.5).mul(.34).add(1)).mul(smoothstep(px.add(.012), .004, jn).mul(min(float(1), float(.022).div(px))).mul(.6).oneMinus()).mul(ck.r.mul(cm).mul(.5).oneMinus());
    pc.assign(mix(pc, cc, con)); const gb = gc(0, ...D(.62)), gm = gn(0, ...D(.62)); pc.assign(mix(pc, gravelTint.mul(mix(vec3(1), gb.rgb.div(GM(0)), near.mul(.6))).mul(n1.y.sub(.5).mul(.4).add(.95)), gr.mul(con.oneMinus()))); pn.assign(mix(pn, gm.xy.mul(2).sub(1).mul(near), gr.mul(con.oneMinus())));
    c.assign(mix(c, pc, pe)); nx.assign(mix(nx, pn, pe)); r.assign(mix(r, pr, pe)); flat.assign(pe.mul(smoothstep(.62, .72, n1.x.add(n2.y.sub(.5).mul(.3)))));
  });
  // rain
  const wet = U.wet, pud = flat.mul(smoothstep(.25, .9, wet)); c.mulAssign(wet.mul(mix(float(.32), float(.5), pe)).mul(pud.mul(.35).add(1)).oneMinus()); r.assign(mix(mix(r, r.mul(mix(float(.82), float(.46), pe)), wet), float(.035), pud)); nx.mulAssign(pud.mul(.96).oneMinus());
  out.assign(vec4(nx.mul(near), r, select(d.lessThan(13).and(dist.lessThan(400)), float(1), float(0)))); return max(c, 0);
}
