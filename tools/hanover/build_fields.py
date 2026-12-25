"""Fields for July: what stands in each one, which way its rows run, and where the bales lie.
In: apps/hanover/data/{klass,roads,buildings}. Out: apps/hanover/data/fields.bin (gz): u8 crop per 4 m cell (0 none, 1 corn, 2 soybeans, 3 ripe wheat, 4 stubble, 5 standing hay, 6 cut hay),
u8 row angle (0..255 = half a turn) and u8 field hash per 8 m cell, u32 bale count, f32 x, z, angle per bale."""
import gzip, json, os, numpy as np, cv2
from scipy.ndimage import label, distance_transform_edt as edt, find_objects, binary_erosion
from geo import HALF, SIZE, MOVE, OUT as D
G = SIZE // 4; X0, Z0 = ((m - HALF + 11264) // 4 for m in MOVE)      # dice are thrown by the place on the whole map
rd = lambda n: gzip.open(f'{D}/{n}').read(); k = np.frombuffer(rd('klass.bin'), 'u1').reshape(G, G); rng = np.random.default_rng(7)
px = lambda p: np.round((np.asarray(p) + HALF) / 4 * 16 - 8).astype('i4'); road = np.zeros((G, G), 'u1')
for e in json.loads(rd('roads.json.gz'))['edges']:
    if e[2] > 5: continue
    p = np.array(e[12]).reshape(-1, 3).cumsum(0)[:, [0, 2]] / 100; cv2.polylines(road, [px(p)], False, 1, max(1, round(e[4] / 400)), shift=4)
bl = json.loads(rd('buildings.json.gz')); B = bl if isinstance(bl, list) else bl.get('b') or bl.get('list') or next(v for v in bl.values() if isinstance(v, list)); print('building record', str(B[0])[:160])
crop = np.zeros((G, G), 'u1'); ang = np.zeros((G, G), 'u1'); hsh = np.zeros((G, G), 'u1'); far = edt(road == 0) * 4 > 9.5; other = np.isin(k, [1, 2, 3, 9, 11, 12, 13]); clear = edt(~other) * 4 > 5; bales = []; stat = {}
for c in (4, 5, 6, 7):
    core = binary_erosion((k == c) & far & clear, iterations=1); L, n = label(core); full = (k == c) & far & clear; ix = edt(L == 0, return_distances=False, return_indices=True)
    for i, s in enumerate(find_objects(L), 1):
        m = L[s] == i; a = m.sum()
        if a < 60: L[s][m] = 0; continue
        z, x = np.nonzero(m); rng = np.random.default_rng([7, c, (int(x.mean() + s[1].start) + X0) // 12 & 0xffffffff, (int(z.mean() + s[0].start) + Z0) // 12 & 0xffffffff]); q = np.array(cv2.findContours(m.astype('u1'), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[0][0][:, 0], 'f4')
        ap = cv2.approxPolyDP(q[:, None].astype('f4'), 2.2, True)[:, 0]; d = np.roll(ap, -1, 0) - ap; l = np.hypot(*d.T); t = np.arctan2(d[:, 1], d[:, 0])          # long straight sides vote for the grid the farmer follows
        v = (l ** 1.5 * np.exp(4j * t)).sum(); t0 = np.angle(v) / 4; e = [np.ptp(x * np.cos(u) + z * np.sin(u)) for u in (t0, t0 + np.pi / 2)]; t0 = t0 if e[0] >= e[1] else t0 + np.pi / 2; r = rng.random()
        code = {4: 1, 5: 2, 6: 3 if r < .74 else 4, 7: 5 if r < .55 else 6}[c]; S = ang[s]; S[m] = int(round((t0 % np.pi) / np.pi * 255)) ; H = hsh[s]; H[m] = rng.integers(1, 256); K = crop[s]; K[m] = code; stat[code] = stat.get(code, 0) + a * 16 / 1e4
        if code in (4, 6) and a > 200 and (code == 6 or r > .80):
            u = np.array([np.cos(t0), np.sin(t0)]); w = np.array([-u[1], u[0]]); X = np.c_[x + s[1].start, z + s[0].start] * 4. - HALF + 2; cu, cw = X @ u, X @ w; row = 26 if code == 6 else 34
            inside = set(map(tuple, np.c_[x + s[1].start, z + s[0].start]))
            for b in np.arange(cw.min() + 9, cw.max(), row):
                g = cu.min() + rng.uniform(5, 40)
                while g < cu.max(): p = u * g + w * (b + rng.normal(0, 1.2)); g += rng.uniform(36, 64); (bales.append((*p, t0 + rng.normal(0, .25))) if all((int((p[0] + dx + HALF) // 4), int((p[1] + dz + HALF) // 4)) in inside for dx, dz in ((0, 0), (8, 0), (-8, 0), (0, 8), (0, -8))) else None)
    grow = full & (crop == 0) & (edt(L == 0) < 3); zz, xx = np.nonzero(grow); a, b = ix[0][zz, xx], ix[1][zz, xx]; crop[zz, xx] = crop[a, b]; ang[zz, xx] = ang[a, b]; hsh[zz, xx] = hsh[a, b]
for A in (ang, hsh):                                                  # carry the row direction past the field edge so lookups at the rim agree
    i = edt(crop == 0, return_distances=False, return_indices=True); A[:] = A[i[0], i[1]]
b = np.array(bales, '<f4'); raw = crop.tobytes() + ang[::2, ::2].tobytes() + hsh[::2, ::2].tobytes() + np.uint32(len(b)).tobytes() + b.tobytes(); open(f'{D}/fields.bin', 'wb').write(gzip.compress(raw, 9, mtime=0)); print('ha', {a: round(b) for a, b in sorted(stat.items())}, 'bales', len(b), os.path.getsize(f'{D}/fields.bin') // 1024, 'KB')
if os.path.isdir('shots-plants'): cv2.imwrite('shots-plants/fields.png', np.dstack([crop * 40, ang, hsh])[::4, ::4])
