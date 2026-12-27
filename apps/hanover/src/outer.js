// The hand-made buildings of the towns away from Hanover, as fine as Hanover's own but only held while you are there. Loading runs every one of them once for its walls, roofs and signs (the
// sign sheet is painted for good); its windows, trim, shop rooms, glass and sign boards are made again, a little each frame, for the 512 m squares near the camera, and let go behind you.
//   OUTER.add('WD') before the kit builds: every block() and it() in frame WD, and in its turned twin WDq, is held that way. What a block's or an item's function does must depend on nothing but its frame
import { PHONE } from './core.js';
import { QL } from './quality.js';
import { Feed, retire } from './fast.js';
import { pieces } from './chunks.js';
import { into, NIL } from './facade.js';
export const OUTER = new Set(), outer = f => OUTER.has(f) || f.at(-1) === 'q' && OUTER.has(f.slice(0, -1));
const CH = 512, IN = PHONE ? 130 : 350, OUT = PHONE ? 220 : 600, T = new Map(), KIT = {}, FREE = []; let left = [], last = null, hurry = false, held = false, show, Buf, square, city;
class Sink { constructor() { this.nv = this.ni = 0; } cell() {} room() {} v() { return 0; } t() {} quad() {} tri() {} poly() {} box() {} bar() {} even() {} }
const NONE = new Sink(), keepLen = L => { const n = L.map(a => a.length); return () => L.forEach((a, i) => { a.length = n[i]; }); };
// one building or item: job(B, D) puts walls and roofs into B and the rest into D. lists: what it adds to besides, which must not grow the second time
export function twice(x, z, B, job, lists) { const rects = []; into(NIL, rects, null); job(B, NONE); into(null); const k = Math.floor(x / CH) * 1000 + Math.floor(z / CH); let t = T.get(k); if (!t) T.set(k, t = { x: Math.floor(x / CH) * CH + CH / 2, z: Math.floor(z / CH) * CH + CH / 2, jobs: [], state: 0, n: 0, D: null, X: null, feed: null, made: null }); t.jobs.push({ x, z, job, rects, lists }); }
export function outerCity(g, s, B, sq) { city = g; show = s; Buf = B; square = sq; } export const outerShops = (g, make) => { KIT.g = g; KIT.make = make; };
const away = (t, p, up) => Math.hypot(Math.max(0, Math.abs(p.x - t.x) - CH / 2), Math.max(0, Math.abs(p.z - t.z) - CH / 2), up);
function drop(t) { if (t.feed) retire(t.feed.g); for (const o of t.made || []) { o.parent?.remove(o); retire(o.geometry); left.push(o); } if (t.D) { t.D.nv = t.D.ni = 0; t.D.M = null; FREE[0] ||= t.D; } t.D = t.X = t.feed = t.made = null; t.n = t.state = 0; }
const again = (geo, k, d) => { const i = left.findIndex(o => o.userData.kit === k); if (i < 0) return null; const o = left.splice(i, 1)[0]; pieces(o, geo.pieces); o.geometry = geo; o.userData.c = geo.boundingSphere.center; o.userData.dirty = 4; (k === 'city' ? city : KIT.g).add(o); return o; };
// until: the clock at which to stop; all: finish now. true when the square stands
function work(t, until, all) {
  if (t.state === 0) { t.state = 1; t.D = FREE.pop() || new Buf(4096); t.X = {}; t.made = []; for (const k in NIL) t.X[k] = new Map(); }
  while (t.n < t.jobs.length) { const j = t.jobs[t.n++], back = keepLen(j.lists); t.D.cell(square(j.x, j.z)); into(t.X, null, j.rects); try { j.job(NONE, t.D); } finally { into(null); back(); } t.D.even(); if (!all && performance.now() > until) return false; }
  if (t.D && t.D.ni) { if (!t.feed) { const D = t.D, P = D.parts(all ? Infinity : until); if (!P) return false; t.feed = new Feed(D.P, D.N, D.U, D.C, D.I, D.nv, D.ni); t.feed.g.pieces = P; if (globalThis.__sent) globalThis.__sent(D.geometry()); if (!all) return false; } if (all) t.feed.step(1e9); else if (!t.feed.step()) return false; const o = again(t.feed.g, 'city') || show(t.feed.g, 900); o.userData.kit = 'city'; t.made.push(o); t.feed = null; }
  if (t.D) { t.D.nv = t.D.ni = 0; t.D.M = null; FREE[0] ||= t.D; t.D = null; if (!all) return false; }
  for (const k in t.X) { const m = [...t.X[k].values()][0]; delete t.X[k]; if (!m || !m.i.length) continue; const geo = m.geo(k), o = again(geo, k) || KIT.make(k, geo); o.userData.kit = k; t.made.push(o); if (!all) return false; }
  t.X = null; t.state = 2; return true;
}
export function outerReady(p) { for (const t of T.values()) if (away(t, p, 0) < QL.det) work(t, 0, true); }
export function outerUpdate(cam, cast) {
  const p = cam.position, up = Math.max(0, p.y - 400); let best = null, bd = QL.det + IN; for (const t of T.values()) { const d = away(t, p, up); if (t.state && d > QL.det + OUT && !held) drop(t); else if (t.state < 2 && d < bd) { bd = d; best = t; } if (t.state === 2) for (const o of t.made) if (o.userData.kit === 'city') { o.visible = d < QL.det; o.castShadow = d < cast; } }
  // set down somewhere else on the map: hurry until all of it stands
  if (last && Math.hypot(last[0] - p.x, last[1] - p.z) > 200) hurry = true; last = [p.x, p.z]; if (best) work(best, performance.now() + (hurry ? 24 : bd < 60 ? 6 : 1.5), hurry && bd < 60); else hurry = false;
}
// for the tools: all of it at once, wherever the camera is
export const outerTiles = T, outerAll = () => { held = true; for (const t of T.values()) if (t.state < 2) work(t, 0, true); };
