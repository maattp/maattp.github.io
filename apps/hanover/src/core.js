// Shared state, loaders and small helpers.
import * as THREE from 'three/webgpu';
import { uniform } from './fast.js';
export { THREE };
export const HALF = 11264, SIZE = 22528, HN = 5632, CELL = 4;
export const Q = new URLSearchParams(location.search);
export const PHONE = Q.has('phone') ? Q.get('phone') !== '0' : /iPhone|iPad|Android/.test(navigator.userAgent) || navigator.maxTouchPoints > 1 && matchMedia('(pointer: coarse)').matches;   // smaller buffers, shorter ranges, touch controls
export const U = {
  time: uniform(0), dt: uniform(0.016), frame: uniform(0),
  sunDir: uniform(new THREE.Vector3(0.4, 0.7, 0.3).normalize()), sunCol: uniform(new THREE.Color(1, 1, 1)),
  cam: uniform(new THREE.Vector3()), night: uniform(0), wet: uniform(0), wind: uniform(1), cloud: uniform(0.2), haze: uniform(1),
};
export const S = { tod: 15.2, player: null, vehicle: null, quality: 1 };   // time of day in hours, live game state
export async function gz(url) {
  const r = await fetch(url); if (!r.ok) throw new Error(url + ' ' + r.status);
  let b = await r.arrayBuffer(); const h = new Uint8Array(b, 0, 2);
  if (h[0] === 0x1f && h[1] === 0x8b) b = await new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
  return b;
}
export async function bitmap(url, opt) { const r = await fetch(url); if (!r.ok) throw new Error(url + ' ' + r.status); return createImageBitmap(await r.blob(), { premultiplyAlpha: 'none', colorSpaceConversion: 'none', ...opt }); }
export const clamp = (v, a, b) => v < a ? a : v > b ? b : v, lerp = (a, b, t) => a + (b - a) * t;
export const smooth = (a, b, v) => { const t = clamp((v - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
export function rng(s) { return () => { s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
// ---- layered scan textures: colour in texC (sRGB), normal.xy + roughness in texN
export let texC, texN, texMean;
export async function loadScans() {
  const n = 16, s = 1024, m = await (await fetch('tex/means.json')).json(); texMean = m.mean;
  const cv = new OffscreenCanvas(s, s), g = cv.getContext('2d', { willReadFrequently: true });
  const C = new Uint8Array(n * s * s * 4), N = new Uint8Array(n * s * s * 4);
  await Promise.all([...Array(n * 2).keys()].map(async i => {
    const l = i >> 1, b = await bitmap(`tex/${l}${i & 1 ? 'n' : 'c'}.webp`);
    g.drawImage(b, 0, 0); (i & 1 ? N : C).set(g.getImageData(0, 0, s, s).data, l * s * s * 4); b.close();
  }));
  const mk = (d, srgb) => { const t = new THREE.DataArrayTexture(d, s, s, n); t.format = THREE.RGBAFormat; t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.anisotropy = 8; t.generateMipmaps = true; t.needsUpdate = true; return t; };
  texC = mk(C, true); texN = mk(N, false);
}
