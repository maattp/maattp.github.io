// The town as it was built once, offline, by the game's own code (tools/hanover/bake.mjs runs city.js, houses.js and yards.js in Chrome and saves the result here).
// Building 12 500 houses and their yards at every start cost seconds and left the script heap full of holes; now a start reads finished meshes, and house records are unpacked only for the squares near the player.
// data/town.bin: u32 header length, header JSON, then gzipped pieces: solids (collision boxes, driveways, shrubs), the distant meshes, and one piece of house records per 512 m square.
import { THREE, HALF, WEST, Q, drop, PHONE, LEAN } from './core.js';
import { coverHash } from './ground.js';
import { h1 } from './trees.js';
import { Feed } from './fast.js';
import { marked, together } from './chunks.js';
export const TOWN = { on: false, stale: '' };
let head = null, body = null, S = null, cut = 0;
const fnv = (h, a) => { for (let i = 0; i < a.length; i++) h = Math.imul(h ^ a[i], 16777619); return h >>> 0; };
// what the bake depends on that other people edit: which plots downtown and on the strip replace town houses, and the paving they correct
export const inputs = C => fnv(fnv(2166136261, Int32Array.from([...(C.plots || []).flat(2), ...C.list.filter(b => b.k === 'dt').flatMap(b => [b.x, b.z])], v => Math.round(v * 100))), [coverHash()]);
const unzip = async (o, n) => new Response(new Response(body.subarray(o - cut, o - cut + n)).body.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
export async function loadTown() {
  if (Q.has('raw') || Q.get('bake') === '1') return false; const r = await fetch('data/town.bin'); if (!r.ok) return false;
  const b = await r.arrayBuffer(), n = new Uint32Array(b, 0, 1)[0]; head = JSON.parse(new TextDecoder().decode(new Uint8Array(b, 4, n))); body = new Uint8Array(b, 4 + n);
  const s = await unzip(...head.solids), at = head.sol, get = (T, k) => new T(s, at[k][0], at[k][1]); S = { cat: get(Int32Array, 'cat'), w0: get(Int32Array, 'w0'), W: get(Float32Array, 'W'), P: get(Float32Array, 'P'), key: get(Int32Array, 'key'), k0: get(Int32Array, 'k0'), ids: get(Int32Array, 'ids'), cells: new Map(), a: new Map(), b: new Map() };
  for (let i = 0; i < S.key.length; i++) S.cells.set(S.key[i], i); return TOWN.on = true;
}
// call once the hand-made plots are known: a bake made for other plots shows houses standing in them
export function checkTown(C) { const h = inputs(C); if (h !== head.inputs) wrong('plots or paving'); }
// the survey files themselves, by content. Only on the machine they are edited on: a player would fetch 30 MB for nothing (hashing needs https or localhost anyway)
const SURVEY = ['buildings.json.gz', 'roads.json.gz', 'surf.bin', 'height.bin', 'cover.bin.gz', 'klass.bin', 'roofs.bin', 'pools.json', 'block.bin', 'lanes.json.gz'];
export async function survey() { const all = []; for (const f of SURVEY) all.push(...new Uint8Array(await crypto.subtle.digest('SHA-256', await (await fetch('data/' + f)).arrayBuffer())).slice(0, 8)); return [...new Uint8Array(await crypto.subtle.digest('SHA-256', new Uint8Array(all)))].slice(0, 12).map(v => v.toString(16).padStart(2, '0')).join(''); }
const wrong = why => { TOWN.stale = 'data/town.bin is out of date (' + why + ' changed): run node bake.mjs in tools/hanover'; console.error(TOWN.stale); window.__h?.errors.push(TOWN.stale); };
export async function checkSurvey() { if (TOWN.on && !PHONE && /^(localhost|127\.0\.0\.1)$/.test(location.hostname) && await survey() !== head.survey) wrong('survey data'); }
// ---- collision boxes: kept as flat numbers, handed out as the small objects the callers expect. Recently used ones are kept in two generations, so the same building is the same object
const KIND = ['house', 'barn', 'shed', 'industrial', 'shop', 'church', 'school', 'apartment', 'hangar', 'yard'];
const make = i => { const W = [], c = S.cat[i]; for (let q = S.w0[i] * 10, e = S.w0[i + 1] * 10; q < e; q += 10) W.push({ x: S.W[q], z: S.W[q + 1], w: S.W[q + 2], d: S.W[q + 3], a: S.W[q + 4], c: S.W[q + 5], s: S.W[q + 6], t: S.W[q + 7], e: S.W[q + 8], r: S.W[q + 9] }); return { id: i, k: KIND[c & 15], u: c >> 4 & 1, nw: c >> 5 & 1, x: S.P[i * 4], z: S.P[i * 4 + 1], y: S.P[i * 4 + 2], lo: S.P[i * 4 + 3], W }; };
const solid = i => { const o = S.a.get(i) || S.b.get(i) || make(i); if (S.a.get(i)) return o; if (S.a.size > 600) { S.b = S.a; S.a = new Map(); } S.a.set(i, o); return o; };
export function solidsAt(q, more) { const k = S.cells.get(q); if (k === undefined) return more; const out = more ? more.slice() : []; for (let i = S.k0[k]; i < S.k0[k + 1]; i++) out.push(solid(S.ids[i])); return out; }
// every box of every building (not the yard things): f(x, z, w, d, cos, sin); every house: g(x, z, isNew)
export function eachBox(f) { for (let i = 0; i < S.cat.length; i++) if ((S.cat[i] & 15) !== 9) for (let q = S.w0[i] * 10, e = S.w0[i + 1] * 10, W = S.W; q < e; q += 10) f(W[q], W[q + 1], W[q + 2], W[q + 3], W[q + 5], W[q + 6]); }
export function eachHouse(g) { for (let i = 0; i < S.cat.length; i++) if ((S.cat[i] & 15) === 0) g(S.P[i * 4], S.P[i * 4 + 1], S.cat[i] >> 5 & 1); }
// all buildings of a kind, in the order of the survey: made for the caller, not kept
export const allOf = kind => { const k = KIND.indexOf(kind), out = []; for (let i = 0; i < S.cat.length; i++) if ((S.cat[i] & 15) === k) { out.push(S.a.get(i) || make(i)); } return out; };
export const extras = async () => { const j = JSON.parse(new TextDecoder().decode(await unzip(...head.extras))), one = { drives: [1] }, D = []; for (let i = 0; i < j.drives.length; i += 9) { const [x0, z0, x1, z1, y1, w, k, real, d] = j.drives.slice(i, i + 9); D.push({ x0, z0, x1, z1, y1, w, k, real: !!real, b: d ? one : null }); } const T = []; for (let i = 0; i < j.shrubs.length; i += 6) T.push(j.shrubs.slice(i, i + 6)); return { drives: D, shrubs: T, names: j.names }; };
// ---- distant meshes
export const farList = () => head.far;
// planes of bytes: neighbours in a plane are alike, which is what gzip likes. Positions are steps of 1/1024 m from the vertex before
export const farBytes = async f => new Uint8Array(await unzip(f.o, f.n));
// all go through one set of arrays, as big as the biggest needs: 63 MB of new ones would all lie about until the browser cleans up
let one = null; const room = () => { const v = Math.max(...head.far.map(f => f.v)), m = Math.max(...head.far.map(f => f.i)); return one = { P: new Float32Array(v * 3), N: new Int8Array(v * 4), U: new Uint16Array(v * 4), K: new Uint16Array(v * 4), I: new Uint32Array(m) }; };
// the distant meshes are all in: let go of the arrays and of their part of the file, half of it. The records are its last part
export function farDone() { if (one && !PHONE) { Object.values(one).forEach(drop); one = null; } if (cut || PHONE) return; const o = Math.min(...head.rec.map(r => r.o)), b = body.slice(o); drop(body); body = b; cut = o; }
export function farMesh(f, b) {
  const v = f.v, m = f.i, { P, N, U, K, I } = one || room(); let q = 0;
  for (let k = 0; k < 3; k++) { let s = f.p[k]; const a = q, c = q + v, d = q + v * 2; for (let i = 0; i < v; i++) { const z = b[a + i] | b[c + i] << 8 | b[d + i] << 16; s += z >> 1 ^ -(z & 1); P[i * 3 + k] = s / 1024; } q += v * 3; }
  for (let k = 0; k < 3; k++) { for (let i = 0; i < v; i++) N[i * 4 + k] = b[q + i]; q += v; }
  for (const A of [U, K]) for (let k = 0; k < 4; k++) { const c = q + v; for (let i = 0; i < v; i++) A[i * 4 + k] = b[q + i] | b[c + i] << 8; q += v * 2; }
  let s = 0; const c = q + m; for (let i = 0; i < m; i++) { const z = b[q + i] | b[c + i] << 8; I[i] = s += z >> 1 ^ -(z & 1); }
  drop(b); const d = new Feed(P, N, new Float16Array(U.buffer), new Float16Array(K.buffer), I, v, m); d.g.pieces = marked(f.sq.map(a => [0, a]), I, P, m); return d;
}
// ---- house records of one 512 m square
export const squares = () => head.rec;
// room for the fullest square: a store that grows while driving copies megabytes and sets off a collection
export const mostIn = () => head.most;
// one line of JSON to a building, so that they can be unpacked one at a time
export const records = async r => new TextDecoder().decode(await unzip(r.o, r.n));

// ================ the other side: run by tools/hanover/bake.mjs with ?bake=1
const gzip = async a => new Uint8Array(await new Response(new Response(a).body.pipeThrough(new CompressionStream('gzip'))).arrayBuffer());
const SKIP = new Set(['at', 'lot', 'keep', 'wings', 'front', 'drives', 'porch', 'deck', 'F0', 'gy', 'pools', 'off', 'walk0', 'walk', 'drive', 'st', 'wall', 'wc', 'stone']);
const tidy = (k, v) => typeof v === 'number' && !Number.isInteger(v) ? +v.toFixed(5) : v;
export async function bakeTown(C, B) {
  const H = { inputs: inputs(C), survey: await survey(), far: [], rec: [], most: B.most }, parts = []; let off = 0; const add = async a => { const z = await gzip(a), r = [off, z.length]; parts.push(z); off += z.length; return r; };
  // solids
  const id = new Map(), cat = [], w0 = [0], W = [], P = [], key = [], k0 = [0], ids = [];
  const enter = b => { let i = id.get(b); if (i === undefined) { id.set(b, i = cat.length); const k = KIND.indexOf(b.k); if (k < 0) throw new Error('kind ' + b.k); cat.push(k | (b.u ? 16 : 0) | (b.nw || b.era === 'nw' ? 32 : 0)); P.push(b.x, b.z, b.y, b.lo); for (const w of b.W) W.push(w.x, w.z, w.w, w.d, w.a, w.c, w.s, w.t || 0, w.e, w.r); w0.push(W.length / 10); } return i; }; for (const b of C.list) if (b.k !== 'dt') enter(b);      // in the order of the survey: traffic.js draws lots over them
  for (const [q, l] of [...C.solids].sort((a, b) => a[0] - b[0])) { const n = ids.length; for (const b of l) if (b.k !== 'dt') ids.push(enter(b)); if (ids.length > n) { key.push(q); k0.push(ids.length); } }
  { const A = { cat: Int32Array.from(cat), w0: Int32Array.from(w0), W: Float32Array.from(W), P: Float32Array.from(P), key: Int32Array.from(key), k0: Int32Array.from(k0), ids: Int32Array.from(ids) }, all = new Uint8Array(Object.values(A).reduce((s, a) => s + a.byteLength, 0)); H.sol = {}; let o = 0; for (const k in A) { all.set(new Uint8Array(A[k].buffer), o); H.sol[k] = [o, A[k].length]; o += A[k].byteLength; } H.solids = await add(all); }
  H.extras = await add(JSON.stringify({ drives: C.driveways.flatMap(d => [d.x0, d.z0, d.x1, d.z1, d.y1, d.w, d.k, d.real ? 1 : 0, d.b?.drives?.length ? 1 : 0]), shrubs: B.shrubs.flatMap(s => [...s, h1(s[0], s[1])])        /* its kind hangs on its exact place, which is rounded here */, names: B.names }, tidy));
  // distant meshes
  for (const { x, z, c } of B.far) {
    const v = c.nv, m = c.ni, b = new Uint8Array(v * 28 + m * 2); let q = 0; const zz = (d, bits) => { const u = (d << 1 ^ d >> 31) >>> 0; if (u >= 2 ** bits) throw new Error('step too long'); return u; };
    for (let k = 0; k < 3; k++) { let s = Math.round(c.P[k] * 1024); for (let i = 0; i < v; i++) { const p = Math.round(c.P[i * 3 + k] * 1024), u = zz(p - s, 24); s = p; b[q + i] = u; b[q + v + i] = u >> 8; b[q + v * 2 + i] = u >> 16; } q += v * 3; }
    for (let k = 0; k < 3; k++) { for (let i = 0; i < v; i++) b[q + i] = c.N[i * 3 + k]; q += v; }
    for (const F of [c.U, c.C]) { const A = new Uint16Array(F.buffer); for (let k = 0; k < 4; k++) { for (let i = 0; i < v; i++) { b[q + i] = A[i * 4 + k]; b[q + v + i] = A[i * 4 + k] >> 8; } q += v * 2; } }
    let s = 0; for (let i = 0; i < m; i++) { const u = zz(c.I[i] - s, 16); s = c.I[i]; b[q + i] = u; b[q + m + i] = u >> 8; } q += m * 2;
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(c.P.slice(0, v * 3), 3)); g.computeBoundingSphere(); const e = g.boundingSphere, r = await add(b.subarray(0, q)); c.fi = H.far.length; H.far.push({ x, z, v, m, i: m, o: r[0], n: r[1], sq: (c.M || [[0, 0]]).map((q, i) => i ? q[1] : 0), p: [0, 1, 2].map(k => Math.round(c.P[k] * 1024)), s: [e.center.x, e.center.y, e.center.z, e.radius].map(t => +t.toFixed(3)) });
  }
  // records, square by square: first every building, then the yards, as they are drawn. fat: where the house sits in the distant mesh [mesh, first index, count]
  const sq = new Map(); for (const b of together(C.list)) { if (b.k === 'dt') continue; const x = (b.x + WEST) / 512 | 0, z = (b.z + HALF) / 512 | 0, k = z * 100 + x; let l = sq.get(k); if (!l) sq.set(k, l = { x, z, L: [] }); const o = {}; for (const q in b) if (!SKIP.has(q) && (q !== 'p' || b.k !== 'house') && b[q] !== undefined) o[q] = b[q]; if (b.k === 'house') o.fat = (b.at || []).filter(e => e[0].fi !== undefined).map(e => [e[0].fi, e[1], e[2]]); l.L.push(o); }
  for (const { x, z, L } of [...sq.values()].sort((a, b) => a.z - b.z || a.x - b.x)) { const r = await add(L.map(o => JSON.stringify(o, tidy) + '\n').join('')); H.rec.push({ f: [...new Set(L.flatMap(o => (o.fat || []).map(e => e[0])))], x: (x + .5) * 512 - WEST, z: (z + .5) * 512 - HALF, c: L.length, o: r[0], n: r[1] }); }
  let t = new TextEncoder().encode(JSON.stringify(H)); const pad = new Uint8Array(t.length + 3 & ~3).fill(32); pad.set(t); const out = new Uint8Array(4 + pad.length + off); new Uint32Array(out.buffer, 0, 1)[0] = pad.length; out.set(pad, 4); let o = 4 + pad.length; for (const p of parts) { out.set(p, o); o += p.length; } return out;
}
