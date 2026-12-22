// Building shaders. Apple's compiler needs about half a second for each and takes one at a time, and after an update of the game a phone has none of them ready: 40 seconds and more.
// Made when first needed, each of them stopped the picture while playing (turning the camera brings new things into view). Safari also gives up on a page whose drawing waits 15 seconds for them.
// So: first the passes that finish the picture, with the world hidden; then all that can be seen from the start, behind the loading screen; the rest is ordered there too and comes in the background.
// A thing whose shader is not there yet is left out of the picture (the library checks), nothing waits for it. tools/hanover/shaders.js times them, COLD=1 phonecost.mjs plays a first start.
import { THREE, PHONE } from './core.js';
import * as Cars from './cars.js';
export const Warm = { before: null, late: 0, made: 0, asked: 0, log: [] };
const tick = (ms = 0) => new Promise(r => setTimeout(r, ms));
export async function warmUp(h, say) {
  const { scene, camera, renderer, csm, post } = h, q = renderer.backend.device.queue, free = h.free, held = h.pause, at = camera.rotation.clone(), b = renderer.backend, make = b.createRenderPipeline.bind(b), finish = new Set(Object.values(post.quads).map(x => x.material)), t0 = performance.now(); h.free = h.pause = true;
  // ordered one after another (Chrome: 8 at once): all at once, the browser's side of the page is as good as stuck until the last is there
  let playing = false, busy = 0; const line = [], next = () => { while (busy < (PHONE ? 1 : 8) && line.length) { const o = line.shift(), l = []; busy++; const f = () => { busy--; Warm.made++; next(); }; try { make(o, l); } catch (e) { console.warn(e); } Promise.all(l).then(f, f); } };
  b.createRenderPipeline = (o, p) => { if (p || !(o.scene === scene || !playing && finish.has(o.material))) return make(o, p); if (playing) Warm.late++; Warm.asked++; line.push(o); next(); };
  const done = () => Promise.race([q.onSubmittedWorkDone(), tick(20000)]), draw = async w => { const t = performance.now(); csm.keep = null; h.frame(t); const c = performance.now(); await done(); Warm.log.push([w, Math.round(c - t), Math.round(performance.now() - c)]); await tick(); };
  const wait = async () => { const t = performance.now(), n = Warm.made, all = Warm.asked; while (Warm.made < Warm.asked && performance.now() - t < 90000) { if (performance.now() - t > 1200) say(`Preparing graphics, ${Warm.made} of ${Warm.asked}. Only after an update`, .96 + .04 * Warm.made / Warm.asked); await tick(50); } Warm.log.push([`waited for ${all - n}`, 0, Math.round(performance.now() - t)]); return all > n; };
  // what is made by calling for it (sky, and what counts trees, grass and crops): a few at a time, waiting in between
  for (const [w, f] of h.steps) { const t = performance.now(); renderer._nodes.nodeFrame.update(); f(); const c = performance.now(); await done(); Warm.log.push([w, Math.round(c - t), Math.round(performance.now() - c)]); }
  // the picture's own passes; twice, because the first time those not ready are left out
  const world = scene.children.filter(c => c.visible && !c.isLight && !c.isCamera && !c.target); for (const c of world) c.visible = false; const show = () => { for (const c of world) c.visible = false; }; Warm.before = show; await draw('passes'); await wait(); post.fullClouds = true; await draw('clouds'); await wait(); post.fullClouds = false; Warm.before = null; for (const c of world) c.visible = true;
  // your own vehicle, then all round
  const pass = async (L, w) => { const was = []; Warm.before = () => { for (const o of L) for (let p = o; p && p !== scene; p = p.parent) { was.push([p, p.visible, p.frustumCulled]); p.visible = true; p.frustumCulled = false; } }; try { await draw(w); } finally { Warm.before = null; was.reverse().forEach(([p, v, f]) => { p.visible = v; p.frustumCulled = f; }); } };
  const meshes = m => m.lods.concat(m.sh, m.own ? [m.own] : []).flatMap(l => l.mesh), ram = Cars.M.get('ram'); if (ram?.lods) { ram.sit(); await pass(meshes(ram), 'ram'); }
  const round = async () => { for (let i = 1; i <= 8; i++) { camera.rotation.set(0, i * Math.PI / 4, 0); camera.updateMatrixWorld(); await draw('turn'); } };
  await round(); if (await wait()) await round(); await wait();
  // the kinds of vehicles about town: they share most shaders
  let k = 0; const kinds = PHONE ? h.Tr.kinds() : [...Cars.M].filter(([, m]) => m.lods).map(([n]) => n); for (const n of kinds) { if (PHONE) say(`Vehicles ${++k} of ${kinds.length}`, .99); const m = await Cars.loadModel(n); if (m?.lods) await pass(meshes(m), n); }
  // one object for every material that has not been in view: far shops, farm stones, people, rain
  const seen = new Set(), rest = []; scene.traverse(o => { if (!o.isMesh || !o.material || Array.isArray(o.material)) return; const k = o.material.uuid + (o.castShadow ? 1 : 0) + Object.keys(o.geometry.attributes); if (seen.has(k)) return; seen.add(k); rest.push(o); });
  for (let i = 0; i < rest.length; i += 8) await pass(rest.slice(i, i + 8), 'rest');
  camera.rotation.copy(at); csm.keep = null; post.u.reset.value = 1; h.free = free; h.pause = held; playing = true; Warm.ms = Math.round(performance.now() - t0);
}
// Safari on an iPhone sometimes runs the game but does not put its picture on the screen: the page's own background shows (v17, v26). Reading the canvas back cannot see that, it is filled
// correctly, and costs 15 ms. Opening and closing the map brought it back. So the canvas is taken out of the page's layout and put back, which makes Safari build its layer anew.
const DUE = [1, 12, 45, 100, 240, 600]; let from = -1e9, then = 0; export const Layer = { n: 0 }; export const relayer = () => { from = 0; };
export function layerStep(cv) { if (!PHONE) return; const t = performance.now(); if (t - then > 400) relayer(); then = t;      // after a rest too: title, menu, map, another app
  if (from < 0) return; from++; if (!DUE.includes(from)) { if (from > 600) from = -1; return; } cv.style.setProperty('display', 'none', 'important'); void cv.offsetWidth; cv.style.removeProperty('display'); void cv.offsetWidth; Layer.n++; }
