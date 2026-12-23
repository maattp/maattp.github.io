// The maps the ground shaders read, on a phone: fine around the camera, coarse everywhere else. Whole, at full size, they are 195 MB; so they are 25.
// Each is one texture with two parts: the whole map in big cells, and below it a window of small ones that follows the camera. The window wraps round: moving on writes only the strip that came into it.
//   height  4 m to 2 km, then 16 m        land class and crop  4 m to 4 km, then 16 m        field map and crop map (row direction, edge, number, wetness; height)  8 m to 3.5 km, then 32 m
// The script's own heights stay whole: physics and everything that is placed on the map use those.
import { THREE, HALF, HN, NZ, PHONE, Q, clamp, upload, free } from './core.js';
import { H16, KL, land8, heightIJ } from './ground.js';
import { uniform, R3 } from './fast.js';
import { Fn, vec2, vec4, float, ivec2, int, textureLoad, floor, max, abs, clamp as cl, mix, smoothstep, If } from 'three/tsl';
export const GR = { on: (Q.has('grids') ? Q.get('grids') !== '0' : PHONE) && !Q.has('raw') && !Q.has('bake') };
const TILE = 128, FN = HN / 2, FZ = NZ / 2, NT = FN / TILE, NR = FZ / TILE;      // the field map: FN x FZ cells of 8 m, NT x NR squares
class Window {      // size: cells across the window, y0: the row of the texture where it starts, snap: cells it moves at a time, read(i, j, w, h, out): values of a stretch of the map
  constructor(tex, size, y0, snap, cell, bytes, read) { Object.assign(this, { tex, size, y0, snap, cell, bytes, read, x: null, z: null, mid: uniform(new THREE.Vector2(1e7, 1e7)) }); this.out = new Uint8Array(size * snap * bytes); }
  at(v) { return Math.round((v + HALF) / this.cell / this.snap) * this.snap - this.size / 2; }      // where the window should begin for a camera there
  put(i, j, w, h) { const { size: s, bytes: b, out } = this; this.read(i, j, w, h, out); const q = R3.r.backend.device.queue, t = R3.r.backend.get(this.tex).texture, m = v => (v % s + s) % s; for (let z = 0; z < h;) { const tz = m(j + z), n = Math.min(h - z, s - tz); for (let x = 0; x < w;) { const tx = m(i + x), k = Math.min(w - x, s - tx); q.writeTexture({ texture: t, origin: [tx, this.y0 + tz] }, out, { offset: (z * w + x) * b, bytesPerRow: w * b }, [k, n]); x += k; } z += n; } }
  go(x, z) {
    const { size: s, snap: n } = this, ox = this.x, oz = this.z; if (x === ox && z === oz) return; this.x = x; this.z = z;
    if (ox === null || Math.abs(x - ox) >= s || Math.abs(z - oz) >= s) for (let j = 0; j < s; j += n) this.put(x, z + j, s, n);
    else { const dx = x - ox, dz = z - oz; for (let k = 0; k < Math.abs(dx); k += n) this.put(dx > 0 ? ox + s + k : ox - n - k, z, n, s); for (let k = 0; k < Math.abs(dz); k += n) this.put(x, dz > 0 ? oz + s + k : oz - n - k, s, n); }
    this.mid.value.set((x + s / 2) * this.cell - HALF, (z + s / 2) * this.cell - HALF);
  }
}
// the coarse map of everything (n x nz cells, written on row after row in the full width of the texture) and under it the window; returns [texture, first row of the window]
const rowsOf = (n, nz, size) => Math.ceil(n * nz / size), fold = (i, n, w) => { const a = i.y.mul(int(n)).add(i.x).toVar(); return ivec2(a.bitAnd(int(w.size - 1)), a.shiftRight(int(Math.log2(w.size)))); };
const two = (far, n, nz, size, b, f) => { const h = rowsOf(n, nz, size), d = new Uint8Array(size * (h + size) * b); d.set(far); const t = new THREE.DataTexture(d, size, h + size, f, THREE.UnsignedByteType); t.unpackAlignment = 1; t.needsUpdate = true; return upload(free(t, true)); };
const lim = v => clamp(v, 0, HN - 1), limZ = v => clamp(v, 0, NZ - 1); let W = {}, index = null, body = null, heading = '', tries = 0;
const unzip = async (o, n) => new Uint8Array(await new Response(new Response(body.subarray(o, o + n)).body.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer());
const sums = (a, w) => { for (let i = 0; i < a.length; i++) if (i % w) a[i] = a[i] + a[i - 1] & 255; return a; };
// heights and land class: once ground.js has them and the crops are merged in
export function buildGrids() {
  const n = HN / 4, nz = NZ / 4, h = new Uint8Array(n * nz * 2), k = new Uint8Array(n * nz); for (let z = 0, i = 0; z < nz; z++) for (let x = 0; x < n; x++, i++) { let s = 8; for (let b = 0; b < 4; b++) for (let a = 0, o = (z * 4 + b) * HN + x * 4; a < 4; a++) s += H16[o + a]; s >>= 4; h[i * 2] = s & 255; h[i * 2 + 1] = s >> 8; k[i] = KL[(z * 4 + 2) * HN + x * 4 + 2]; }
  W.h = new Window(two(h, n, nz, 1024, 2, THREE.RGFormat), 1024, rowsOf(n, nz, 1024), 16, 4, 2, (i, j, w, H, out) => { for (let z = 0, o = 0; z < H; z++) { const r = limZ(j + z); for (let x = 0; x < w; x++) { const v = heightIJ(lim(i + x), r); out[o++] = v & 255; out[o++] = v >> 8; } } });
  W.k = new Window(two(k, n, nz, 2048, 1, THREE.RedFormat), 2048, rowsOf(n, nz, 2048), 16, 4, 1, (i, j, w, H, out) => { for (let z = 0, o = 0; z < H; z++) { const r = limZ(j + z); for (let x = 0; x < w; x++) out[o++] = land8(lim(i + x), r); } });
}
// data/land/fields.bin: the field map and the crop map in squares of 1024 m, and once more in 32 m cells
export async function loadFields() {
  const r = await fetch('data/land/fields.bin'); if (!r.ok) throw new Error('fields.bin ' + r.status); const b = await r.arrayBuffer(), n = new Uint32Array(b, 0, 1)[0]; index = JSON.parse(new TextDecoder().decode(new Uint8Array(b, 4, n))); body = new Uint8Array(b, 4 + n);
  const m = FN / 4, mz = FZ / 4, M = m * mz, f = sums(await unzip(...index.far), m), A = new Uint8Array(M * 4), B = f.subarray(5 * M, 6 * M); for (let i = 0; i < M; i++) { for (let c = 0; c < 4; c++) A[i * 4 + c] = f[c * M + i]; }
  const from = (c0, nc) => (i, j, w, H, out) => { for (let z = 0, o = 0; z < H; z++) { const gz = clamp(j + z, 0, FZ - 1); for (let x = 0; x < w; x++) { const gx = clamp(i + x, 0, FN - 1), t = tiles.get((gz >> 7) * NT + (gx >> 7)), q = (gz & 127) * TILE + (gx & 127); for (let c = 0; c < nc; c++) out[o++] = t[(c + c0) * TILE * TILE + q]; } } };
  W.f = new Window(two(A, m, mz, 1024, 4, THREE.RGBAFormat), 1024, rowsOf(m, mz, 1024), TILE, 8, 4, from(0, 4)); W.a = new Window(two(B, m, mz, 1024, 1, THREE.RedFormat), 1024, rowsOf(m, mz, 1024), TILE, 8, 1, from(5, 1));      // the direction of a crop is that of its field, already in the other map
}
const tiles = new Map();
async function fields(p) {      // the squares of the new window first, then the move
  const w = W.f, x = w.at(p.x), z = w.at(p.z), key = x + ' ' + z; if (x === w.x && z === w.z || heading === key || performance.now() < tries) return; heading = key;
  try { const need = []; for (let j = z; j < z + w.size; j += TILE) for (let i = x; i < x + w.size; i += TILE) { const inside = w.x !== null && i >= w.x && i < w.x + w.size && j >= w.z && j < w.z + w.size, k = (clamp(j, 0, FZ - 1) >> 7) * NT + (clamp(i, 0, FN - 1) >> 7); if (!inside && !tiles.has(k) && !need.includes(k)) need.push(k); }
    for (const k of need) { tiles.set(k, sums(await unzip(...index.t[k]), TILE)); if (heading !== key) return; } W.f.go(x, z); W.a.go(x, z); tiles.clear(); } catch (e) { tries = performance.now() + 3000; throw e; } finally { if (heading === key) heading = ''; }
}
export function updateGrids(p) { if (!GR.on) return; for (const w of [W.h, W.k]) w.go(w.at(p.x), w.at(p.z)); fields(p); }
export const gridsReady = async p => { if (GR.on) { updateGrids(p); while (heading) await new Promise(r => setTimeout(r, 5)); } };
// ---- shader side
const wrap = (i, w) => i.bitAnd(ivec2(w.size - 1)).add(ivec2(0, w.y0)), off = (w, m) => { const a = abs(w.sub(m.mid)); return max(a.x, a.y); };
export const heightGrid = Fn(([w]) => {
  const m = W.h, d = off(w, m).toVar(), y = float(0).toVar(), bil = (c, n, nz, f) => { const g = w.add(HALF).div(c).sub(.5), b = floor(g).toVar(), q = g.sub(b), i = ivec2(b), t = (x, z) => dot2(textureLoad(m.tex, f(cl(i.add(ivec2(x, z)), ivec2(0), ivec2(n - 1, nz - 1)))).xy); return mix(mix(t(0, 0), t(1, 0), q.x), mix(t(0, 1), t(1, 1), q.x), q.y).mul(.01).add(200); };
  If(d.lessThan(1960), () => { y.assign(bil(4, HN, NZ, i => wrap(i, m))); }); If(d.greaterThan(1700), () => { y.assign(mix(y, bil(16, HN / 4, NZ / 4, i => fold(i, HN / 4, m)), smoothstep(1700, 1960, d))); }); return y;
});
const dot2 = v => v.x.mul(255).add(v.y.mul(65280));
// one value of a nearest-cell map: i is a cell of the fine map
const cell = (name, c, n, nz, k, take) => Fn(([i0]) => { const m = W[name], i = cl(i0, ivec2(0), ivec2(n - 1, nz - 1)).toVar(), d = off(vec2(i).add(.5).mul(c).sub(HALF), m), o = vec4(0).toVar(); If(d.lessThan(m.size / 2 * c), () => { o.assign(textureLoad(m.tex, wrap(i, m))); }).Else(() => { o.assign(textureLoad(m.tex, fold(i.div(int(k)), n / k, m))); }); return take(o); });
export const classGrid = cell('k', 4, HN, NZ, 4, o => o.x), fieldGrid = cell('f', 8, FN, FZ, 4, o => o), cropGrid = cell('a', 8, FN, FZ, 4, o => o.x);
// ================ the other side (bake.mjs, ?bake=land): the two maps as the game has them, FLD four bytes to a cell, ah two
export async function bakeFields(FLD, ah) {
  const gzip = async a => new Uint8Array(await new Response(new Response(a).body.pipeThrough(new CompressionStream('gzip'))).arrayBuffer()), parts = [], head = { t: [] }; let off = 0;
  const add = async (n, m, f) => { const b = new Uint8Array(n * m * 6); for (let c = 0; c < 6; c++) for (let z = 0; z < m; z++) { let p = 0; for (let x = 0; x < n; x++) { const v = f(c, x, z); b[(c * m + z) * n + x] = v - p; p = v; } } const g = await gzip(b), r = [off, g.length]; parts.push(g); off += g.length; return r; }, get = (c, x, z) => { const i = z * FN + x; return c < 4 ? FLD[i * 4 + c] : ah[i * 2 + c - 4]; };
  head.far = await add(FN / 4, FZ / 4, (c, x, z) => get(c, x * 4 + 2, z * 4 + 2)); for (let z = 0; z < NR; z++) for (let x = 0; x < NT; x++) head.t.push(await add(TILE, TILE, (c, i, j) => get(c, x * TILE + i, z * TILE + j)));
  let t = new TextEncoder().encode(JSON.stringify(head)); const pad = new Uint8Array(t.length + 3 & ~3).fill(32); pad.set(t); const o = new Uint8Array(4 + pad.length + off); new Uint32Array(o.buffer, 0, 1)[0] = pad.length; o.set(pad, 4); let q = 4 + pad.length; for (const p of parts) { o.set(p, q); q += p.length; } return o;
}
