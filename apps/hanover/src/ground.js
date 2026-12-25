// CPU side of the land: height, land class and water level lookups. Everything that stands on the map asks here.
import { gz, drop, Blocks, HALF, WEST, SOUTH, EAST, HN, NZ, CELL, clamp } from './core.js';
export let H16, KL;                        // u16 cm above 200 m; land class in the low four bits, crop above them (whole grid only until it is on the GPU)
let LC, PV, SO;                            // the same class and crop grid, and the two cover planes, in blocks
// Town cover from the aerial photo, 5120 m square centred on the origin, 1 m cells, two planes: signed distance to paving (128 = edge, 16 per metre, more = paved), bare soil 0..255
export const COVER = { n: 5120, data: null };
export function cover(x, z) { const n = 5120, i = Math.floor(x + 2560), j = Math.floor(z + 2560); if (i < 0 || j < 0 || i >= n || j >= n) return [-8, 0]; if (PV) return [(PV.at(i, j) - 128) / 16, SO.at(i, j) / 255]; const k = j * n + i; return [(COVER.data[k] - 128) / 16, COVER.data[k + n * n] / 255]; }
// the first of the two alone, without making an array: this is asked millions of times while loading
export function pavedAt(x, z) { const i = Math.floor(x + 2560), j = Math.floor(z + 2560); if (i < 0 || j < 0 || i >= 5120 || j >= 5120) return -8; return ((PV ? PV.at(i, j) : COVER.data[j * 5120 + i]) - 128) / 16; }
export function packCover() { const n = 5120, d = COVER.data; PV = new Blocks(Uint8Array, n, 4, d); SO = new Blocks(Uint8Array, n, 4, d.subarray(n * n)); drop(d); COVER.data = null; }
// changes whenever the paving does (see town.js)
export const coverHash = () => { let h = 7; for (const a of [PV.I, new Uint32Array(PV.D.buffer), SO.I, new Uint32Array(SO.D.buffer)]) for (let i = 0; i < a.length; i++) h = Math.imul(h ^ a[i], 16777619); return h | 0; };
export function packLand(crop) { COVER.crops?.(KL, crop); for (let i = 0; i < KL.length; i++) KL[i] |= crop[i] << 4; LC = new Blocks(Uint8Array, HN, 3, KL, null, NZ); }
export const dropLand = () => { KL = null; };
let grounded; export const onGround = new Promise(r => { grounded = r; });      // heights and classes are there
// Heights come as what is left of each when west + north - northwest is taken away, sign in the lowest bit, in bands of 64 rows (all low bytes, then all high ones; tools/hanover/east.py: packed). They are worked out as they arrive: whole, the bytes would be another 98 MB
async function heights() {
  const r = await fetch('data/height.bin'); if (!r.ok) throw new Error('height.bin ' + r.status); let S = r.body.getReader(), f = await S.read(); const packed = f.value?.[0] === 0x1f, first = f.value; let given = false;
  const src = new ReadableStream({ async pull(c) { if (!given) { given = true; c.enqueue(first); return; } const q = await S.read(); if (q.done) c.close(); else c.enqueue(q.value); } }), rd = (packed ? src.pipeThrough(new DecompressionStream('gzip')) : src).getReader();
  const o = new Uint16Array(HN * NZ), m = HN * 64, b = new Uint8Array(m * 2); let at = 0, i = 0;
  const band = () => { for (let k = 0; k < m; k++, i++) { const v = b[k] | b[k + m] << 8, x = k % HN; o[i] = ((v >> 1) ^ -(v & 1)) + (i < HN ? x ? o[i - 1] : 0 : x ? o[i - 1] + o[i - HN] - o[i - HN - 1] : o[i - HN]); } at = 0; };
  for (;;) { const { done, value } = await rd.read(); if (done) break; for (let p = 0; p < value.length;) { const n = Math.min(value.length - p, m * 2 - at); b.set(value.subarray(p, p + n), at); p += n; at += n; if (at === m * 2) band(); } }
  if (i !== o.length) throw new Error('height.bin does not fit the map'); return o;
}
export async function loadGround(step) {
  const [h, k, c] = await Promise.all([heights(), gz('data/klass.bin'), gz('data/cover.bin.gz')]); COVER.data = new Uint8Array(c); COVER.fix?.(COVER.data); step?.();
  H16 = h; KL = new Uint8Array(k); COVER.land?.(H16); grounded();
}
let fine = null; export const setFine = f => { fine = f; };      // metre-scale shape beside roads (field.js)
export const height = (x, z) => fine?.(x, z) ?? coarse(x, z);
export function coarse(x, z) {
  if (x > EAST) x = 2 * EAST - x; else if (x < -WEST) x = -2 * WEST - x; if (z > SOUTH) z = 2 * SOUTH - z; else if (z < -HALF) z = -2 * HALF - z;      // beyond the edge: mirrored (outskirts.js)
  const u = clamp((x + WEST) / CELL - .5, 0, HN - 1.001), v = clamp((z + HALF) / CELL - .5, 0, NZ - 1.001), i = u | 0, j = v | 0, a = u - i, b = v - j, k = j * HN + i;
  if (H8) return 200 + .01 * ((h8(i, j) * (1 - a) + h8(i + 1, j) * a) * (1 - b) + (h8(i, j + 1) * (1 - a) + h8(i + 1, j + 1) * a) * b);
  return 200 + .01 * ((H16[k] * (1 - a) + H16[k + 1] * a) * (1 - b) + (H16[k + HN] * (1 - a) + H16[k + HN + 1] * a) * b);
}
// the heights in little more than half the space, once everything is placed: a byte a cell, counted from the lowest of its 8 x 8 cells after their common slope (whole cm a cell) is taken away. Exact in 19 squares of 20; where one still spans more than 2.55 m the steps are 2 or 4 cm and so on
let H8 = null, HB, HS, HX, HZ; const h8 = (i, j) => { const q = (j >> 3) * (HN >> 3) + (i >> 3); return HB[q] + HX[q] * (i & 7) + HZ[q] * (j & 7) + (H8[j * HN + i] << HS[q]); };
export const heightIJ = (i, j) => H8 ? h8(i, j) : H16[j * HN + i];
// the mean of the 4 x 4 cells of a 16 m square
export function mean16(i, j) {
  let s = 8; if (!H8) { for (let b = 0; b < 4; b++) for (let a = 0, o = (j * 4 + b) * HN + i * 4; a < 4; a++) s += H16[o + a]; return s >> 4; }
  const q = (j >> 1) * (HN >> 3) + (i >> 1); let v = 0; for (let b = 0, o = j * 4 * HN + i * 4; b < 4; b++, o += HN) v += H8[o] + H8[o + 1] + H8[o + 2] + H8[o + 3]; return s + 16 * HB[q] + HX[q] * (i & 1 ? 88 : 24) + HZ[q] * (j & 1 ? 88 : 24) + (v << HS[q]) >> 4;
}
export function packHeights() {
  const m = HN >> 3, k2 = m * (NZ >> 3), r = new Uint8Array(HN * NZ), lo = new Int32Array(k2), sh = new Uint8Array(k2), X = new Int16Array(k2), Z = new Int16Array(k2), v = new Int32Array(64);
  for (let q = 0; q < k2; q++) { const o = ((q / m | 0) * HN + q % m) * 8; let gx = 0, gz = 0; for (let i = 0; i < 64; i++) { const h = v[i] = H16[o + (i >> 3) * HN + (i & 7)]; gx += i & 4 ? h : -h; gz += i & 32 ? h : -h; } gx = Math.round(gx / 128); gz = Math.round(gz / 128); let a = 1e9, b = -1e9; for (let i = 0; i < 64; i++) { const h = v[i] -= gx * (i & 7) + gz * (i >> 3); if (h < a) a = h; if (h > b) b = h; }
    let s = 0; while (b - a + (1 << s >> 1) >> s > 255) s++; lo[q] = a; sh[q] = s; X[q] = gx; Z[q] = gz; for (let i = 0; i < 64; i++) r[o + (i >> 3) * HN + (i & 7)] = v[i] - a + (1 << s >> 1) >> s; }
  HB = lo; HS = sh; HX = X; HZ = Z; H8 = r; drop(H16); H16 = null;
}
export function normal(x, z, out) { const e = 2, a = height(x - e, z) - height(x + e, z), b = height(x, z - e) - height(x, z + e); return out.set(a, 2 * e, b).normalize(); }
let cell = null; export const setCell = f => { cell = f; };      // a finer grid over part of the map (block.js): -1 outside it
const land = (x, z) => { const v = cell ? cell(x, z) : -1; return v < 0 ? LC.at(clamp((x + WEST) / CELL | 0, 0, HN - 1), clamp((z + HALF) / CELL | 0, 0, NZ - 1)) : v; };
let cut = null; export const setCut = f => { cut = f; };      // cut.js: what a combine has taken counts as stubble
export const klass = (x, z) => land(x, z) & 15, cropRaw = (x, z) => land(x, z) >> 4, crop = (x, z) => { const c = land(x, z) >> 4; return c && cut ? cut(x, z, c) : c; }, cropIJ = (i, j) => LC.at(i, j) >> 4, land8 = (i, j) => LC.at(i, j);
