// Lists that are only filled while the world is built, or read rarely, as plain numbers. Safari's full clean-up of script memory stops the game for a time that grows with the number of THINGS kept, not their size:
// a million small lists were left over from building the town (tools/hanover/kept.mjs counts them). Called once behind the loading screen, when everything stands.
// a Map from a cell to a list of short lists of n numbers, packed. get() makes the lists again for whoever asks; each() hands the numbers over without making anything
export class Shelf {
  constructor(map, n) { let c = 0; for (const l of map.values()) c += l.length; this.n = n; this.at = new Map(); this.from = new Uint32Array(map.size + 1); this.v = new Float64Array(c * n); let i = 0, k = 0; for (const [q, l] of map) { this.at.set(q, i); this.from[i++] = k; for (const e of l) { for (let j = 0; j < n; j++) this.v[k * n + j] = e[j]; k++; } } this.from[i] = k; }
  get(q) { const i = this.at.get(q); if (i === undefined) return undefined; const o = [], n = this.n; for (let k = this.from[i]; k < this.from[i + 1]; k++) o.push([...this.v.subarray(k * n, k * n + n)]); return o; }
  size(q) { const i = this.at.get(q); return i === undefined ? 0 : this.from[i + 1] - this.from[i]; }
  each(q, f) { const i = this.at.get(q); if (i === undefined) return; const n = this.n, v = this.v; for (let k = this.from[i] * n, e = this.from[i + 1] * n; k < e; k += n) f(v[k], v[k + 1], v[k + 2], v[k + 3]); }
}
// something with an outline p, a list of [x, z]: from now on the numbers lie flat in f, and p is made when asked for (the last one asked for is remembered)
let last = null, made = null; const Outline = Object.create(Object.prototype, { p: { get() { if (last !== this) { const f = this.f, o = []; for (let i = 0; i < f.length; i += 2) o.push([f[i], f[i + 1]]); last = this; made = o; } return made; } } });
export const flatten = o => { const f = new Float64Array(o.p.length * 2); o.p.forEach((q, i) => { f[i * 2] = q[0]; f[i * 2 + 1] = q[1]; }); delete o.p; o.f = f; Object.setPrototypeOf(o, Outline); };
