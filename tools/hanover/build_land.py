"""Land classes with natural edges, and what makes a field look farmed. Reads shared data/mid and data/raw, writes only apps/hanover/data:
klass.bin  4 m land class, as in build_ground.py, but fields are traced on the July satellite image between hedges, roads and streams, and woods end where the lidar canopy ends
field.bin  8 m, 4 planes: row direction (0..255 = 0..180 deg from east towards south), metres to the field edge, field number, wetness (128 neutral, more = hollow)"""
import json, gzip, os, numpy as np, rasterio, cv2
from collections import Counter
from scipy.ndimage import gaussian_filter, map_coordinates
from shapely.geometry import Polygon, LineString
from geo import *
G = SIZE // 4; osm = json.load(open(f'{RAW}/osm.json'))['elements']
old = np.load(f'{MID}/klass.npy'); print('old', dict(zip(*[v.tolist() for v in np.unique(old, return_counts=True)])))
nd = rasterio.open(f'{RAW}/ndsm.tif').read(1, out_shape=(G, G), resampling=rasterio.enums.Resampling.average).astype('f4'); nd = nd / 100 if nd.max() > 200 else nd
# the lidar was flown over standing corn: an even sheet 1.5 to 3.2 m high with nothing taller in it is a field, not a wood (2640 ha of it were)
from scipy.ndimage import uniform_filter, maximum_filter
f = rasterio.open(f'{RAW}/ndsm.tif').read(1).astype('f4').reshape(G, 4, G, 4) / 100; a = uniform_filter(f.mean((1, 3)), 5); sd = np.sqrt(np.maximum(uniform_filter((f ** 2).mean((1, 3)), 5) - a * a, 0)); mx = maximum_filter(f.max((1, 3)), 5); del f
corn = cv2.dilate(cv2.morphologyEx(((a > 1.5) & (a < 3.2) & (sd < .55) & (mx < 4.2)).astype('u1'), cv2.MORPH_OPEN, np.ones((7, 7), 'u1')), np.ones((5, 5), 'u1')) > 0; corn &= maximum_filter(nd, 3) < 3.6; nd[corn] = 0; np.save(f'{MID}/corn.npy' if os.environ.get('FRAME') else f'{HERE}/shots-ground/corn.npy', corn); print('standing corn', int(corn.sum()) * 16 / 1e4, 'ha')
tall = rasterio.open(f'{RAW}/ndsm.tif').read(1, out_shape=(G, G), resampling=rasterio.enums.Resampling.nearest)
K = HALF // 10 + 1; s2 = rasterio.open(f'{RAW}/s2.tif').read(window=((4096 - K, 4096 + K), (4096 - K, 4096 + K))).astype('f4'); n0 = 2 * K; M = np.float32([[2.5, 0, (HALF - K * 10) / 4], [0, 2.5, (HALF - K * 10) / 4]])
S = np.stack([cv2.warpAffine(np.clip(b, 0, 7000), M, (G, G), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE) for b in s2[[0, 1, 2, 3]]]); print('s2 bands', S.shape, flush=True)
cr = rasterio.open(f'{RAW}/crops.tif').read(1); lut = np.zeros(256, 'u1')
for a, b in {147: 4, 158: 5, 145: 6, 146: 6, 133: 6, 136: 6, 137: 6, 138: 6, 139: 6, 134: 6, 122: 7, 110: 8, 50: 14, 80: 3, 210: 1, 220: 1, 230: 1, 34: 9, 20: 2, 30: 10}.items(): lut[a] = b
crop = cv2.resize(cv2.medianBlur(lut[cr], 5), (G, G), interpolation=cv2.INTER_NEAREST)
# mown yards round houses that are not there (clear_phantoms.py) go back to what the crop map says
GN = set(json.load(open(f'{HERE}/lanes/gone.json'))); MB = json.load(open(f'{MID}/buildings.json'))
if FRAME: P = np.array(json.load(open(f'{HERE}/lanes/gone_{FRAME}.json')) or [[1e9, 1e9]]) - MOVE; GN = {i for i, b in enumerate(MB) if np.hypot(*(P - np.mean(b['p'], 0)).T).min() < 2.5}
yard = [np.zeros((G, G), 'u1') for _ in 'ab']
for i, b in enumerate(MB):
    if b['k'] in ('house', 'shop', 'church', 'school', 'apartment'): cv2.fillPoly(yard[i in GN], [np.round((np.array(Polygon(b['p']).buffer(24 if b['k'] == 'house' else 12).exterior.coords) + HALF) / 4 * 16 - 8).astype('i4')], 1, shift=4)
m = (yard[1] > 0) & (yard[0] == 0) & (old == 9); old = old.copy(); old[m] = np.where(np.isin(crop[m], (9, 2)), 0, crop[m]); print('phantom yards cleared', int(m.sum()) * 16 / 1e4, 'ha')
# farmyard outlines in the map data take in whole lots: only what lies by a traced yard or a building, or is gravel in the photo, is yard (lanes/build_lanes.py; the lanes of the last run do)
if os.path.exists(f'{OUT}/lanes.json.gz') and os.path.exists(f'{RAW}/ortho1.tif'):
    LJ = json.loads(gzip.open(f'{OUT}/lanes.json.gz').read()); by = np.zeros((G, G), 'u1'); px4 = lambda p: np.round((np.asarray(p) + HALF) / 4 * 16 - 8).astype('i4'); q = lambda a: np.array(a, float).reshape(-1, 2).cumsum(0) / 10
    for y in LJ['yards']: cv2.fillPoly(by, [px4(q(y[1:]))], 1, shift=4)
    for i, b in enumerate(MB):
        if i not in GN: cv2.fillPoly(by, [px4(b['p'])], 1, shift=4)
    by = cv2.dilate(by, np.ones((3, 3), 'u1')); ph = np.zeros((G, G), 'f4')
    with rasterio.open(f'{RAW}/ortho1.tif') as f: ph = f.read(out_shape=(f.count, G, G), resampling=rasterio.enums.Resampling.average)[:3].astype('f4')
    pale = gaussian_filter(ph.mean(0), 1) > 172; pale &= gaussian_filter(ph.max(0) - ph.min(0), 1) < 42; t = np.zeros((G, G), bool); c0 = (HALF - 2560) // 4; t[c0:-c0, c0:-c0] = FRAME not in ('east', 'west')
    m = (old == 13) & (by == 0) & ~pale & ~t; old[m] = np.where(np.isin(crop[m], (4, 5, 6, 7, 8)), crop[m], 0); print('farmyard given back', int(m.sum()) * 16 / 1e4, 'ha of', int((old == 13).sum() + m.sum()) * 16 / 1e4); del ph
# ---- what separates fields: canopy, roads, streams, yards, water
canopy = gaussian_filter((nd > 1.6).astype('f4'), 1.6); bar = np.zeros((G, G), 'u1')
for e in json.loads(gzip.open(f'{OUT}/roads.json.gz').read())['edges']:             # where the roads lie now (after build_surfaces.py)
    p = np.array(e[12]).reshape(-1, 3).cumsum(0)[:, [0, 2]] / 100
    if e[2] < 5: cv2.polylines(bar, [np.round((p + HALF) / 4 * 16 - 8).astype('i4')], 0, 1, max(1, int((e[4] / 100 + 5) / 4)), shift=4)
hard = (bar > 0) | (canopy > .42) | np.isin(old, (2, 9, 11, 12, 13, 10))
farm = np.isin(crop, (4, 5, 6, 7, 8, 14, 0)) & ~hard; core = cv2.erode(farm.astype('u1'), np.ones((3, 3), 'u1'))
# markers: middles of same-crop areas; flood them over the image gradient
mk = np.zeros((G, G), 'i4'); n = 1
for k in (4, 5, 6, 7, 8, 14):
    m = cv2.erode(((crop == k) & (core > 0)).astype('u1'), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13))); q, lb, st, _ = cv2.connectedComponentsWithStats(m, connectivity=4); ok = np.nonzero(st[1:, 4] > 60)[0] + 1; rm = np.zeros(q, 'i4'); rm[ok] = np.arange(len(ok)) + n + 1; mk = np.where(lb > 0, rm[lb], mk); n += len(ok)
mk[hard] = 1; im = np.stack([gaussian_filter(np.clip(S[b] / d * 255, 0, 255), .8) for b, d in ((0, 2200), (1, 2000), (3, 6500))], -1).astype('u1'); lab = cv2.watershed(im, mk.copy()); lab[lab < 0] = 0; print('fields', n, flush=True)
lab = np.where(lab == 0, cv2.dilate(np.maximum(lab, 0).astype('f4'), np.ones((3, 3), 'u1')).astype('i4'), lab)
# straight field edges: the satellite's 10 m pixels leave steps, so each outline is simplified to two cells and filled again; hedges, roads and streams still cut it
from scipy.ndimage import find_objects as _fo, distance_transform_edt
was = lab > 1; new = np.zeros((G, G), 'i4'); wild = ~was
for i, sl in sorted(((i, sl) for i, sl in enumerate(_fo(lab)) if sl is not None and i), key=lambda v: -(v[1][0].stop - v[1][0].start) * (v[1][1].stop - v[1][1].start)):
    z0, x0 = max(0, sl[0].start - 2), max(0, sl[1].start - 2); z1, x1 = sl[0].stop + 2, sl[1].stop + 2; m = (lab[z0:z1, x0:x1] == i + 1).astype('u1'); c = [cv2.approxPolyDP(q, 2., True) for q in cv2.findContours(m, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)[0]]; c = [q for q in c if len(q) > 2]; f = np.zeros_like(m); cv2.fillPoly(f, c, 1) if c else None
    w = new[z0:z1, x0:x1]; w[(f > 0) & ~hard[z0:z1, x0:x1] & ((w == 0) | (m > 0))] = i + 1
gap = was & (new == 0) & (cv2.dilate((wild & ~hard).astype('u1'), np.ones((5, 5), 'u1')) == 0); ix = distance_transform_edt(new == 0, return_distances=False, return_indices=True); new[gap] = new[ix[0][gap], ix[1][gap]]; print('field edges straightened,', int((new != lab)[was | (new > 0)].sum()) * 16 / 1e4, 'ha changed hands'); lab = new
if os.environ.get('FRAME'): np.save(f'{MID}/lab.npy', lab.astype('i4'))
# class of a field = its commonest crop; smooth the outlines by letting neighbours vote
ids = lab.ravel(); on = ids > 1; cnt = np.zeros((n + 2, 16)); np.add.at(cnt, (ids[on], crop.ravel()[on]), 1); cnt[:, [0, 1, 2, 3, 9]] *= .02; fc = cnt.argmax(1).astype('u1')
ndvi = (S[3] - S[0]) / (S[3] + S[0] + 1); hm = np.bincount(ids[on], minlength=n + 2); mean = lambda a: np.bincount(ids[on], a.ravel()[on], minlength=n + 2) / np.maximum(hm, 1); fv = mean(ndvi); print('class ndvi', {k: round(float(fv[2:][fc[2:] == k].mean()), 2) for k in (4, 5, 6, 7, 8) if (fc[2:] == k).any()})
kl = old.copy(); inf = lab > 1; kl[inf] = fc[lab[inf]]; free = ~inf & np.isin(old, (4, 5, 6, 7, 8, 1, 0, 14, 3)); kl[free & (canopy > .42)] = 1; kl[free & (canopy <= .42) & np.isin(old, (1, 4, 5, 6, 7, 8))] = 0
kl[(kl == 1) & (canopy < .2)] = 14; kl[(canopy > .5) & np.isin(kl, (0, 14, 8))] = 1
keep = np.isin(kl, (2, 12)); vote, best = np.zeros((G, G), 'f4'), np.zeros((G, G), 'u1')
for k in range(15):
    if k in (2, 12): continue
    v = gaussian_filter((kl == k).astype('f4'), 1.7); u = v > vote; vote[u] = v[u]; best[u] = k
kl = np.where(keep, kl, best); print('new', dict(zip(*[v.tolist() for v in np.unique(kl, return_counts=True)])), flush=True)
# ---- per field: rows along the long side, distance in from the edge
ang = np.zeros(n + 2); idf = np.zeros(n + 2, 'i4'); q = lab.copy(); q[~np.isin(kl, (4, 5, 6, 7, 8))] = 0; from scipy.ndimage import find_objects
for i, sl in enumerate(find_objects(q)):
    if sl is None: continue
    zz, xx = np.nonzero(q[sl] == i + 1)
    if len(zz) < 20: continue
    (_, _), (w, h), a = cv2.minAreaRect(np.c_[xx, zz].astype('f4')); a = a if w >= h else a + 90; ang[i + 1] = a % 180
inside = np.zeros((G, G), 'u1'); inside[1:-1, 1:-1] = ((q[1:-1, 1:-1] > 0) & (q[1:-1, 1:-1] == q[:-2, 1:-1]) & (q[1:-1, 1:-1] == q[2:, 1:-1]) & (q[1:-1, 1:-1] == q[1:-1, 2:]) & (q[1:-1, 1:-1] == q[1:-1, :-2])).astype('u1'); dist = cv2.distanceTransform(inside, cv2.DIST_L2, 5) * 4
dtm = rasterio.open(f'{RAW}/dtm.tif').read(1, out_shape=(G // 2, G // 2), resampling=rasterio.enums.Resampling.average).astype('f4') / 100; wet = np.clip((gaussian_filter(dtm, 9) - gaussian_filter(dtm, 1.5)) * 60 + 128, 0, 255)
F = q[::2, ::2]; D = dist.reshape(G // 2, 2, G // 2, 2).mean((1, 3)); out = np.stack([np.round(ang[F] / 180 * 255), np.clip(D, 0, 255), F * 97 % 255 + (F > 0), np.round(wet / 8) * 8]).clip(0, 255).astype('u1')
dl = np.diff(out.astype('i2'), axis=2, prepend=0).astype('u1'); b = gzip.compress(dl.tobytes(), 9, mtime=0); open(f'{OUT}/field.bin', 'wb').write(b); print('field', round(len(b) / 1e6, 2), 'MB')
b = gzip.compress(kl.astype('u1').tobytes(), 9, mtime=0); open(f'{OUT}/klass.bin', 'wb').write(b); print('klass', round(len(b) / 1e6, 2), 'MB')
if os.environ.get('FRAME'): raise SystemExit
P = np.array([[90, 120, 50], [30, 60, 25], [60, 90, 160], [70, 100, 110], [60, 140, 40], [120, 170, 60], [220, 190, 90], [150, 190, 90], [130, 160, 80], [180, 180, 180], [150, 120, 80], [110, 200, 90], [40, 70, 190], [200, 160, 130], [110, 100, 50]], 'u1'); c = slice(2700, 3500); r = slice(2900, 3700); a = P[kl[r, c]]; b2 = P[old[r, c]]; t = np.clip(S[:3][:, r, c].transpose(1, 2, 0) / 2200 * 255, 0, 255).astype('u1'); cv2.imwrite('shots-ground/s.jpg', np.hstack([b2, a, t])[..., ::-1])
