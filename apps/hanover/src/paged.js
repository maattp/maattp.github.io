// Hand-made detail that is only seen from close by, on a phone with little memory: windows, trim, shop fronts and rooms of five towns, of which one at most is in view.
// Each mesh waits packed (gzip, a fifth of its size) in the page's memory, goes to the graphics chip when you come near and is let go again behind you.
import { THREE, drop } from './core.js';
import { R3, send } from './fast.js';
const through = async (b, S) => new Uint8Array(await new Response(new Response(b).body.pipeThrough(new S('gzip'))).arrayBuffer());
export const letGo = g => { const L = [...Object.values(g.attributes), g.index]; g.dispose(); for (const a of L) if (a && R3.r._attributes.has(a)) R3.r._attributes.delete(a); };
// one mesh for the whole map falls apart into squares of 1 km; only the corners a square uses go with it
function split(geo) {
  const M = new Map(), I = geo.index.array, A = Object.entries(geo.attributes), map = new Int32Array(geo.attributes.position.count).fill(-1); for (const p of geo.pieces) { const c = p[2].center, k = Math.floor(c.x / 1024) + ',' + Math.floor(c.z / 1024); if (!M.has(k)) M.set(k, []); M.get(k).push(p); }
  const out = [...M.values()].map(P => {
    const n = P.reduce((s, p) => s + p[1], 0), i2 = new Uint32Array(n), old = []; let o = 0; const pieces = P.map(p => { const at = o; for (let i = p[0]; i < p[0] + p[1]; i++) { const v = I[i]; if (map[v] < 0) { map[v] = old.length; old.push(v); } i2[o++] = map[v]; } return [at, p[1], p[2]]; });
    const g = new THREE.BufferGeometry(); for (const [k, a] of A) { const w = a.itemSize, s = a.array, r = new s.constructor(old.length * w); for (let j = 0; j < old.length; j++) for (let c = 0; c < w; c++) r[j * w + c] = s[old[j] * w + c]; g.setAttribute(k, new THREE.BufferAttribute(r, w, a.normalized)); }
    for (const v of old) map[v] = -1; g.setIndex(new THREE.BufferAttribute(old.length < 65535 ? new Uint16Array(i2) : i2, 1)); g.pieces = pieces; g.computeBoundingSphere(); return g; });
  for (const [, a] of A) drop(a.array); drop(I); return out;
}
export class Paged {
  // IN: how much further off than it is seen a mesh comes in, OUT: and goes
  constructor(IN = 200, OUT = 420) { Object.assign(this, { IN, OUT, L: [], busy: 0, turn: 0, last: null }); }
  // geo: finished, not sent yet, its arrays are taken over. sees(): how far off it is seen, now. make(geo) puts the mesh in place, gone(mesh) takes it away
  add(geo, sees, make, gone) { if (!geo.boundingSphere) geo.computeBoundingSphere(); if (geo.boundingSphere.radius > 1200 && geo.pieces.length > 1) { for (const g of split(geo)) this.add(g, sees, make, gone); return; } this.L.push({ geo, sees, make, gone, z: null, at: null, mesh: null, state: 0, c: geo.boundingSphere, pieces: geo.pieces }); }
  off(e, p) { return e.c.center.distanceTo(p) - e.c.radius - e.sees(); }
  async pack(e) {
    const g = e.geo, A = [...Object.entries(g.attributes).map(([k, a]) => [k, a]), ['', g.index]], n = A.reduce((s, [, a]) => s + (a.array.byteLength + 7 & ~7), 0), all = new Uint8Array(n); let o = 0;
    e.at = A.map(([k, a]) => { const r = a.array; all.set(new Uint8Array(r.buffer, r.byteOffset, r.byteLength), o); const q = [k, r.constructor, o, r.length, a.itemSize, a.normalized]; o += r.byteLength + 7 & ~7; drop(r); return q; }); e.geo = null; e.z = await through(all, CompressionStream); drop(all);
  }
  async bring(e) {
    if (e.state) return; e.state = 1; this.busy++; try {
      const b = (await through(e.z, DecompressionStream)).buffer, g = new THREE.BufferGeometry(); for (const [k, T, o, n, w, z] of e.at) { const a = new THREE.BufferAttribute(new T(b, o, n), w, z); if (k) g.setAttribute(k, a); else g.setIndex(a); }
      g.boundingSphere = e.c.clone(); g.pieces = e.pieces.map(p => [...p]); send(g); drop(b); e.mesh = e.make(g); e.state = 2;
    } catch (x) { console.warn('paged', x); e.state = 0; } finally { this.busy--; }
  }
  // before the start: all is packed, what is near comes in
  async ready(p) { p = new THREE.Vector3(p.x, p.y || 0, p.z); for (const e of this.L) if (e.geo) await this.pack(e); for (const e of this.L) if (this.off(e, p) < this.IN) await this.bring(e); }
  update(p) {
    const leap = !this.last || this.last.distanceTo(p) > 200; (this.last ||= p.clone()).copy(p); if (!leap && this.turn++ % 6) return; let best = null, bd = this.IN; const all = [];
    for (const e of this.L) { if (e.geo) continue; const d = this.off(e, p); if (e.state === 2 && d > this.OUT) { const g = e.mesh.geometry; e.gone(e.mesh); letGo(g); e.mesh = null; e.state = 0; } else if (!e.state) { if (d < 0) all.push(e); if (d < bd) { bd = d; best = e; } } }
    if (all.length) for (const e of all) { if (this.busy < (leap ? 24 : 4)) this.bring(e); } else if (best && !this.busy) this.bring(best);
  }
}
