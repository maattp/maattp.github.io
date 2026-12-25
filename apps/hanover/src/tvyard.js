// The grass round the tall television tower near Formosa: the mown wedge between the road and the hedge with its lane, the yard at the foot, a patch of rough grass at each block where the guys are held, willows by the brick house. Outlines from the aerial photo.
import { mow } from './places.js';
import { tree } from './strip.js';
import { TWOTRACK, GRAVEL } from './farmlanes.js';
import { lane, yard } from './neustadt.js';
import { lot, clearTrees as trees } from './mildmay.js';
import { drive } from './formosa-mill.js';
const X = -14312.6, Z = 6815.4, L = (x, z) => [x - X, z - Z], h1 = (a, b) => { const q = Math.sin(a * 127.1 + b * 311.7) * 43758.5453; return q - Math.floor(q); };
lot('TVY', X, Z, 0, f => {
  const box = (x0, x1, z0, z1, c = 9) => mow(f, x0 - X, x1 - X, z0 - Z, z1 - Z, c, 1);
  // west edge of the grass, going south: a slanting line to the road, then the road itself
  const west = z => z < 6825 ? -14331 : z < 6890 ? -14330 - (z - 6825) * .6 : -14369 + (z - 6890) * 1.07; for (let z = 6798; z < 6944; z += 4) box(west(z + 2), z > 6826 ? -14304 : -14294, z, z + 4);
  // at the anchors: a strip along the guy, as far as the tractor stays away from it
  for (const [x, z, l, w] of [[-14233, 6708, 13, 8], [-14258.5, 6939.5, 14, 8], [-14445, 6800, 13, 7]]) { const d = Math.hypot(x - X, z - Z), u = [(x - X) / d, (z - Z) / d]; for (let t = -l; t <= l; t += 4) box(x + u[0] * t - w / 2 - 1, x + u[0] * t + w / 2 + 1, z + u[1] * t - w / 2, z + u[1] * t + w / 2, 0); }
  trees(-30, 14, -20, 132);
  drive(f, [[-14312.4, 6943], [-14313.4, 6925], [-14314.6, 6900], [-14316.5, 6872], [-14319.5, 6856], [-14321.5, 6846]].map(p => L(...p)), 2.9, TWOTRACK); yard(f, [[-14330, 6840], [-14313, 6841], [-14312, 6850], [-14318, 6856], [-14329, 6852]].map(p => L(...p)), GRAVEL);
  // the hedge along the lane: big bushes with low growth between, a few young trees
  for (const [x, z, h, r, t] of [[-14306.6, 6863, 7.5, 4.4, 6], [-14306.5, 6907, 6.5, 3.6, 6], [-14306, 6930, 5.4, 3, 6], [-14308, 6856, 4.2, 2.2, 8], [-14307, 6826, 3.2, 1.9, 5], [-14339, 6857.5, 11.5, 5.2, 9], [-14338, 6864.5, 10, 4.6, 9], [-14330, 6868.5, 8.6, 4, 9], [-14347, 6857, 2.6, 1.8, 5]]) tree(f, ...L(x, z), h, r, t); for (let z = 6832; z < 6938; z += 3.4) if (h1(z, 1) < .72) tree(f, ...L(-14306.4 + h1(z, 2) * 1.6, z), 1.1 + h1(z, 3) * 1.9, .9 + h1(z, 4) * .7, 5);
});
