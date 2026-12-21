"""Which way the water runs: apps/hanover/data/flow.bin, 4 m cells, 3 planes (direction x, z as 128 + 127 v, white water 0..255), zero away from water.
River centrelines are from OpenStreetMap (drawn downstream); the drop along them comes from the lidar water levels."""
import json, gzip, numpy as np, cv2
from scipy.ndimage import gaussian_filter1d, distance_transform_edt
from geo import *
MID = f'{HERE}/data/mid'; G = SIZE // 4; wl = np.load(f'{MID}/wl.npy').astype('f4') / 100; on = wl > 0; o = json.load(open(f'{RAW}/osm.json'))['elements']
wat = cv2.distanceTransform((np.load(f'{MID}/klass.npy') == 2).astype('u1'), cv2.DIST_L2, 5) * 4
nid = {e['id']: (e['lon'], e['lat']) for e in o if e['type'] == 'node'}
def pts(e): g = e.get('geometry') or [dict(lon=nid[i][0], lat=nid[i][1]) for i in e['nodes'] if i in nid]; return np.array([ll2w(p['lon'], p['lat']) for p in g]).reshape(-1, 2)
dx = np.zeros((G, G), 'f4'); dz = dx.copy(); rf = dx.copy(); seed = np.zeros((G, G), 'u1'); slopes = []
cell = lambda p: np.clip(((p + HALF) / 4).astype(int), 0, G - 1)
for e in o:
    k = e.get('tags', {}).get('waterway')
    if e['type'] != 'way' or k not in ('river', 'stream'): continue
    p = pts(e)
    if len(p) < 2 or (np.abs(p) > HALF - 8).all(): continue
    L = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; s = np.arange(0, L[-1], 3.); q = np.c_[np.interp(s, L, p[:, 0]), np.interp(s, L, p[:, 1])]; q = q[(np.abs(q) < HALF - 8).all(1)]
    if len(q) < 4: continue
    c = cell(q); lv = wl[c[:, 1], c[:, 0]]; ok = lv > 0
    if ok.sum() < 4: continue
    q = q[ok]; c = c[ok]; lv = lv[ok]; t = np.gradient(gaussian_filter1d(q, 3, axis=0, mode='nearest'), axis=0); t /= np.maximum(np.hypot(*t.T), 1e-6)[:, None]; sl = -np.gradient(gaussian_filter1d(lv, 6, mode='nearest')) / 3; slopes += list(sl) if k == 'river' else []
    dx[c[:, 1], c[:, 0]] = t[:, 0]; dz[c[:, 1], c[:, 0]] = t[:, 1]; rf[c[:, 1], c[:, 0]] = np.clip((sl - .0026) / .006, 0, 1); seed[c[:, 1], c[:, 0]] = 1
for e in o:
    if e['type'] == 'way' and e.get('tags', {}).get('waterway') in ('rapids', 'dam', 'waterfall'):
        for x, z in cell(pts(e)[(np.abs(pts(e)) < HALF - 20).all(1)]): rf[max(0, z - 3):z + 4, max(0, x - 3):x + 4] = 1
print('river slope', np.percentile(slopes, [5, 25, 50, 75, 90, 97]).round(5))
d, (iz, ix) = distance_transform_edt(seed == 0, return_indices=True); near = on & (d * 4 < 70); w = np.exp(-(d * 4 / 45) ** 2) * near
S = lambda a: np.where(near, a[iz, ix], 0) * w
X, Z, R = (cv2.GaussianBlur(S(a).astype('f4'), (0, 0), 2.2) for a in (dx, dz, rf)); W = cv2.GaussianBlur(near.astype('f4'), (0, 0), 2.2) + 1e-3; X /= W; Z /= W; R /= W
edge = .35 + .65 * np.clip(wat / 12, 0, 1); f = lambda v: np.where(on, np.clip(np.round((128 + 127 * v) / 4) * 4, 0, 255), 0).astype('u1'); out = np.stack([f(X * edge), f(Z * edge), np.where(on, np.round(np.clip(R, 0, 1) * 31) * 8, 0).astype('u1')])
b = gzip.compress(out.tobytes(), 9, mtime=0); open(f'{OUT}/flow.bin', 'wb').write(b); print('flow', round(len(b) / 1e6, 2), 'MB; moving cells', int((np.hypot(X, Z) > .2).sum()), 'of', int(on.sum()), 'white', int((R > .5).sum()))
