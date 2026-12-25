// The fish of the Saugeen and how one fights. Plain numbers and sums, no imports: fishing.js plays them, fishmesh.js draws them, tools/hanover/fish.mjs runs hundreds of fights in node.
// Who lives here: Fisheries and Oceans Canada's netting of the Saugeen in 2005 and 2006 (Manuscript Report 2911) found rock bass, smallmouth and largemouth bass, pike, carp, white sucker and, in the Rocky Saugeen and the headwaters,
// brook trout; Ontario's fishing rules name rainbow and brown trout and Pacific salmon in the Saugeen up to the dam at Walkerton and beyond.
// len: [smallest, usual, longest] cm; k: kg for a fish one metre long; f: how hard it pulls for its weight; j: how gladly it jumps
export const KINDS = [
  { id: 'smallmouth', n: 'Smallmouth bass', len: [18, 31, 53], k: 15.5, f: 1.25, j: .6 },
  { id: 'rockbass', n: 'Rock bass', len: [12, 18, 29], k: 20, f: .8, j: 0 },
  { id: 'brown', n: 'Brown trout', len: [18, 33, 72], k: 10.8, f: 1.05, j: .25 },
  { id: 'rainbow', n: 'Rainbow trout', len: [20, 38, 60], k: 10.8, f: 1.2, j: .65 },
  { id: 'steelhead', n: 'Steelhead', len: [55, 68, 88], k: 10.6, f: 1.25, j: .7 },
  { id: 'chinook', n: 'Chinook salmon', len: [65, 84, 108], k: 12.6, f: 1.2, j: .3 },
  { id: 'brook', n: 'Brook trout', len: [14, 22, 42], k: 11, f: 1, j: .1 },
  { id: 'pike', n: 'Northern pike', len: [42, 61, 104], k: 6.8, f: 1.05, j: .2 },
  { id: 'largemouth', n: 'Largemouth bass', len: [20, 32, 52], k: 16, f: 1.05, j: .55 },
  { id: 'carp', n: 'Common carp', len: [38, 60, 90], k: 16, f: 1.15, j: 0 },
  { id: 'sucker', n: 'White sucker', len: [25, 39, 55], k: 11.5, f: .8, j: 0 },
  { id: 'boot', n: 'An old boot', len: [30, 30, 30], k: 33, f: .3, j: 0, thing: true }];
export const KIND = Object.fromEntries(KINDS.map(k => [k.id, k]));
// How cold a water stays in summer, 0 to 1: the spring-fed upper rivers are trout water, the main river warms on its way down
const COLD = { 'Rocky Saugeen': 1, Styx: .95, 'Beatty Saugeen': .9, 'Camp Creek': .9, 'South Saugeen': .4, 'Meux Creek': .6, 'Carrick Creek': .6, 'Otter Creek': .35, creek: .6, lake: 0, pond: 0 };
export const cold = (r, x) => r === 'Saugeen' ? Math.max(.12, Math.min(.85, .12 + (x + 9000) / 26000)) : COLD[r] ?? .3;
// w: { r: river, x, deep: metres, flow: 0 to 1, dam: metres to a dam, month: 0 to 11 }. How likely each kind is there
export function chances(w) {
  const c = cold(w.r, w.x), still = w.r === 'lake' || w.r === 'pond', run = !still && w.r !== 'creek', slow = still ? 1 : 1 - w.flow, big = w.deep > 1.1 ? 1 : .35, pool = w.dam < 160 ? 2 : 1, up = w.x > -9100 ? .45 : 1, m = w.month, fall = m > 7 && m < 11, cool = m > 8 || m < 5;
  return { smallmouth: (still ? 1 : 3.2) * (1 - c * .95) * (.5 + big * .5), rockbass: 2 * (1 - c * .8), brown: still ? 0 : 2.6 * c * (.5 + w.flow * .5) + .25, rainbow: still ? 0 : .3 + 1.3 * c * (.5 + w.flow * .5), steelhead: run ? .34 * big * pool * up * (cool ? 2 : .7) : 0, chinook: run ? .26 * big * pool * up * (fall ? 3.5 : .6) : 0,
    brook: still ? 0 : c > .75 ? 2.6 * c : 0, pike: (still ? 2 : .25 + 1.1 * slow) * big * (1 - c * .8), largemouth: still ? 2.4 : 0, carp: (still ? .8 : .15 + .7 * slow) * big * (1 - c), sucker: still ? .4 : .9, boot: .16 };
}
export function choose(w, rnd = Math.random) {
  const c = chances(w); let s = 0; for (const k in c) s += c[k]; let r = rnd() * s, id = 'smallmouth'; for (const k in c) if ((r -= c[k]) <= 0) { id = k; break; }
  return catchOf(id, rnd);
}
// one fish: most are of the usual size, one in twenty-five is one to talk about
export function catchOf(id, rnd = Math.random) {
  const k = KIND[id], [a, b, z] = k.len; let L; if (rnd() < .04) L = b + (z - b) * (.55 + .45 * rnd()); else { const g = (rnd() + rnd() + rnd()) / 1.5 - 1; L = g < 0 ? b + (b - a) * g : b + (z - b) * g * .62; }
  if (k.thing) L = b; const cm = Math.round(L), kg = k.thing ? .9 : k.k * (L / 100) ** 3 * (.9 + .2 * rnd()); return { k, cm, kg, seed: rnd() };
}
export const weigh = kg => kg < 1 ? Math.round(kg * 100) * 10 + ' g' : kg.toFixed(1) + ' kg';
// ---- the fight. d: metres to the angler; T: load on the line, 1 is as much as it holds; st: what strength the fish has left; mode: rest, run or jump
export function hooked(c, d, rnd = Math.random) { const pull = c.k.thing ? .12 : Math.min(.92, (.20 + .24 * Math.log(1 + c.kg * 1.7)) * c.k.f); return { c, d, pull, T: .35, st: c.k.thing ? .1 : 1, mode: 'run', t: .9 + rnd() * .5, side: rnd() < .5 ? -1 : 1, over: 0, slack: 0, v: 0, wait: 0, time: 0 }; }
// reel: the player winds in. Returns what happened: '', 'run', 'jump', 'snap' (the line broke), 'off' (the hook came out)
export function fight(f, dt, reel, rnd = Math.random) {
  const P = f.pull, thing = f.c.k.thing; f.time += dt; f.t -= dt; let e = '';
  if (f.t <= 0) {
    if (f.mode !== 'rest' || thing || f.d > 38) { f.mode = 'rest'; f.t = (1.3 + rnd() * 1.5) * (1.5 - .5 * f.st); if (thing) f.t = 99; }
    else { f.mode = 'run'; f.t = (.8 + rnd() * 1.3) * (.45 + .55 * f.st) * (.7 + P * .6); if (rnd() < .55) f.side = -f.side; e = 'run'; if (rnd() < f.c.k.j * (.35 + .65 * f.st)) { f.mode = 'jump'; f.t = .55 + .25 * P; e = 'jump'; if (reel) f.T += .28; } }
  }
  const run = f.mode === 'run', go = .4 + .6 * f.st, want = run ? reel ? (.62 + P * .72) * (.55 + .45 * f.st) : .22 + P * .34 : f.mode === 'jump' ? reel ? .5 + P * .6 : .14 : reel ? .34 + P * .30 : .11;
  f.T += (want - f.T) * (1 - Math.exp(-dt * (want > f.T ? 2.1 : 4.5)));
  f.v = run ? (1.1 + P * 2.3) * go * (reel ? .22 : 1) : f.mode === 'jump' ? .4 : reel ? -(1.75 - f.T * .8) : .12 * f.st; if (f.d > 42 && f.v > 0) f.v = 0; f.d = Math.max(0, f.d + f.v * dt);
  f.st = Math.max(.12, f.st - dt * f.T * .125 / (.34 + P * 1.25));
  f.over = f.T >= 1 ? f.over + dt : Math.max(0, f.over - dt * 2); if (f.over > .45) return 'snap';
  f.slack = f.T < .16 && !reel ? f.slack + dt : 0; if (f.slack > 4.5 && rnd() < dt * .16) return 'off';
  return e;
}
