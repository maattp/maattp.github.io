// Continuous-LOD terrain over a 22.5 km heightfield, shaded from land class + aerial colour + scanned detail.
import { THREE, U, HALF, HN, CELL, SIZE, texC, texN, texMean, bitmap } from './core.js';
import { H16, KL } from './ground.js';
import { fineAt } from './field.js';
import { Fn, vec2, vec3, vec4, float, int, ivec2, attribute, positionGeometry, textureLoad, texture, floor, fract, mix, smoothstep, clamp, max, min, length, varying, normalize, cameraViewMatrix, dot, abs, sin, select, pow, mx_noise_float, dFdx, dFdy, If, step, Discard } from 'three/tsl';
const GRID = 48, LEAF = 32, LV = 7, ROOT = LEAF << LV - 1, RANGE = 2.6;
export let hTex, kTex, macroTex, tileArr, tileMap;
export const matTiles = { size: 512, layers: 48 };
// u16 heights travel as two 8-bit channels: 16-bit norm/uint textures are not exposed by the renderer
const tex16 = (d, n) => { const t = new THREE.DataTexture(new Uint8Array(d.buffer, d.byteOffset, d.byteLength), n, n, THREE.RGFormat, THREE.UnsignedByteType); t.needsUpdate = true; return t; };
const tex8 = (d, n) => { const t = new THREE.DataTexture(d, n, n, THREE.RedFormat, THREE.UnsignedByteType); t.unpackAlignment = 1; t.needsUpdate = true; return t; };
const hAt = p => dot(textureLoad(hTex, clamp(p, ivec2(0), ivec2(HN - 1))).xy, vec2(255, 65280));
export const heightAt = Fn(([w]) => {        // metres: the 4 m field, and near the camera the metre-scale ground beside roads
  const c = coarseAt(w).toVar(), d = length(w.sub(U.cam.xz)); If(d.lessThan(405), () => { const f = fineAt(w); c.assign(mix(c, f.x, smoothstep(400, 330, d).mul(select(f.y.lessThan(90), float(1), float(0))))); }); return c;
});
export const coarseAt = Fn(([w]) => {        // bilinear, metres
  const g = w.add(HALF).div(CELL).sub(.5), b = floor(g), f = g.sub(b), i = ivec2(b);
  return mix(mix(hAt(i), hAt(i.add(ivec2(1, 0))), f.x), mix(hAt(i.add(ivec2(0, 1))), hAt(i.add(ivec2(1, 1))), f.x), f.y).mul(.01).add(200);
});
export const groundNormal = Fn(([w, e]) => normalize(vec3(heightAt(w.sub(vec2(e, 0))).sub(heightAt(w.add(vec2(e, 0)))), e.mul(2), heightAt(w.sub(vec2(0, e))).sub(heightAt(w.add(vec2(0, e)))))));
export const klassAt = w => textureLoad(kTex, clamp(ivec2(floor(w.add(HALF).div(CELL))), ivec2(0), ivec2(HN - 1))).x.mul(255).add(.5).toInt();
const MEAN = i => vec3(...texMean[i]);
export const scan = (layer, uv) => texture(texC, uv).depth(int(layer)).rgb;
export const scanN = (layer, uv) => texture(texN, uv).depth(int(layer)).xyz;
// two scales plus rotation, so a 3 m scan does not tile visibly across a field
export const detail = Fn(([l, w]) => { const a = scan(l, w.mul(.37)), b = scan(l, vec2(w.x.mul(.83).sub(w.y.mul(.55)), w.x.mul(.55).add(w.y.mul(.83))).mul(.071)); return a.mul(b); });
export async function makeTerrain(scene) {
  hTex = tex16(H16, HN); kTex = tex8(KL, HN);
  const mb = await bitmap('data/macro.webp'); macroTex = new THREE.Texture(mb); macroTex.colorSpace = THREE.SRGBColorSpace; macroTex.minFilter = THREE.LinearMipmapLinearFilter; macroTex.generateMipmaps = true; macroTex.anisotropy = 8; macroTex.flipY = false; macroTex.needsUpdate = true;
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
  const dist = length(vec3(wxz.x, heightAt(wxz), wxz.y).sub(U.cam));
  const shade = Fn(() => {
    const fg = fineAt(wxz).toVar(); If(fg.y.lessThan(-.04).and(fg.y.greaterThan(-2.4)).and(dist.lessThan(330)), () => { Discard(); });
    // jitter the class lookup so 4 m cells meet along ragged natural edges
    const j = vec2(mx_noise_float(vec3(wxz.mul(.31), 0)), mx_noise_float(vec3(wxz.mul(.31), 7))).mul(3.2), k = klassAt(wxz.add(j)), macro = texture(macroTex, wxz.add(HALF).div(SIZE)).rgb.mul(.5).toVar();
    const near = smoothstep(260, 25, dist), n1 = mx_noise_float(vec3(wxz.mul(.045), 3)), n2 = mx_noise_float(vec3(wxz.mul(.9), 1)), lay = int(0).toVar(), tint = macro.toVar(), rough = float(.95).toVar(), bump = float(.6).toVar(), lawn = float(0).toVar();
    const G = vec3(.052, .078, .022), is = v => k.equal(v);
    If(is(1), () => { lay.assign(1); tint.assign(mix(macro, vec3(.060, .046, .026), near.mul(.85))); })
      .ElseIf(is(2), () => { lay.assign(6); tint.assign(vec3(.045, .042, .026)); })
      .ElseIf(is(3), () => { tint.assign(mix(macro, vec3(.05, .066, .024), .4)); })
      .ElseIf(is(4).or(is(5)), () => { lay.assign(2); tint.assign(mix(macro, vec3(.10, .068, .04), near.mul(.75))); bump.assign(1); })
      .ElseIf(is(6), () => { lay.assign(2); tint.assign(mix(macro, vec3(.23, .17, .085), .45)); })
      .ElseIf(is(10), () => { lay.assign(3); tint.assign(mix(macro, vec3(.27, .22, .15), .6)); })
      .ElseIf(is(13), () => { lay.assign(3); tint.assign(mix(macro, vec3(.16, .14, .1), smoothstep(-.1, .35, n1))); })
      .ElseIf(is(12), () => { tint.assign(mix(macro, vec3(.05, .06, .025), .5)); })
      .ElseIf(is(9).or(is(11)), () => { lawn.assign(1); tint.assign(mix(macro, mix(vec3(.066, .118, .024), vec3(.105, .128, .040), smoothstep(.0, .55, n1.add(n2.mul(.35)))), .86)); })
      .Else(() => { tint.assign(mix(macro, G.mul(1.1), .35).mul(n1.mul(.2).add(1))); });
    const mean = vec3(.32, .236, .106).toVar(); If(lay.equal(1), () => { mean.assign(MEAN(1)); }).ElseIf(lay.equal(2), () => { mean.assign(MEAN(2)); }).ElseIf(lay.equal(3), () => { mean.assign(MEAN(3)); }).ElseIf(lay.equal(6), () => { mean.assign(MEAN(6)); });
    const det = detail(lay, wxz).div(mean.mul(mean)), lum = dot(det, vec3(.3, .55, .15)), c = tint.mul(mix(vec3(1), mix(vec3(lum), det, mix(float(.35), float(.06), lawn)), near.mul(mix(float(.8), float(.42), lawn)).add(.06))).mul(n2.mul(.12).mul(near).add(1));
    return vec4(max(c, 0), bump.mul(near));
  })().toVar();
  m.colorNode = vec4(shade.rgb, 1); m.roughnessNode = float(.93);
  m.normalNode = Fn(() => {
    const n = groundNormal(wxz, max(dist.mul(.004), 2.)).toVar(), t = scanN(0, wxz.mul(.37)).xy.mul(2).sub(1).mul(shade.a.mul(.7)); n.assign(normalize(vec3(n.x.add(t.x), n.y, n.z.sub(t.y)))); return cameraViewMatrix.mul(vec4(n, 0)).xyz.normalize();
  })();
  const mesh = new THREE.Mesh(ig, m); mesh.frustumCulled = false; mesh.receiveShadow = true; mesh.castShadow = false; mesh.name = 'terrain'; scene.add(mesh);
  const fr = new THREE.Frustum(), pm = new THREE.Matrix4(), box = new THREE.Box3(); let lo = [], hi = [];
  for (let l = 0; l < LV; l++) {             // min/max height pyramid for culling
    const s = LEAF << l, n = Math.ceil(SIZE / s), a = lo[l] = new Float32Array(n * n).fill(1e9), b = hi[l] = new Float32Array(n * n).fill(-1e9), c = s / CELL;
    if (!l) { for (let z = 0; z < HN; z++) for (let x = 0; x < HN; x++) { const i = (z / c | 0) * n + (x / c | 0), v = 200 + H16[z * HN + x] * .01; if (v < a[i]) a[i] = v; if (v > b[i]) b[i] = v; } }
    else { const p = Math.ceil(SIZE / (s / 2)); for (let z = 0; z < p; z++) for (let x = 0; x < p; x++) { const i = (z >> 1) * n + (x >> 1), q = z * p + x; a[i] = Math.min(a[i], lo[l - 1][q]); b[i] = Math.max(b[i], hi[l - 1][q]); } }
  }
  mesh.userData.update = (cam) => {
    pm.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse); fr.setFromProjectionMatrix(pm, cam.coordinateSystem, cam.reversedDepth); let n = 0; const c = cam.position;
    const visit = (l, x, z) => {
      const s = LEAF << l, w = Math.ceil(SIZE / s); if (x >= w || z >= w) return; const i = z * w + x, x0 = x * s - HALF, z0 = z * s - HALF, y0 = lo[l][i], y1 = hi[l][i]; if (y0 > y1) return;
      box.min.set(x0, y0 - 2, z0); box.max.set(x0 + s, y1 + 6, z0 + s); if (!fr.intersectsBox(box)) return;
      const dx = Math.max(x0 - c.x, 0, c.x - x0 - s), dy = Math.max(y0 - c.y, 0, c.y - y1), dz = Math.max(z0 - c.z, 0, c.z - z0 - s), d = Math.hypot(dx, dy, dz);
      if (l && d < (s / 2) * RANGE) { for (let q = 0; q < 4; q++) visit(l - 1, x * 2 + (q & 1), z * 2 + (q >> 1)); return; }
      if (n < 1400) { data[n * 4] = x0; data[n * 4 + 1] = z0; data[n * 4 + 2] = s; data[n * 4 + 3] = l < LV - 1 ? 1 : 0; n++; }
    };
    const R = Math.ceil(SIZE / ROOT); for (let z = 0; z < R; z++) for (let x = 0; x < R; x++) visit(LV - 1, x, z);
    ig.instanceCount = n; inst.clearUpdateRanges(); inst.addUpdateRange(0, n * 4); inst.needsUpdate = true; mesh.userData.count = n;
  };
  return mesh;
}
