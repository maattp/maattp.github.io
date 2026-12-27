// The dark patch where a vehicle meets the ground: occlusion under the body and a tight, darker spot at each tyre. The sun's shadow map is too coarse for this,
// and without it a car looks as if it hovers.
import { THREE, PHONE, U } from './core.js';
import { groundY } from './physics.js';
import { Fn, vec2, vec4, float, attribute, positionGeometry, varying, abs, max, min, length, smoothstep, mrt, exp, cameraViewMatrix } from 'three/tsl';
// The patch is a small grid that follows the ground: as one flat sheet the least hump came through it, and it trembled as the car went along.
const N = PHONE ? 16 : 36, NX = 4, NZ = 6, V = (NX + 1) * (NZ + 1), CELLS = NX * NZ;
export function makeContacts(scene, bodies) {
  const g = new THREE.BufferGeometry(), P = new Float32Array(N * V * 3), L = new Float32Array(N * V * 4), W = new Float32Array(N * V * 4), I = new Uint16Array(N * CELLS * 6); for (let i = 0, q = 0; i < N; i++) for (let j = 0; j < NZ; j++) for (let k = 0; k < NX; k++) { const a = i * V + j * (NX + 1) + k, b = a + NX + 1; for (const v of [a, a + 1, b + 1, a, b + 1, b]) I[q++] = v; }
  const at = (n, a, s) => { const b = new THREE.BufferAttribute(a, s); b.setUsage(THREE.DynamicDrawUsage); g.setAttribute(n, b); return b; }, bP = at('position', P, 3), bL = at('cL', L, 4), bW = at('cW', W, 4); g.setIndex(new THREE.BufferAttribute(I, 1)); g.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 1e9);
  const m = new THREE.MeshBasicNodeMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, forceSinglePass: true }), l = varying(attribute('cL', 'vec4')), w = varying(attribute('cW', 'vec4'));      // cL: x across, z along, half width, half length.  cW: half track, front axle, rear axle, strength
  { const e = U.cam.sub(positionGeometry), d = max(length(e), .5); m.positionNode = positionGeometry.add(e.div(d).mul(min(d.mul(.004).add(.09), d.mul(.2)))); }      // a hand's breadth towards the eye: the same place on the screen, but never under the road
  m.colorNode = vec4(.006, .006, .008, 1).rgb.mul(U.night.clamp(0, 1).mul(-.985).add(1));      /* the night's ground is darker than that grey: it shone under the cars, and they seemed to float */
  m.opacityNode = Fn(() => {
    const q = abs(l.xy).sub(vec2(l.z, l.w).sub(.42)), d = length(max(q, 0)).add(min(max(q.x, q.y), 0)), under = smoothstep(.62, -.25, d).mul(U.night.clamp(0, 1).mul(.2).add(.62));
    const tyre = z => { const e = vec2(abs(l.x).sub(w.x), l.y.sub(z)); return exp(e.x.mul(e.x).mul(-38).sub(e.y.mul(e.y).mul(17))); };
    return float(1).sub(float(1).sub(under).mul(float(1).sub(max(tyre(w.y), tyre(w.z)).mul(.75)))).mul(w.w); })(); m.mrtNode = mrt({ velocity: vec4(0, 0, 0, 0), normal: vec4(cameraViewMatrix.mul(vec4(0, 1, 0, 0)).xyz.mul(.5).add(.5), .95) });
  const mesh = new THREE.Mesh(g, m); mesh.name = 'contacts'; mesh.frustumCulled = false; mesh.renderOrder = 1; mesh.castShadow = false; scene.add(mesh);
  const f = new THREE.Vector3(), r = new THREE.Vector3(), near = [];
  // the ground under a vehicle that stands where it stood (parked, waiting at a light) is not asked for again: up to 39 points each. A millimetre of movement counts, and now and then everything is looked up anew
  const GRID = new WeakMap(); let turn = 0; const grid = (b, fx, fz, H) => { let c = GRID.get(b); const p = b.pos; if (!c) GRID.set(b, c = { x: 1e9, y: 0, z: 0, fx: 0, fz: 0, H: null, n: 0, Y: [0, 0, 0, 0], F: new Float64Array(V), fine: false, corners: false }); if (Math.abs(p.x - c.x) > .001 || Math.abs(p.z - c.z) > .001 || Math.abs(p.y - c.y) > .02 || Math.abs(fx - c.fx) > .0003 || Math.abs(fz - c.fz) > .0003 || c.H !== H || turn - c.n > 240) { c.x = p.x; c.y = p.y; c.z = p.z; c.fx = fx; c.fz = fz; c.H = H; c.n = turn; c.corners = c.fine = false; } return c; };
  mesh.userData.update = cam => { turn++;
    near.length = 0; for (const b of bodies()) { if (!b?.model || b.dead) continue; const d = b.pos.distanceTo(cam.position); if (d < 130) near.push([d, b]); } near.sort((a, b) => a[0] - b[0]); let n = 0;
    for (const [d, b] of near) { if (n >= N) break; const H = b.model.h, wh = H.wheels.length > 1 ? H.wheels : null, z0 = H.lo[2], z1 = H.hi[2], plane = H.prop || H.jet || H.afloat; if (plane) continue; /* a canoe, its paddle and the water in it lie on the ground or on water: no wheels */ f.set(0, 0, -1).applyQuaternion(b.quat); r.set(1, 0, 0).applyQuaternion(b.quat); if (f.y > .6 || r.y > .5 || r.y < -.5) continue;
      const fl = Math.hypot(f.x, f.z), fx = f.x / fl, fz = f.z / fl, hw = H.hi[0], hl = (z1 - z0) / 2, mz = (z0 + z1) / 2, E = .5; let y0 = 0, up = 0;
      const C = grid(b, fx, fz, H), Y = C.Y; if (!C.corners) { C.corners = true; for (let q = 0; q < 4; q++) { const x = (q === 0 || q === 3 ? -1 : 1) * (hw + E), z = mz + (q < 2 ? -1 : 1) * (hl + E); Y[q] = groundY(b.pos.x - fz * x - fx * z, b.pos.z + fx * x - fz * z, b.pos.y + 1.5); } } y0 = (Y[0] + Y[1] + Y[2] + Y[3]) / 4; up = b.pos.y + f.y * -mz - y0; const k = 1 - Math.min(1, Math.max(0, (up - .08) / .7)); if (k <= 0) continue;
      const fa = 1 - Math.min(1, Math.max(0, (d - 90) / 40)), wx = wh ? Math.max(...wh.map(a => Math.abs(a[0]))) : hw * .82, zs = wh ? wh.map(a => a[2]) : [z0 * .6, z1 * .6], lift = .018 + d * .0009;
      const w1 = Math.min(...zs) - mz, w2 = Math.max(...zs) - mz, fine = d < 22, look = fine && !C.fine, F = C.F; if (look) C.fine = true; let o = n * V, e = 0;
      for (let j = 0; j <= NZ; j++) for (let i = 0; i <= NX; i++, o++, e++) { const s = i / NX, t = j / NZ, x = (s * 2 - 1) * (hw + E), z = mz + (t * 2 - 1) * (hl + E), X = b.pos.x - fz * x - fx * z, Z = b.pos.z + fx * x - fz * z; P[o * 3] = X; if (look) F[e] = groundY(X, Z, b.pos.y + 1.5); P[o * 3 + 1] = (fine ? F[e] : (Y[0] * (1 - s) + Y[1] * s) * (1 - t) + (Y[3] * (1 - s) + Y[2] * s) * t) + lift; P[o * 3 + 2] = Z; L[o * 4] = x; L[o * 4 + 1] = z - mz; L[o * 4 + 2] = hw; L[o * 4 + 3] = hl; W[o * 4] = wx; W[o * 4 + 1] = w1; W[o * 4 + 2] = w2; W[o * 4 + 3] = k * fa; } n++; }
    g.setDrawRange(0, n * CELLS * 6); mesh.visible = n > 0; bP.needsUpdate = bL.needsUpdate = bW.needsUpdate = true;
  }; return mesh;
}
