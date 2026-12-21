// CPU side of the land: height, land class and water level lookups. Everything that stands on the map asks here.
import { gz, HALF, HN, CELL, clamp } from './core.js';
export let H16, KL;                        // u16 cm above 200 m; land class
export async function loadGround(step) {
  const [h, k] = await Promise.all([gz('data/height.bin'), gz('data/klass.bin')]); step?.();
  const b = new Uint8Array(h), n = HN * HN, o = H16 = new Uint16Array(n); KL = new Uint8Array(k);
  for (let z = 0, i = 0; z < HN; z++) {
    let p = z ? o[(z - 1) * HN] : 0;
    for (let x = 0; x < HN; x++, i++) { const v = b[i] | b[i + n] << 8; p = p + ((v >> 1) ^ -(v & 1)) & 65535; o[i] = p; }
  }
}
export function height(x, z) {
  const u = clamp((x + HALF) / CELL - .5, 0, HN - 1.001), v = clamp((z + HALF) / CELL - .5, 0, HN - 1.001), i = u | 0, j = v | 0, a = u - i, b = v - j, k = j * HN + i;
  return 200 + .01 * ((H16[k] * (1 - a) + H16[k + 1] * a) * (1 - b) + (H16[k + HN] * (1 - a) + H16[k + HN + 1] * a) * b);
}
export function normal(x, z, out) { const e = 2, a = height(x - e, z) - height(x + e, z), b = height(x, z - e) - height(x, z + e); return out.set(a, 2 * e, b).normalize(); }
export const klass = (x, z) => KL[clamp((z + HALF) / CELL | 0, 0, HN - 1) * HN + clamp((x + HALF) / CELL | 0, 0, HN - 1)];
