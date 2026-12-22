// Many pieces of ground as one object: a single geometry, drawn as a list of ranges chosen each frame. A piece costs one draw call but no object, which is what the CPU pays for.
// The ranges go through the renderer's batched path, which draws them directly. (An indirect buffer works too, but Chrome validates those: 2 ms a frame more in submit.)
import { THREE } from './core.js';
import { send } from './fast.js';
const pm = new THREE.Matrix4(), fr = new THREE.Frustum();
// attrs: { name: [TypedArray, itemSize, normalized] }, pieces: [[first index, index count, bounding sphere, seen to (m from its edge)]] in index order: neighbours in view become one draw
export function chunked(name, attrs, index, pieces, material) {
  const g = new THREE.BufferGeometry(); for (const k in attrs) g.setAttribute(k, new THREE.BufferAttribute(...attrs[k])); g.setIndex(new THREE.BufferAttribute(index, 1)); for (const a of [...Object.values(g.attributes), g.index]) a.own = true; g.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 2e4); send(g);
  // positions are already in the world, so the shader must not look for a matrix per piece
  if (!material.userData.ranges) { material.userData.ranges = true; const setup = material.setupPosition; material.setupPosition = function (b) { const o = b.object, was = o.isBatchedMesh; o.isBatchedMesh = false; try { return setup.call(this, b); } finally { o.isBatchedMesh = was; } }; }
  const m = new THREE.Mesh(g, material), n = pieces.length, S = new Uint32Array(n), C = new Uint32Array(n); m.name = name; m.frustumCulled = false; m.receiveShadow = true; m.matrixAutoUpdate = false;
  Object.assign(m, { isBatchedMesh: true, _matricesTexture: { id: 0, version: 0 }, _indirectTexture: { version: 0 }, _colorsTexture: null, _mergedDrawStarts: S, _mergedDrawCounts: C, _mergedDrawInstanceCounts: new Uint32Array(n).fill(1), _mergedDrawCount: 0, _multiDrawBytesPerElement: 1 });
  m.userData.update = (cam, range = 1) => { pm.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse); fr.setFromProjectionMatrix(pm, cam.coordinateSystem, cam.reversedDepth); const c = cam.position; let k = 0; for (let i = 0; i < n; i++) { const p = pieces[i], s = p[2]; if (s.center.distanceTo(c) - s.radius >= p[3] * range || !fr.intersectsSphere(s)) continue; if (k && S[k - 1] + C[k - 1] === p[0]) C[k - 1] += p[1]; else { S[k] = p[0]; C[k++] = p[1]; } } m._mergedDrawCount = k; m.visible = k > 0; };
  return m;
}
