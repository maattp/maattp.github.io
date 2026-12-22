// Textures and shader helpers shared by the ground and the roads: extra scans, the crack map, a tiling noise and sampling that does not show its tiles.
import { THREE, PHONE, free, bitmap, squeeze, texC, texN } from './core.js';
import { Fn, vec2, vec3, vec4, float, int, texture, floor, fract, sin, mix, smoothstep, dot, select, step, If } from 'three/tsl';
export let gC, gN, crackT, noiseT, gMean;
const G = 8, S = PHONE ? 512 : 1024;
export async function loadGroundTex() {
  gMean = (await (await fetch('tex/gmeans.json')).json()).mean; noiseT = fin(new THREE.DataTexture(noise(512), 512, 512), false); noiseT.anisotropy = 1;
  { const mk = async (k, srgb) => squeeze(await Promise.all([...Array(G).keys()].map(l => bitmap(`tex/g${l}${k}.webp`, { resizeWidth: S, resizeHeight: S, resizeQuality: 'high' }))), { srgb, w: S, h: S, wrap: true, aniso: PHONE ? 4 : 8 }); gC = await mk('c', true); if (gC) { gN = await mk('n', false); crackT = squeeze(await bitmap('tex/crack.webp'), { wrap: true }) || crack0(await bitmap('tex/crack.webp')); return; } }
  const cv = new OffscreenCanvas(S, S), g = cv.getContext('2d', { willReadFrequently: true }), C = new Uint8Array(G * S * S * 4), N = new Uint8Array(G * S * S * 4);
  await Promise.all([...Array(G * 2).keys()].map(async i => { const l = i >> 1, b = await bitmap(`tex/g${l}${i & 1 ? 'n' : 'c'}.webp`); g.drawImage(b, 0, 0, S, S); (i & 1 ? N : C).set(g.getImageData(0, 0, S, S).data, l * S * S * 4); b.close(); }));
  const mk = (d, srgb) => fin(new THREE.DataArrayTexture(d, S, S, G), srgb); gC = free(mk(C, true)); gN = free(mk(N, false));
  crackT = crack0(await bitmap('tex/crack.webp'));
}
const crack0 = b => { const t = free(fin(new THREE.Texture(b), false)); t.flipY = false; return t; };
const fin = (t, srgb) => { t.format = THREE.RGBAFormat; t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.anisotropy = 4; t.generateMipmaps = true; t.needsUpdate = true; return t; };
// four independent tiling fractal noises: R soft (4 cells across), G medium (16), B ridged, A fine (64). Mean .5, about .2 to .8
function noise(n) {
  const o = new Uint8Array(n * n * 4), layer = (seed, f0, oct, ridge) => { const a = new Float32Array(n * n); let amp = 1; for (let k = 0; k < oct; k++) { const f = f0 << k, h = new Float32Array(f * f); let s = seed * 7919 + k * 104729 | 1; for (let i = 0; i < f * f; i++) { s = Math.imul(s ^ s >>> 15, 0x2c1b3c6d) + 0x9e3779b9 | 0; const t = Math.imul(s ^ s >>> 12, 0x297a2d39); h[i] = ((t ^ t >>> 15) >>> 0) / 4294967296; } const st = n / f;
      for (let y = 0; y < n; y++) { const v = y / st, j = v | 0, b0 = v - j, b = b0 * b0 * b0 * (b0 * (b0 * 6 - 15) + 10), j1 = (j + 1) % f; for (let x = 0; x < n; x++) { const u = x / st, i = u | 0, c0 = u - i, c = c0 * c0 * c0 * (c0 * (c0 * 6 - 15) + 10), i1 = (i + 1) % f, q = (h[j * f + i] * (1 - c) + h[j * f + i1] * c) * (1 - b) + (h[j1 * f + i] * (1 - c) + h[j1 * f + i1] * c) * b; a[y * n + x] += amp * (ridge ? 1 - Math.abs(q * 2 - 1) : q); } } amp *= .5; }
    let m = 0, v = 0; for (const q of a) m += q; m /= a.length; for (const q of a) v += (q - m) ** 2; v = Math.sqrt(v / a.length); return a.map(q => .5 + (q - m) / v * .16); };
  [layer(1, 4, 6), layer(2, 16, 5), layer(3, 8, 5, true), layer(4, 64, 3)].forEach((a, c) => { for (let i = 0; i < n * n; i++) o[i * 4 + c] = Math.max(0, Math.min(255, a[i] * 255)); }); return o;
}
// everything here takes explicit derivatives, so it is safe inside branches
export const nz = (uv, dx, dy) => dx ? texture(noiseT, uv).grad(dx, dy) : texture(noiseT, uv).level(0);
export const raw = (t, l, uv, dx, dy) => texture(t, uv).depth(int(l)).grad(dx, dy);
export const crack = (uv, dx, dy) => texture(crackT, uv).grad(dx, dy);
export const hash1 = p => fract(sin(p.mul(127.1).add(11.7)).mul(43758.5453)), hash2 = p => fract(sin(dot(p, vec2(127.1, 311.7))).mul(43758.5453));
// one scan laid twice with offsets that change every few metres: no visible repeat. k01: a slow noise. Returns colour; the offsets are reused for the normal
// between the changes one of the two has no weight and is not looked up at all: that is half the ground, and these are most of the lookups on the screen
export const loose = (t, l, uv, dx, dy, k01) => { const k = k01.mul(9).toVar(), i = floor(k).toVar(), f = smoothstep(.25, .75, fract(k)).toVar(), o = q => sin(vec2(3, 7).mul(q)).mul(.5), p = step(.5, f).toVar(), r = raw(t, l, uv.add(o(i.add(p))), dx, dy).toVar(), g = mix(f, f.oneMinus(), p).toVar(); If(g.greaterThan(.002), () => { r.assign(mix(r, raw(t, l, uv.add(o(i.add(p.oneMinus()))), dx, dy), g)); }); return r; };
export const sc = (l, uv, dx, dy, k) => loose(texC, l, uv, dx, dy, k), sn = (l, uv, dx, dy, k) => loose(texN, l, uv, dx, dy, k);
export const gc = (l, uv, dx, dy, k) => loose(gC, l, uv, dx, dy, k), gn = (l, uv, dx, dy, k) => loose(gN, l, uv, dx, dy, k);
