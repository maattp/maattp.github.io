// Phones: pictures are squeezed to BC7 (a quarter of the size, no visible loss) by the graphics chip itself while loading. Nothing is kept or even decoded on the script side.
// squeeze(images, opts) returns a texture, or null where this is off (desktop, or no BC support): callers then make an ordinary one.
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
let D = null, enc, smp; const mip = {};
export function startSqueeze(renderer) {
  const d = renderer.backend.device; if (!d.features.has('texture-compression-bc')) return; D = d; enc = d.createComputePipeline({ layout: 'auto', compute: { module: d.createShaderModule({ code: ENC }), entryPoint: 'main' } }); smp = d.createSampler({ minFilter: 'linear', magFilter: 'linear' });
}
const blit = f => mip[f] ||= (m => D.createRenderPipeline({ layout: 'auto', vertex: { module: m, entryPoint: 'vs' }, fragment: { module: m, entryPoint: 'fs', targets: [{ format: f }] }, primitive: { topology: 'triangle-list' } }))(D.createShaderModule({ code: MIP }));
// images: one picture or canvas, a list of them (an array texture), or a GPU texture. w, h: size of one layer; a tall picture is cut into layers of that height
export function squeeze(images, { srgb = false, w, h, wrap = false, aniso = 4, array = false } = {}) {
  if (!D) return null; const list = Array.isArray(images) ? images : [images], ready = list[0].createView ? list[0] : null; w ||= list[0].width; h ||= list[0].height; if (w % 4 || h % 4) return null;
  const n = ready ? 1 : list.length > 1 ? list.length : Math.round(list[0].height / h), mips = Math.floor(Math.log2(Math.max(w, h))) + 1, f = 'rgba8unorm' + (srgb ? '-srgb' : ''), size = [w, h, n], E = GPUTextureUsage;
  const src = ready || D.createTexture({ size, format: f, viewFormats: ['rgba8unorm'], mipLevelCount: mips, usage: E.TEXTURE_BINDING | E.COPY_DST | E.RENDER_ATTACHMENT });
  if (!ready) for (let l = 0; l < n; l++) D.queue.copyExternalImageToTexture({ source: list.length > 1 ? list[l] : list[0], origin: [0, list.length > 1 ? 0 : l * h] }, { texture: src, origin: [0, 0, l] }, [w, h]);
  const out = D.createTexture({ size, format: 'bc7-rgba-unorm' + (srgb ? '-srgb' : ''), mipLevelCount: src.mipLevelCount, usage: E.TEXTURE_BINDING | E.COPY_DST }), row = v => v + 15 & ~15, bw = w >> 2, bh = h >> 2, buf = D.createBuffer({ size: row(bw) * bh * 16, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC });
  const view = (l, m, format) => src.createView({ dimension: '2d', baseArrayLayer: l, arrayLayerCount: 1, baseMipLevel: m, mipLevelCount: 1, format }), L = enc.getBindGroupLayout(0);
  for (let l = 0; l < n; l++) {
    const c = D.createCommandEncoder(); if (!ready) for (let m = 1; m < mips; m++) { const p = c.beginRenderPass({ colorAttachments: [{ view: view(l, m, f), loadOp: 'clear', storeOp: 'store' }] }), q = blit(f); p.setPipeline(q); p.setBindGroup(0, D.createBindGroup({ layout: q.getBindGroupLayout(0), entries: [{ binding: 0, resource: view(l, m - 1, f) }, { binding: 1, resource: smp }] })); p.draw(3); p.end(); }
    for (let m = 0; m < src.mipLevelCount; m++) { const mw = Math.max(1, w >> m) + 3 >> 2, mh = Math.max(1, h >> m) + 3 >> 2, p = c.beginComputePass(); p.setPipeline(enc); p.setBindGroup(0, D.createBindGroup({ layout: L, entries: [{ binding: 0, resource: view(l, m, 'rgba8unorm') }, { binding: 1, resource: { buffer: buf } }] })); p.dispatchWorkgroups(mw + 7 >> 3, mh + 7 >> 3); p.end(); c.copyBufferToTexture({ buffer: buf, bytesPerRow: row(mw) * 16 }, { texture: out, mipLevel: m, origin: [0, 0, l] }, [mw * 4, mh * 4]); }
    D.queue.submit([c.finish()]);
  }
  buf.destroy(); if (!ready) src.destroy(); for (const i of ready ? [] : list) { i.close?.(); if (i.getContext) i.width = i.height = 1; }
  const t = new THREE.ExternalTexture(out); t.image = { width: w, height: h, depth: n }; if (n > 1 || array) t.isArrayTexture = true; t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; t.flipY = false; t.generateMipmaps = false; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.anisotropy = aniso; if (wrap) t.wrapS = t.wrapT = THREE.RepeatWrapping; return t;
}
