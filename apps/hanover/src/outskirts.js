// The country beyond the surveyed map: the same land mirrored at the edge, coarse and coloured from the aerial picture. It is only there to be seen from the air (or from a road that ends).
import { THREE, HALF, WEST, SOUTH, EAST, SIZE, SIZEZ, inEdge, mapUV, PHONE } from './core.js';
import { coarse } from './ground.js';
import { macroTex } from './terrain.js';
import { positionWorld, texture, float } from 'three/tsl';
export const OUT = HALF;      // how far it goes on past the edge
export function outskirts(scene) {
  const o = [0]; for (let s = 16; o[o.length - 1] < OUT; s = Math.min(s * 1.22, PHONE ? 560 : 420)) o.push(Math.min(OUT, o[o.length - 1] + s));
  const st = PHONE ? 128 : 64, inner = [], innerZ = []; for (let v = -WEST; v <= EAST; v += st) inner.push(v); for (let v = -HALF; v <= SOUTH; v += st) innerZ.push(v);
  const lowX = o.map(v => -WEST - v).reverse(), low = o.map(v => -HALF - v).reverse(), high = o.map(v => EAST + v), south = o.map(v => SOUTH + v), all = [...lowX.slice(0, -1), ...inner, ...high.slice(1)];
  const m = new THREE.MeshStandardNodeMaterial({ metalness: 0, roughness: .95 });
  const w = mapUV(positionWorld.xz), mu = float(1).sub(w.sub(w.div(2).floor().mul(2)).sub(1).abs());      // there and back again
  m.colorNode = texture(macroTex, mu).rgb.mul(.5);
  const group = new THREE.Group(); group.name = 'outskirts';
  for (const [X, Z] of [[all, low], [all, south], [lowX, innerZ], [high, innerZ]]) {
    const nx = X.length, nz = Z.length, P = new Float32Array((nx * nz + 2 * nx + 2 * nz) * 3), N = new Float32Array(P.length), I = []; let k = 0;
    const put = (x, z, y = coarse(x, z)) => { const e = 24, a = coarse(x - e, z) - coarse(x + e, z), b = coarse(x, z - e) - coarse(x, z + e), l = Math.hypot(a, 2 * e, b); P.set([x, y, z], k * 3); N.set([a / l, 2 * e / l, b / l], k * 3); return k++; };
    for (const z of Z) for (const x of X) put(x, z);
    for (let j = 0; j < nz - 1; j++) for (let i = 0; i < nx - 1; i++) { const a = j * nx + i; I.push(a, a + nx, a + 1, a + 1, a + nx, a + nx + 1); }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(P.slice(0, k * 3), 3)); g.setAttribute('normal', new THREE.BufferAttribute(N.slice(0, k * 3), 3)); g.setIndex(new THREE.BufferAttribute(new Uint32Array(I), 1)); g.computeBoundingSphere();
    group.add(new THREE.Mesh(g, m));
  }
  // a curtain below the edge closes the slits between the fine ground inside and the coarse ground outside
  { const P = [], N = [], I = []; for (const [f, m] of [[i => [i * 32 - WEST, -HALF], SIZE / 32], [i => [i * 32 - WEST, SOUTH], SIZE / 32], [i => [-WEST, i * 32 - HALF], SIZEZ / 32], [i => [EAST, i * 32 - HALF], SIZEZ / 32]]) { const b = P.length / 3; for (let i = 0; i <= m; i++) { const [x, z] = f(i), y = coarse(x, z); P.push(x, y - .1, z, x, y - 30, z); N.push(0, 1, 0, 0, 1, 0); if (i < m) { const a = b + i * 2; I.push(a, a + 1, a + 2, a + 2, a + 1, a + 3); } } }
    const g = new THREE.BufferGeometry(), c = m.clone(); c.side = THREE.DoubleSide; g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3)); g.setIndex(I); g.computeBoundingSphere(); group.add(new THREE.Mesh(g, c)); }
  scene.add(group); let n = 0;
  group.userData.update = cam => { const p = cam.position; group.visible = ++n < 60 || inEdge(p.x, p.z) < 3500 || p.y - coarse(p.x, p.z) > 45; };
  return group;
}
