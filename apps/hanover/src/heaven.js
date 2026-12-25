// The sky at night and what the weather adds to it: true stars that turn with the clock, the Milky Way away from towns, a meteor now and then, northern light on very few nights; the edge of a thunderstorm, its light on land and cloud, the rainbow after it; mist and dew
// before a clear morning. The first half are pieces of the shader that puts the picture together (post.js), each behind a switch that stands at 0 when there is nothing of it; the second half moves them.
import { THREE, U, S, Q, PHONE, clamp } from './core.js';
import { skyLookup } from './sky.js'; import { tx, under, CU } from './clouds.js';
import { X, W, MIST, MCELL } from './skies.js'; import { starMap, skyTurn, G } from './stars.js'; import { height } from './ground.js'; import { W as Weather } from './weather.js';
import { Fn, If, Loop, vec2, vec3, vec4, float, int, ivec2, texture, textureLoad, abs, max, min, floor, fract, sin, cos, dot, cross, exp, pow, sqrt, length, normalize, mix, smoothstep, select, clamp as sat, acos, atan, sign } from 'three/tsl';
const lum = c => dot(c, vec3(.2126, .7152, .0722)), step2 = (a, b) => b.greaterThan(a).select(float(1), float(0));
let map = null;
// ---- stars, Milky Way, meteor, northern light: what shines behind the clouds. pix: how wide a pixel is
const NGP = [-.8677, -.1981, .4560], GC = [-.0549, -.8734, -.4839], perp = [NGP[1] * GC[2] - NGP[2] * GC[1], NGP[2] * GC[0] - NGP[0] * GC[2], NGP[0] * GC[1] - NGP[1] * GC[0]];
export function starry(c, dir) {
  map ||= starMap(); const d = vec3(dot(X.ex, dir), dot(X.ey, dir), dot(X.ez, dir)).toVar(), a = abs(d), m = max(a.x, max(a.y, a.z)).toVar(), k = select(a.x.equal(m), float(0), select(a.y.equal(m), float(1), float(2))).toVar(), v = select(k.lessThan(.5), d.x, select(k.lessThan(1.5), d.y, d.z)), q = select(k.lessThan(.5), d.yz, select(k.lessThan(1.5), d.xz, d.xy)).div(m).toVar(), low = smoothstep(.02, .30, dir.y).toVar();
  // the faint ones nobody knows by name, on a finer grid; a town's light takes them
  const g = q.mul(170), id = floor(g), hs = j => fract(sin(dot(vec3(id, k.mul(2).add(step2(0, v))), vec3(127.1, 311.7, 74.7)).add(j)).mul(43758.5453)), o = vec2(hs(1.7), hs(5.3)).mul(.7).add(.15), mag = pow(hs(9.1), 9).mul(.55).add(step2(.90, hs(3.3)).mul(.14)); const s = smoothstep(.15, .0, length(fract(g).sub(o))).mul(mag).mul(mix(float(.25), float(1), X.dark)).mul(.11); c.addAssign(mix(vec3(1, .85, .7), vec3(.75, .85, 1), hs(2.2)).mul(s).mul(U.night).mul(low));
  // the bright ones, each where it is
  const p = q.mul(.5).add(.5).mul(G).toVar(), cell = floor(p).min(G - 1).toVar(), t = textureLoad(map, ivec2(int(cell.x), int(cell.y.add(k.mul(2).add(v.lessThan(0).select(1, 0)).mul(G))))).toVar(); If(t.z.greaterThan(0), () => { const r = length(p.sub(cell).sub(t.xy)).mul(2 / G).mul(pow(m, 1.5)), w = max(U.pix.mul(.85), t.z.mul(.0010).add(.00105)); c.addAssign(mix(mix(vec3(.62, .76, 1), vec3(1, .97, .92), smoothstep(.05, .35, t.w)), vec3(1, .62, .32), smoothstep(.4, .95, t.w)).mul(exp(r.div(w).pow(2).negate())).mul(t.z).mul(1.15).mul(U.night).mul(low)); });
  // the Milky Way: brighter and broader towards the Archer, split by dark clouds from the Swan down
  const b = dot(d, vec3(...NGP)).toVar(); If(abs(b).lessThan(.48).and(X.dark.greaterThan(.05)), () => { const l = dot(d, vec3(...GC)).toVar(), along = dot(d, vec3(...perp)), n1 = tx(vec3(l.mul(.55), along.mul(.55), b.mul(.8))).x, n2 = tx(vec3(l.mul(1.7).add(.3), along.mul(1.7), b.mul(2.6))).x, heart = smoothstep(-.35, 1, l), band = exp(b.div(heart.mul(.09).add(.12)).pow(2).negate()).mul(heart.mul(.85).add(.30)), rift = exp(b.sub(.012).sub(n1.sub(.5).mul(.16)).div(.034).pow(2).negate()).mul(smoothstep(.0, .5, l)).mul(smoothstep(.35, .55, n2.add(.12))).mul(.72);
    c.addAssign(mix(vec3(.80, .90, 1), vec3(1, .94, .86), heart).mul(band).mul(n1.mul(.9).add(n2.mul(.9)).sub(.22).max(.06)).mul(rift.oneMinus()).mul(.0135).mul(X.dark).mul(U.night).mul(smoothstep(.0, .35, dir.y))); });
  If(X.met.z.greaterThan(.001), () => { const u = atan(dot(dir, X.metB), dot(dir, X.metA)), e = dot(dir, cross(X.metA, X.metB)), f = u.sub(X.met.x.sub(X.met.y)).div(X.met.y), w = max(U.pix.mul(.8), .0011); c.addAssign(vec3(.80, 1, .92).mul(exp(e.div(w).pow(2).negate())).mul(f.greaterThan(0).and(f.lessThan(1)).select(f.mul(f), 0)).mul(X.met.z)); });
  // northern light: a low green arch, its foot sharp, with rays that wander
  If(X.north.greaterThan(.001).and(dir.z.lessThan(-.2)), () => { const az = dir.x.div(dir.z.negate()).toVar(), T = U.time, wav = tx(vec3(az.mul(.31), T.mul(.0011), .3)).x.sub(.5).mul(.10), foot = float(.115).sub(az.mul(az).mul(.05)).add(wav), el = dir.y.sub(foot).toVar(), ray = tx(vec3(az.mul(1.9).add(T.mul(.0021)), .5, T.mul(.0037))).x, up = smoothstep(-.012, .012, el).mul(exp(el.max(0).mul(ray.mul(12).sub(17)))), glow = exp(el.mul(el).mul(-60)).mul(.35);
    c.addAssign(mix(vec3(.16, 1, .40), vec3(.75, .20, .42), smoothstep(.10, .30, el)).mul(up.mul(smoothstep(.30, .75, ray).mul(1.5).add(.25)).add(glow)).mul(.0085).mul(X.north).mul(U.night).mul(smoothstep(1.9, .7, abs(az)))); });
}
// ---- the storm, in the sky: called with the clouds already in the picture. A shelf of low cloud runs before it, a long roll in smooth steps; under it the rain shows as a pale curtain, and everything beneath the storm is dark
export function stormSky(c, dir) {
  If(X.storm.greaterThan(.001).and(U.cam.y.lessThan(CU.base.sub(200))), () => {
    const y = max(dir.y, .004).toVar(), hd = length(dir.xz).toVar(), tan = y.div(hd.max(1e-3)).toVar(), at = U.cam.x.add(dir.x.mul(CU.base.sub(U.cam.y).add(200).div(y).min(26000))), cw = dir.x.negate().div(hd.max(1e-3)).toVar(), D = U.cam.x.sub(X.front).toVar(), grey = lum(skyLookup(normalize(vec3(dir.x, max(y, .12), dir.z)))).toVar();
    c.assign(mix(c, c.mul(min(float(1), grey.mul(1.1).div(max(lum(c), 1e-5)))), max(under(at), smoothstep(0, .3, X.shut)).mul(X.storm)));      /* no sun through a thunderstorm, and no red of the evening */
    c.assign(mix(c, vec3(.93, 1.02, 1.06).mul(lum(c)), max(under(at), X.shut.mul(.7)).mul(X.storm).mul(.85)));
    c.mulAssign(mix(vec3(1), vec3(.46, .53, .55), under(at).mul(U.night.mul(-.5).add(1))));
    /* how much rain one looks through: the part of the way that lies between where it starts and where it ends */
    const a = X.tail.add(1500), b = X.front.sub(2300), through = min(max(U.cam.x, at), b).sub(max(min(U.cam.x, at), a)).max(0).div(abs(cw).max(.05)), veil = float(1).sub(exp(through.mul(X.storm).div(-6500))), sheets = tx(vec3(dir.z.div(hd.max(1e-3)).mul(2.1).add(U.cam.z.div(9000)), y.mul(.35), U.time.mul(.002))).x.sub(.5).mul(.55).add(1);
    c.assign(mix(c, mix(vec3(.60, .68, .69), vec3(.36, .42, .45), smoothstep(.0, .55, y)).mul(sheets).mul(grey).mul(.80), veil));
    If(D.greaterThan(-300).and(cw.greaterThan(.02)), () => {
      const q = D.max(60).div(cw).toVar(), wide = dir.z.div(hd.max(1e-3)).mul(q).add(U.cam.z).toVar(), n = tx(vec3(wide.div(9000), .2, U.time.mul(.0016))).x.sub(.5), h = q.mul(tan).toVar(), LIP = n.mul(260).add(430).toVar(), M = cw.mul(.62), run = h.sub(LIP).div(max(M.sub(tan), .02)).max(0).toVar(), hit = run.mul(cw).mul(.62).toVar(), v = hit.div(1250).toVar(), up = M.greaterThan(tan.add(.02)).toVar();
      const far = q.add(run).toVar(), n2 = tx(vec3(wide.div(2900), hit.div(900), U.time.mul(.004))).toVar(), steps = sin(v.mul(17).add(n.mul(9)).add(n2.x.mul(2.2))).mul(.5).add(.5), face = mix(vec3(.20, .245, .29), vec3(.50, .56, .63), smoothstep(0, 1, v)).mul(steps.mul(.50).add(.62)).mul(n2.y.mul(.6).add(.66)).mul(smoothstep(-.02, .07, v).mul(.45).add(.55)).mul(grey).mul(.72), air = exp(far.div(-19000).mul(U.haze.min(1.5)));
      const below = mix(vec3(.60, .70, .69), vec3(.17, .21, .235), smoothstep(.0, .95, h.div(LIP))).mul(tx(vec3(wide.div(1700), h.div(5200), U.time.mul(.002))).x.sub(.5).mul(.7).add(1)).mul(grey).mul(.9), h0 = skyLookup(normalize(vec3(dir.x, .015, dir.z))), hz = mix(h0, vec3(lum(h0)), .8).mul(vec3(.42, .50, .55)), body = mix(hz, select(h.lessThan(LIP), below, face), air), alpha = max(smoothstep(1.16, .97, h.div(LIP).add(n2.x.sub(.5).mul(.22))), select(up.and(h.greaterThanEqual(LIP)), smoothstep(1.02, .62, v.add(n2.x.sub(.5).mul(.35))), float(0))).mul(smoothstep(.02, .22, cw)).mul(smoothstep(-300, 400, D)).mul(smoothstep(11500, 8000, D)).mul(X.storm);
      c.assign(mix(c, body, alpha));
    });
  });
}
// ---- a light far above (lightning, a firework shell): the cloud round it glows from inside, the land takes it in proportion to what is already seen of it, so that shade stays shade, and lamps do not burn out
export function flashSky(c, dir) { If(X.flash.w.greaterThan(1), () => { const to = normalize(X.flash.xyz.sub(U.cam)), mu = max(dot(dir, to), 0), n = tx(vec3(dir.xz.div(dir.y.max(0).add(.22)).mul(.42), .3)).x, near = pow(mu, 9); c.addAssign(c.mul(X.flashC).mul(near.mul(1.7).add(.22)).mul(n.mul(1.7).add(.15)).mul(X.flat)); }); }
export function flashLand(c, w, wn) { const L = X.flash.xyz.sub(w), l = length(L), nd = max(dot(wn, L.div(max(l, 1))), 0).mul(.75).add(.25), far = float(1).div(l.div(X.flash.w).pow(2).add(1)); c.addAssign(c.mul(X.flashC).mul(nd).mul(far).div(lum(c).mul(9).add(1))); }
// ---- the rainbow, in front of everything that lies some way off: 42 degrees round the point opposite the sun, red outside; a second one at 51, faint and turned round; between them the sky is darker, inside brighter
export function bowed(c, dir, dist) { If(X.bow.greaterThan(.001), () => {
  const a = acos(sat(dot(dir, U.sunDir.negate()), -1, 1)).mul(180 / Math.PI).toVar(); If(a.lessThan(56), () => {
    const G3 = (at, w) => exp(a.sub(at).div(w).pow(2).negate()), one = vec3(G3(42.05, .46).add(G3(40.4, .40).mul(.16)), G3(41.55, .42), G3(41.0, .46)), two = vec3(G3(50.5, .8), G3(51.4, .75), G3(52.4, .8)).mul(.30), k = X.bow.mul(lum(U.sunCol)).mul(smoothstep(500, 5000, dist).mul(.8)).mul(smoothstep(-.10, .03, dir.y)), veil = tx(vec3(dir.xz.mul(.6), dir.y.add(.2))).x.mul(.5).add(.75);
    c.mulAssign(float(1).sub(smoothstep(42.4, 43.2, a).mul(smoothstep(51, 49.5, a)).mul(.07).mul(X.bow))); c.addAssign(one.add(two).mul(.020).add(vec3(1, 1, 1).mul(smoothstep(41.4, 38, a)).mul(smoothstep(8, 40, a)).mul(.0022)).mul(k).mul(veil)); }); }); }
// ---- mist: lies in low ground and over water, about as deep as a house is high. The map holds the height of its top and how thick it is, 64 m to a cell round the camera
export function misty(c, dir, dist, ns) { If(X.mist.greaterThan(.001), () => {
  const mp = texture(W.mist), N = PHONE ? 4 : 6, len = dist.min(2200).toVar(), od = float(0).toVar(); Loop({ start: int(0), end: int(N), name: 'mi', type: 'int' }, ({ mi }) => { const a = float(mi).add(ns).div(N), t = len.mul(a).mul(a), p = U.cam.add(dir.mul(t)), m = mp.sample(p.xz.sub(X.mistO).div(MIST * MCELL).add(.5)).level(0), curl = sin(p.x.mul(.021).add(U.time.mul(.05))).mul(sin(p.z.mul(.017).sub(U.time.mul(.04)))).mul(1.2); od.addAssign(smoothstep(1.5, -4.5, p.y.sub(m.x.mul(128).add(230)).add(curl)).mul(m.y).mul(a).mul(len.mul(2 / N))); });
  const T = exp(od.mul(-.0085).mul(X.mist)), s = skyLookup(normalize(vec3(dir.x, max(dir.y, .10), dir.z))), col = mix(s, vec3(lum(s)), .55).mul(1.02).add(U.sunCol.mul(pow(max(dot(dir, U.sunDir), 0), 6)).mul(.012)); c.assign(mix(col, c, T)); }); }

// ================ the clock of the week, and what comes when
export const DAY = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat']; S.day = Q.has('day') ? +Q.get('day') % 7 : Q.has('test') ? 3 : new Date().getDay(); let was = null, nightNo = Math.floor(Date.now() / 864e5);
// lights of the towns: x, z, how far they reach (m)
const TOWNS = [[0, 0, 1900], [-9600, 3300, 1700], [16795, -2772, 1300], [-7150, 12000, 750], [2234, 8205, 450], [8120, 10800, 550], [-14829, 9367, 450], [-2185, -9966, 350]];
const lit = (x, z) => { let a = 0; for (const t of TOWNS) { const d = Math.sqrt((x - t[0]) ** 2 + (z - t[1]) ** 2) / t[2]; a += 1 / (1 + d * d * d); } return clamp(a * 1.25, 0, 1); };
const M3 = new THREE.Matrix3(), V = new THREE.Vector3(), up = (a, b, v) => { const t = clamp((v - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); }, hash = n => { const s = Math.sin(n * 127.1 + 3.7) * 43758.5453; return s - Math.floor(s); };
export const still = () => { const n = Weather.now; return !Weather.storm && U.rain.value < .02 && U.wind.value < 1.15 && U.wet.value < .5 && (n === 'fair' || n === 'clear'); };
// a storm at night has its own dark; ?north=1 for a look at the northern light
const NORTH = Q.has('north'); let metT = 90, met = null, fly = null, show = null, ask1 = false, ask2 = false, wantMist = 0;
export const Heaven = { fly: () => fly, show: () => show, meteor() { metT = 0; }, get night() { return nightNo; }, set night(v) { nightNo = v; } };
export const isNorth = n => NORTH || hash(n * 1.37 + 11) < .035;
export function initHeaven() { const n = new Uint16Array(MIST * MIST * 2), t = W.mist = new THREE.DataTexture(n, MIST, MIST, THREE.RGFormat, THREE.HalfFloatType); t.minFilter = t.magFilter = THREE.LinearFilter; t.needsUpdate = true; }
export function stepHeaven(dt, cam, post, scene, ctx) {
  const t = S.tod, c = cam.position; if (S.dayFix) { was = null; S.dayFix = false; } if (was !== null) { if (t < was - 12) { S.day = (S.day + 1) % 7; nightNo++; } else if (t > was + 12) { S.day = (S.day + 6) % 7; nightNo--; } } was = t;
  const n = U.night.value; if (n > .02) {
    skyTurn(M3, 7.72 + t - 13.48); const e = M3.elements; X.ex.value.set(e[0], e[3], e[6]); X.ey.value.set(e[1], e[4], e[7]); X.ez.value.set(e[2], e[5], e[8]); X.dark.value = 1 - lit(c.x, c.z);
    const nn = t < 12 ? nightNo - 1 : nightNo, dark = up(22.2, 23.2, t < 12 ? t + 24 : t) * (1 - up(26.6, 27.6, t < 12 ? t + 24 : t)); X.north.value = isNorth(nn) && U.cloud.value < .3 ? dark * (.55 + .45 * Math.sin(U.time.value * .031) * Math.sin(U.time.value * .0113 + 1)) * (1 - .6 * (1 - X.dark.value)) : 0;
    if (met) { met.t += dt; const u = met.t / met.T; if (u > 1.25) { met = null; X.met.value.z = 0; } else X.met.value.set(met.L * Math.min(u, 1), Math.max(.02, met.tail * Math.min(1, u * 3) * (u > 1 ? 1 - (u - 1) * 4 : 1)), met.b * Math.min(1, u * 6) * (u > .75 ? Math.max(0, 1 - (u - .75) * 2) : 1) * n, 0); }
    else if (n > .7 && U.cloud.value < .5 && !ctx.off && (metT -= dt) < 0) { metT = 60 + Math.random() * 190; const a = Math.random() * 6.283, y = .35 + Math.random() * .45, b = Math.random() * 6.283, h = Math.sqrt(1 - y * y); V.set(Math.cos(a) * h, y, Math.sin(a) * h); X.metA.value.copy(V); const w = new THREE.Vector3(Math.cos(b), -.5 - Math.random() * .4, Math.sin(b)); w.addScaledVector(V, -w.dot(V)).normalize(); X.metB.value.copy(w); met = { t: 0, T: .45 + Math.random() * .7, L: .16 + Math.random() * .25, tail: .07 + Math.random() * .10, b: .10 + Math.random() ** 3 * .5 }; }
  } else if (X.north.value || X.met.value.z) { X.north.value = X.met.value.z = 0; met = null; }
  // before a clear morning: mist from the last dark hour, thinning until nine; dew a little longer
  const calm = still() ? 1 : 0, m = up(3.6, 5.2, t) * (1 - up(6.6, 9.3, t)), rate = dt * .02 * (S.fastWeather ? 60 : 1); wantMist = m * calm; X.dew.value += clamp(up(2.5, 4.5, t) * (1 - up(8, 10.3, t)) * calm - X.dew.value, -rate, rate); if (wantMist > 0 || X.mist.value > 0) { if (lowGround(c) || X.mist.value > 0) X.mist.value += clamp(wantMist - X.mist.value, -rate, rate); if (X.mist.value < .0005) X.mist.value = 0; } else map0 = null;
  // fireflies and fireworks are fetched when their hour comes
  if (ctx.off) return; const flies = t > 20.9 || t < 2 ? 1 : 0; if (flies && still() && !fly && !ask1) { ask1 = true; import('./fireflies.js').then(m => m.init(post)).then(m => { fly = m; }, e => console.error('fireflies', e)); } fly?.step(dt, cam, t);
  const sat = S.day === 6 && t > 21.4 || S.day === 0 && t < 1.6, near = (c.x + 575) ** 2 + (c.z + 985) ** 2 < 9500 ** 2; if (sat && near && !show && !ask2) { ask2 = true; import('./fireworks.js').then(m => m.init(post)).then(m => { show = m; }, e => console.error('fireworks', e)); } ctx.sat = sat; ctx.night = nightNo; show?.step(dt, cam, t, ctx);
}
// ---- which ground is low: each cell against the lowest place 300 m round it and the mean of 1.5 km. Worked out a few rows a picture, then sent at once
let map0 = null; const RAW = new Float32Array(MIST * MIST), LOWS = new Float32Array(MIST * MIST), TMP = new Float32Array(MIST * MIST);
function lowGround(c) {
  const gx = Math.round(c.x / MCELL / 6) * 6 * MCELL, gz = Math.round(c.z / MCELL / 6) * 6 * MCELL; if (map0 && (map0.row >= MIST + 40) && Math.abs(gx - map0.x) < MCELL * 7 && Math.abs(gz - map0.z) < MCELL * 7) return true;
  if (!map0 || map0.row >= MIST + 40) map0 = { x: gx, z: gz, row: 0, first: !map0 }; const o = map0, half = MIST / 2; for (let k = 0; k < (o.first ? 12 : 3); k++) {
    if (o.row < MIST) { const j = o.row++; for (let i = 0; i < MIST; i++) RAW[j * MIST + i] = height(o.x + (i - half + .5) * MCELL, o.z + (j - half + .5) * MCELL); continue; }
    if (o.row === MIST) { const R = 4; for (let j = 0; j < MIST; j++) for (let i = 0; i < MIST; i++) { let v = 1e9; for (let a = Math.max(0, i - R); a <= Math.min(MIST - 1, i + R); a++) v = Math.min(v, RAW[j * MIST + a]); TMP[j * MIST + i] = v; } o.row++; return false; }
    if (o.row === MIST + 1) { const R = 4; for (let j = 0; j < MIST; j++) for (let i = 0; i < MIST; i++) { let v = 1e9; for (let a = Math.max(0, j - R); a <= Math.min(MIST - 1, j + R); a++) v = Math.min(v, TMP[a * MIST + i]); LOWS[j * MIST + i] = v; } o.row++; return false; }
    if (o.row === MIST + 2) { blur(LOWS, 2); TMP.set(RAW); blur(TMP, 11); const d = W.mist.image.data, H = THREE.DataUtils.toHalfFloat; for (let k2 = 0; k2 < MIST * MIST; k2++) { const deep = TMP[k2] - LOWS[k2]; d[k2 * 2] = H((LOWS[k2] + 5 + Math.min(4, deep * .15) - 230) / 128); d[k2 * 2 + 1] = H(clamp((deep - 4) / 9, 0, 1)); } X.mistO.value.set(o.x, o.z); W.mist.needsUpdate = true; o.row = 1e6; return true; }
  } return false;
}
const B1 = new Float32Array(MIST); function blur(a, R) { for (let ax = 0; ax < 2; ax++) for (let l = 0; l < MIST; l++) { const at = i => ax ? i * MIST + l : l * MIST + i; for (let i = 0; i < MIST; i++) B1[i] = a[at(i)]; for (let i = 0; i < MIST; i++) { let s = 0, n = 0; for (let k = Math.max(0, i - R); k <= Math.min(MIST - 1, i + R); k++) { s += B1[k]; n++; } a[at(i)] = s / n; } } }
