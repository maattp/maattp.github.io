// Speed test in the pause menu: times each part of the picture on this very machine by leaving it out, then shows numbers to copy.
// Eight pictures are drawn without a pause and the graphics chip waited for: that is the time the work needs, not the rhythm of the screen.
import { THREE, PHONE, LEAN, U } from './core.js';
import { QL } from './quality.js';
import { Occ } from './occ.js';
import { last } from './guard.js';
import { Past } from './meter.js';
const med = a => a.sort((x, y) => x - y)[a.length >> 1], K = 8;
export async function speedTest(h, say, spots) {
  const { renderer, post: po, scene: sc, camera } = h, q = renderer.backend.device.queue, was = { pause: h.pause, free: h.free, p: camera.position.clone(), r: camera.quaternion.clone(), tod: h.S.tod }, lines = [], t0 = performance.now(), past = Past.text(); Past.held = true; h.pause = true; h.free = true; renderer.setAnimationLoop(null);
  const nf = renderer._nodes.nodeFrame;      // without the animation loop three stops counting frames, and shadows would not be redrawn
  let js = 0; const one = async () => { const t = performance.now(); let c = 0; for (let i = 0; i < K; i++) { const u = performance.now(); nf.update(); h.frame(u); c += performance.now() - u; if (i % 4 === 3) await q.onSubmittedWorkDone(); } js = c / K; return (performance.now() - t) / K; };      // never more than 4 frames waiting: a long queue can trip the watchdog of the graphics chip
  const by = (...n) => sc.children.filter(c => n.includes(c.name)), hide = l => () => { const v = l.filter(c => c.visible); v.forEach(c => c.visible = false); return () => v.forEach(c => c.visible = true); }, qd = (...n) => () => { const o = n.map(k => po.quads[k]), r = o.map(x => x.render); o.forEach(x => x.render = () => {}); return () => o.forEach((x, i) => x.render = r[i]); };
  const size = f => () => { const a = po.scale; po.scale = a * f; po.resize(...h.Play.viewSize()); return () => { po.scale = a; po.resize(...h.Play.viewSize()); }; };
  const shadows = () => { const L = h.csm.lights; L.forEach(l => Object.defineProperty(l.shadow, 'needsUpdate', { configurable: true, get: () => false, set() {} })); return () => L.forEach(l => { delete l.shadow.needsUpdate; l.shadow.needsUpdate = true; }); };
  const compute = () => { const c = renderer.compute; renderer.compute = () => {}; return () => renderer.compute = c; }, all = sc.children.filter(c => c.visible && !c.isLight && !c.isCamera);
  const T = { all: () => () => {}, 'half size': size(.5), world: hide(all), trees: hide(by('trees')), ground: hide(by('terrain')), 'roads, poles': hide(by('land')), 'grass, crops': hide(by('grass', 'crops')), buildings: hide(by('city', 'homes', 'shops')), 'cars, rest': hide(all.filter(c => !c.name)), shadows, compute, 'hidden trees drawn': () => { Occ.on = false; return () => { Occ.on = true; }; }, 'contact shade': qd('ao'), clouds: qd('clouds', 'cloudFill'), air: qd('combine'), upscale: qd('upscale'), blur: qd('blur'), 'glow, finish': qd('bloomDown', 'bloomUp', 'final') };
  if (last()) lines.push('picture: ' + last()); lines.push(`canvas put back ${h.Layer.n} times, shaders ${h.Warm.made} of ${h.Warm.asked}, ${h.Warm.late} late, ${h.Helpers.used || 0} helpers${h.Helpers.why ? ' (' + h.Helpers.why + ')' : ''}, start ${(h.Warm.ms / 1000).toFixed(1)} s`);
  try {
    const i = renderer.info; lines.push(`Hanover ${document.getElementById('ver')?.textContent} ${QL.want}/${QL.level}${QL.sharp ? "/" + QL.sharp : ""} ${po.u.res.value.x}x${po.u.res.value.y} of ${po.u.out.value.x}x${po.u.out.value.y}, screen ${innerWidth}x${innerHeight}@${devicePixelRatio}${PHONE ? ' phone' : ''}${LEAN ? ' lean' : ''}${h.tried ? ', levels tried ' + h.tried.map(v => v.toFixed(0)).join(' ') + ' ms' : ''}`);
    for (const [name, p] of spots) {
      h.look(...p); for (let k = 0; k < 8; k++) await one(); const R = {}, J = [], keys = Object.keys(T); let n = 0; i.autoReset = false; i.reset(); h.frame(performance.now()); const tri = i.render.triangles, dc = i.render.drawCalls; i.autoReset = true;
      for (let r = 0; r < 3; r++) for (const k of keys) { const u = T[k](); try { await one(); (R[k] ||= []).push(await one()); if (k === 'all') J.push(js); } finally { u(); } say(`${name} ${Math.round(++n / keys.length / 3 * 100)} %`); }
      const F = med(R.all); lines.push(`${name}: ${F.toFixed(1)} ms a picture (${Math.round(1000 / F)} fps), script ${med(J).toFixed(1)}, ${(tri / 1e6).toFixed(1)}M triangles, ${dc} draws`); lines.push('  saved without ' + keys.slice(1).map(k => `${k} ${(F - med(R[k])).toFixed(1)}`).join(', '));
    }
  } catch (e) { lines.push('stopped: ' + (e.message || e)); }
  camera.position.copy(was.p); camera.quaternion.copy(was.r); h.S.tod = was.tod; h.pause = was.pause; h.free = was.free; po.u.reset.value = 1; renderer.setAnimationLoop(h.loop); lines.push(`${Math.round((performance.now() - t0) / 1000)} s`); Past.held = false; if (past) lines.push('played, 20 s a row:', past); lines.push(navigator.userAgent); return lines.join('\n');
}
