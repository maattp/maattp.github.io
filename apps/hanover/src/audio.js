// Nothing here is a recording: engine loops are built firing by firing (tools/hanover/build_engines.py), all the rest stroke by stroke and stone by stone (build_sounds.py, sound/world.bin).
// Plain noise is never played as it is: through a phone's speaker it is a hiss or a scratch.
import { U, clamp, gz } from './core.js'; import { ENGINE, REV } from './engines.js'; import { klass, crop, height } from './ground.js'; import { roadAt } from './roads.js'; import { laneAt } from './farmlanes.js';
let A = null; const N = () => A.createGain(), noise = () => { const b = A.createBuffer(1, A.sampleRate * 3, A.sampleRate), d = b.getChannelData(0); for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1; return b; };
// engine loops made by tools/hanover/build_engines.py: neighbouring speeds are blended, each played a little faster or slower
const bank = {}; const kind = k => bank[k] ||= { L: null, ready: gz('sound/' + k + '.bin').then(z => { const d = new DataView(z), n = d.getUint32(0, true); let o = 4 + n * 8; bank[k].L = Array.from({ length: n }, (_, i) => { const rpm = d.getFloat32(4 + i * 8, true), m = d.getUint32(8 + i * 8, true), b = A.createBuffer(1, m, 24000), c = b.getChannelData(0); for (let j = 0; j < m; j++, o += 2) c[j] = d.getInt16(o, true) / 32768; return { rpm, b }; }); }).catch(e => console.error('engine sound', k, e)) };
class Engine {
  constructor(out) { this.f = A.createBiquadFilter(); this.f.type = 'lowpass'; this.f.Q.value = .4; this.g = N(); this.g.gain.value = 0; this.pan = A.createStereoPanner(); this.f.connect(this.g).connect(this.pan).connect(out); this.v = []; }
  type(k) { if (k !== this.k) { this.k = k; for (const v of this.v) { v.g.gain.setTargetAtTime(0, A.currentTime, .03); v.s.stop(A.currentTime + .25); } this.v = []; } const L = kind(k).L; if (L && !this.v.length) this.v = L.map(({ rpm, b }) => { const s = A.createBufferSource(), g = N(); s.buffer = b; s.loop = true; g.gain.value = 0; s.connect(g).connect(this.f); s.start(0, Math.random() * b.duration); return { s, g, rpm }; }); }
  set(rpm, load, vol, pan = 0, open = 1) {
    const t = A.currentTime, V = this.v, n = V.length; if (n) { let i = 0; while (i < n - 2 && rpm > V[i + 1].rpm) i++; const u = clamp(Math.log(Math.max(rpm, 1) / V[i].rpm) / Math.log(V[i + 1].rpm / V[i].rpm), 0, 1); V.forEach((v, j) => { v.g.gain.setTargetAtTime(j === i ? Math.cos(u * Math.PI / 2) : j === i + 1 ? Math.sin(u * Math.PI / 2) : 0, t, .04); v.s.playbackRate.setTargetAtTime(clamp(rpm / v.rpm, .5, 2), t, .04); }); }
    this.f.frequency.setTargetAtTime((700 + load * 6500) * open, t, .07); this.g.gain.setTargetAtTime(n ? vol : 0, t, .07); this.pan.pan.setTargetAtTime(clamp(pan, -1, 1), t, .06);
  }
}
let S = null; const B = {}, any = k => B[k + (Math.random() * COUNT[k] | 0)], COUNT = { step: 4, stepgrass: 4, stepgravel: 4, stepwater: 4, bump: 4, crash: 3, robin: 3, chickadee: 2, sparrow: 2, crow: 2 };
const LOOPS = { asphalt: 1, soil: 1, grass: 1, crop: 1, gravel: 1, spray: 1, squeal: 1, wind: 1, rain: 0, roof: 0, leaves: 0, crickets: 0, horn: 0 };      // 1: heard through the body of the car when inside
// An iPhone that has been to the home screen and back may say the sound is running while nothing is heard, or its clock stands still, and asking it to resume changes nothing.
// So after the page has been hidden, or the clock has stopped, the first real touch throws the whole output away and builds a new one. The samples are kept.
let born = 0, stale = false, clock = -1, since = 0;
export const doubt = () => { if (A) stale = true; };
export const sound = () => audible() && !stale;
export function startAudio(touch = false) {
  if (A && !(touch && (stale || A.state === 'closed' || A.state !== 'running' && performance.now() - born > 2500))) { if (A.state !== 'closed') A.resume().catch(() => {}); return; }
  if (A) { const old = A; A = null; S = null; if (old.state !== 'closed') old.close().catch(() => {}); } stale = false; clock = -1; since = born = performance.now(); lastHit = lastBump = hold = 0; A = new AudioContext(); A.resume().catch(() => {}); const lim = A.createDynamicsCompressor(), out = N(), car = A.createBiquadFilter(); lim.threshold.value = -14; lim.ratio.value = 5; lim.attack.value = .004; lim.release.value = .18; out.gain.value = .75; out.connect(lim).connect(A.destination); car.type = 'lowpass'; car.frequency.value = 9000; car.Q.value = .3; car.connect(out);
  S = { out, car, b: noise(), own: new Engine(out), near: [0, 1, 2, 3].map(() => new Engine(out)), L: {}, next: 1, load: [0, 0, 0, 0], quiet: 0 };
  if (B.pass) return loops(); if (asked) return; asked = true; gz('sound/world.bin').then(z => { const n = new DataView(z).getUint32(0, true), J = JSON.parse(new TextDecoder().decode(new Uint8Array(z, 4, n))), I = new Int16Array(z, 4 + n); for (const k in J) { const [o, m, loop] = J[k], b = A.createBuffer(1, m, 24000), c = b.getChannelData(0); for (let i = 0; i < m; i++) c[i] = I[o + i] / 32768; B[k] = b; if (loop && k in LOOPS) RING.push(k); } loops(); }).catch(e => { asked = false; console.error('sounds', e); });
}
let asked = false; const RING = [], loops = () => { for (const k of RING) S.L[k] = start(B[k], LOOPS[k] ? S.car : S.out); for (const e of S.near) e.tyre = start(B.pass, e.pan); };
const start = (b, to) => { const s = A.createBufferSource(), g = N(); s.buffer = b; s.loop = true; g.gain.value = 0; s.connect(g).connect(to); s.start(0, Math.random() * b.duration); return { s, g }; };
const play = (b, vol, { pan = 0, rate = 1, at = 0, dark = 0, to = S.out } = {}) => { if (!b || vol < .003) return; const s = A.createBufferSource(), g = N(), p = A.createStereoPanner(); s.buffer = b; s.playbackRate.value = rate; g.gain.value = vol; p.pan.value = pan; let h = s; if (dark) { const f = A.createBiquadFilter(); f.type = 'lowpass'; f.frequency.value = dark; h = s.connect(f); } h.connect(g).connect(p).connect(to); s.start(A.currentTime + at); };
export const audible = () => A?.state === 'running';
export const muted = v => { if (S) S.out.gain.value = v ? 0 : .75; };
// automatic door: a motor and a rush of air
export function swish(open) { if (!A || A.state !== 'running') return; const s = A.createBufferSource(), f = A.createBiquadFilter(), g = N(), t = A.currentTime; s.buffer = S.b; f.type = 'bandpass'; f.Q.value = 1.4; f.frequency.setValueAtTime(open ? 420 : 760, t); f.frequency.exponentialRampToValueAtTime(open ? 900 : 380, t + .7); g.gain.setValueAtTime(.001, t); g.gain.exponentialRampToValueAtTime(.09, t + .12); g.gain.exponentialRampToValueAtTime(.001, t + .85); s.connect(f).connect(g).connect(S.out); s.start(t, Math.random() * 2, .9); }
// What is under a wheel or a foot: 0 hard, 1 gravel, 2 grass, 3 standing crop, 4 bare or cut field, 5 forest floor
const soft = (x, z) => { const c = crop(x, z), k = klass(x, z); return c ? c === 4 || c === 6 ? 4 : 3 : k === 10 || k === 13 ? 5 : 2; };
const foot = P => { const x = P.pos.x, z = P.pos.z; if (P.indoor) return 0; const l = laneAt(x, z, .3), r = roadAt(x, z, e => e.c < 6, .6); if (l) return l.m === 1 || l.m === 2 ? 0 : 1; if (r) return r.e.g ? 1 : 0; return P.pos.y > height(x, z) + .05 ? 0 : soft(x, z); };
const MIX = [{ asphalt: 1 }, { gravel: 1, soil: .45 }, { grass: 1, soil: .8 }, { crop: 1, soil: .8 }, { grass: .4, soil: 1 }, { grass: .55, soil: .9 }], GROUND = ['asphalt', 'gravel', 'grass', 'crop', 'soil'];
const SONG = [['robin', 5, 0], ['sparrow', 4, 0], ['chickadee', 3, 0], ['crow', 2, 1], ['dove', 2, 0], ['jay', 1.5, 0], ['blackbird', 3, 1]];
let stp = 0, lastHit = 0, lastBump = 0, was = null, hold = 0, blink = 0;
export function stepAudio(dt, P, Tr, cam) {
  if (!A || A.state !== 'running' || !S.L.asphalt) return; { const n = performance.now(); if (A.currentTime !== clock) { clock = A.currentTime; since = n; } else if (n - since > 1500) stale = true; }
  const t = A.currentTime, c = P.car, L = S.L, to = (k, v, tc = .1) => L[k].g.gain.setTargetAtTime(v, t, tc), rate = (k, v) => L[k].s.playbackRate.setTargetAtTime(v, t, .12), sp = P.v.length(), inside = !!c && !c.quad && P.view > 0, open = !!c?.quad || !!c?.bike || !!c?.plane, kind_ = c && (ENGINE[c.h.n] || 'four');
  S.car.frequency.setTargetAtTime(inside ? 1100 : 9000, t, .15);
  if (c !== was) { if (c && !open) { play(B.dooropen, .35); play(B.doorshut, .6, { at: .5 }); if (!P.ran && kind_ !== 'electric') { play(B.starter, .55, { at: .8, rate: kind_ === 'diesel' ? .8 : 1 }); hold = t + 1.75; } } else if (!c && was && !was.quad && !was.bike) play(B.doorshut, .55, { at: .1 }); was = c; S.load.fill(0); }
  if (c) {
    const ld = c.plane ? c.power : c.load; if (hold && (t > hold || sp > 1.5)) hold = 0;
    if (kind_ === 'electric') S.own.set(0, 0, 0); else { S.own.type(kind_); S.own.set(c.rpm, ld, hold ? 0 : (c.jet ? .42 + ld * .85 : c.plane ? .5 + ld * .9 : (kind_ === 'muscle' ? .62 : kind_ === 'diesel' ? .6 : .42) * (.55 + ld * .75)) * (inside ? .75 : 1), 0, inside && !c.plane ? .45 : 1); }
    if (c.hit > 1.2 && t - lastHit > .18) { if (c.hit > 3) play(any('crash'), Math.min(1.2, c.hit * .11), { rate: .85 + Math.random() * .3 }); play(any('bump'), Math.min(1, c.hit * .16)); lastHit = t; }
    // the springs: a wheel that suddenly carries much more or less than before
    let b = 0; c.W.forEach((w, i) => { b = Math.max(b, Math.abs(w.n - S.load[i]) / (c.s.m * 2.45)); S.load[i] = w.n; }); if (b > .75 && sp > 1.5 && t - lastBump > .11) { play(any('bump'), Math.min(.6, (b - .55) * .22), { rate: .85 + Math.random() * .35 + (c.quad ? .3 : 0), to: S.car }); lastBump = t; }
    const n = Math.floor(U.time.value * 1.45 * 2); if (P.sig && n !== blink) play(n & 1 ? B.tick : B.tock, inside ? .2 : .09); blink = n;
  } else S.own.g.gain.setTargetAtTime(0, t, .15);
  // tyres
  const gnd = c && c.on ? Math.min(1, c.on / 2) : 0, f = c?.surf === 2 ? soft(c.p.x, c.p.z) : c?.surf || 0, M = MIX[f], v = clamp(sp / 24, 0, 1.25), slip = c ? clamp(c.slip * .8, 0, 1) * clamp(sp / 5, 0, 1) : 0, loud = f ? .75 : .62;
  for (const k of GROUND) { to(k, gnd * (M[k] || 0) * loud * (v ** .75 + (f ? slip * .35 : 0)) * (k === 'gravel' ? .8 : 1), .13); rate(k, .62 + .55 * v + slip * .1); }
  const wet = U.wet.value; to('spray', gnd * (f ? .25 : 1) * wet * v * v * .8); rate('spray', .8 + .3 * v); to('squeal', gnd && !f ? slip * .55 * (1 - wet * .7) : 0, .05); rate('squeal', .84 + slip * .16 + v * .12); to('wind', clamp(sp / 60, 0, 1.3) ** 1.7 * (open ? 1.1 : .62)); rate('wind', .7 + sp / 110); to('horn', c && P.honk ? .55 : 0, .012); if (c) L.horn.s.playbackRate.value = kind_ === 'diesel' ? .62 : c.s.m > 1900 ? .88 : 1.04;
  // the four nearest vehicles: engine and tyres
  const Q = []; for (const d of Tr.cars) if (!d.crash) { const q = d.b.pos.distanceTo(cam.position); if (q < 110) Q.push([q, d]); } Q.sort((a, b) => a[0] - b[0]); const e = cam.matrixWorld.elements;
  S.near.forEach((n, i) => {
    const x = Q[i]; if (!x) { n.tyre.g.gain.setTargetAtTime(0, t, .2); return n.g.gain.setTargetAtTime(0, t, .2); }
    const [q, d] = x, k = ENGINE[d.name] || 'four', [id, red] = REV[k], dx = d.b.pos.x - cam.position.x, dz = d.b.pos.z - cam.position.z, cl = d.prevQ == null ? 0 : (d.prevQ - q) / Math.max(dt, .001); d.prevQ = q; const near = 1 / (1 + q * q / 160) * (c ? inside ? .3 : .5 : 1), dop = 1 + clamp(cl, -30, 30) / 340; n.tyre.g.gain.setTargetAtTime(near * clamp(d.v / 16, 0, 1.4) ** 1.3 * (d.big ? 1.1 : .8), t, .09); n.tyre.s.playbackRate.setTargetAtTime((.75 + d.v / 60) * dop, t, .09); const pan = (dx * e[0] + dz * e[2]) / Math.max(q, 1);
    if (k === 'electric') { n.pan.pan.setTargetAtTime(clamp(pan, -1, 1), t, .06); return n.g.gain.setTargetAtTime(0, t, .1); } n.type(k); const gear = [0, 5, 10, 16, 23, 60].findIndex(v => d.v < v), lo = [0, 5, 10, 16, 23][Math.max(0, gear - 1)], top = [5, 10, 16, 23, 34][Math.max(0, gear - 1)], u = clamp(d.a / 2, 0, 1); d.rv = (d.rv || id) + (id + (red - id) * (d.v < .3 ? 0 : .12 + .3 * clamp((d.v - lo) / (top - lo), 0, 1) + u * .1) - (d.rv || id)) * Math.min(1, dt * 5);
    n.set(d.rv * dop, .15 + u * .5, .34 * (.45 + u * .5 + d.v / 60) * near * (d.big ? 1.7 : 1), pan, .8);
  });
  // weather and animals
  const alt = c?.plane && c.on < 2 ? 0 : 1, night = U.night.value, rain = U.rain.value, quiet = P.indoor ? .06 : c ? inside ? .1 : .4 / (1 + sp / 8) : 1; to('rain', rain * (P.indoor ? .1 : inside ? .12 : .6) * alt, .4); to('roof', rain * (inside ? .6 : P.indoor ? .3 : .05), .4); to('leaves', .22 * alt * quiet, .5); to('crickets', night > .5 && rain < .3 ? .16 * alt * quiet : 0, .6);
  S.next -= dt; if (S.next < 0) { S.next = 1.2 + Math.random() * 6; if (night < .4 && alt && rain < .3 && !P.indoor) { const far = Math.random(), town = Math.abs(cam.position.x) < 2600 && Math.abs(cam.position.z) < 1100, W = SONG.map(s => s[1] * (s[2] && town ? .3 : 1)); let r = Math.random() * W.reduce((a, b) => a + b, 0), i = 0; while ((r -= W[i]) > 0 && i < W.length - 1) i++; const k = SONG[i][0]; play(COUNT[k] ? any(k) : B[k], quiet * (.2 - .15 * far), { pan: Math.random() * 1.6 - .8, rate: .94 + Math.random() * .12, dark: 6500 - 4300 * far }); } }
  // steps
  if (!c && P.step > .5) { stp += P.step * dt; if (stp > (P.swim ? 1.3 : P.step > 4 ? 1.35 : .78)) { stp = 0; const f = P.wade > .04 ? -1 : foot(P), run = P.step > 4 ? 1.35 : 1; play(any(f < 0 ? 'stepwater' : f === 0 ? 'step' : f === 1 ? 'stepgravel' : 'stepgrass'), (f < 0 ? .5 : f ? .42 : .3) * run * (.8 + Math.random() * .3), { rate: .92 + Math.random() * .16 }); } }
}
