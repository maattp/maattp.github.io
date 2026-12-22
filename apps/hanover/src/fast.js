// Keeps the JavaScript per frame small. Nothing in the world has its own transform (geometry is in world coordinates, vehicles are placed in
// the shader), so matrices and settings are the same for every object: they are uploaded once per frame, not once per object and pass.
import * as THREE from 'three/webgpu';
import * as T from 'three/tsl';
import { QL } from './quality.js';
import { CSMShadowNode } from 'three/addons/csm/CSMShadowNode.js';
// Give memory back now. Safari collects dropped arrays late, so loading garbage counts against a phone's limit; moving a buffer empties it at once.
export const drop = a => { const b = a?.buffer || a; try { b?.transfer?.(0); } catch {} };
export const uniform = (...a) => T.uniform(...a).setGroup(T.renderGroup), uniformArray = (...a) => T.uniformArray(...a).setGroup(T.renderGroup);
const I4 = T.mat4(T.vec4(1, 0, 0, 0), T.vec4(0, 1, 0, 0), T.vec4(0, 0, 1, 0), T.vec4(0, 0, 0, 1)), I3 = T.mat3(T.vec3(1, 0, 0), T.vec3(0, 1, 0), T.vec3(0, 0, 1));
// material context for the scene and its shadow passes: every model matrix is the identity
export const still = T.overrideNodes([[T.modelWorldMatrix, () => I4], [T.modelNormalMatrix, () => I3]]);
// Once a buffer is on the GPU the script's copy is dead weight: drop it. House swaps edit the index on the GPU (houses.js).
export const R3 = { r: null };             // the renderer, once it runs
// this buffer attribute's array goes as soon as the GPU has it
export const once = a => { a.once = true; a.onUploadCallback = function () { if (this.own) drop(this.array); this.array = new this.array.constructor(0); }; };
export const shed = a => { a.own = true; once(a); return a; };
// send a finished geometry to the graphics chip now and drop it here. Left to the renderer that happens when a thing is first drawn, so everything out of view, and all of loading, piles up in memory.
export const send = g => { if (!g.boundingSphere) g.computeBoundingSphere(); g.lean = true; const A = R3.r._attributes; for (const a of Object.values(g.attributes)) if (a.isBufferAttribute && a.usage === THREE.StaticDrawUsage) { if (!a.once) once(a); A.update(a, 1); } if (g.index) { if (!g.index.once) once(g.index); A.update(g.index, 2); } return g; };
export const gpuOnly = n => { n.value.own = true; once(n.value); R3.r._attributes.update(n.value, 3); return n; };      // a storage buffer that only shaders read after its first upload
const lean = o => { const g = o.geometry; if (!g || g.lean) return; g.lean = true; if (!g.boundingSphere) g.computeBoundingSphere(); for (const a of [...Object.values(g.attributes), g.index]) if (a) { const b = a.data || a; if (b.usage === THREE.StaticDrawUsage && !b.once) once(b); } };
let hold = 0; export const refresh = (n = 3) => { hold = n; };      // after a resize or a new environment map: rebind everything for a few frames
export function settle(scene) {                                     // call once per frame before drawing
  scene.matrixWorldAutoUpdate = false; const on = hold <= 0; if (hold > 0) hold--;
  for (const g of scene.children) if (!g.name) { if (g.geometry?.attributes.cid) lean(g); } else if (g.name !== 'cars' && g.name !== 'contacts' && g.name !== 'grass' && g.name !== 'crops' && g.name !== 'trees') { if (g.isMesh) g.static = on && !g.geometry.isInstancedBufferGeometry; else for (const o of g.children) { const k = o.userData.dirty || 0; if (k) o.userData.dirty = k - 1; o.static = on && !k; lean(o); } }
}
// Shadow cascades: the two near ones follow every frame, the far ones take turns unless the view has moved a lot.
export class Cascades extends CSMShadowNode {
  updateBefore(f) {
    const L = this.lights, c = this.camera, n = this.n = (this.n || 0) + 1, keep = this.keep ||= [], e = c.matrixWorld.elements;
    super.updateBefore(f);
    for (let i = 0; i < L.length; i++) {
      const l = L[i], every = QL.turns[i] || 1, pad = i > 1 || every > 1 ? 1.18 : 1, sc = l.shadow.camera;      // the far layers are drawn a little wider, so a turning view can wait for its turn
      if (pad > 1 && l.padded !== sc.right) { sc.left *= pad; sc.right *= pad; sc.top *= pad; sc.bottom *= pad; sc.updateProjectionMatrix(); l.padded = sc.right; keep[i] = null; } l.shadow.autoUpdate = false;
      const kk = keep[i], turned = !kk || n - kk.n > 1 && (kk.d.x * -e[8] + kk.d.y * -e[9] + kk.d.z * -e[10] < (i === 2 ? .991 : .985) || kk.p.distanceTo(c.position) > (i === 2 ? 5 : 16));
      if (every === 1 || i > 1 && turned || i < 2 && !kk || n - kk.n >= every && n % every === [0, 1, 0, 2][i] % every) { l.shadow.needsUpdate = true; keep[i] = { n, d: new THREE.Vector3(-e[8], -e[9], -e[10]), p: c.position.clone(), a: l.position.clone(), t: l.target.position.clone() }; }
      else { l.position.copy(kk.a); l.target.position.copy(kk.t); l.updateMatrixWorld(); l.target.updateMatrixWorld(); }
    }
  }
}
