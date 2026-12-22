// Picture quality: Auto, Low, Medium, High, Ultra. All but the shadow map size changes while the game runs; that is taken at the start (a new size would leave the old map in use for a frame: errors, black picture).
// So Auto remembers the level it found for the next start.
// Auto times a few frames behind the loading screen to choose a level, then meter.js steps down the same ladder if the frame rate does not hold.
import { U, S, Q, PHONE, LEAN, ANDROID, FRAIL } from './core.js';
// scale: share of the output size that is drawn, out: most output pixels, plant and thick: range and density of grass and flowers, tree: distance at which trees get simpler, wood: how many of the far trees are drawn,
// shadow: pixels of a shadow map, turns: frames between redraws of the four shadow layers, ao: contact shade slices, blur: motion blur, cars: traffic near you, home: range of hand-made detail, det: how far off window frames, trim and fences are drawn (m), side: range of kerbs, sidewalks and road paint
const PX = (w, h) => w * h, ALL = {
  low: { n: 'Low', scale: .54, out: PX(1360, 850), plant: .45, thick: .55, tree: .5, wood: .16, shadow: 1024, turns: [1, 2, 5, 10], ao: 0, blur: 0, cars: 45, home: .55, det: 420, side: .5 },
  medium: { n: 'Medium', scale: .6, out: PX(1920, 1200), plant: .7, thick: .8, tree: .72, wood: .4, shadow: 1024, turns: [1, 1, 4, 8], ao: 1, blur: 1, cars: 70, home: .8, det: 600, side: .7 },
  high: { n: 'High', scale: .67, out: PX(2560, 1600), plant: 1, thick: 1, tree: 1, wood: .8, shadow: 2048, turns: [1, 1, 3, 6], ao: 1, blur: 1, cars: 90, home: 1, det: 900, side: 1 },
  ultra: { n: 'Ultra', scale: .85, out: PX(3456, 2234), plant: 1, thick: 1, tree: 1.35, wood: 1, shadow: 3072, turns: [1, 1, 2, 4], ao: 1, blur: 1, cars: 110, home: 1.5, det: 900, side: 1 },
};
const FONE = { low: { ...ALL.low, scale: .5, out: PX(1311, 603), plant: .65, thick: .6, tree: .6, wood: .1, home: .6, det: 300, side: .32, turns: [1, 3, 6, 12], glow: 2 }, medium: { ...ALL.medium, scale: .6, out: PX(1520, 700), plant: .85, thick: .8, tree: .75, wood: .16, turns: [1, 2, 4, 8], ao: 0, blur: 0, cars: 45, det: 380, side: .38 }, high: { ...ALL.high, scale: .7, out: PX(1748, 804), tree: .9, wood: .25, shadow: 1024, turns: [1, 2, 4, 8], blur: 0, cars: 45, det: 460, side: .45 } };
if (LEAN) { Object.assign(FONE.high, { out: FONE.medium.out, det: 340, side: .36, home: .8 }); Object.assign(FONE.medium, { det: 320, side: .34 }); for (const k in FONE) FONE[k].shadow = 768; }
const T = PHONE ? FONE : ALL, KEY = 'hanover-quality', NAMES = ['auto', ...Object.keys(T)];
// what Auto walks down, best first: a level, or a level with a smaller picture
export const LADDER = PHONE ? [['high'], ['high', .6, 1], ['medium'], ['medium', .54, .85], ['low'], ['low', .45, .9], ...(LEAN || ANDROID || !PHONE ? [['medium', 0, 1, 30]] : [])] : [['ultra'], ['high'], ['high', .6, .77], ['medium'], ['medium', .54, .8], ['low'], ['low', .5, .75], ['low', .5, .5], ...(LEAN || ANDROID || !PHONE ? [['low', 0, 1, 30]] : [])];
let want = Q.get('quality'); if (!NAMES.includes(want)) try { want = localStorage.getItem(KEY); } catch { /* private mode */ } if (!NAMES.includes(want)) want = 'auto';
export const QL = { ...T.high, want, rung: PHONE ? 0 : 1, changed: null };
// cap: pictures a second. The last step for a phone that cannot hold 60 at Low: a steady 30 and a better picture
export function apply(level, scale, out = 1, cap = 0) { const t = T[level]; Object.assign(QL, { glow: 1 }, t, { level, cap }); QL.scale = scale || t.scale; QL.out = t.out * out; U.plant.value = t.plant; U.thick.value = t.thick; U.wood.value = t.wood; QL.changed?.(); }
export const rung = k => { QL.rung = k; apply(...LADDER[k]); };
export function choose(w) { QL.want = w; try { localStorage.setItem(KEY, w); } catch { /* private mode */ } if (w === 'auto') { rung(QL.best ?? (PHONE ? 0 : 1)); QL.again?.(); } else apply(w); }
export const next = () => choose(NAMES[(NAMES.indexOf(QL.want) + 1) % NAMES.length]);
export const title = () => QL.want === 'auto' ? `Auto (${T[QL.level].n}${QL.cap ? ', 30 a second' : ''})` : T[QL.want].n;
export function first() { if (!PHONE && QL.want === 'auto') try { const k = +localStorage.getItem(KEY + '-found'); if (k > 0 && k < LADDER.length) QL.rung = k; } catch { /* private mode */ } if (QL.want === 'auto' || !T[QL.want]) { QL.want = 'auto'; rung(QL.rung); } else apply(QL.want); }
// Older phones, and Androids of every kind: try the levels behind the loading screen, best first, and keep the first that holds 60 pictures a second. frame() gives the time of one. An iPhone with more memory starts at High as ever
export const TRIES = Q.has('tries') || (LEAN || ANDROID) && !Q.has('test') && !Q.has('fixed');
export async function tryLevels(frame) { if (QL.want !== 'auto') return; const got = []; for (let k = FRAIL ? 4 : 0; k < LADDER.length; k++) { rung(k); const t = []; for (let i = 0; i < 10; i++) t.push(await frame()); t.splice(0, 3); const ms = t.sort((a, b) => a - b)[3]; got.push(ms); if (ms < (QL.cap ? 28 : 14.5)) break; } QL.best = QL.rung; return got; }
// ms: time for one whole frame at High in the busiest view, waiting for the graphics chip; script: the part of it that is JavaScript
export function judge(ms, script) { if (QL.want !== 'auto' || PHONE) return; const t = Math.max(ms, script * 1.35), k = t < 6.5 && devicePixelRatio * innerWidth > 1900 ? 0 : t < 15 ? 1 : t < 20 ? 2 : t < 28 ? 3 : t < 38 ? 4 : t < 55 ? 5 : t < 85 ? 6 : 7; QL.best = k; try { localStorage.setItem(KEY + '-found', k); } catch { /* private mode */ } rung(k); }
