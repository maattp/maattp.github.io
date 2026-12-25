// Safari puts a checking step of its own round every draw whose count the graphics chip worked out (drawIndexedIndirect). After a jump that step sometimes never ended: the picture stood still for three
// seconds and the graphics chip was taken away (tools/hanover/jump.js). So there the counts are read back, and the same draws are given plain numbers.
// They are two or three pictures old. Each draw asks for a few more than were counted, or plants would blink while the view turns; those extra places hold plants of an earlier picture, which does no harm.
import { Q } from './core.js';
const ON = Q.has('plain') ? Q.get('plain') !== '0' : /^Apple/.test(navigator.vendor), all = new Map(); let be = null, set = false;
export const watch = (attr, cap, least = null, flat = null) => { if (ON) all.set(attr, { attr, cap, least, flat, buf: null, a: new Uint32Array(attr.array), top: new Float32Array(attr.array.length / 5), free: [] }); };      // attr: five numbers to a draw, cap: the most each draw may ask for, least(draw): the fewest, flat[draw]: whether it is a card where the number of corners would mislead
export function readCounts(renderer) {      // once a picture, after the counting
  if (!ON) return; be ||= renderer.backend; const dv = be.device; let enc = null; const sent = [];
  for (const k of all.values()) {
    if (!k.buf) { k.buf = be.get(k.attr).buffer; if (!k.buf) continue; by.set(k.buf, k); for (let i = 0; i < 3; i++) k.free.push(dv.createBuffer({ size: k.a.byteLength, usage: GPUBufferUsage.MAP_READ | GPUBufferUsage.COPY_DST })); }
    const f = k.free.pop(); if (!f) continue; enc ||= dv.createCommandEncoder(); enc.copyBufferToBuffer(k.buf, 0, f, 0, f.size); sent.push([k, f]);
  }
  if (enc) dv.queue.submit([enc.finish()]); for (const [k, f] of sent) f.mapAsync(GPUMapMode.READ).then(() => { const now = new Uint32Array(f.getMappedRange()); if (short.on) for (let j = 1; j < now.length; j += 5) if (now[j]) { short.n++; const d = now[j] - asked(k, j - 1); if (d > 0) { const w = 'x' + now[j - 1]; (short.by ||= {})[w] = (short.by[w] || 0) + d; short.draws++; short.plants += d; short.of += now[j]; } } k.a.set(now); for (let j = 0; j < k.top.length; j++) k.top[j] = Math.max(now[j * 5 + 1], k.top[j] * .98); f.unmap(); k.free.push(f); }, () => {});
  if (!set) { set = true; const P = GPURenderPassEncoder.prototype, was = P.drawIndexedIndirect; P.drawIndexedIndirect = function (b, o) { const k = by.get(b); if (!k) return was.call(this, b, o); const j = o / 4, a = k.a; this.drawIndexed(a[j], asked(k, j), a[j + 2], 0, a[j + 4]); }; }
}
const by = new Map(), asked = (k, j) => { const n = k.a[j + 1]; const card = k.flat?.[j / 5] ?? k.a[j] <= 60; return Math.min(k.cap[j / 5], card ? Math.max(n + 800 + (n >> 1), k.top[j / 5] | 0, k.least ? k.least(j / 5) : 0) : n ? n + Math.max(6, n >> 2) : 1); };      // flat cards cost next to nothing, so they get the wide margin
export const askedFor = (attr, j) => { const k = all.get(attr); return k ? asked(k, j * 5) : 1e9; };
export const short = { on: Q.has('short'), n: 0, draws: 0, plants: 0, of: 0 };      // ?short: how often a draw asked for too few
