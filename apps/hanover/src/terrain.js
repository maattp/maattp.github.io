// Continuous-LOD terrain over a 35.8 x 25.6 km heightfield, shaded from land class + aerial colour + scanned detail.
import { Q, PHONE, THREE, U, HALF, WEST, SOUTH, EAST, HN, NZ, CELL, SIZE, SIZEZ, texC, texN, texMean, bitmap, free, squeeze, upload } from './core.js';
import { H16, KL, packCover, dropLand } from './ground.js';
import { fineAt, fineH } from './field.js';
import { cropGround } from './crops.js';
import { landSurface, loadLand } from './land.js';
import { GR, buildGrids, heightGrid } from './grids.js';
import { blockTex, cellOf } from './block.js';
import { Fn, vec2, vec3, vec4, float, int, ivec2, attribute, positionGeometry, textureLoad, texture, floor, fract, mix, smoothstep, clamp, max, min, length, varying, normalize, cameraViewMatrix, dot, abs, sin, select, pow, If, step, Discard, property, positionWorld } from 'three/tsl';
const GRID = +Q.get('grid') || (PHONE ? 16 : 48), LEAF = 32, LV = 7, ROOT = LEAF << LV - 1, RANGE = 2.6, FINE = GRID < 32;      // phones: half the grid, and one step finer near the camera, so the ground at your feet stays as it was
export let hTex, kTex, macroTex, tileArr, tileMap;
export const matTiles = { size: 512, layers: 48 };
// The map has more columns (HN) than a texture may have texels in a row unless one asks for more (8192), so its cells run on from row to row of a texture WIDE texels wide: cell number a = row * HN + column lies at (a mod WIDE, a / WIDE)
const WIDE = 8192, FOLD = Math.ceil(HN * NZ / WIDE), full = d => { const n = d.length / (HN * NZ) * WIDE * FOLD; if (n === d.length) return d; const o = new d.constructor(n); o.set(d); return o; };
export const folded = p => { const a = p.y.mul(int(HN)).add(p.x).toVar(); return ivec2(a.bitAnd(int(WIDE - 1)), a.shiftRight(int(Math.log2(WIDE)))); };
// u16 heights travel as two 8-bit channels: 16-bit norm/uint textures are not exposed by the renderer
const tex16 = (d, n, m) => { const t = new THREE.DataTexture(new Uint8Array(d.buffer, d.byteOffset, d.byteLength), n, m, THREE.RGFormat, THREE.UnsignedByteType); t.needsUpdate = true; return t; };
const tex8 = (d, n, m) => { const t = new THREE.DataTexture(d, n, m, THREE.RedFormat, THREE.UnsignedByteType); t.unpackAlignment = 1; t.needsUpdate = true; return t; };
const hAt = p => dot(textureLoad(hTex, folded(clamp(p, ivec2(0), ivec2(HN - 1, NZ - 1)))).xy, vec2(255, 65280));
export const heightAt = Fn(([w]) => {        // metres: the 4 m field, and near the camera the metre-scale ground beside roads
  const d = length(w.sub(U.cam.xz)).toVar(), h = float(-1).toVar(), k = smoothstep(400, 330, d).toVar(), c = float(0).toVar(); If(d.lessThan(405), () => { h.assign(fineH(w)); });
  If(h.greaterThan(0).and(k.greaterThanEqual(1)), () => { c.assign(h); }).Else(() => { c.assign(coarseAt(w)); If(h.greaterThan(0), () => { c.assign(mix(c, h, k)); }); }); return c;
});
export const coarseAt = GR.on ? heightGrid : Fn(([w]) => {        // bilinear, metres
  const g = w.div(CELL).sub(.5), b = floor(g), f = g.sub(b), i = ivec2(b).add(ivec2(WEST / CELL, HALF / CELL)).toVar();
  return mix(mix(hAt(i), hAt(i.add(ivec2(1, 0))), f.x), mix(hAt(i.add(ivec2(0, 1))), hAt(i.add(ivec2(1, 1))), f.x), f.y).mul(.01).add(200);
});
export const groundNormal = Fn(([w, e]) => normalize(vec3(heightAt(w.sub(vec2(e, 0))).sub(heightAt(w.add(vec2(e, 0)))), e.mul(2), heightAt(w.sub(vec2(0, e))).sub(heightAt(w.add(vec2(0, e)))))));
const coarseNormal = Fn(([w, e]) => normalize(vec3(coarseAt(w.sub(vec2(e, 0))).sub(coarseAt(w.add(vec2(e, 0)))), e.mul(2), coarseAt(w.sub(vec2(0, e))).sub(coarseAt(w.add(vec2(0, e)))))));
export const klassAt = w => cellOf(w).bitAnd(int(15));
const MEAN = i => vec3(...texMean[i]);
export const scan = (layer, uv) => texture(texC, uv).depth(int(layer)).rgb;
export const scanN = (layer, uv) => texture(texN, uv).depth(int(layer)).xyz;
// two scales plus rotation, so a 3 m scan does not tile visibly across a field
export const detail = Fn(([l, w]) => { const a = scan(l, w.mul(.37)), b = scan(l, vec2(w.x.mul(.83).sub(w.y.mul(.55)), w.x.mul(.55).add(w.y.mul(.83))).mul(.071)); return a.mul(b); });
export async function makeTerrain(scene) {
  await loadLand(); packCover(); if (GR.on) buildGrids(); else { hTex = upload(tex16(full(H16), WIDE, FOLD)); kTex = upload(free(tex8(full(KL), WIDE, FOLD), true)); } dropLand(); blockTex(kTex);
  const mb = await bitmap('data/macro.webp'); macroTex = squeeze(mb, { srgb: true, aniso: 8 }); if (!macroTex) { macroTex = free(new THREE.Texture(mb)); macroTex.colorSpace = THREE.SRGBColorSpace; macroTex.minFilter = THREE.LinearMipmapLinearFilter; macroTex.generateMipmaps = true; macroTex.anisotropy = 8; macroTex.flipY = false; macroTex.needsUpdate = true; }
  const g = new THREE.PlaneGeometry(1, 1, GRID, GRID); g.rotateX(-Math.PI / 2); g.translate(.5, 0, .5);
  const ig = new THREE.InstancedBufferGeometry(); ig.index = g.index; ig.setAttribute('position', g.attributes.position); ig.setAttribute('normal', g.attributes.normal);
  const data = new Float32Array(1400 * 4), inst = new THREE.InstancedBufferAttribute(data, 4); inst.setUsage(THREE.DynamicDrawUsage); ig.setAttribute('tileInst', inst);
  const m = new THREE.MeshStandardNodeMaterial({ metalness: 0 });
  const patch = attribute('tileInst', 'vec4'), P = positionGeometry.xz;
  const world = Fn(() => {                   // CDLOD: odd vertices slide onto the coarser grid before the switch
    const s = patch.z, w0 = patch.xy.add(P.mul(s)), d = length(vec3(w0.x, heightAt(w0), w0.y).sub(U.cam)), k = smoothstep(.72, .96, d.div(s.mul(RANGE))).mul(patch.w);
    const q = P.mul(GRID), odd = fract(q.mul(.5)).mul(2); return w0.sub(odd.mul(s.div(GRID)).mul(k));
  })();
  const wxz = varying(world, 'vWorldXZ'); m.positionNode = vec3(world.x, heightAt(world), world.y);
  const dist = length(positionWorld.sub(U.cam));
  const bump = property('vec4', 'landBump'), shade = Fn(() => {
    const w = wxz.toVar(), ds = dist.toVar(), fg = vec4(0, 99, 4, 0).toVar(), tile = float(0).toVar(); If(ds.lessThan(405), () => { fg.assign(fineAt(w, tile)); }); /* beside a kerb the ground ends under its top, or the lawn hides the kerb's face; far off, where no kerb is drawn, it still reaches under the pavement */ If(fg.y.lessThan(select(fg.w.lessThan(.5), mix(float(.05), float(-.16), smoothstep(35, 50, ds)), float(-.16))).and(fg.y.greaterThan(-2.4)).and(ds.lessThan(330)), () => { Discard(); });
    return landSurface(w, ds, fg, bump, tile);
  })().toVar();
  m.colorNode = vec4(shade, 1); m.roughnessNode = bump.z.add(shade.x.mul(0));
  m.normalNode = Fn(() => { const z = shade.x.mul(0), e = clamp(dist.mul(.006), .7, 24), n = vec3(0, 1, 0).toVar(); If(bump.w.greaterThan(.5), () => { n.assign(groundNormal(wxz, e)); }).Else(() => { n.assign(coarseNormal(wxz, max(e, 1.5))); }); return cameraViewMatrix.mul(vec4(normalize(vec3(n.x.add(bump.x.mul(.75)).add(z), n.y, n.z.sub(bump.y.mul(.75)))), 0)).xyz.normalize(); })();
  const mesh = new THREE.Mesh(ig, m); mesh.frustumCulled = false; mesh.receiveShadow = true; mesh.castShadow = false; mesh.name = 'terrain'; mesh.renderOrder = .5; scene.add(mesh);      // after what stands on it: hidden ground is not shaded
  const fr = new THREE.Frustum(), pm = new THREE.Matrix4(), F = new Float64Array(24); let lo = [], hi = [];
  for (let l = 0; l < LV; l++) {             // min/max height pyramid for culling, cm above 200 m
    const s = LEAF << l, n = Math.ceil(SIZE / s), nz = Math.ceil(SIZEZ / s), a = lo[l] = new Uint16Array(n * nz).fill(65535), b = hi[l] = new Uint16Array(n * nz), c = s / CELL;
    if (!l) { for (let z = 0; z < NZ; z++) for (let x = 0; x < HN; x++) { const i = (z / c | 0) * n + (x / c | 0), v = H16[z * HN + x]; if (v < a[i]) a[i] = v; if (v > b[i]) b[i] = v; } }
    else { const p = Math.ceil(SIZE / (s / 2)), pz = Math.ceil(SIZEZ / (s / 2)); for (let z = 0; z < pz; z++) for (let x = 0; x < p; x++) { const i = (z >> 1) * n + (x >> 1), q = z * p + x; a[i] = Math.min(a[i], lo[l - 1][q]); b[i] = Math.max(b[i], hi[l - 1][q]); } }
  }
  mesh.userData.update = (cam) => {
    pm.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse); fr.setFromProjectionMatrix(pm, cam.coordinateSystem, cam.reversedDepth); let n = 0; const c = cam.position;
    for (let k = 0; k < 6; k++) { const q = fr.planes[k]; F[k * 4] = q.normal.x; F[k * 4 + 1] = q.normal.y; F[k * 4 + 2] = q.normal.z; F[k * 4 + 3] = q.constant; }
    const visit = (l, x, z) => {
      const s = LEAF << l, w = Math.ceil(SIZE / s); if (x >= w || z >= Math.ceil(SIZEZ / s)) return; const i = z * w + x, x0 = x * s - WEST, z0 = z * s - HALF, y0 = 200 + lo[l][i] * .01, y1 = 200 + hi[l][i] * .01; if (y0 > y1) return;
      /* is the square's box in view? Frustum.intersectsBox written out: without the compiler its calls were half of this walk. The same sums in the same order */
      for (let k = 0; k < 24; k += 4) { const a = F[k], b = F[k + 1], e = F[k + 2]; if (a * (a > 0 ? x0 + s : x0) + b * (b > 0 ? y1 + 6 : y0 - 2) + e * (e > 0 ? z0 + s : z0) + F[k + 3] < 0) return; }
      const dx = Math.max(x0 - c.x, 0, c.x - x0 - s), dy = Math.max(y0 - c.y, 0, c.y - y1), dz = Math.max(z0 - c.z, 0, c.z - z0 - s), d = Math.hypot(dx, dy, dz);
      if (l && (d < (s / 2) * RANGE || z0 + s > SOUTH || x0 + s > EAST)) {      /* the largest squares do not come out even in the south and the east: one that reaches past the edge is always divided */ for (let q = 0; q < 4; q++) visit(l - 1, x * 2 + (q & 1), z * 2 + (q >> 1)); return; }
      if (!l && FINE && d < (s / 2) * RANGE && n < 1396) { for (let q = 0; q < 4; q++) { const h = s / 2; data[n * 4] = x0 + (q & 1) * h; data[n * 4 + 1] = z0 + (q >> 1) * h; data[n * 4 + 2] = h; data[n * 4 + 3] = 1; n++; } return; }
      if (n < 1400) { data[n * 4] = x0; data[n * 4 + 1] = z0; data[n * 4 + 2] = s; data[n * 4 + 3] = l < LV - 1 ? 1 : 0; n++; }
    };
    const R = Math.ceil(SIZE / ROOT), RZ = Math.ceil(SIZEZ / ROOT); for (let z = 0; z < RZ; z++) for (let x = 0; x < R; x++) visit(LV - 1, x, z);
    ig.instanceCount = n; inst.clearUpdateRanges(); inst.addUpdateRange(0, n * 4); inst.needsUpdate = true; mesh.userData.count = n;
  };
  return mesh;
}
