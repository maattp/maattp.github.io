// Debug info in the pause menu: while it is on, every picture is measured, and the report says what slow pictures had in common. For finding on a phone what a computer does not show.
// Safari's clock has steps of 1 ms: single parts are only true on average, over many pictures.
import { QL } from './quality.js';
export const D = { on: false, m() {} };
const med = (a, p = .5) => a.length ? [...a].sort((x, y) => x - y)[Math.min(a.length - 1, Math.floor(a.length * p))] : 0, avg = a => a.length ? a.reduce((x, y) => x + y, 0) / a.length : 0, f1 = v => v.toFixed(1), clk = s => `${s / 60 | 0}:${String(Math.floor(s % 60)).padStart(2, '0')}`;
const MAX = 40000; let h = null, rec = null, cur = null, mark = 0, prev = 0, undo = [];
// counting what is sent to the graphics chip: the counters are only in place while recording
function hook() {
  const d = h.renderer.backend.device, q = d.queue, c = (o, k, f) => { const was = o[k], own = Object.hasOwn(o, k); o[k] = function (...a) { if (cur) f(cur, a); return was.apply(this, a); }; undo.push(() => { if (own) o[k] = was; else delete o[k]; }); };
  c(q, 'submit', p => p.sub++); c(q, 'writeBuffer', (p, a) => { p.wr++; p.kb += (a[4] ?? a[2].byteLength) / 1024; }); c(d, 'createBuffer', (p, a) => { p.nb++; p.nkb += a[0].size / 1024; }); c(d, 'createTexture', p => p.nt++); c(d, 'createRenderPipelineAsync', p => p.sh++); c(d, 'createRenderPipeline', p => p.sh++); c(q, 'writeTexture', p => p.nt++); c(d, 'createBindGroup', p => p.bg++);
}
export function toggle(H) {
  h = H; if (D.on) { D.on = false; D.m = () => {}; undo.reverse().forEach(f => f()); undo = []; cur = null; return; }
  D.on = true; rec = { t0: performance.now(), P: [], n: 0 }; prev = 0; hook(); D.m = k => { if (!cur) return; const t = performance.now(); cur.s[k] = (cur.s[k] || 0) + t - mark; mark = t; };
}
// around every picture: begin() before anything is done, end() after the last order went out, done() when the graphics chip has finished it
export function begin(now) { if (!D.on) return null; const P = h.P, c = P.car, stop = P.paused || document.hidden; if (stop) { prev = 0; cur = null; return null; } cur = { gap: prev ? now - prev : 0, at: (now - rec.t0) / 1000, s: {}, js: 0, gpu: 0, sub: 0, wr: 0, kb: 0, nb: 0, nkb: 0, nt: 0, sh: 0, bg: 0, due: 0, v: c ? Math.abs(c.fwd ?? 0) * 3.6 : 0, x: h.camera.position.x, z: h.camera.position.z, cars: h.Tr.cars.length, view: P.view, name: c ? c.b.name : 'on foot', lv: QL.level + (QL.half ? ' 30' : ''), res: h.post.u.res.value.x + 'x' + h.post.u.res.value.y, tod: h.S.tod }; if (cur.gap > 1500) cur.gap = 0; prev = now; mark = performance.now(); cur.t = mark; return cur; }
export function end(p, due) { if (!p) return; p.js = performance.now() - p.t; p.due = due; cur = null; if (rec.P.length >= MAX) rec.P.splice(0, 5000); rec.P.push(p); }
export function done(p) { if (p) p.gpu = performance.now() - p.t - p.js; }
// on the screen, renewed ten times a second. The clock is the one of the report: a time read off a video can be looked up there
let box = null, shown = 0; const stamp = s => { const d = Math.floor(s * 10); return `${d / 600 | 0}:${String((d % 600) / 10 | 0).padStart(2, '0')}.${d % 10}`; };
export function overlay() {
  box ||= document.getElementById('dbg'); if (!box) return; box.hidden = !D.on; if (!D.on) return; const now = performance.now(); if (now - shown < 95) return; shown = now;
  const a = rec.P.slice(-60), b = a.slice(-12), g = a.map(p => p.gap).filter(Boolean), p = a.at(-1), parts = {}; if (!p) { box.textContent = 'DEBUG 0:00.0'; return; } for (const q of a) for (const k in q.s) parts[k] = (parts[k] || 0) + q.s[k] / a.length;
  const t = Object.entries(parts).sort((x, y) => y[1] - x[1]).slice(0, 3).map(([k, v]) => `${k} ${f1(v)}`).join('  ');
  box.textContent = `${stamp((now - rec.t0) / 1000)}   ${g.length ? Math.round(1000 / avg(g)) : 0} fps   longest ${Math.round(Math.max(0, ...g))} ms\nscript ${f1(avg(b.map(q => q.js)))}   graphics ${f1(avg(b.map(q => q.gpu)))}   waiting ${p.due}\n${t}\n${p.cars} cars  ${Math.round(p.v)} km/h  ${Math.round(p.x)}, ${Math.round(p.z)}   ${p.res} ${p.lv}`;
}
export function report() {
  const A = (rec?.P || []).filter(p => p.gap > 0), o = [], want = QL.half || QL.cap ? 33.4 : 16.7; if (A.length < 30) return 'Nothing recorded yet. Close this, press Resume and drive around for a few minutes, then open Debug info again.';
  const T = A.reduce((s, p) => s + p.gap, 0) / 1000, slow = A.filter((p, i) => { p.i = i; return p.gap > want * 1.5; }), ok = A.filter(p => p.gap <= want * 1.5), hist = [0, 0, 0, 0, 0, 0]; for (const p of A) hist[p.gap < 20 ? 0 : p.gap < 28 ? 1 : p.gap < 40 ? 2 : p.gap < 60 ? 3 : p.gap < 100 ? 4 : 5]++;
  o.push(`Hanover ${document.getElementById('ver')?.textContent} debug, ${clk(T)} played, ${A.length} pictures, ${f1(A.length / T)} fps on average, setting ${QL.want}`, `time between pictures: under 20 ms ${hist[0]}, to 28 ${hist[1]}, to 40 ${hist[2]}, to 60 ${hist[3]}, to 100 ${hist[4]}, longer ${hist[5]}`);
  // the slow picture shows in the gap AFTER it was made, so its own work is that of the picture before
  const before = slow.map(p => A[p.i - 1]).filter(Boolean), sum = (L, w) => { const k = {}; for (const p of L) for (const n in p.s) k[n] = (k[n] || 0) + p.s[n]; return `${w} (${L.length}): script ${f1(avg(L.map(p => p.js)))} graphics ${f1(avg(L.map(p => p.gpu)))} waiting ${f1(avg(L.map(p => p.due)))} | ` + Object.entries(k).sort((a, b) => b[1] - a[1]).map(([n, v]) => `${n} ${(v / L.length).toFixed(2)}`).join(', ') + ` | submits ${f1(avg(L.map(p => p.sub)))}, writes ${avg(L.map(p => p.wr)).toFixed(0)} ${avg(L.map(p => p.kb)).toFixed(0)} KB, new buffers ${f1(avg(L.map(p => p.nb)))} ${avg(L.map(p => p.nkb)).toFixed(0)} KB, textures ${f1(avg(L.map(p => p.nt)))}, shaders ${avg(L.map(p => p.sh)).toFixed(2)}, bind ${f1(avg(L.map(p => p.bg)))}`; };
  o.push(sum(ok, 'on time'), sum(before, 'before a slow one'));
  const by = (w, f) => { const G = {}; for (const p of A) (G[f(p)] ||= []).push(p); o.push(`by ${w}: ` + Object.entries(G).filter(([, L]) => L.length > 60).map(([k, L]) => `${k}: ${f1(1000 / avg(L.map(p => p.gap)))} fps, script ${f1(avg(L.map(p => p.js)))}, graphics ${f1(avg(L.map(p => p.gpu)))} (${L.length})`).join(' | ')); };
  by('quality', p => p.lv + ' ' + p.res); by('minute', p => String(p.at / 60 | 0).padStart(2, '0')); by('speed', p => p.name === 'on foot' ? 'on foot' : p.v < 5 ? 'standing' : p.v < 40 ? 'to 40' : p.v < 80 ? 'to 80' : 'faster'); by('cars about', p => p.cars < 20 ? 'under 20' : p.cars < 35 ? '20-34' : '35 on'); by('vehicle', p => p.name); by('view', p => ['behind', 'inside', 'bonnet', 'front'][p.view]);
  const S = []; for (const p of A) { const k = p.at | 0; let r = S.at(-1); if (!r || r.k !== k) S.push(r = { k, L: [] }); r.L.push(p); } const W = S.filter(r => r.L.length > 8).map(r => ({ ...r, f: 1000 / avg(r.L.map(p => p.gap)) }));
  o.push('EVERY SECOND: time fps longest-ms late script graphics km/h x,z cars most-submits new-KB'); for (const r of W) o.push(`${clk(r.k)} ${Math.round(r.f)} ${Math.round(Math.max(...r.L.map(p => p.gap)))} ${r.L.filter(p => p.gap > want * 1.5).length} ${f1(avg(r.L.map(p => p.js)))} ${f1(avg(r.L.map(p => p.gpu)))} ${Math.round(r.L[0].v)} ${Math.round(r.L[0].x)},${Math.round(r.L[0].z)} ${r.L[0].cars} ${Math.max(...r.L.map(p => p.sub))} ${Math.round(r.L.reduce((q, p) => q + p.nkb, 0))}`);
  o.push('SLOW PICTURES: time, ms, script, graphics, waiting, submits, new KB, shaders, biggest parts'); for (const p of before.map(b => [A[b.i + 1], b]).sort((a, b) => b[0].gap - a[0].gap).slice(0, 300).sort((a, b) => a[0].at - b[0].at)) { const b = p[1]; o.push(`${stamp(p[0].at)} ${Math.round(p[0].gap)} ${Math.round(b.js)} ${Math.round(b.gpu)} ${b.due} ${b.sub} ${Math.round(b.nkb)} ${b.sh} ${Object.entries(b.s).sort((x, y) => y[1] - x[1]).slice(0, 2).map(([n, v]) => n + ' ' + Math.round(v)).join(' ')}`); }
  const t = slow.map(p => p.at), g = t.slice(1).map((v, i) => v - t[i]).filter(v => v > .3); if (g.length > 4) o.push(`seconds between slow pictures: ${f1(med(g, .25))} / ${f1(med(g))} / ${f1(med(g, .75))}`);
  o.push(navigator.userAgent); return o.join('\n');
}
