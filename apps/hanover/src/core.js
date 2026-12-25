// Shared state, loaders and small helpers.
import * as THREE from 'three/webgpu';
import { uniform, drop, R3 } from './fast.js';
import { squeeze } from './bc.js'; import { vec2 } from 'three/tsl';
export { drop, squeeze };
export { THREE };
// The map is not square and does not have its origin in the middle: x from -WEST to EAST, z from -HALF (north) to SOUTH. SIZE is its width, SIZEZ its height. Grids have HN cells to a row and NZ rows, row 0 in the north, so a cell is always row * HN + column.
// ORG is the north-west corner with its signs turned, for shaders: w.add(ORG) counts metres from there. Past 32768 such a sum is only good to 4 mm, so where the rest within a cell matters take the floor of w itself and add whole cells after it.
export const HALF = 11264, WEST = 16384, SOUTH = 14336, EAST = 19456, SIZE = WEST + EAST, SIZEZ = HALF + SOUTH, CELL = 4, HN = SIZE / CELL, NZ = SIZEZ / CELL;
// how far a place lies inside the map's edge (negative: outside), and where it is on a picture of the whole map (shader)
export const inEdge = (x, z) => Math.min(x + WEST, EAST - x, z + HALF, SOUTH - z), ORG = vec2(WEST, HALF), mapUV = w => w.add(ORG).div(vec2(SIZE, SIZEZ));
export const Q = new URLSearchParams(location.search);
export const PHONE = Q.has('phone') ? Q.get('phone') !== '0' : /iPhone|iPad|Android/.test(navigator.userAgent) || navigator.maxTouchPoints > 1 && matchMedia('(pointer: coarse)').matches;   // smaller buffers, shorter ranges, touch controls
// phones with 6 GB or less, where a page may hold about 1.5 GB: iPhones up to the 15 Plus, told by their screen (Safari does not say how much memory there is; the 15 Pro and the 16 share a size with the 15), Androids by what the browser says
export const ANDROID = PHONE && /Android/.test(navigator.userAgent); let DIED = null; try { DIED = localStorage.getItem('hanover-last') && (ANDROID ? 'Android' : 'yes'); if (DIED && ANDROID) localStorage.setItem('hanover-lean', 1); if (ANDROID && localStorage.getItem('hanover-lean')) DIED = 'Android'; } catch { /* private mode */ }      // main.js: the phone closed the game last time
const side = Math.min(screen.width, screen.height); export const LEAN = Q.has('lean') ? Q.get('lean') !== '0' : PHONE && (/iPhone/.test(navigator.userAgent) ? side < 402 || side === 428 || side === 430 : (navigator.deviceMemory || 8) < 8 || DIED === 'Android');
let small = 0; try { small = +localStorage.getItem('hanover-small') || 0; } catch { /* private mode */ }
// how many times the graphics were stopped on this small phone; once for each start (two places ask)
export const stoppedAgain = () => { try { if (LEAN) localStorage.setItem('hanover-small', Math.min(small + 1, 3)); } catch { /* private mode */ } };
export const FRAIL = LEAN && (!!DIED || small || Q.has('frail'));      // and closed it although it held little: start at Low. hanover-small: the graphics were stopped once (guard.js, main.js)
// what a phone that was stopped goes without: 0 nothing, 1 the far country, distant houses and full-detail parked cars, 2 more of the same. A smaller picture alone saves hardly any memory (v71: 650 MB instead of 700)
// iPhones of the 12, 13 and 14 series (screens 375, 390 and 428 wide) start with 1: no version before ever got through loading on a 13 Pro
const SLIM = PHONE && !Q.has('lean') && /iPhone/.test(navigator.userAgent) && (side < 393 || side === 428);
// 3, the bare version: no grass, no crops, a third of the trees, a short view, at most two pictures waiting for the graphics chip. Every version up to 2 was stopped on a 13 Pro, so those phones start with it
export const LESS = !LEAN ? 0 : Q.has('frail') ? clamp3(+Q.get('frail') || 1) : SLIM ? 3 : Math.min(3, (FRAIL ? 1 : 0) + (small > 1 ? small - 1 : 0)), BARE = LESS > 2; function clamp3(v) { return Math.max(1, Math.min(3, v)); }
export const U = { pix: uniform(.0018),      /* how wide a pixel is, a metre away */
  time: uniform(0), dt: uniform(0.016), frame: uniform(0),
  sunDir: uniform(new THREE.Vector3(0.4, 0.7, 0.3).normalize()), sunCol: uniform(new THREE.Color(1, 1, 1)),
  cam: uniform(new THREE.Vector3()), night: uniform(0), wet: uniform(0), wind: uniform(1), cloud: uniform(0.2), haze: uniform(1), plant: uniform(1), thick: uniform(1), wood: uniform(1), cabin: uniform(0),
  clear: uniform(0),      // behind a vehicle: leaves and twigs closer to the camera than this many metres shrink away
};
export const S = { tod: 15.2, player: null, vehicle: null, quality: 1 };   // time of day in hours, live game state
export const resize = (a, n) => { const b = a.buffer, T = a.constructor; if (b.transfer && a.byteOffset === 0) return new T(b.transfer(n * T.BYTES_PER_ELEMENT)); const c = new T(n); c.set(n < a.length ? a.subarray(0, n) : a); return c; };
// a file of the game; asked for three times, because on a poor line one lost file would take its thing away for the whole visit
export async function get(url) {
  for (let n = 0; ; n++) { let r = null, why = null; try { r = await fetch(url); } catch (e) { why = e; } if (r?.ok) return r; if (n > 1 || r && r.status < 500 && r.status !== 429) throw why || new Error(url + ' ' + r.status); await new Promise(f => setTimeout(f, 500 + n * 2000)); }
}
export async function gz(url) {
  const r = await get(url);
  let b = await r.arrayBuffer(); const h = new Uint8Array(b, 0, 2);
  if (h[0] === 0x1f && h[1] === 0x8b) { const c = b; b = await new Response(new Response(c).body.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer(); drop(c); }
  return b;
}
const RAW = { premultiplyAlpha: 'none', colorSpaceConversion: 'none' };
export async function bitmap(url, opt) {
  const r = await get(url); const b = await createImageBitmap(await r.blob(), { ...RAW, ...opt });
  if (!PHONE || !/leaf|herb|macro|cars\//.test(url) || b.width < 1024) return b; const h = await createImageBitmap(b, { ...RAW, resizeWidth: b.width >> 1, resizeHeight: b.height >> 1, resizeQuality: 'high' }); b.close(); return h;   // a phone gets the big pictures at half size
}
// a texture nobody reads from script: drop the script's copy once it is on the GPU
export const free = (t, own) => { t.onUpdate = () => { t.onUpdate = null; const s = t.source, d = s.data; if (!d) return; if (own) drop(d.data); s.data = { width: d.width, height: d.height, depth: d.depth, data: null }; d.close?.(); if (d.getContext) d.width = d.height = 1; }; return t; };
// send a texture up now instead of at the first frame, so its source does not wait in memory for everything else
export const upload = t => { R3.r.initTexture(t); return t; };
// growable numbers: an array you push to, without the slack and the garbage of a plain one
export class Grow {
  constructor(T = Float32Array, n = 192) { this.a = new T(n); this.length = 0; }
  push() { const n = arguments.length, o = this.length; if (o + n > this.a.length) this.a = resize(this.a, Math.max(o + n, this.a.length * 1.7 | 0)); for (let i = 0; i < n; i++) this.a[o + i] = arguments[i]; return this.length = o + n; }
  take(T) { let r = resize(this.a, this.length); if (T && T !== r.constructor) { const c = new T(r); drop(r); r = c; } this.a = new this.a.constructor(0); this.length = 0; return r; }
}
export const attr = (g, k, norm, T) => { const a = new THREE.BufferAttribute(g.take(T), k, norm); a.own = true; return a; };
export const indexOf = (g, nv) => attr(g, 1, false, nv < 65535 ? Uint16Array : Uint32Array);
// a grid (n cells to a row, m rows) kept in small blocks: a block of one value costs four bytes. a: the values, hi: their high bytes if they come in two planes
export class Blocks {
  constructor(T, n, s, a, hi, m = n) {
    const w = this.w = n >> s, N = w * (m >> s), B = 1 << s, I = this.I = new Int32Array(N); this.s = s; this.m = B - 1; let c = 0;
    for (let q = 0; q < N; q++) { const o = ((q / w | 0) * n + q % w) << s, v = a[o], u = hi ? hi[o] : 0; let same = true; for (let z = 0; z < B && same; z++) for (let k = o + z * n, e = k + B; k < e; k++) if (a[k] !== v || hi && hi[k] !== u) { same = false; break; } I[q] = same ? -1 - (v | u << 8) : c++ << 2 * s; }
    const D = this.D = new T(c << 2 * s); for (let q = 0; q < N; q++) if (I[q] >= 0) { const o = ((q / w | 0) * n + q % w) << s; for (let z = 0, d = I[q]; z < B; z++, d += B) { const k = o + z * n; if (!hi) D.set(a.subarray(k, k + B), d); else for (let x = 0; x < B; x++) D[d + x] = a[k + x] | hi[k + x] << 8; } }
  }
  at(i, j) { const s = this.s, q = this.I[(j >> s) * this.w + (i >> s)]; return q < 0 ? -1 - q : this.D[q + ((j & this.m) << s) + (i & this.m)]; }
}
export const clamp = (v, a, b) => v < a ? a : v > b ? b : v, lerp = (a, b, t) => a + (b - a) * t;
export const smooth = (a, b, v) => { const t = clamp((v - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
// a seed that hangs on a place and not on a place in a list: one road more then changes nothing elsewhere, and the baked files of the other regions stay as they are
export const seedAt = (x, z) => (Math.imul(Math.round(x), 73856093) ^ Math.imul(Math.round(z), 19349663)) >>> 0;
export function rng(s) { return () => { s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
// ---- layered scan textures: colour in texC (sRGB), normal.xy + roughness in texN
export let texC, texN, texMean;
export async function loadScans() {
  const n = 16, s = PHONE ? 512 : 1024, m = await (await fetch('tex/means.json')).json(); texMean = m.mean;
  { const mk = async (k, srgb) => squeeze(await Promise.all([...Array(n).keys()].map(l => bitmap(`tex/${l}${k}.webp`, { resizeWidth: s, resizeHeight: s, resizeQuality: 'high' }))), { srgb, w: s, h: s, wrap: true, aniso: 8 }); texC = await mk('c', true); if (texC) { texN = await mk('n', false); return; } }
  const cv = new OffscreenCanvas(s, s), g = cv.getContext('2d', { willReadFrequently: true });
  const C = new Uint8Array(n * s * s * 4), N = new Uint8Array(n * s * s * 4);
  await Promise.all([...Array(n * 2).keys()].map(async i => {
    const l = i >> 1, b = await bitmap(`tex/${l}${i & 1 ? 'n' : 'c'}.webp`);
    g.drawImage(b, 0, 0, s, s); (i & 1 ? N : C).set(g.getImageData(0, 0, s, s).data, l * s * s * 4); b.close();
  }));
  const mk = (d, srgb) => { const t = new THREE.DataArrayTexture(d, s, s, n); t.format = THREE.RGBAFormat; t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.anisotropy = 8; t.generateMipmaps = true; t.needsUpdate = true; return t; };
  texC = free(mk(C, true)); texN = free(mk(N, false));
}
