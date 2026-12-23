// CPU side of the land: height, land class and water level lookups. Everything that stands on the map asks here.
import { gz, drop, Blocks, HALF, SOUTH, HN, NZ, CELL, clamp } from './core.js';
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
export async function loadGround(step) {
  const [h, k, c] = await Promise.all([gz('data/height.bin'), gz('data/klass.bin'), gz('data/cover.bin.gz')]); COVER.data = new Uint8Array(c); COVER.fix?.(COVER.data); step?.();
  const b = new Uint8Array(h), n = HN * NZ, o = H16 = new Uint16Array(n); KL = new Uint8Array(k);
  for (let z = 0, i = 0; z < NZ; z++) {
    let p = z ? o[(z - 1) * HN] : 0;
    for (let x = 0; x < HN; x++, i++) { const v = b[i] | b[i + n] << 8; p = p + ((v >> 1) ^ -(v & 1)) & 65535; o[i] = p; }
  }
  COVER.land?.(o); drop(h); grounded();
}
let fine = null; export const setFine = f => { fine = f; };      // metre-scale shape beside roads (field.js)
export const height = (x, z) => fine?.(x, z) ?? coarse(x, z);
export function coarse(x, z) {
  if (x > HALF) x = 2 * HALF - x; else if (x < -HALF) x = -2 * HALF - x; if (z > SOUTH) z = 2 * SOUTH - z; else if (z < -HALF) z = -2 * HALF - z;      // beyond the edge: mirrored (outskirts.js)
  const u = clamp((x + HALF) / CELL - .5, 0, HN - 1.001), v = clamp((z + HALF) / CELL - .5, 0, NZ - 1.001), i = u | 0, j = v | 0, a = u - i, b = v - j, k = j * HN + i;
  if (H8) return 200 + .01 * ((h8(i, j) * (1 - a) + h8(i + 1, j) * a) * (1 - b) + (h8(i, j + 1) * (1 - a) + h8(i + 1, j + 1) * a) * b);
  return 200 + .01 * ((H16[k] * (1 - a) + H16[k + 1] * a) * (1 - b) + (H16[k + HN] * (1 - a) + H16[k + HN + 1] * a) * b);
}
// the heights in half the space, once everything is placed: a byte a cell, counted from the lowest of its 8 x 8 cells. Where those span more than 2.55 m the steps are 2 or 4 cm and so on
let H8 = null, HB, HS; const h8 = (i, j) => { const q = (j >> 3) * (HN >> 3) + (i >> 3); return HB[q] + (H8[j * HN + i] << HS[q]); };
export const heightIJ = (i, j) => H8 ? h8(i, j) : H16[j * HN + i];
export function packHeights() {
  const m = HN >> 3, k2 = m * (NZ >> 3), r = new Uint8Array(HN * NZ), lo = new Uint16Array(k2), sh = new Uint8Array(k2);
  for (let q = 0; q < k2; q++) { const o = ((q / m | 0) * HN + q % m) * 8; let a = 65535, b = 0; for (let z = 0; z < 8; z++) for (let x = 0; x < 8; x++) { const v = H16[o + z * HN + x]; if (v < a) a = v; if (v > b) b = v; } let s = 0; while (b - a + (1 << s >> 1) >> s > 255) s++; lo[q] = a; sh[q] = s; for (let z = 0; z < 8; z++) for (let x = 0; x < 8; x++) { const k = o + z * HN + x; r[k] = H16[k] - a + (1 << s >> 1) >> s; } }
  HB = lo; HS = sh; H8 = r; drop(H16); H16 = null;
}
export function normal(x, z, out) { const e = 2, a = height(x - e, z) - height(x + e, z), b = height(x, z - e) - height(x, z + e); return out.set(a, 2 * e, b).normalize(); }
let cell = null; export const setCell = f => { cell = f; };      // a finer grid over part of the map (block.js): -1 outside it
const land = (x, z) => { const v = cell ? cell(x, z) : -1; return v < 0 ? LC.at(clamp((x + HALF) / CELL | 0, 0, HN - 1), clamp((z + HALF) / CELL | 0, 0, NZ - 1)) : v; };
export const klass = (x, z) => land(x, z) & 15, crop = (x, z) => land(x, z) >> 4, cropIJ = (i, j) => LC.at(i, j) >> 4, land8 = (i, j) => LC.at(i, j);
