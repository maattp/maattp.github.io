// Canoeing on the Saugeen: what the rest of the game knows of it. The canoes themselves (canoe.js), their paddlers and the life along the river are fetched when one of these places is near, and nothing runs before that.
import { BARE, Q } from './core.js';
// The river authority's access points of the canoe route from Hanover down, by its published coordinates; the canoes lie at the nearest gentle piece of bank in the game. s: metres along the river line (rivers.js, the long piece); lie: where the canoes lie [x, z, heading]
export const SITES = [
  { id: 3, n: 'the Town Park', x: -640, z: -1078, s: 38880, lie: [[-634, -1084.2, 1.60], [-639.6, -1084.8, 1.52]] },
  { id: 4, n: 'Maple Hill', x: -3044, z: 945, s: 43450, lie: [[-3033.5, 950.4, 2.22], [-3038.0, 953.6, 2.30]] },
  { id: 5, n: 'Lobies Park', x: -9500, z: 1686, s: 57870, lie: [[-9496.6, 1675.5, 2.85], [-9496.2, 1688.5, 3.10]] },
  { id: 7, n: 'Concession 10', x: -10988, z: -8330, s: 78780, lie: [[-10992.6, -8330.4, .72], [-10995.4, -8327.8, .78]] },
];
export const marks = () => BARE ? [] : SITES.map(s => ['Canoes', s.x, s.z, 1]);
export const C = { mod: null, state: 0, off: BARE || Q.get('canoe') === '0', keep: null };      // keep: where a trip was broken off, [x, z]
export const KEY = 'hanover-canoe'; try { const k = JSON.parse(localStorage.getItem(KEY))?.trip?.at; if (Array.isArray(k) && k.length === 3 && k.every(Number.isFinite)) C.keep = k; } catch { /* nothing kept */ }
let t = 0, api = null; export const init = a => { api = a; };
// true while a place, a trip that was broken off or another player's canoe is near
export function near(p, r) { for (const s of SITES) if (Math.abs(s.x - p.x) < r && Math.abs(s.z - p.z) < r) return true; if (C.keep && Math.abs(C.keep[0] - p.x) < r && Math.abs(C.keep[1] - p.z) < r) return true; const g = api.ghosts(); for (let i = 0; i < g.length; i++) if (g[i].h.paddle) return true; return false; }
export function step(dt, cam, P) {
  if (C.mod) return C.mod.frame(dt, cam, P); if (C.off || C.state || !P || (t -= dt) > 0) return; t = .7; if (!near(P.pos, 700)) return;
  C.state = 1; import('./canoe.js').then(m => m.begin(api)).then(m => { m.V.P = P; /* before anything asks for a verb: who stands by a canoe when this arrives would stop every picture */ C.mod = m; C.state = 2; }).catch(e => { C.state = 0; t = 20; console.error('canoe', e); });
}
// short ways for the code that asks in every picture
export const is = c => !!c?.h.paddle, held = () => C.mod?.V.held || null, slow = () => C.mod ? C.mod.pace() : 1;
