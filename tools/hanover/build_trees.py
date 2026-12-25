"""Every tree, from the lidar canopy: position, height, crown radius, conifer flag. Runs in padded tiles to keep memory low.
Out: apps/hanover/data/trees.bin (gz): u32 count per 256 m cell, then planar u8 x, z (m in cell), h (*0.2 m), r (*0.05 m), type (1 conifer, 2 in woods), seed."""
import json, gzip, os, numpy as np, rasterio, cv2
from multiprocessing import Pool
from rasterio.windows import Window
from scipy.ndimage import maximum_filter, gaussian_filter, map_coordinates
from geo import *
T = 1280 if FRAME in ('east', 'west') else 1408; PAD = 16
def init():
    global kl, crops, s2, K, blds, rds
    kl = np.load(f'{MID}/klass.npy', mmap_mode='r'); crops = rasterio.open(f'{RAW}/crops.tif').read(1)
    K = HALF // 10 + 1; s2 = rasterio.open(f'{RAW}/s2.tif').read(window=((4096 - K, 4096 + K), (4096 - K, 4096 + K))).astype('f4')
    blds = [np.array(b['p'], 'f4') for b in json.load(open(f'{MID}/buildings.json'))]; blds = (blds, np.array([p.mean(0) for p in blds]))
    rds0 = json.load(open(f'{MID}/roads.json'))['edges'] if not os.environ.get('FRAME') else [dict(c=e[2], w=e[4] / 100, p=(np.array(e[12]).reshape(-1, 3).cumsum(0) / 100).tolist()) for e in json.loads(gzip.open(f'{OUT}/roads.json.gz').read())['edges']]
    rds = [(np.array(e['p'], 'f4')[:, [0, 2]], e['w']) for e in rds0 if e['c'] < 5]
def spring(x0, z0, w, h):
    """Greenness of the leaf-off aerial photo at 1 m where it has been downloaded, else None."""
    f = f'{RAW}/ortho1.tif'
    if not os.path.exists(f) or os.path.getsize(f) < 1e6: return None
    a = rasterio.open(f).read(window=Window(x0, z0, w, h), boundless=True, fill_value=128).astype('f4'); a = np.stack([gaussian_filter(q, 1.6) for q in a]); return (a[1] - (a[0] + a[2]) / 2) / (a.sum(0) / 3 + 8), a.sum(0) / 3
def tile(j):
    r, c = j; z0, x0 = r * T - PAD, c * T - PAD; n = T + 2 * PAD
    h = rasterio.open(f'{RAW}/ndsm.tif').read(1, window=Window(x0, z0, n, n), boundless=True, fill_value=0).astype('f4') / 100
    no = np.zeros((n, n), 'u1'); off = np.array([HALF - x0, HALF - z0]); cen = blds[1] + off
    for i in np.nonzero((cen > -60).all(1) & (cen < n + 60).all(1))[0]: cv2.fillPoly(no, [np.round((blds[0][i] + off) * 16 - 8).astype('i4')], 1, shift=4)
    no = cv2.dilate(no, np.ones((3, 3), 'u1'))
    for p, w in rds:
        q = p + off
        if (q.max(0) > -20).all() and (q.min(0) < n + 20).all(): cv2.polylines(no, [np.round(q * 16 - 8).astype('i4')], 0, 1, max(1, int(w - .5)), shift=4)
    h[(no > 0) | (h > 38)] = 0; s = gaussian_filter(h, .8); pk = np.zeros(h.shape, bool)
    for lo, hi, w in ((2.2, 6, 3), (6, 12, 5), (12, 19, 5), (19, 60, 7)):
        pk |= (s >= lo) & (s < hi) & (s == maximum_filter(s, footprint=cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (w, w)))) & (h > 2)
    pk[:PAD] = pk[-PAD:] = False; pk[:, :PAD] = pk[:, -PAD:] = False; z, x = np.nonzero(pk); H = maximum_filter(h, 3)[z, x]; R = np.zeros(len(x), 'f4')
    for t in np.arange(8) * np.pi / 4:
        alive = np.ones(len(x), bool); rr = np.zeros(len(x), 'f4'); prev = s[z, x]
        for d in range(1, 7):
            q = s[(z + np.sin(t) * d + .5).astype(int), (x + np.cos(t) * d + .5).astype(int)]; alive &= (q > .55 * H) & (q <= prev + .35); rr[alive] = d; prev = q
        R += rr / 8
    R = np.clip(R + .6, .8, 6); gx, gz = x + x0, z + z0; cc = crops[np.minimum(gz * len(crops) // SIZE, len(crops) - 1), np.minimum(gx * len(crops) // SIZE, len(crops) - 1)]
    nir = map_coordinates(s2[3], [(gz - HALF) / 10 + K, (gx - HALF) / 10 + K], order=1); rng = np.random.default_rng(r * 97 + c); sp = spring(x0, z0, n, n)
    if sp: g, v = sp[0][z, x], sp[1][z, x]; con = np.clip((g - .055) * 7, -.5, .5) + (v < 78) * .12 + (nir < 3700) * .12 + (cc == 210) * .1
    else: con = np.clip((3900 - nir) / 1400, -.5, .5) + (cc == 210) * .25 - (cc == 220) * .15
    ty = (con + rng.normal(0, .08, len(x)) > .08).astype('u1'); wood = np.asarray(kl[gz // 4, gx // 4]) == 1
    return np.c_[gx + rng.random(len(x)), gz + rng.random(len(x)), H, R, ty | (wood << 1), rng.integers(0, 256, len(x))].astype('f4')
if __name__ == '__main__':
    k = SIZE // T
    with Pool(4, init) as p: A = np.concatenate(p.map(tile, [(r, c) for r in range(k) for c in range(k)], chunksize=4))
    C = 256; n = SIZE // C; cell = (A[:, 1] // C).astype(int) * n + (A[:, 0] // C).astype(int); o = np.argsort(cell, kind='stable'); A = A[o]; cnt = np.bincount(cell, minlength=n * n).astype('u4')
    f = lambda v: np.clip(v, 0, 255).astype('u1').tobytes()
    raw = cnt.tobytes() + f(A[:, 0] % C) + f(A[:, 1] % C) + f(A[:, 2] * 5) + f(A[:, 3] * 20) + f(A[:, 4]) + f(A[:, 5]); g = gzip.compress(raw, 7, mtime=0); open(f'{OUT}/trees.bin', 'wb').write(g)
    print('trees', len(A), round(len(g) / 1e6, 1), 'MB conifer', (A[:, 4].astype(int) & 1).mean().round(3), 'height pct', np.percentile(A[:, 2], [5, 50, 95]).round(1), 'max/cell', cnt.max())
