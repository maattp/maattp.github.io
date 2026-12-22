// Farm lanes, yards, field entrances and bush tracks: centrelines with width and material, traced from the aerial photo by tools/hanover/lanes. The ground itself carries them (field.js shapes and
// uploads them near the camera, land.js draws them), so there is no strip laid on top. Far off they come from a coarse map of the whole country.
// addLane({ p: [[x, z], ...], w: metres, m: material, r0, r1: starts / ends at a road, g: guessed, t: 0 lane 1 track 2 field entrance }) and addYard([[x, z], ...], material) before binLanes().
import { THREE, gz, HALF, HN, CELL, clamp, PHONE, free } from './core.js';
import { COVER } from './ground.js';
import { Fn, vec2, vec3, float, int, ivec2, textureLoad, floor, mix, If, select } from 'three/tsl';
export const GRAVEL = 0, ASPHALT = 1, CONCRETE = 2, TWOTRACK = 3, LN = { list: [], yards: [] };
const TS = 32, NT = 704, REACH = 5; let S, ls, ll, YX, YN, YR, YM, ys, yl;
export const addLane = l => { l.i = LN.list.length; LN.list.push(l); return l; }, addYard = (p, m = GRAVEL) => { p = p.flatMap((b, i) => { const a = p.at(i - 1), c = p[(i + 1) % p.length], u = [a[0] - b[0], a[1] - b[1]], v = [c[0] - b[0], c[1] - b[1]], l = Math.hypot(...u), k = Math.hypot(...v); return l > 1 && k > 1 && u[0] * v[0] + u[1] * v[1] > -.05 * l * k ? [[b[0] + u[0] / l * .4, b[1] + u[1] / l * .4], [b[0] + v[0] / k * .4, b[1] + v[1] / k * .4]] : [b]; });      /* a corner sharper than square has no inside at its tip: cut it, or paving spills out behind it */ let A = 0; p.forEach((a, i) => { const b = p[(i + 1) % p.length]; A += a[0] * b[1] - b[0] * a[1]; }); const y = { p: A < 0 ? p.slice().reverse() : p, m, i: LN.yards.length }; LN.yards.push(y); return y; };
// ground made by hand (store lots, raceway, drive-in): traced lanes and yards that lie mostly in there are left out. Tests (x, z) => bool, pushed before loading
export const OFF = [];
export async function loadLanes() {
  const j = JSON.parse(new TextDecoder().decode(await gz('data/lanes.json.gz'))), un = (a, k) => { const p = []; let x = 0, z = 0; for (; k < a.length; k += 2) p.push([(x += a[k]) / 10, (z += a[k + 1]) / 10]); return p; }, out = p => { let n = 0; for (const q of p) if (OFF.some(f => f(q[0], q[1]))) n++; return n * 2 >= p.length; };
  for (const a of j.lanes) if (!out(un(a, 4))) addLane({ t: a[0], m: a[1], w: a[2] / 10, g: a[3] & 1, r0: a[3] >> 1 & 1, r1: a[3] >> 2 & 1, p: un(a, 4) }); for (const a of j.yards) if (!out(un(a, 1))) addYard(un(a, 1), a[0]);
}
// a crop stops short of a lane: the 4 m cells along it are grass verge, near and far
const crops = COVER.crops; COVER.crops = (KL, crop) => { crops?.(KL, crop);
  for (const l of LN.list) { if (l.t > 1) continue; const r = l.w / 2 + (l.t ? 1.4 : 2.2), P = l.p; for (let i = 1; i < P.length; i++) { const [ax, az] = P[i - 1], dx = P[i][0] - ax, dz = P[i][1] - az, L = dx * dx + dz * dz || 1e-9, x0 = Math.floor((Math.min(ax, P[i][0]) - r + HALF) / CELL), x1 = Math.floor((Math.max(ax, P[i][0]) + r + HALF) / CELL), z1 = Math.floor((Math.max(az, P[i][1]) + r + HALF) / CELL);
    for (let z = Math.floor((Math.min(az, P[i][1]) - r + HALF) / CELL); z <= z1; z++) for (let x = x0; x <= x1; x++) { const k = z * HN + x, c = KL[k]; if (c < 4 || c > 6) continue; const px = x * CELL - HALF + 2 - ax, pz = z * CELL - HALF + 2 - az, u = clamp((px * dx + pz * dz) / L, 0, 1); if (Math.hypot(px - dx * u, pz - dz * u) < r) { KL[k] = 0; crop[k] = 0; } } } } };
function bin(n, seg) {                       // which pieces matter to each 32 m tile
  const c = new Uint32Array(NT * NT + 1), g = v => clamp((v + HALF) / TS | 0, 0, NT - 1), each = f => { for (let i = 0; i < n; i++) { const [ax, az, bx, bz, r] = seg(i), z1 = g(Math.max(az, bz) + r), x0 = g(Math.min(ax, bx) - r), x1 = g(Math.max(ax, bx) + r); for (let z = g(Math.min(az, bz) - r); z <= z1; z++) for (let x = x0; x <= x1; x++) f(z * NT + x, i); } };
  each(t => c[t + 1]++); for (let i = 0; i < NT * NT; i++) c[i + 1] += c[i]; const l = new Uint32Array(c[NT * NT]), w = c.slice(); each((t, i) => { l[w[t]++] = i; }); return [c, l];
}
export function binLanes() {                 // seven numbers a piece: from, to, half width at both ends, lane. The mouth at a road opens like a funnel
  const o = []; for (const l of LN.list) { const P = l.p, s = [0]; for (let i = 1; i < P.length; i++) s.push(s[i - 1] + Math.hypot(P[i][0] - P[i - 1][0], P[i][1] - P[i - 1][1])); const L = l.L = s[s.length - 1], F = Math.min(9, L * .6), h = l.w / 2, fl = l.t === 1 ? 1.5 : 3.3, half = d => { let q = h; if (l.r0 && d < F) q += fl * (1 - d / F) ** 2.4; if (l.r1 && L - d < F) q += fl * (1 - (L - d) / F) ** 2.4; return q; }; l.s = s; l.half = half;
    for (let i = 1; i < P.length; i++) { const a = P[i - 1], b = P[i], d = s[i] - s[i - 1], n = l.r0 && s[i - 1] < F || l.r1 && L - s[i] < F ? Math.max(1, Math.ceil(d / 1.5)) : 1; for (let k = 0; k < n; k++) { const u = k / n, v = (k + 1) / n; o.push(a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u, a[0] + (b[0] - a[0]) * v, a[1] + (b[1] - a[1]) * v, half(s[i - 1] + d * u), half(s[i - 1] + d * v), l.i); } } }
  S = Float32Array.from(o); [ls, ll] = bin(S.length / 7, i => { const k = i * 7; return [S[k], S[k + 1], S[k + 2], S[k + 3], REACH + Math.max(S[k + 4], S[k + 5])]; });
  const P = [], N = [], R = []; LN.yards.forEach((y, r) => { const s = P.length / 2, n = y.p.length; for (let i = 0; i < n; i++) { P.push(...y.p[i]); N.push(s + (i + 1) % n); R.push(r); } }); YX = Float32Array.from(P); YN = Uint32Array.from(N); YR = Uint32Array.from(R); [ys, yl] = bin(N.length, i => [YX[i * 2], YX[i * 2 + 1], YX[N[i] * 2], YX[N[i] * 2 + 1], REACH]);
  LN.bytes = S.byteLength + ls.byteLength * 2 + ll.byteLength + yl.byteLength + YX.byteLength * 2;
}
export const hasLane = t => !!ls && (ls[t + 1] > ls[t] || ys[t + 1] > ys[t]);
// the nearest lane or yard: e metres outside its edge (negative inside), a metres to the right of its centre line (99 in a yard), h half its width, m material, l the lane
export const Z = { e: 99, a: 99, h: 0, m: 0, l: null, y: 0, le: 99, n: 9 };      // le: metres outside the nearest lane, yards left aside; n: metres to the next lane or yard
export function laneIn(t, x, z) {
  Z.e = 99; Z.a = Z.le = 99; Z.l = null; Z.y = 0; Z.n = 9; let b = -1, e2 = 9, id = -1;
  for (let q = ls[t], Q = ls[t + 1]; q < Q; q++) { const k = ll[q] * 7, ax = S[k], az = S[k + 1], dx = S[k + 2] - ax, dz = S[k + 3] - az, px = x - ax, pz = z - az, L = dx * dx + dz * dz || 1e-9; let u = (px * dx + pz * dz) / L; u = u < 0 ? 0 : u > 1 ? 1 : u; const h = S[k + 4] + (S[k + 5] - S[k + 4]) * u, d = Math.hypot(px - dx * u, pz - dz * u), e = d - h, w = S[k + 6]; if (w !== id && e >= Z.e - 1e-4 && e < e2) e2 = e; if (e < Z.e - 1e-4) { if (w !== id && id >= 0) e2 = Z.e; id = w; Z.e = e; Z.h = h; Z.a = dx * pz - dz * px > 0 ? d : -d; b = k; } }
  Z.n = e2; Z.le = Z.e; if (b >= 0) { Z.l = LN.list[S[b + 6]]; Z.m = Z.l.m; }
  for (let q = ys[t], Q = ys[t + 1], r = -1, d0 = 1e9, s0 = 0; q <= Q; q++) { const i = q < Q ? yl[q] : -1, rr = i < 0 ? -2 : YR[i]; if (rr !== r) { if (r >= 0) { const d = s0 > 0 ? -Math.sqrt(d0) : Math.sqrt(d0); if (d < Z.n) Z.n = d; if (d < Z.e && !(Z.l && Z.e < -.4 && Z.l.m && !LN.yards[r].m)) { Z.e = d; Z.a = 99; Z.h = 9; Z.m = LN.yards[r].m; Z.y = 1; } } r = rr; d0 = 1e9; if (i < 0) break; }
    const j = YN[i], ax = YX[i * 2], az = YX[i * 2 + 1], dx = YX[j * 2] - ax, dz = YX[j * 2 + 1] - az, px = x - ax, pz = z - az, L = dx * dx + dz * dz || 1e-9; let u = (px * dx + pz * dz) / L; u = u < 0 ? 0 : u > 1 ? 1 : u; const ox = px - dx * u, oz = pz - dz * u, d = ox * ox + oz * oz; if (d < d0 - 1e-9) { d0 = d; s0 = dx * pz - dz * px; } }
  return Z.e < REACH;
}
export function laneAt(x, z, reach = 0) { const i = (x + HALF) / TS | 0, j = (z + HALF) / TS | 0; if (!ls || i < 0 || j < 0 || i >= NT || j >= NT) return null; const t = j * NT + i; return hasLane(t) && laneIn(t, x, z) && Z.e <= reach ? Z : null; }
// is there a farm lane or yard within r metres (a house that has one)
export function lanesBy(x, z, r) { for (let d = 0; d <= r; d += 4.5) for (let i = 0, n = d ? Math.ceil(d * 6.283 / 7) : 1; i < n; i++) { const q = laneAt(x + d * Math.cos(i / n * 6.283), z + d * Math.sin(i / n * 6.283), 4); if (q && (q.y || q.l.t === 0)) return true; } return false; }
// how the ground is raised: a crown on a lane, wheel tracks worn into a two-track
export const lift = q => { if (q.e > 0) return 0; const k = Math.min(1, -q.e / .7); if (q.y) return .02 * k; const c = Math.max(0, 1 - (q.a / q.h) ** 2); return q.m === TWOTRACK ? k * (.03 - .055 * Math.exp(-(((Math.abs(q.a) - .82) / .34) ** 2))) : k * (.012 + .05 * c); };
// ---- the whole map, 2 m to a texel, in 64 m squares where there are any: 0..127 how much of the texel is lane, + 128 where it is dark or paved
const FS = 64, FT = 352, FR = 32, FW = FR + 2; let pg, at;
export function farLanes() {
  const id = new Int32Array(FT * FT).fill(-1), tiles = [], C = TS / 2, E = new Float64Array(C * C), H = new Float64Array(C * C), M = new Uint8Array(C * C), D0 = new Float64Array(C * C), S0 = new Float64Array(C * C), g = v => v < 0 ? 0 : v > C - 1 ? C - 1 : v;
  // the same answer as laneAt(x, z, 1) at every texel, but a tile at a time: each piece looks only at the texels in its reach
  for (let t = 0; t < NT * NT; t++) { if (!hasLane(t)) continue; const tx = t % NT, tz = t / NT | 0, X0 = tx * TS - HALF + 1, Z0 = tz * TS - HALF + 1; E.fill(99);
    for (let q = ls[t], Q = ls[t + 1]; q < Q; q++) { const k = ll[q] * 7, ax = S[k], az = S[k + 1], bx = S[k + 2], bz = S[k + 3], h0 = S[k + 4], dh = S[k + 5] - h0, dx = bx - ax, dz = bz - az, L = dx * dx + dz * dz || 1e-9, r = Math.max(h0, h0 + dh) + 1.01, m = LN.list[S[k + 6]].m, i0 = g(Math.ceil((Math.min(ax, bx) - r - X0) / 2)), i1 = g(Math.floor((Math.max(ax, bx) + r - X0) / 2)), j1 = g(Math.floor((Math.max(az, bz) + r - Z0) / 2));
      for (let j = g(Math.ceil((Math.min(az, bz) - r - Z0) / 2)); j <= j1; j++) for (let i = i0; i <= i1; i++) { const px = X0 + i * 2 - ax, pz = Z0 + j * 2 - az; let u = (px * dx + pz * dz) / L; u = u < 0 ? 0 : u > 1 ? 1 : u; const ox = px - dx * u, oz = pz - dz * u, h = h0 + dh * u, e = Math.sqrt(ox * ox + oz * oz) - h, o = j * C + i; if (e < E[o] - 1e-4) { E[o] = e; H[o] = h; M[o] = m; } } }
    for (let q = ys[t], Q = ys[t + 1]; q < Q;) { const r = YR[yl[q]], m = LN.yards[r].m; D0.fill(1e9);
      for (; q < Q && YR[yl[q]] === r; q++) { const n = yl[q], j2 = YN[n], ax = YX[n * 2], az = YX[n * 2 + 1], dx = YX[j2 * 2] - ax, dz = YX[j2 * 2 + 1] - az, L = dx * dx + dz * dz || 1e-9; for (let j = 0, o = 0; j < C; j++) { const pz = Z0 + j * 2 - az, z2 = pz * dz, zx = dx * pz; for (let i = 0; i < C; i++, o++) { const px = X0 + i * 2 - ax; let u = px * dx + z2; u = u <= 0 ? 0 : u >= L ? 1 : u / L; const ox = px - dx * u, oz = pz - dz * u, d = ox * ox + oz * oz; if (d < D0[o] - 1e-9) { D0[o] = d; S0[o] = zx - dz * px; } } } }
      for (let o = 0; o < C * C; o++) { const d = S0[o] > 0 ? -Math.sqrt(D0[o]) : Math.sqrt(D0[o]); if (d < E[o] && !(E[o] < -.4 && M[o] && !m)) { E[o] = d; H[o] = 9; M[o] = m; } } }
    let T = null; for (let o = 0; o < C * C; o++) { if (E[o] > .95) continue; const v = clamp(.5 - E[o] / 2, 0, 1) * Math.min(1, H[o]) * (M[o] === TWOTRACK ? .55 : 1); if (v <= .04) continue; if (!T) { const k = (tz >> 1) * FT + (tx >> 1); if (id[k] < 0) { id[k] = tiles.length; tiles.push(new Uint8Array(FW * FW)); } T = tiles[id[k]]; } T[((tz & 1) * C + (o / C | 0) + 1) * FW + (tx & 1) * C + o % C + 1] = Math.round(v * 127) | (M[o] === ASPHALT ? 128 : 0); } }
  // the rim of each square repeats its neighbours, so that it can be blended; and which eighths (16 x 32 m) of a square hold anything at all
  const n = Math.max(1, Math.ceil(Math.sqrt(tiles.length))), w = n * FW, D = new Uint8Array(w * w), I = new Uint8Array(FT * FT * 4), W = FW - 1;
  for (let k = 0; k < id.length; k++) { if (id[k] < 0) continue; const T = tiles[id[k]], X = k % FT, Y = k / FT | 0, nb = (dx, dz) => X + dx < 0 || Y + dz < 0 || X + dx >= FT || Y + dz >= FT ? undefined : tiles[id[k + dz * FT + dx]], l = nb(-1, 0), r = nb(1, 0), a = nb(0, -1), b = nb(0, 1);
    for (let i = 1; i <= FR; i++) { if (l) T[i * FW] = l[i * FW + FR]; if (r) T[i * FW + W] = r[i * FW + 1]; if (a) T[i] = a[FR * FW + i]; if (b) T[W * FW + i] = b[FW + i]; } for (const [dx, dz] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) { const q = nb(dx, dz); if (q) T[(dz < 0 ? 0 : W) * FW + (dx < 0 ? 0 : W)] = q[(dz < 0 ? FR : 1) * FW + (dx < 0 ? FR : 1)]; }
    let m = 0; for (let c = 0; c < 8; c++) { const x0 = (c & 3) * 8, y0 = (c >> 2) * 16; q: for (let y = y0; y < y0 + 18; y++) for (let x = x0; x < x0 + 10; x++) if (T[y * FW + x]) { m |= 1 << c; break q; } }
    const u = id[k] % n, v = id[k] / n | 0; for (let y = 0; y < FW; y++) D.set(T.subarray(y * FW, y * FW + FW), (v * FW + y) * w + u * FW); I[k * 4] = u; I[k * 4 + 1] = v; I[k * 4 + 2] = m; }
  const mk = (d, n, f) => { const t = new THREE.DataTexture(d, n, n, f, THREE.UnsignedByteType); t.unpackAlignment = 1; t.minFilter = t.magFilter = THREE.NearestFilter; t.needsUpdate = true; return t; }; pg = mk(I, FT, THREE.RGBAFormat); at = free(mk(D, w, THREE.RedFormat), true); LN.far = [tiles.length, D.length + I.length]; LN.tex = [pg, at];
}
// shader: vec2(share of lane, share of that which is dark)
export const farLane = Fn(([w]) => {
  const p = w.add(HALF).toVar(), r = vec2(0).toVar(), g = textureLoad(pg, ivec2(floor(p.div(FS))).clamp(ivec2(0), ivec2(FT - 1))).toVar();
  const l = p.sub(floor(p.div(FS)).mul(FS)).toVar(), c8 = floor(l.div(vec2(16, 32))).toVar(); If(g.z.mul(255).add(.5).toInt().shiftRight(c8.x.add(c8.y.mul(4)).toInt()).bitAnd(int(1)).equal(int(1)), () => { const q = l.div(2).add(.5).toVar(), b = floor(q).toVar(), f = q.sub(b).toVar(), o = ivec2(g.xy.mul(255).add(.5)).mul(FW).add(ivec2(b)).toVar(), L = (x, y) => { const v = textureLoad(at, o.add(ivec2(x, y))).x.mul(255).add(.25), d = floor(v.div(128)), c = v.sub(d.mul(128)).div(127); return vec2(c, c.mul(d)); }; const m = mix(mix(L(0, 0), L(1, 0), f.x), mix(L(0, 1), L(1, 1), f.x), f.y).toVar(); r.assign(vec2(m.x, m.y.div(m.x.max(.01)))); });
  return r;
});
