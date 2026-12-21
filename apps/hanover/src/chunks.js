// Many pieces of ground as one object: a single geometry, drawn as a list of ranges chosen each frame. A piece costs one draw call but no object, which is what the CPU pays for.
import { THREE } from './core.js';
const pm = new THREE.Matrix4(), fr = new THREE.Frustum();
// attrs: { name: [TypedArray, itemSize, normalized] }, pieces: [[first index, index count, bounding sphere, seen to (m from its edge)]]
export function chunked(name, attrs, index, pieces, material) {
  const g = new THREE.BufferGeometry(); for (const k in attrs) g.setAttribute(k, new THREE.BufferAttribute(...attrs[k])); g.setIndex(new THREE.BufferAttribute(index, 1));
  const d = new Uint32Array(pieces.length * 5); pieces.forEach((p, i) => d.set([p[1], 1, p[0], 0, 0], i * 5)); const on = []; g.setIndirect(new THREE.IndirectStorageBufferAttribute(d, 5), on); g.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 2e4);
  const m = new THREE.Mesh(g, material); m.name = name; m.frustumCulled = false; m.receiveShadow = true; m.matrixAutoUpdate = false;
  m.userData.update = cam => { pm.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse); fr.setFromProjectionMatrix(pm, cam.coordinateSystem, cam.reversedDepth); on.length = 0; const c = cam.position; for (let i = 0; i < pieces.length; i++) { const s = pieces[i][2], q = s.center.distanceTo(c) - s.radius; if (q < pieces[i][3] && fr.intersectsSphere(s)) on.push(i * 20); } m.visible = on.length > 0; };
  return m;
}
