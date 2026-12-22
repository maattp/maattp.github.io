"""Shared by the farm block builder: the box, its photo, its lidar. World metres, x east, z south."""
import sys, os, json, gzip, numpy as np, cv2, rasterio
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from geo import *
from rasterio.windows import Window
X0, Z0, X1, Z1 = 4096, 512, 6656, 2560       # whole cells of 256 m, so the box can replace the tree lists of its cells
W, H = X1 - X0, Z1 - Z0
def photo(x0=X0, z0=Z0, x1=X1, z1=Z1, res=1):       # .25 m photo; the last 26 m in the east only exist at 1 m
    def rd(f, a, b, c, d):
        r = rasterio.open(f'{RAW}/{f}.tif'); k = r.transform.a; return r.read([1, 2, 3], window=Window((a - (r.transform.c - E0)) / k, (b - (N0 - r.transform.f)) / k, (c - a) / k, (d - b) / k), out_shape=(3, round((d - b) / res), round((c - a) / res)), resampling=rasterio.enums.Resampling.average).transpose(1, 2, 0)
    e = min(x1, 6628); parts = ([rd('orthoblock', x0, z0, e, z1)] if e > x0 else []) + ([rd('ortho1', max(e, x0), z0, x1, z1)] if x1 > e else []); return np.concatenate(parts, 1)
def lidar(name, x0=X0, z0=Z0, x1=X1, z1=Z1, res=1):
    r = rasterio.open(f'{RAW}/{name}.tif'); s = r.width / SIZE
    return r.read(1, window=Window((x0 + HALF) * s, (z0 + HALF) * s, (x1 - x0) * s, (z1 - z0) * s), out_shape=(int((z1 - z0) / res), int((x1 - x0) / res)), resampling=rasterio.enums.Resampling.bilinear).astype('f4') / 100
def poly(p, res=1, v=1, out=None):          # filled polygon on the box grid
    o = np.zeros((int(H / res), int(W / res)), 'u1') if out is None else out
    cv2.fillPoly(o, [np.round(((np.asarray(p, 'f8') - [X0, Z0]) / res - .5) * 16).astype('i4')], v, shift=4); return o
def lines(ls, w, res=1, out=None):
    o = np.zeros((int(H / res), int(W / res)), 'u1') if out is None else out
    for p in ls: cv2.polylines(o, [np.round(((np.asarray(p, 'f8') - [X0, Z0]) / res - .5) * 16).astype('i4')], False, 1, max(1, round(w / res)), 8, 4)
    return o
J = lambda n: json.loads(gzip.open(f'{OUT}/{n}').read())
def roads():
    R = []
    for i, e in enumerate(J('roads.json.gz')['edges']):
        q = np.array(e[12]).reshape(-1, 3).cumsum(0) / 100
        if q[:, 0].max() > X0 - 50 and q[:, 0].min() < X1 + 50 and q[:, 2].max() > Z0 - 50 and q[:, 2].min() < Z1 + 50: R.append((i, e[2], e[4] / 100, q[:, [0, 2]]))
    return R
def houses():
    return [(i, np.array(b[7]).reshape(-1, 2) / 100) for i, b in enumerate(J('buildings.json.gz')) if not (len(b) > 8 and isinstance(b[-1], dict) and b[-1].get('gone'))]
def lanes():
    j = J('lanes.json.gz'); f = lambda a: np.array(a).reshape(-1, 2).cumsum(0) / 10
    src = open(f'{OUT}/../src/farmblock.js').read(); get = lambda n: json.loads(src[src.index(f'const {n} = ') + len(n) + 9:].split(';\n')[0]); mend = get('MEND')      # the hand-made lanes of farmblock.js count too
    La = []
    for l in j['lanes']:
        p = f(l[4:]); q = next((m for m in mend if np.hypot(*(p[0] - m[0])) < .3 and (m[0][0] != 5017.7 or p[1][1] > 1142)), None)
        if q is None: La.append((l[0], l[1], l[2] / 10, p))
        elif q[1]: La.append((l[0], l[1], q[2] if len(q) > 2 else l[2] / 10, np.array(q[1], 'f8')))
    return La + [(0, m, w, np.array(p, 'f8')) for p, w, m, _ in get('LANES')], [(y[0], f(y[1:])) for y in j['yards']] + [(0, np.array(p, 'f8')) for p in get('YARDS')]
