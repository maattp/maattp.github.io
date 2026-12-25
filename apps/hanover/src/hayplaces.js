// The hay fields that lie ready to be baled: cut hay raked into windrows. baler.js works them, hay.js draws them, crops.js leaves the bales of the map out of them.
// x, z: the middle; a: the way the field is worked, as in the map of fields (0 to 255 for half a turn); len, half: how far it reaches along and across; end: 1 or -1, where the baler stands; row: which windrow it stands on, counted from the middle; paint: of the baler
export const SWATH = 6.1, WIDE = .70, KGM = 2.35;      // from one windrow to the next, half its width, kilograms on a square metre of it: 400 kg in some 120 m
export const HAY = [
  { x: 1780, z: 16, a: 112, len: 90, half: 45, end: 1, row: 3, paint: 0xa3171b },            // east side of Hanover, beyond the lane from the first combine
  { x: 6237, z: 1224, a: 111, len: 90, half: 40, end: 1, row: -2, paint: 0x2c7a25 },         // by the hand-made farm block
  { x: -826, z: -1438, a: 112, len: 90, half: 42, end: -1, row: 2, paint: 0xa3171b },        // north-west of town
];
const hash = k => { const s = Math.sin(k * 12.9898) * 43758.5453; return s - Math.floor(s); };
for (const h of HAY) {
  const t = h.a * Math.PI / 255; h.c = Math.cos(t); h.s = Math.sin(t); h.v = -h.x * h.s + h.z * h.c; h.k0 = Math.ceil((h.v - h.half) / SWATH - .25); h.k1 = Math.floor((h.v + h.half) / SWATH - .25); h.mid = Math.round(h.v / SWATH - .25); h.R = Math.hypot(h.len, h.half) + 8;
}
// along and across the field; the middle of windrow k; how far each one reaches: they do not end on one line
export const along = (h, x, z) => (x - h.x) * h.c + (z - h.z) * h.s, across = (h, x, z) => -x * h.s + z * h.c, mid = k => (k + .25) * SWATH;
export const at = (h, l, v) => [h.x + h.c * l - h.s * (v - h.v), h.z + h.s * l + h.c * (v - h.v)];
export const reach = (h, k, e) => h.len - 5 * hash(k + (e > 0 ? 7 : 31) + h.x);
export const fieldOf = (x, z, m = 0) => { for (const h of HAY) if (Math.abs(x - h.x) < h.R + m && Math.abs(z - h.z) < h.R + m && Math.abs(along(h, x, z)) < h.len + m && Math.abs(across(h, x, z) - h.v) < h.half + m) return h; return null; };
// the windrow nearest to a place: its field, its number, how far off it is (positive: it lies further across)
export function rowAt(x, z, m = 0) { const h = fieldOf(x, z, m); if (!h) return null; const v = across(h, x, z), k = Math.min(h.k1, Math.max(h.k0, Math.round(v / SWATH - .25))); return { h, k, off: mid(k) - v, l: along(h, x, z) }; }
export const onHay = (x, z) => { const r = rowAt(x, z); return !!r && Math.abs(r.off) < WIDE && r.l < reach(r.h, r.k, 1) && r.l > -reach(r.h, r.k, -1); };
// what the pickup clears: a little more than the heap, so that nothing of its edges is left. TAKE: kilograms for a square metre of that
export const SWEPT = .90, TAKE = KGM * WIDE / SWEPT, swept = (x, z) => { const r = rowAt(x, z); return !!r && Math.abs(r.off) < SWEPT && r.l < reach(r.h, r.k, 1) + .4 && r.l > -reach(r.h, r.k, -1) - .4; };
