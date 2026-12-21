// Rivers and ponds: a mesh cut from the lidar water levels, rippled in the shader. waterY(x, z) is what floats and splashes ask.
import { THREE, U, gz, HALF, HN, CELL, SIZE, clamp } from './core.js';
import { heightAt } from './terrain.js';
import { Fn, vec2, vec3, vec4, float, positionWorld, mix, smoothstep, mx_noise_float, cameraViewMatrix, normalize, length } from 'three/tsl';
let WL; export async function loadWater() { const b = new Uint8Array(await gz('data/water.bin')), n = HN * HN; WL = new Uint16Array(n); for (let i = 0; i < n; i++) WL[i] = b[i] | b[i + n] << 8; }
export const waterY = (x, z) => { const v = WL[clamp((z + HALF) / CELL | 0, 0, HN - 1) * HN + clamp((x + HALF) / CELL | 0, 0, HN - 1)]; return v ? 200 + v * .01 : -1e9; };
export function buildWater(scene) {
  const id = new Map(), P = [], I = [], B = 22, tiles = Array.from({ length: B * B }, () => []), v = k => { let i = id.get(k); if (i === undefined) { id.set(k, i = P.length / 3); P.push((k % HN + .5) * CELL - HALF, 200 + WL[k] * .01, ((k / HN | 0) + .5) * CELL - HALF); } return i; };
  for (let z = 0; z < HN - 1; z++) for (let x = 0; x < HN - 1; x++) { const k = z * HN + x; if (!WL[k] || !WL[k + 1] || !WL[k + HN] || !WL[k + HN + 1]) continue; const a = v(k), b = v(k + 1), c = v(k + HN), d = v(k + HN + 1); tiles[(z * B / HN | 0) * B + (x * B / HN | 0)].push(a, c, b, b, c, d); }
  const pos = new THREE.Float32BufferAttribute(P, 3), nor = new Float32Array(P.length); for (let i = 1; i < nor.length; i += 3) nor[i] = 1; const na = new THREE.BufferAttribute(nor, 3), m = new THREE.MeshStandardNodeMaterial({ metalness: 0 });
  const w = positionWorld.xz, dist = length(positionWorld.sub(U.cam)), dep = positionWorld.y.sub(heightAt(w));
  m.colorNode = Fn(() => { const n = mx_noise_float(vec3(w.mul(.12), 2)); return vec4(mix(vec3(.075, .058, .034), mix(vec3(.020, .026, .015), vec3(.030, .030, .017), n.mul(.5).add(.5)), smoothstep(.02, .85, dep)), 1); })();
  m.roughnessNode = mix(float(.07), float(.20), smoothstep(60, 1500, dist));
  m.normalNode = Fn(() => { const t = U.time, f = smoothstep(900, 30, dist).mul(.10).add(.012), h = (s, k, o) => vec2(mx_noise_float(vec3(w.mul(s).add(vec2(t.mul(k), t.mul(k * .6))), t.mul(.35).add(o))), mx_noise_float(vec3(w.mul(s).add(vec2(17.3, 5.1)).sub(vec2(t.mul(k * .4), t.mul(k))), t.mul(.3).add(o + 9)))), g = h(.55, .35, 0).add(h(2.3, .9, 4).mul(.55)).mul(f); return cameraViewMatrix.mul(vec4(normalize(vec3(g.x, 1, g.y)), 0)).xyz.normalize(); })();
  const grp = new THREE.Group(); grp.name = 'water'; for (const t of tiles) if (t.length) { const g = new THREE.BufferGeometry(); g.setAttribute('position', pos); g.setAttribute('normal', na); g.setIndex(t); const b = new THREE.Box3(), q = new THREE.Vector3(); for (const i of t) b.expandByPoint(q.fromBufferAttribute(pos, i)); g.boundingBox = b; g.boundingSphere = b.getBoundingSphere(new THREE.Sphere()); const s = new THREE.Mesh(g, m); s.receiveShadow = true; grp.add(s); }
  scene.add(grp); return grp;
}
