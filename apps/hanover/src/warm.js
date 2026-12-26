// Building shaders. Apple's compiler needs about half a second for each and takes one at a time, and after an update of the game a phone has none of them ready: 40 seconds and more.
// Made when first needed, each of them stopped the picture while playing (turning the camera brings new things into view). Safari also gives up on a page whose drawing waits 15 seconds for them.
// So: first the passes that finish the picture, with the world hidden; then all that can be seen from the start, behind the loading screen; the rest is ordered there too and comes in the background.
// A thing whose shader is not there yet is left out of the picture (the library checks), nothing waits for it. tools/hanover/shaders.js times them, COLD=1 phonecost.mjs plays a first start.
import { warmSky } from './sky.js';
import { THREE, PHONE, LESS, Q } from './core.js';
import * as Cars from './cars.js';
import { Helpers } from './helpers.js'; import { readyCockpit } from './cockpit.js';
export const Warm = { part: '', before: null, late: 0, made: 0, asked: 0, log: [], left: [] };
// Small phones: a stop of the graphics chip while one kind of thing was drawn by itself. The next start leaves that kind out; a new version tries everything again
const BAD = 'hanover-leave', ver = () => document.getElementById('ver')?.textContent; const bad = () => { try { const v = JSON.parse(localStorage.getItem(BAD) || '{}'); return v.ver === ver() ? v.L : []; } catch { return []; } };
export function blame() { if (!Warm.part.startsWith('=')) return; try { localStorage.setItem(BAD, JSON.stringify({ ver: ver(), L: [...bad(), Warm.part] })); } catch { /* private mode */ } }
const tick = (ms = 0) => new Promise(r => setTimeout(r, ms));
export async function warmUp(h, say) {
  const { scene, camera, renderer, csm, post } = h, q = renderer.backend.device.queue, free = h.free, held = h.pause, at = camera.rotation.clone(), b = renderer.backend, make = b.createRenderPipeline.bind(b), finish = new Set(Object.values(post.quads).map(x => x.material)), t0 = performance.now(); h.free = h.pause = true;
  // Safari: ordered one after another (all at once, the browser's side of the page is as good as stuck until the last is there), or as many as there are helpers. Chrome: 8 at once
  let playing = false, busy = 0, slow = 0; const line = [], next = () => { while (busy < (PHONE ? Helpers.n + 1 : 8) && line.length) { const f = line.shift(), l = [], t = performance.now(); busy++; const end = () => { busy--; Warm.made++; if (!playing && performance.now() - t > 200 && ++slow > 2) Helpers.start(); next(); }; try { f(l); } catch (e) { console.warn(e); } Promise.all(l).then(end, end); } }, order = f => { Warm.asked++; line.push(f); next(); };
  b.createRenderPipeline = (o, p) => { if (p || !(o.scene === scene || !playing && finish.has(o.material))) return make(o, p); if (playing) Warm.late++; order(l => make(o, l)); };
  const makeC = b.createComputePipeline.bind(b), run = b.compute.bind(b); b.createComputePipeline = (c, g, p) => p || playing ? makeC(c, g, p) : order(l => makeC(c, g, l)); b.compute = (n, c, g, p, s) => { if (b.get(p).pipeline) run(n, c, g, p, s); };
  const done = () => Promise.race([q.onSubmittedWorkDone(), tick(20000)]), log = (w, t, c) => Warm.log.push([w, Math.round(c - t), Math.round(performance.now() - c), h.Held ? Math.round((h.Held.buf + h.Held.tex) / 1e6) : 0]), draw = async w => { note(w); const t = performance.now(); csm.keep = null; h.frame(t); const c = performance.now(); await done(); log(w, t, c); await tick(); };
  const note = w => { Warm.part = w; };      // the stop screen names it (guard.js)
  const steps = async L => { for (const [w, f] of L) { note(w); const t = performance.now(); renderer._nodes.nodeFrame.update(); f(); const c = performance.now(); await done(); log(w, t, c); } }, round = async () => { for (let i = 1; i <= 8; i++) { camera.rotation.set(0, i * Math.PI / 4, 0); camera.updateMatrixWorld(); await draw('turn'); } };
  // Small phones: one kind of thing after another, each alone in the picture and named, before the whole world is drawn at once. A phone that stopped at the first look round then says at what
  const oneByOne = async () => { const kinds = new Map(), masks = [], leave = bad(); world.forEach((c, i) => c.traverse(o => { if (!o.isMesh || !o.material) return; masks.push([o, o.layers.mask]); if (!o.visible) return; const m = Array.isArray(o.material) ? o.material[0] : o.material, k = m.uuid + (o.castShadow ? 1 : 0); if (!kinds.has(k)) kinds.set(k, { name: `=${c.name || 'thing' + i}/${o.name || o.parent?.name || ''}${Object.keys(o.geometry.attributes).length}.${kinds.size}`, L: [] }); kinds.get(k).L.push(o); }));
    const off = v => { for (const [o, m] of masks) o.layers.mask = v ? 0 : m; }, all = () => new Promise(r => { const t = performance.now(), f = () => Warm.made >= Warm.asked || performance.now() - t > 20000 ? r() : setTimeout(f, 20); f(); }); let n = 0;
    try { off(true); for (const { name, L } of kinds.values()) { say(`Checking graphics ${++n} of ${kinds.size}`, .95); if (leave.includes(name)) { Warm.left.push(name); continue; } const m = L.map(o => masks.find(x => x[0] === o)[1]); L.forEach((o, i) => { o.layers.mask = m[i]; }); await draw(name); await all(); await draw(name); L.forEach(o => { o.layers.mask = 0; }); } } finally { off(false); for (const { name, L } of kinds.values()) if (leave.includes(name)) L.forEach(o => { o.layers.mask = 0; }); }
    note('everything'); };
  // Everything is asked for first, in short steps; the frames drawn meanwhile leave out what is not there yet. The sky's two small shaders tell whether this is a first start
  const [sky, ...counts] = h.steps; let t = performance.now(); await steps([sky]); if (performance.now() - t > 120) Helpers.start(); await steps(counts);
  // the picture's own passes, with the world hidden
  const world = scene.children.filter(c => c.visible && !c.isLight && !c.isCamera && !c.target), show = v => { for (const c of world) c.visible = v; }; Warm.before = () => show(false); show(false); await draw('passes'); post.fullClouds = true; await draw('clouds'); post.fullClouds = false; Warm.before = null; show(true);
  if (LESS && Q.get('kinds') !== '0') await oneByOne();
  // your own vehicle, all round, then the kinds of vehicles about town
  const pass = async (L, w) => { const was = [], none = [];      /* a kind with none of it about yet: with a count of 0 nothing reaches the graphics chip, and the first cow in play stopped the picture for 0.4 s */ Warm.before = () => { for (const o of L) for (let p = o; p && p !== scene; p = p.parent) { was.push([p, p.visible, p.frustumCulled]); p.visible = true; p.frustumCulled = false; if (p.geometry?.instanceCount === 0) { none.push(p.geometry); p.geometry.instanceCount = 1; } } }; try { await draw(w); } finally { Warm.before = null; none.forEach(g => { g.instanceCount = 0; }); was.reverse().forEach(([p, v, f]) => { p.visible = v; p.frustumCulled = f; }); } };
  const meshes = m => m.lods.concat(m.sh, m.own ? [m.own] : []).flatMap(l => l.mesh), ram = Cars.M.get('model3'); if (ram?.lods) { readyCockpit(ram.h); ram.sit(); await pass(meshes(ram), 'own'); } await round();
  const seenCars = []; let k = 0; const kinds = PHONE ? h.Tr.kinds() : [...Cars.M].filter(([, m]) => m.lods).map(([n]) => n); for (const n of kinds) { if (PHONE) say(`Vehicles ${++k} of ${kinds.length}`, .96); const m = await Cars.loadModel(n); if (m?.lods) { seenCars.push(...meshes(m)); await pass(meshes(m), n); } }
  // one object for every material that has not been in view: far shops, farm stones, people, rain
  const seen = new Set(), rest = []; scene.traverse(o => { if (!o.isMesh || !o.material || Array.isArray(o.material)) return; const k = o.material.uuid + (o.castShadow ? 1 : 0) + Object.keys(o.geometry.attributes); if (seen.has(k)) return; seen.add(k); rest.push(o); });
  const few = LESS ? 2 : 8; for (let i = 0; i < rest.length; i += few) { const L = rest.slice(i, i + few); await pass(L, LESS ? 'rest ' + L.map(o => o.name || o.parent?.name || '?').join() : 'rest'); }
  t = performance.now(); while (Warm.made < Warm.asked && performance.now() - t < 90000) { say(`Preparing graphics, ${Warm.made} of ${Warm.asked}. Only after an update`, .96 + .04 * Warm.made / Warm.asked); await tick(50); } log('waited', t, t); Helpers.stop();
  // The first real use of a shader takes time too, and above most of them were still missing: everything once more. Not on small phones, which stopped while loading before
  if (!LESS) { const L = [...seenCars, ...rest]; for (let i = 0; i < L.length; i += 16) await pass(L.slice(i, i + 16), 'use'); }
  // and once more now that everything is there
  await steps(h.steps); await steps([['reflections', () => warmSky(renderer)]]); post.fullClouds = true; await draw('clouds'); post.fullClouds = false; await round();
  camera.rotation.copy(at); csm.keep = null; post.u.reset.value = 1; h.free = free; h.pause = held; playing = true; Warm.ms = Math.round(performance.now() - t0);
}
// Safari on an iPhone sometimes runs the game but does not put its picture on the screen: the page's own background shows (v17, v26). Reading the canvas back cannot see that, it is filled
// correctly, and costs 15 ms. Opening and closing the map brought it back. So the canvas is taken out of the page's layout and put back, which makes Safari build its layer anew.
const DUE = [1, 12, 45, 100, 240, 600]; let from = -1e9, then = 0; export const Layer = { n: 0 }; export const relayer = () => { from = 0; };
export function layerStep(cv) { if (!PHONE) return; const t = performance.now(); if (t - then > 400) relayer(); then = t;      // after a rest too: title, menu, map, another app
  if (from < 0) return; from++; if (!DUE.includes(from)) { if (from > 600) from = -1; return; } cv.style.setProperty('display', 'none', 'important'); void cv.offsetWidth; cv.style.removeProperty('display'); void cv.offsetWidth; Layer.n++; }
