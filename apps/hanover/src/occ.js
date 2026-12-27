// What the last picture hides is not drawn. After the scene pass the farthest depth of each cell of a coarse grid is kept (reversed depth: the smallest value), once in 128 x 64 cells and once in 32 x 16.
// A round thing whose nearest point lies behind that in every cell it touches cannot be seen. The test uses the view the depth was drawn with, so turning is exact; what a step to the side uncovers appears one frame later.
import { THREE, U } from './core.js';
import { Fn, vec2, vec4, float, int, ivec2, uv, texture, textureLoad, uniform, floor, min, max, Loop, If, select } from 'three/tsl';
const G = [[128, 64], [32, 16]], mk = ([w, h]) => { const t = new THREE.RenderTarget(w, h, { type: THREE.FloatType, format: THREE.RedFormat, depthBuffer: false, generateMipmaps: false, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter }); t.texture.name = 'output'; return t; }, rts = G.map(mk);
const vp = uniform(new THREE.Matrix4()), on = uniform(0), foc = uniform(new THREE.Vector2()), near = uniform(.12), slack = uniform(0), last = new THREE.Vector3();      // slack: how far an edge 14 m away moves over the picture in one frame; a moving eye looks that much further round it
 export const Occ = { on: true, rts };
// p: middle, r: radius; true when it is certainly hidden
export const hidden = Fn(([p, r]) => {
  const out = float(0).toVar(), c = vp.mul(vec4(p, 1)).toVar(), z = c.w.sub(r).toVar();
  If(on.greaterThan(.5).and(z.greaterThan(4)), () => {
    const s = c.xy.div(c.w).mul(vec2(.5, -.5)).add(.5), e = foc.mul(r).div(z).mul(.5).add(slack), lo = s.sub(e).toVar(), hi = s.add(e).toVar(), w = hi.sub(lo).toVar();
    If(lo.x.greaterThan(0).and(lo.y.greaterThan(0)).and(hi.x.lessThan(1)).and(hi.y.lessThan(1)).and(w.x.lessThan(.17)).and(w.y.lessThan(.34)), () => {
      const big = w.x.greaterThan(.045).or(w.y.greaterThan(.09)), g = select(big, vec2(...G[1]), vec2(...G[0])).toVar(), a = ivec2(floor(lo.mul(g))).toVar(), b = ivec2(floor(hi.mul(g))).toVar(), d = near.div(z), far = float(1).toVar();
      Loop({ start: int(0), end: int(7), name: 'j', type: 'int' }, ({ j }) => Loop({ start: int(0), end: int(7), name: 'i', type: 'int' }, ({ i }) => {
        const q = a.add(ivec2(i, j)); If(q.x.lessThanEqual(b.x).and(q.y.lessThanEqual(b.y)), () => { far.assign(min(far, select(big, textureLoad(rts[1].texture, q).x, textureLoad(rts[0].texture, q).x))); }); }));
      If(d.lessThan(far), () => { out.assign(1); });
    });
  }); return out;
});
export function makeOcc(renderer, depth, res, nearU) {
  const quad = f => { const m = new THREE.NodeMaterial(); m.fragmentNode = f; m.depthTest = m.depthWrite = false; m.toneMapped = false; const q = new THREE.QuadMesh(m); q.frustumCulled = false; q.camera.matrixWorldAutoUpdate = false; return q; };
  const q0 = quad(Fn(() => { // every pixel of the cell and at least one row more on each side, four to a lookup
    const g = vec2(...G[0]), c = floor(uv().mul(g)), a = ivec2(floor(c.div(g).mul(res))).toVar(), b = ivec2(floor(c.add(1).div(g).mul(res))).min(ivec2(res).sub(1)).toVar(), m = float(1).toVar();
    Loop({ start: a.y, end: b.y, name: 'y', type: 'int', condition: '<=', update: 2 }, ({ y }) => Loop({ start: a.x, end: b.x, name: 'x', type: 'int', condition: '<=', update: 2 }, ({ x }) => { const v = texture(depth, vec2(ivec2(x, y)).add(1).div(res)).gather().toVar(); m.assign(min(m, min(min(v.x, v.y), min(v.z, v.w)))); })); return vec4(m, 0, 0, 1); })());
  const q1 = quad(Fn(() => { const a = ivec2(floor(uv().mul(vec2(...G[1])))).mul(4), m = float(1).toVar(); for (let y = 0; y < 4; y++) for (let x = 0; x < 4; x++) m.assign(min(m, textureLoad(rts[0].texture, a.add(ivec2(x, y))).x)); return vec4(m, 0, 0, 1); })());
  return (VP, P) => { const m = last.distanceTo(U.cam.value); last.copy(U.cam.value); slack.value = m > 20 ? 0 : Math.min(.03, m / 14 * P.elements[0] * .5); near.value = nearU.value; foc.value.set(P.elements[0], P.elements[5]); vp.value.copy(VP); on.value = Occ.on ? 1 : 0; if (!Occ.on) return; renderer.setRenderTarget(rts[0]); q0.render(renderer); renderer.setRenderTarget(rts[1]); q1.render(renderer); };
}
