// Racing at Hanover Raceway, the part that is always there: a few lines that wait until somebody comes near the track, then fetch the rest (racenight.js).
import { Trot } from './trotters.js';
export const G = { on: false, phase: '', view: 0, size: null, go: '', again: false };
let ran = false, eye = null, mod = null, busy = null, ctx = null; export const Night = { get mod() { return mod; }, off: false };
export const initRaces = (scene, say) => { ctx = { scene, say }; };
export function stepRaces(dt, cam, P) { if (!mod) { if (Trot.near && Trot.ready && !busy && !Night.off && ctx) busy = import('./racenight.js').then(m => { m.init(ctx); mod = m; }).catch(() => { setTimeout(() => { busy = null; }, 20000); }); return; } if (ran) { ran = false; return; } eye = cam; mod.frame(dt, cam, P); }
export const offer = P => mod && !G.on ? mod.offer(P) : null, start = (o, P) => mod.start(o, P), step = (dt, P, I) => { mod.step(dt, P, I, eye); ran = true; },      /* behind a horse everything moves before the camera does */
   camera = (dt, cam, P) => mod.camera(dt, cam, P), act = a => mod.act(a), quit = () => { if (G.on) mod.quit(); }, hear = (p, id, d) => mod?.hear(p, id, d);
