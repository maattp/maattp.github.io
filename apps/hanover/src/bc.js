// Pictures are squeezed to BC7, or to ASTC 4x4 where the chip cannot read BC7 (iPhones before the 15 Pro, most Android phones): a quarter of the size, no visible loss, by the graphics chip itself while loading. Nothing is kept or even decoded on the script side.
// squeeze(images, opts) returns a texture, or null where this is off (neither format, or ?raw=tex). ?tc=astc forces ASTC: callers then make an ordinary one.
import * as THREE from 'three/webgpu';
const ENC = `
@group(0) @binding(0) var t: texture_2d<f32>; @group(0) @binding(1) var<storage, read_write> o: array<vec4u>;
fn quant(v: vec4f) -> vec4f { let c = clamp(v, vec4f(0), vec4f(255)); let a = clamp(round(c / 2), vec4f(0), vec4f(127)) * 2; let b = clamp(round((c - 1) / 2), vec4f(0), vec4f(127)) * 2 + 1; let da = a - c; let db = b - c; return select(b, a, dot(da, da) <= dot(db, db)); }
@compute @workgroup_size(8, 8) fn main(@builtin(global_invocation_id) id: vec3u) {
  let dim = textureDimensions(t); let bl = (dim + vec2u(3)) / 4; if (any(id.xy >= bl)) { return; }
  var p: array<vec4f, 16>; var m = vec4f(0); for (var i = 0u; i < 16; i++) { p[i] = textureLoad(t, min(id.xy * 4 + vec2u(i & 3, i >> 2), dim - vec2u(1)), 0) * 255; m += p[i]; } m /= 16;
  var C = mat4x4f(vec4f(0), vec4f(0), vec4f(0), vec4f(0)); for (var i = 0u; i < 16; i++) { let d = p[i] - m; C[0] += d * d.x; C[1] += d * d.y; C[2] += d * d.z; C[3] += d * d.w; }
  let vr = vec4f(C[0].x, C[1].y, C[2].z, C[3].w); let hi = max(max(vr.x, vr.y), max(vr.z, vr.w)); var ax = select(select(select(C[3], C[2], vr.z == hi), C[1], vr.y == hi), C[0], vr.x == hi);
  for (var k = 0; k < 6; k++) { let q = C * ax; ax = q / max(length(q), 1e-6); }
  var lo = 1e9; var up = -1e9; for (var i = 0u; i < 16; i++) { let s = dot(p[i] - m, ax); lo = min(lo, s); up = max(up, s); } if (hi < .01) { lo = 0; up = 0; ax = vec4f(0); }
  var a = m + ax * lo; var b = m + ax * up; var ix: array<u32, 16>;
  for (var k = 0; k < 3; k++) {
    let qa = quant(a); let qb = quant(b); let d = qb - qa; let l = max(dot(d, d), 1e-6); var aa = 0.; var ab = 0.; var bb = 0.; var sa = vec4f(0); var sb = vec4f(0);
    for (var i = 0u; i < 16; i++) { ix[i] = u32(clamp(round(dot(p[i] - qa, d) / l * 15), 0, 15)); let w = f32(ix[i]) / 15; let v = 1 - w; aa += v * v; ab += v * w; bb += w * w; sa += p[i] * v; sb += p[i] * w; }
    let det = aa * bb - ab * ab; if (k == 2 || det < 1e-4) { a = qa; b = qb; break; } a = (sa * bb - sb * ab) / det; b = (sb * aa - sa * ab) / det;
  }
  if (ix[0] > 7) { let c = a; a = b; b = c; for (var i = 0u; i < 16; i++) { ix[i] = 15 - ix[i]; } }
  let A = vec4u(a); let B = vec4u(b); let r = A >> vec4u(1); let s = B >> vec4u(1); var w = vec4u(0);
  w.x = 64u | (r.x << 7) | (s.x << 14) | (r.y << 21) | (s.y << 28); w.y = (s.y >> 4) | (r.z << 3) | (s.z << 10) | (r.w << 17) | (s.w << 24) | ((A.x & 1) << 31);
  w.z = (B.x & 1) | (ix[0] << 1); for (var i = 1u; i < 8; i++) { w.z |= ix[i] << (i * 4); } for (var i = 8u; i < 16; i++) { w.w |= ix[i] << (i * 4 - 32); }
  o[id.y * ((bl.x + 15) & ~15u) + id.x] = w;
}`, MIP = `
@group(0) @binding(0) var t: texture_2d<f32>; @group(0) @binding(1) var s: sampler; struct V { @builtin(position) p: vec4f, @location(0) u: vec2f };
@vertex fn vs(@builtin(vertex_index) i: u32) -> V { let q = vec2f(f32(i & 1) * 4 - 1, f32(i >> 1) * 4 - 1); return V(vec4f(q, 0, 1), vec2f(q.x + 1, 1 - q.y) / 2); }
@fragment fn fs(v: V) -> @location(0) vec4f { return textureSampleLevel(t, s, v.u, 0); }`;
// ASTC 4x4, one partition. Opaque blocks: RGB ends and 4-bit weights; others: RGBA ends and 3-bit weights. What is left for the ends is 192 levels in both (6 bits and a trit): Q192 gives the code nearest to a byte and what it unpacks to, TR packs five trits.
const T192 = () => { const val = [], tr = new Uint32Array(243).fill(999), q = new Uint32Array(256); for (let v = 0; v < 192; v++) { const m = v & 63, t = v >> 6, b = i => m >> i & 1, A = b(0) ? 511 : 0, B = b(5) << 8 | b(4) << 7 | b(3) << 6 | b(2) << 5 | b(1) << 4 | b(5); let T = t * 5 + B ^ A; T = A & 128 | T >> 2; val[v] = T; }
  for (let i = 0; i < 256; i++) { let k = 0; for (let v = 1; v < 192; v++) if (Math.abs(val[v] - i) < Math.abs(val[k] - i)) k = v; q[i] = k | val[k] << 8; }
  for (let T = 0; T < 256; T++) { const b = (h, l) => T >> l & (1 << h - l + 1) - 1; let C, t3, t4, t0, t1, t2; if (b(4, 2) === 7) { C = b(7, 5) << 2 | b(1, 0); t4 = t3 = 2; } else { C = b(4, 0); if (b(6, 5) === 3) { t4 = 2; t3 = b(7, 7); } else { t4 = b(7, 7); t3 = b(6, 5); } }
    const c = i => C >> i & 1; if ((C & 3) === 3) { t2 = 2; t1 = c(4); t0 = c(3) << 1 | c(2) & ~c(3) & 1; } else if ((C >> 2 & 3) === 3) { t2 = 2; t1 = 2; t0 = C & 3; } else { t2 = c(4); t1 = C >> 2 & 3; t0 = c(1) << 1 | c(0) & ~c(1) & 1; } const k = t0 + 3 * t1 + 9 * t2 + 27 * t3 + 81 * t4; if (tr[k] === 999) tr[k] = T; } return [q, tr]; };
const ENCA = () => { const [q, tr] = T192(), L = a => `array<u32, ${a.length}>(${[...a].join(',')})`; return `
@group(0) @binding(0) var t: texture_2d<f32>; @group(0) @binding(1) var<storage, read_write> o: array<vec4u>; const Q = ${L(q)}; const TR = ${L(tr)}; var<private> w: array<u32, 4>;
fn code(v: f32) -> u32 { return Q[u32(clamp(round(v), 0, 255))]; } fn quant(v: vec4f) -> vec4f { return vec4f(f32(code(v.x) >> 8), f32(code(v.y) >> 8), f32(code(v.z) >> 8), f32(code(v.w) >> 8)); }
fn put(at: u32, n: u32, v: u32) { let k = at >> 5; let s = at & 31; w[k] |= v << s; if (s + n > 32) { w[k + 1] |= v >> (32 - s); } }
@compute @workgroup_size(8, 8) fn main(@builtin(global_invocation_id) id: vec3u) {
  let dim = textureDimensions(t); let bl = (dim + vec2u(3)) / 4; if (any(id.xy >= bl)) { return; }
  var p: array<vec4f, 16>; var m = vec4f(0); for (var i = 0u; i < 16; i++) { p[i] = textureLoad(t, min(id.xy * 4 + vec2u(i & 3, i >> 2), dim - vec2u(1)), 0) * 255; m += p[i]; } m /= 16;
  var C = mat4x4f(vec4f(0), vec4f(0), vec4f(0), vec4f(0)); for (var i = 0u; i < 16; i++) { let d = p[i] - m; C[0] += d * d.x; C[1] += d * d.y; C[2] += d * d.z; C[3] += d * d.w; }
  let vr = vec4f(C[0].x, C[1].y, C[2].z, C[3].w); let hi = max(max(vr.x, vr.y), max(vr.z, vr.w)); var ax = select(select(select(C[3], C[2], vr.z == hi), C[1], vr.y == hi), C[0], vr.x == hi);
  for (var k = 0; k < 6; k++) { let q = C * ax; ax = q / max(length(q), 1e-6); }
  var lo = 1e9; var up = -1e9; for (var i = 0u; i < 16; i++) { let s = dot(p[i] - m, ax); lo = min(lo, s); up = max(up, s); } if (hi < .01) { lo = 0; up = 0; ax = vec4f(0); }
  let solid = m.w > 254.9; let top = select(7., 15., solid); if (solid) { ax.w = 0; }
  var a = m + ax * lo; var b = m + ax * up; var ix: array<u32, 16>;
  for (var k = 0; k < 3; k++) {
    let qa = quant(a); let qb = quant(b); let d = qb - qa; let l = max(dot(d, d), 1e-6); var aa = 0.; var ab = 0.; var bb = 0.; var sa = vec4f(0); var sb = vec4f(0);
    for (var i = 0u; i < 16; i++) { ix[i] = u32(clamp(round(dot(p[i] - qa, d) / l * top), 0, top)); let w1 = f32(ix[i]) / top; let v = 1 - w1; aa += v * v; ab += v * w1; bb += w1 * w1; sa += p[i] * v; sb += p[i] * w1; }
    let det = aa * bb - ab * ab; if (k == 2 || det < 1e-4) { a = qa; b = qb; break; } a = (sa * bb - sb * ab) / det; b = (sb * aa - sa * ab) / det;
  }
  if (a.x + a.y + a.z > b.x + b.y + b.z) { let c = a; a = b; b = c; for (var i = 0u; i < 16; i++) { ix[i] = u32(top) - ix[i]; } }
  w = array<u32, 4>(0, 0, 0, 0); let n = select(8u, 6u, solid); put(0, 17, select(0x53u | (12u << 13), 0x242u | (8u << 13), solid)); var c: array<u32, 10>; for (var i = 0u; i < 4; i++) { c[i * 2] = code(a[i]) & 255; c[i * 2 + 1] = code(b[i]) & 255; } for (var i = n; i < 10; i++) { c[i] = 0; }
  var at = 17u; for (var g = 0u; g < n; g += 5) { let T = TR[(c[g] >> 6) + 3 * (c[g + 1] >> 6) + 9 * (c[g + 2] >> 6) + 27 * (c[g + 3] >> 6) + 81 * (c[g + 4] >> 6)]; let sh = array<u32, 6>(0, 2, 4, 5, 7, 8); for (var i = 0u; i < 5 && g + i < n; i++) { put(at, 6, c[g + i] & 63); at += 6; let k = sh[i + 1] - sh[i]; put(at, k, (T >> sh[i]) & ((1u << k) - 1)); at += k; } }
  let bits = select(3u, 4u, solid); for (var i = 0u; i < 16; i++) { for (var k = 0u; k < bits; k++) { put(127 - (i * bits + k), 1, (ix[i] >> k) & 1); } }
  o[id.y * ((bl.x + 15) & ~15u) + id.x] = vec4u(w[0], w[1], w[2], w[3]);
}`; };
let D = null, enc, smp, kind = 'bc7-rgba-unorm'; const mip = {};
export function startSqueeze(renderer) {
  const d = renderer.backend.device; const bc = d.features.has('texture-compression-bc') && new URLSearchParams(location.search).get('tc') !== 'astc'; if (!bc && !d.features.has('texture-compression-astc')) return; if (!bc) kind = 'astc-4x4-unorm'; D = d; enc = d.createComputePipeline({ layout: 'auto', compute: { module: d.createShaderModule({ code: bc ? ENC : ENCA() }), entryPoint: 'main' } }); smp = d.createSampler({ minFilter: 'linear', magFilter: 'linear' });
}
const blit = f => mip[f] ||= (m => D.createRenderPipeline({ layout: 'auto', vertex: { module: m, entryPoint: 'vs' }, fragment: { module: m, entryPoint: 'fs', targets: [{ format: f }] }, primitive: { topology: 'triangle-list' } }))(D.createShaderModule({ code: MIP }));
// images: one picture or canvas, a list of them (an array texture), or a GPU texture. w, h: size of one layer; a tall picture is cut into layers of that height
export function squeeze(images, { srgb = false, w, h, wrap = false, aniso = 4, array = false } = {}) {
  if (!D) return null; const list = Array.isArray(images) ? images : [images], ready = list[0].createView ? list[0] : null; w ||= list[0].width; h ||= list[0].height; if (w % 4 || h % 4) return null;
  const n = ready ? 1 : list.length > 1 ? list.length : Math.round(list[0].height / h), mips = Math.floor(Math.log2(Math.max(w, h))) + 1, f = 'rgba8unorm' + (srgb ? '-srgb' : ''), size = [w, h, n], E = GPUTextureUsage;
  const src = ready || D.createTexture({ size, format: f, viewFormats: ['rgba8unorm'], mipLevelCount: mips, usage: E.TEXTURE_BINDING | E.COPY_DST | E.RENDER_ATTACHMENT });
  if (!ready) for (let l = 0; l < n; l++) D.queue.copyExternalImageToTexture({ source: list.length > 1 ? list[l] : list[0], origin: [0, list.length > 1 ? 0 : l * h] }, { texture: src, origin: [0, 0, l] }, [w, h]);
  const out = D.createTexture({ size, format: kind + (srgb ? '-srgb' : ''), mipLevelCount: src.mipLevelCount, usage: E.TEXTURE_BINDING | E.COPY_DST }), row = v => v + 15 & ~15, bw = w >> 2, bh = h >> 2, buf = D.createBuffer({ size: row(bw) * bh * 16, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC });
  const view = (l, m, format) => src.createView({ dimension: '2d', baseArrayLayer: l, arrayLayerCount: 1, baseMipLevel: m, mipLevelCount: 1, format }), L = enc.getBindGroupLayout(0);
  for (let l = 0; l < n; l++) {
    const c = D.createCommandEncoder(); if (!ready) for (let m = 1; m < mips; m++) { const p = c.beginRenderPass({ colorAttachments: [{ view: view(l, m, f), loadOp: 'clear', storeOp: 'store' }] }), q = blit(f); p.setPipeline(q); p.setBindGroup(0, D.createBindGroup({ layout: q.getBindGroupLayout(0), entries: [{ binding: 0, resource: view(l, m - 1, f) }, { binding: 1, resource: smp }] })); p.draw(3); p.end(); }
    for (let m = 0; m < src.mipLevelCount; m++) { const mw = Math.max(1, w >> m) + 3 >> 2, mh = Math.max(1, h >> m) + 3 >> 2, p = c.beginComputePass(); p.setPipeline(enc); p.setBindGroup(0, D.createBindGroup({ layout: L, entries: [{ binding: 0, resource: view(l, m, 'rgba8unorm') }, { binding: 1, resource: { buffer: buf } }] })); p.dispatchWorkgroups(mw + 7 >> 3, mh + 7 >> 3); p.end(); c.copyBufferToTexture({ buffer: buf, bytesPerRow: row(mw) * 16 }, { texture: out, mipLevel: m, origin: [0, 0, l] }, [mw * 4, mh * 4]); }
    D.queue.submit([c.finish()]);
  }
  buf.destroy(); if (!ready) src.destroy(); for (const i of ready ? [] : list) { i.close?.(); if (i.getContext) i.width = i.height = 1; }
  const t = new THREE.ExternalTexture(out); t.image = { width: w, height: h, depth: n }; if (n > 1 || array) t.isArrayTexture = true; t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; t.flipY = false; t.generateMipmaps = false; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.anisotropy = aniso; if (wrap) t.wrapS = t.wrapT = THREE.RepeatWrapping; return t;
}

// The same for a big picture while playing: tile by tile, one for each next(), and only one tile is ever held uncompressed. levels: how many sizes; tile must be a multiple of 2^(levels + 1). Without compression an ordinary texture comes at once
export function* squeezeTiles(img, { tile = 1024, levels = 9, aniso = 4 } = {}) {
  const w = img.width, h = img.height, E = GPUTextureUsage; if (!D) { const t = new THREE.Texture(img); t.colorSpace = THREE.SRGBColorSpace; t.flipY = false; t.anisotropy = aniso; t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; t.needsUpdate = true; return t; }
  const out = D.createTexture({ size: [w, h], format: kind + '-srgb', mipLevelCount: levels, usage: E.TEXTURE_BINDING | E.COPY_DST }), f = 'rgba8unorm-srgb', src = D.createTexture({ size: [tile, tile], format: f, viewFormats: ['rgba8unorm'], mipLevelCount: levels, usage: E.TEXTURE_BINDING | E.COPY_DST | E.RENDER_ATTACHMENT }), row = v => v + 15 & ~15, bw = tile >> 2, buf = D.createBuffer({ size: row(bw) * bw * 16, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC }), view = (m, format) => src.createView({ baseMipLevel: m, mipLevelCount: 1, format }), q = blit(f), L = enc.getBindGroupLayout(0), VS = [], VU = []; for (let m = 0; m < levels; m++) { VS.push(view(m, f)); VU.push(view(m, 'rgba8unorm')); } yield;
  for (let y = 0; y < h; y += tile) for (let x = 0; x < w; x += tile) { const tw = Math.min(tile, w - x), th = Math.min(tile, h - y); /* cut out beforehand: from the whole sheet the first copy takes 17 ms */ let cut = null, bad = null; createImageBitmap(img, x, y, tw, th, { premultiplyAlpha: 'none', colorSpaceConversion: 'none' }).then(v => { cut = v; }, e => { bad = e; }); while (!cut && !bad) yield 1; if (bad) throw bad; D.queue.copyExternalImageToTexture({ source: cut }, { texture: src }, [tw, th]); cut.close(); const c = D.createCommandEncoder();
    for (let m = 1; m < levels; m++) { const p = c.beginRenderPass({ colorAttachments: [{ view: VS[m], loadOp: 'clear', storeOp: 'store' }] }); p.setPipeline(q); p.setBindGroup(0, D.createBindGroup({ layout: q.getBindGroupLayout(0), entries: [{ binding: 0, resource: VS[m - 1] }, { binding: 1, resource: smp }] })); p.draw(3); p.end(); }
    for (let m = 0; m < levels; m++) { const s = tile >> m + 2, mw = (tw >> m) + 3 & ~3, mh = (th >> m) + 3 & ~3, p = c.beginComputePass(); p.setPipeline(enc); p.setBindGroup(0, D.createBindGroup({ layout: L, entries: [{ binding: 0, resource: VU[m] }, { binding: 1, resource: { buffer: buf } }] })); p.dispatchWorkgroups(s + 7 >> 3, s + 7 >> 3); p.end(); c.copyBufferToTexture({ buffer: buf, bytesPerRow: row(s) * 16 }, { texture: out, mipLevel: m, origin: [x >> m, y >> m] }, [mw, mh]); }
    D.queue.submit([c.finish()]); yield; }
  buf.destroy(); src.destroy(); img.close?.(); const t = new THREE.ExternalTexture(out); t.image = { width: w, height: h, depth: 1 }; t.colorSpace = THREE.SRGBColorSpace; t.flipY = false; t.generateMipmaps = false; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.anisotropy = aniso; t.userData = { gpu: out }; return t;
}
