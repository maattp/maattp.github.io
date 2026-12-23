"""What the open ground really is in town, from the aerial photo: 0 planted, 1 asphalt/concrete, 2 gravel, 3 bare soil. 0.5 m, centred, 5.12 km square.
Out: data/mid/cover.png"""
from datadir import DATA
import os, sys, numpy as np, cv2, rasterio
from rasterio.windows import from_bounds
from concurrent.futures import ProcessPoolExecutor
from geo import *
MID = DATA + '/mid'
D = f'{RAW}/orthotown_tiles'; N = 20
def tile(j):
    r, c = j; f = f'{D}/{r}_{c}.jpg'
    if not os.path.exists(f): return j, None
    a = cv2.imread(f).astype('f4'); a = cv2.GaussianBlur(a, (0, 0), 1.6); B, G, R = a[..., 0], a[..., 1], a[..., 2]; L = (R + G + B) / 3; ch = a.max(2) - a.min(2)
    exg = (2 * G - R - B) / (L + 1); warm = (R - B) / (L + 1)
    m = np.zeros(L.shape, 'u1'); m[(L > 66) & (exg < .125) & (warm < .222)] = 1; m[(L > 200) & (warm > .13) & (exg < .13)] = 2; m[(L > 88) & (warm >= .222) & (exg < .15)] = 3
    sh = (L < 62) & (exg < .10); m[sh] = 9                    # deep shade: decided by what surrounds it
    return j, m[::2, ::2]
if __name__ == '__main__':
    o = np.full((N * 512, N * 512), 0, 'u1')
    with ProcessPoolExecutor(4) as p:
        for (r, c), m in p.map(tile, [(r, c) for r in range(N) for c in range(N)]):
            if m is not None: o[r * 512:r * 512 + 512, c * 512:c * 512 + 512] = m
    with rasterio.open(f'{RAW}/ndsm.tif') as d:
        n = d.read(1, window=from_bounds(E0 - 2560, N0 - 2560, E0 + 2560, N0 + 2560, d.transform), out_shape=o.shape, boundless=True, fill_value=0)
    if n.max() > 200: n = n / 100.
    known = (o != 9) & (n < 1.6); w = known.astype('f4'); k = (0, 0); hard = ((o == 1) | (o == 2)) & known        # under trees and in shade take the majority of the open ground nearby
    s = cv2.GaussianBlur(hard.astype('f4'), k, 5) / np.maximum(cv2.GaussianBlur(w, k, 5), 1e-3); hard = np.where(known, hard, (s > .62) & (n < 2.5)).astype('u1')
    e = lambda q: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (q, q)); hard = cv2.medianBlur(hard, 5); hard = cv2.morphologyEx(cv2.morphologyEx(hard, cv2.MORPH_CLOSE, e(5)), cv2.MORPH_OPEN, e(5))
    q, lb, st, _ = cv2.connectedComponentsWithStats(hard, connectivity=4); small = st[:, 4] < 140; hard[small[lb]] = 0
    q, lb, st, _ = cv2.connectedComponentsWithStats(1 - hard, connectivity=4); small = st[:, 4] < 40; hard[small[lb]] = 1
    g = cv2.boxFilter((o == 2).astype('f4'), -1, (13, 13)) > .55; soil = cv2.morphologyEx(cv2.medianBlur(((o == 3) & (n < 1.6)).astype('u1'), 5), cv2.MORPH_OPEN, e(5))
    out = np.where(hard > 0, np.where(g, 2, 1), np.where(soil > 0, 3, 0)).astype('u1'); cv2.imwrite(f'{MID}/cover.png', out); print([round(float((out == i).mean()), 3) for i in range(4)], n.max())
    # shipped form: 1 m, R = signed distance to the edge of paving (128 = edge, 16 per metre, above = paved), G = bare soil or gravel 0..255
    import gzip
    h = (out == 1) | (out == 2); a = cv2.distanceTransform(h.astype('u1'), cv2.DIST_L2, 5) - cv2.distanceTransform((~h).astype('u1'), cv2.DIST_L2, 5); a = cv2.resize(cv2.GaussianBlur(a, (0, 0), .8), (5120, 5120), interpolation=cv2.INTER_AREA) * .5
    b = cv2.resize(cv2.GaussianBlur(((out == 3) | (out == 2)).astype('f4'), (0, 0), 1.2), (5120, 5120), interpolation=cv2.INTER_AREA)
    v = np.stack([np.clip(128 + a * 16, 0, 255), np.round(b * 15) * 17], -1).astype('u1'); v[..., 0] = np.where(np.abs(a) > 3, np.where(a > 0, 255, 0), v[..., 0])
    open('../../apps/hanover/data/cover.bin.gz', 'wb').write(gzip.compress(v.transpose(2, 0, 1).tobytes(), 9)); print(os.path.getsize('../../apps/hanover/data/cover.bin.gz') / 1e6, 'MB')
