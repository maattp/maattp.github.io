// The shader of something that is drawn after the temporal pass (post.over), built in the background before the thing is first shown: built at its first picture it would hold the game up for up to half a second on a phone.
import { THREE } from './core.js'; import { R3 } from './fast.js';
let cam = null, line = Promise.resolve();
export const ahead = (post, ...meshes) => line = line.then(async () => {
  const r = R3.r, s = new THREE.Scene(), was = r.getRenderTarget(), mrt = r.getMRT(); cam ||= new THREE.PerspectiveCamera(); for (const m of meshes) { m.visible = true; s.add(m); } s.matrixWorldAutoUpdate = true; r.setRenderTarget(post.target()); r.setMRT(null); let p; try { p = r.compileAsync(s, cam, post.over); } finally { r.setRenderTarget(was); r.setMRT(mrt); } await p.catch(e => console.warn('ahead', e)); for (const m of meshes) { m.visible = false; s.remove(m); }
});
