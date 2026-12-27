// Roads, kerbs, paint, sidewalks, driveways, poles and wires, as they were built once offline (tools/hanover/bake.mjs) and are brought in around the camera.
// roads.js and props.js still hold the code that makes them: the bake runs it, and ?raw=1 shows it directly. Built at every start they were 190 MB of graphics memory for the whole map.
// Each kind of thing lives in one pair of buffers of fixed size, big enough for the fullest place on the map. A pack (one 512 m square) takes a stretch of them and gives it back behind you:
// nothing is made or thrown away while driving. Until a pack is there the ground texture shows the road.
// data/land/index.json: what is where. data/land/<x>_<z>.bin: gzipped packs of one 2048 m region; data/land/far.bin: pavement, which is seen from everywhere.
import { THREE, HALF, WEST, SIZE, SIZEZ, PHONE, LEAN, LESS, Q, clamp, drop } from './core.js';
import { ranged, pieces, longer, seen, inside } from './chunks.js'; import { QL } from './quality.js';
import { R3, Mail } from './fast.js';
import { RG } from './field.js';
const F32 = Float32Array, I8 = Int8Array, U8 = Uint8Array, F16 = Float16Array;
// attribute: name, how it is written (q steps of 1/scale from the vertex before, n unit vector in bytes, b bytes, h half floats, f floats), numbers to a vertex, scale
const ROAD = [['position', 'q', 3, 1024], ['normal', 'n', 4], ['rA', 'q', 4, 512], ['rB', 'b', 4]], PROP = [['position', 'q', 3, 1024], ['normal', 'n', 4], ['pc', 'h', 4], ['pu', 'f', 2]], WIRE = [['position', 'q', 3, 1024], ['wd', 'h', 4]];
const GL = { q: [F32, false], n: [I8, true], b: [U8, true], h: [F16, false], f: [F32, false] }, BY = { q: 3, n: 1, b: 1, h: 2, f: 4 };
// see: how far off its nearest edge a piece is still drawn (metres), on a phone and elsewhere. side: times QL.side, the range of kerbs, paint and sidewalks at this quality level; most: the largest QL.side there is, for the size of the buffers
export const SETS = { pave: { L: ROAD, see: [4200, 1e9], far: 1 }, field: { L: ROAD, see: [2500, 6000], far: 1 }, kerb: { L: ROAD, see: [560, 560], side: 1 }, paint: { L: ROAD, see: [480, 480], side: 1 }, walk: { L: ROAD, see: [1500, 1500], side: 1 }, prop: { L: PROP, see: [800, 1500] }, wire: { L: WIRE, see: [560, 640] } };
const NAMES = Object.keys(SETS), see = (s, k = QL.side) => SETS[s].see[PHONE ? 0 : 1] * (SETS[s].side ? k : [1, .65, .45, .3][LESS]), MOST = LESS ? .26 : LEAN ? .36 : PHONE ? .45 : 1, PACK = 512, REGION = 2048;
export const PC = { on: false, stale: '', raw: null, stats: null };
const fnv = (h, a, k) => { for (let i = 0; i < a.length; i++) h = Math.imul(h ^ Math.round(a[i] * k), 16777619); return h >>> 0; };
let index = null;
// changes whenever the outlines, kerbs or heights of the roads do
const roadsNow = () => fnv(fnv(fnv(2166136261, RG.x, 100), RG.y, 100), RG.k, 100);
export async function loadPieces() { if (Q.has('raw') || Q.has('bake')) { PC.raw = new Map(); return; } const r = await fetch('data/land/index.json'); if (!r.ok) { PC.raw = new Map(); return; } index = await r.json(); PC.on = true; }
export function checkRoads() { if (PC.on && roadsNow() !== index.roads) wrong('roads or paving'); }
let posts = 0; export const checkProps = h => { posts = h; if (PC.on && h !== index.posts) wrong('poles or signs'); };
const wrong = why => { PC.stale = 'data/land is out of date (' + why + ' changed): run node bake.mjs in tools/hanover'; console.error(PC.stale); window.__h?.errors.push(PC.stale); };
// what roads.js and props.js have built, piece by piece: { a: arrays in the order of the layout, nv, i: indices, ni }
export function offer(set, list) { if (!PC.raw.has(set)) PC.raw.set(set, []); for (const p of list) if (p.ni) { const P = p.a[0], b = new THREE.Box3(), v = new THREE.Vector3(); for (let i = 0; i < p.nv; i++) b.expandByPoint(v.fromArray(P, i * 3)); const s = b.getBoundingSphere(new THREE.Sphere()); PC.raw.get(set).push({ ...p, s: [s.center.x, s.center.y, s.center.z, s.radius] }); } }
// pieces of all sets gathered into packs: { x, z (corner of its square), far, S: [{ set, nv, ni, parts: [[first index, count, sphere x y z r]], list }] }
function gather() {
  const M = new Map(); for (const set of NAMES) for (const p of PC.raw.get(set) || []) { const far = SETS[set].far || 0, C = far ? REGION : PACK, x = clamp((p.s[0] + WEST) / C | 0, 0, Math.ceil(SIZE / C) - 1), z = clamp((p.s[2] + HALF) / C | 0, 0, Math.ceil(SIZEZ / C) - 1), k = far * 1e4 + z * 100 + x; let q = M.get(k); if (!q) M.set(k, q = { k, x: x * C - WEST, z: z * C - HALF, far, S: [] }); let e = q.S.find(e => e.set === set); if (!e) q.S.push(e = { set, nv: 0, ni: 0, parts: [], list: [] }); e.parts.push([e.ni, p.ni, ...p.s]); e.list.push(p); e.nv += p.nv; e.ni += p.ni; }
  return [...M.values()].sort((a, b) => a.k - b.k);
}
// ---- one stretch of numbers after another, cut from a fixed length
class Room {
  constructor(n) { this.n = n; this.free = [[0, n]]; this.used = 0; this.most = 0; }
  take(n) { const F = this.free; let i = -1; for (let j = 0; j < F.length; j++) if (F[j][1] >= n && (i < 0 || F[j][1] < F[i][1])) i = j;      // the gap that fits best
    if (i >= 0) { const o = F[i][0]; if (F[i][1] === n) F.splice(i, 1); else { F[i][0] += n; F[i][1] -= n; } this.used += n; this.most = Math.max(this.most, this.used); return o; } return -1; }
  give(o, n) { const F = this.free; let i = 0; while (i < F.length && F[i][0] < o) i++; F.splice(i, 0, [o, n]); this.used -= n; if (i + 1 < F.length && F[i][0] + F[i][1] === F[i + 1][0]) { F[i][1] += F[i + 1][1]; F.splice(i + 1, 1); } if (i && F[i - 1][0] + F[i - 1][1] === F[i][0]) { F[i - 1][1] += F[i][1]; F.splice(i, 1); } }
}
class Arena {      // the two buffers of one kind of thing, for nv vertices and ni indices
  constructor(set, nv, ni) {
    const g = this.g = new THREE.BufferGeometry(), be = R3.r.backend, D = be.device, L = SETS[set].L; this.L = L; this.V = new Room(nv); this.I = new Room(ni); this.B = []; this.bytes = 0;
    const put = (T, w, norm, n, z, kind) => { const a = new THREE.BufferAttribute(new T(0), w, norm); a.count = n; a.once = true; const b = D.createBuffer({ label: set, size: Math.max(16, n * z + 3 & ~3), usage: (kind === 2 ? GPUBufferUsage.INDEX : GPUBufferUsage.VERTEX) | GPUBufferUsage.COPY_DST }); be.get(a).buffer = b; R3.r._attributes.update(a, kind); this.bytes += b.size; this.B.push([b, z]); return a; };
    for (const [name, k, w] of L) { const [T, norm] = GL[k]; g.setAttribute(name, put(T, w, norm, nv, w * T.BYTES_PER_ELEMENT, 1)); } g.setIndex(put(Uint32Array, 1, false, ni, 4, 2)); g.lean = true; g.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 2e4);
  }
}
// ---- packs as bytes: planes that gzip likes, written by the bake and read back a component at a time
const zig = d => (d << 1 ^ d >> 31) >>> 0, lay = (e, f) => { for (const [, k, w, sc] of SETS[e.set].L) for (let c = 0; c < (k === 'n' ? 3 : w); c++) f(k, c, w, sc); };
const size = q => q.S.reduce((s, e) => { let b = e.ni * 3; lay(e, k => { b += BY[k] * e.nv; }); return s + b; }, 0);
function pack(q) {
  const out = new Uint8Array(size(q)), w3 = (o, n, i, u) => { if (u >= 1 << 24) throw new Error('step too long in ' + q.k); out[o + i] = u; out[o + n + i] = u >> 8; out[o + 2 * n + i] = u >> 16; }; let o = 0;
  for (const e of q.S) { const n = e.nv; let a = -1; lay(e, (k, c, w, sc) => { if (!c) a++; let i = 0, s = 0; const org = a === 0 ? [q.x, 200, q.z][c] : 0; for (const p of e.list) { const A = p.a[a]; for (let v = 0; v < p.nv; v++, i++) { const x = A[v * w + c]; if (k === 'q') { const y = Math.round((x - org) * sc); w3(o, n, i, zig(y - s)); s = y; } else if (k === 'n' || k === 'b') out[o + i] = x; else { const T = k === 'h' ? new Uint8Array(new Float16Array([x]).buffer) : new Uint8Array(new Float32Array([x]).buffer); for (let b = 0; b < T.length; b++) out[o + b * n + i] = T[b]; } } } o += BY[k] * n; });
    let i = 0, s = 0, v0 = 0; for (const p of e.list) { for (let j = 0; j < p.ni; j++, i++) { const v = p.i[j] + v0; w3(o, e.ni, i, zig(v - s)); s = v; } v0 += p.nv; } o += e.ni * 3; }
  return out;
}
const scratch = { f: new F32(0), h: new Uint16Array(0), b: new U8(0), i: new Uint32Array(0) };
// reads a pack step by step: next() does one component or one upload slice and says whether there is more
function* unpack(q, b, mail) {
  let o = 0; for (const e of q.S) {
    const n = e.nv, A = arenas[e.set]; let at = 0;
    for (const [, k, w, sc] of A.L) {
      const S = k === 'q' || k === 'f' ? scratch.f : k === 'h' ? scratch.h : scratch.b, org = at ? [0, 0, 0, 0] : [q.x, 200, q.z];
      for (let c = 0; c < w; c++) {
        if (k === 'n' && c === 3) { for (let i = 0; i < n; i++) S[i * 4 + 3] = 0; continue; }
        if (k === 'q') { const p1 = o + n, p2 = p1 + n, r = org[c], m = 1 / sc; let s = 0; for (let i = 0; i < n; i++) { const z = b[o + i] | b[p1 + i] << 8 | b[p2 + i] << 16; s += z >> 1 ^ -(z & 1); S[i * w + c] = r + s * m; } }
        else if (k === 'n' || k === 'b') for (let i = 0; i < n; i++) S[i * w + c] = b[o + i];
        else if (k === 'h') { const p1 = o + n; for (let i = 0; i < n; i++) S[i * w + c] = b[o + i] | b[p1 + i] << 8; }
        else { const U = new U8(S.buffer), p1 = o + n, p2 = p1 + n, p3 = p2 + n; for (let i = 0; i < n; i++) { const d = (i * w + c) * 4; U[d] = b[o + i]; U[d + 1] = b[p1 + i]; U[d + 2] = b[p2 + i]; U[d + 3] = b[p3 + i]; } }
        o += BY[k] * n; yield;
      }
      const [buf, z] = A.B[at++]; mail.add(buf, e.v * z, S, n * z); while (!mail.step()) yield 1;
    }
    { const I = scratch.i, m = e.ni, p1 = o + m, p2 = p1 + m, HALFN = 60000; let s = e.v; for (let i = 0; i < m; i++) { const z = b[o + i] | b[p1 + i] << 8 | b[p2 + i] << 16; I[i] = s += z >> 1 ^ -(z & 1); if (i % HALFN === HALFN - 1) yield; } o += m * 3; const [buf] = A.B[at]; mail.add(buf, e.i * 4, I, m * 4); while (!mail.step()) yield 1; }
  }
}
// the same from memory, for ?raw=1
function* copy(q, b, mail) { for (const e of q.S) { const A = arenas[e.set]; let v = e.v, i = e.i; for (const p of e.list) { for (const [k, a] of p.a.entries()) { mail.add(A.B[k][0], v * A.B[k][1], a, p.nv * A.B[k][1]); while (!mail.step()) yield 1; } const I = Uint32Array.from(p.i.subarray(0, p.ni), x => x + v); mail.add(A.B[A.L.length][0], i * 4, I, p.ni * 4); while (!mail.step()) yield 1; v += p.nv; i += p.ni; } } }

// Neighbouring parts in eights with a ball round each eight: one that is too far away, or out of view and too far to throw a shadow, is not looked through. What is drawn is the same to the part
const EIGHT = 8, balls = P => { const B = new Float64Array(Math.ceil(P.length / EIGHT) * 4); for (let g = 0; g * EIGHT < P.length; g++) { const Q = P.slice(g * EIGHT, g * EIGHT + EIGHT); let r = 0; for (let k = 0; k < 3; k++) { let lo = 1e9, hi = -1e9; for (const a of Q) { lo = Math.min(lo, a[2 + k] - a[5]); hi = Math.max(hi, a[2 + k] + a[5]); } B[g * 4 + k] = (lo + hi) / 2; } for (const a of Q) r = Math.max(r, Math.hypot(a[2] - B[g * 4], a[3] - B[g * 4 + 1], a[4] - B[g * 4 + 2]) + a[5]); B[g * 4 + 3] = r + .01; } return B; };
let packs = [], arenas = {};
const flat = (q, p) => { const C = q.far ? REGION : PACK, h = C / 2; const x = Math.abs(p.x - q.x - h) - h, z = Math.abs(p.z - q.z - h) - h; return x > 0 ? z > 0 ? Math.sqrt(x * x + z * z) : x : z > 0 ? z : 0; };
const reach = (q, p) => { const f = flat(q, p), y = p.y - q.top; return y > 0 ? Math.sqrt(f * f + y * y) : f; };
// mats: { road, prop, wire }
export function buildPieces(scene, mats) {
  const AHEAD = PHONE ? 90 : 160, KEEP = PHONE ? 140 : 260, raw = !PC.on; packs = raw ? gather() : index.packs.map(([k, x, z, far, o, n, u, S]) => ({ k, x, z, far, o, n, u, S: S.map(([s, nv, ni, parts]) => ({ set: NAMES[s], nv, ni, parts })) }));
  for (const q of packs) { q.see = Math.max(...q.S.map(e => see(e.set, MOST))); q.top = Math.max(...q.S.flatMap(e => e.parts.map(p => p[3] + p[5]))); q.state = 0; for (const e of q.S) { e.v = e.i = -1; e.B = balls(e.parts); } }
  // room for the fullest place: the most that can be wanted at once, with the packs that are kept a little longer behind the car
  const close = (q, mat, n) => { const P = [], m = pieces(new THREE.Mesh(q, mat), P, n); m.userData.P = P; m.name = 'prop-near'; m.frustumCulled = false; m.matrixAutoUpdate = false; m.castShadow = m.receiveShadow = true; g.add(m); return m; };
  const g = new THREE.Group(), draws = []; g.name = 'land'; let mv = 0, mi = 0;
  for (const set of NAMES) { const L = packs.map(q => [q, q.S.find(e => e.set === set)]).filter(e => e[1]); if (!L.length) continue; let nv = 0, ni = 0, r = L[0][0].see + KEEP, np = 0; for (const [, e] of L) { mv = Math.max(mv, e.nv); mi = Math.max(mi, e.ni); np += e.parts.length; }
    if (r > SIZEOF) for (const [, e] of L) { nv += e.nv; ni += e.ni; } else { const n = SIZE / 256, m = SIZEZ / 256, a = new Float64Array(n * m), b = new Float64Array(n * m), at = v => clamp(v, 0, n - 1), atZ = v => clamp(v, 0, m - 1); for (const [q, e] of L) { const C = q.far ? REGION : PACK, i0 = Math.floor((q.x + WEST - r) / 256), i1 = Math.ceil((q.x + WEST + C + r) / 256), j0 = Math.floor((q.z + HALF - r) / 256), j1 = Math.ceil((q.z + HALF + C + r) / 256); for (let j = atZ(j0); j <= atZ(j1); j++) for (let i = at(i0); i <= at(i1); i++) { const dx = Math.max(q.x + WEST - i * 256, i * 256 - q.x - WEST - C, 0), dz = Math.max(q.z + HALF - j * 256, j * 256 - q.z - HALF - C, 0); if (dx * dx + dz * dz < r * r) { a[j * n + i] += e.nv; b[j * n + i] += e.ni; } } } for (let i = 0; i < n * m; i++) { nv = Math.max(nv, a[i]); ni = Math.max(ni, b[i]); } }
    const A = arenas[set] = new Arena(set, Math.ceil(nv * SPARE(set)), Math.ceil(ni * SPARE(set))), mat = mats[SETS[set].L === ROAD ? 'road' : set], mk = (n, sh) => { const m = ranged(set + n, A.g, np, mat); m.castShadow = sh; m.receiveShadow = set !== 'wire'; if (set === 'wire') m.renderOrder = 4; g.add(m); return m; };
    draws.push({ set, L, near: set === 'prop' ? close(A.g, mat, np) : null, m: mk('', false) }); }
  scratch.f = new F32(mv * 4); scratch.h = new Uint16Array(mv * 4); scratch.b = new U8(mv * 4); scratch.i = new Uint32Array(mi); if (!raw) index = null;
  const S = PC.stats = { packs, arenas, draws, full: 0, moved: 0, late: 0, work: 0, bytes: () => Object.values(arenas).reduce((s, a) => s + a.bytes, 0) }, mail = new Mail(); let job = null, asked = 0, files = new Map();
  const fileOf = q => q.far ? 'far' : (((q.x + WEST) / REGION | 0) + '_' + ((q.z + HALF) / REGION | 0));
  const file = name => { let f = files.get(name); if (!f) { files.set(name, f = { b: null, p: null, bad: 0 }); f.p = fetch('data/land/' + name + '.bin').then(r => { if (!r.ok) throw new Error(r.status); return r.arrayBuffer(); }).then(b => { f.b = new U8(b); }, () => { f.bad = performance.now(); }); } return f; };
  const get = async q => { q.state = 1; asked++; try { if (raw) { q.bytes = null; q.state = 2; return; } const f = file(fileOf(q)); await f.p; if (!f.b) { if (performance.now() - f.bad > 3000 || files.get(fileOf(q)) !== f) files.delete(fileOf(q)); q.state = 0; return; } const b = await new Response(new Response(f.b.subarray(q.o, q.o + q.n)).body.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer(); if (q.state === 1) { q.bytes = new U8(b); q.state = 2; } } catch (e) { console.warn('land', q.k, e); const n = fileOf(q); setTimeout(() => { files.delete(n); if (q.state === 1) q.state = 0; }, 3000); } finally { asked--; } };      // a damaged download is fetched again
  let frees = 0; const free = q => { frees++; for (const e of q.S) { if (e.v >= 0) arenas[e.set].V.give(e.v, e.nv); if (e.i >= 0) arenas[e.set].I.give(e.i, e.ni); e.v = e.i = -1; } q.bytes = null; q.state = 0; if (job?.q === q) { job = null; mail.clear(); } };
  // No stretch long enough, though there may be room in all: what is farthest away makes way, and what is refused asks again only once something has gone (Walkerton had no roads after a drive from Hanover)
  const fits = q => { for (const e of q.S) { const A = arenas[e.set]; e.v = A.V.take(e.nv); e.i = A.I.take(e.ni); if (e.v < 0 || e.i < 0) { for (const f of q.S) { if (f.v >= 0) arenas[f.set].V.give(f.v, f.nv); if (f.i >= 0) arenas[f.set].I.give(f.i, f.ni); f.v = f.i = -1; } return false; } } return true; };
  const begin = q => { if (!fits(q)) { const d = reach(q, eye), sets = new Set(q.S.map(e => e.set)), far = packs.filter(o => o !== q && o.state === 3 && reach(o, eye) > d && o.S.some(e => sets.has(e.set))).sort((a, b) => reach(b, eye) - reach(a, eye)); let ok = false; for (const o of far) { free(o); o.wait = frees; S.moved++; if (ok = fits(q)) break; } if (!ok) { S.full++; q.bytes = null; q.state = 0; q.wait = frees; return null; } for (const o of far) if (!o.state) o.wait = frees; } return { q, it: raw ? copy(q, null, mail) : unpack(q, q.bytes, mail) }; };
  let rev = 0, eye = { x: 0, z: 0 }; const done = q => { q.state = 3; q.bytes = null; if (flat(q, eye) < 300) rev++; };
  // of the 2000 packs of the map only those that could come into reach before the camera has gone 32 m, and those that are here: found anew every 32 m, in the order of the whole list
  let near = [], nx = 1e9, nz = 0, turn = 0; const gather32 = p => { nx = p.x; nz = p.z; near = packs.filter(q => q.state || flat(q, p) < q.see + AHEAD + 40); const N = new Set(near); for (const w of draws) w.N = w.L.filter(e => N.has(e[0])); };
  g.userData.update = cam => {
    const p = eye = cam.position, t0 = performance.now(); let best = null, bd = 1e9, next = null, nd = 1e9, late = 0;
    if (Math.abs(p.x - nx) > 22 || Math.abs(p.z - nz) > 22) gather32(p); for (const q of near) { const d = reach(q, p); if (q.state) { if (d > q.see + KEEP) { free(q); continue; } if (q.state === 2 && d < bd && job?.q !== q) { bd = d; best = q; } } else if (d < q.see + AHEAD && d < nd && q.wait !== frees) { nd = d; next = q; } if (q.state < 3 && d < q.see * .5) late++; }
    if (next && asked < (late ? 6 : 2)) get(next); S.late = late;
    if (!raw && files.size > 1 && !asked && turn++ % 20 === 0) for (const [n] of files) if (!packs.some(q => q.state < 3 && fileOf(q) === n && reach(q, p) < q.see + (q.far ? 1e9 : 900))) files.delete(n);
    const until = t0 + (late ? 2 : 1); if (!job && best) job = begin(best); while (job && performance.now() < until) { const r = job.it.next(); if (r.done) { const b = job.q.bytes; done(job.q); if (b) drop(b); job = null; } else if (r.value) break; }
    // what to draw: the pieces in reach and in view. Poles near enough to throw a shadow are drawn whether in view or not
    const f = seen(cam);
    const cast = (PHONE ? 180 : 260) * longer(); for (const w of draws) { w.m.userData.none(); if (w.near) { w.near.userData.P.length = 0; w.near.userData.limS = cast; } const far = see(w.set); for (let i = 0; i < w.N.length; i++) { const q = w.N[i][0], e = w.N[i][1]; if (q.state === 3) for (let k = 0; k < e.parts.length; k++) { if (k % EIGHT === 0) { const B = e.B, g = k / EIGHT * 4, x = B[g], y = B[g + 1], z = B[g + 2], r = B[g + 3], u = x - p.x, v = y - p.y, n = z - p.z, d = Math.sqrt(u * u + v * v + n * n) - r; if (d >= far || !(w.near && d < cast) && !inside(f, x, y, z, r)) { k += EIGHT - 1; continue; } } const a = e.parts[k], dx = a[2] - p.x, dy = a[3] - p.y, dz = a[4] - p.z, d = Math.sqrt(dx * dx + dy * dy + dz * dz) - a[5]; if (d >= far) continue; if (w.near && d < cast) { const o = a.o ||= [0, a[1], new THREE.Sphere(new THREE.Vector3(a[2], a[3], a[4]), a[5])]; o[0] = e.i + a[0]; w.near.userData.P.push(o); continue; } if (inside(f, a[2], a[3], a[4], a[5])) w.m.userData.add(e.i + a[0], a[1]); } } if (w.near) { w.near.userData.P.sort((a, b) => a[0] - b[0]); w.near.visible = w.near.userData.P.length > 0; } }
    S.work = performance.now() - t0;
  };
  // the same roads and walks in another material, for the map of what is paved (grass.js): pick() chooses the pieces round a point, rev() changes when one near the camera has come in
  g.userData.flat = mat => { const D = draws.filter(w => SETS[w.set].L === ROAD).map(w => ({ w, m: ranged(w.set, w.m.geometry, w.L.reduce((n, [, e]) => n + e.parts.length, 0), mat) })); return { meshes: D.map(d => d.m), rev: () => rev, pick(x, z, r) { for (const { w, m } of D) { m.userData.none(); for (const [q, e] of w.L) if (q.state === 3) for (const a of e.parts) if (Math.abs(a[2] - x) < a[5] + r && Math.abs(a[4] - z) < a[5] + r) m.userData.add(e.i + a[0], a[1]); } } }; };
  // before the start: everything in reach of p
  g.userData.ready = async p => { const L = packs.filter(q => q.state < 3 && reach(q, p) < q.see).sort((a, b) => reach(a, p) - reach(b, p)); for (let i = 0; i < L.length; i += 8) { const B = L.slice(i, i + 8); await Promise.all(B.map(async q => { if (!q.state) await get(q); })); for (const q of B) if (q.state === 2) { mail.now = true; const j = begin(q); if (j) { const b = q.bytes; for (const _ of j.it); done(q); if (b) drop(b); } mail.now = false; } } if (!packs.some(q => q.far && q.state < 3)) files.delete('far'); nx = 1e9; };
  scene.add(g); return g;
}
const SIZEOF = 3e4, SPARE = s => s === 'pave' ? 1.3 : 1.06;      // the big squares of pavement leave gaps too short for one another

// ================ the other side: run by tools/hanover/bake.mjs with ?bake=land. Gives [[file name, bytes]]
const gzip = async a => new Uint8Array(await new Response(new Response(a).body.pipeThrough(new CompressionStream('gzip'))).arrayBuffer());
export async function bakePieces() {
  const files = new Map(), out = []; for (const q of gather()) { const name = q.far ? 'far' : (((q.x + WEST) / REGION | 0) + '_' + ((q.z + HALF) / REGION | 0)), z = await gzip(pack(q)); let f = files.get(name); if (!f) files.set(name, f = { n: 0, l: [] }); out.push([q.k, q.x, q.z, q.far, f.n, z.length, size(q), q.S.map(e => [NAMES.indexOf(e.set), e.nv, e.ni, e.parts.map(p => p.map((v, i) => i < 2 ? v : +v.toFixed(2)))])]); f.l.push(z); f.n += z.length; }
  const join = l => { const b = new Uint8Array(l.reduce((s, a) => s + a.length, 0)); let o = 0; for (const a of l) { b.set(a, o); o += a.length; } return b; };
  return [['index.json', new TextEncoder().encode(JSON.stringify({ roads: roadsNow(), posts, packs: out }))], ...[...files].map(([n, f]) => [n + '.bin', join(f.l)])];
}
