"""After align_roads.py, build_surfaces.py and build_lanes.py: the 4 m ground under roads that moved and under steep farm lanes, and trees where a road or a phantom building used to stand. Everything else is left byte for byte.
In: data/mid/height.npy (roads as first imported), lidar, roads.json.gz. Out: height.bin, trees.bin (trees are added, and tops of standing corn taken out; a second run changes nothing)."""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); from datadir import DATA
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ent import *
from scipy.spatial import cKDTree
from scipy.ndimage import maximum_filter, gaussian_filter
G = 5632; MID = f'{DATA}/mid'; h4 = np.load(f'{MID}/height.npy').astype('f4'); kl = np.load(f'{MID}/klass.npy'); old = json.load(open(f'{MID}/roads.json'))['edges']; dt = rasterio.open(f'{RAW}/dtm.tif').read(1).astype('f4') / 100; raw = dt.reshape(G, 2, G, 2).mean((1, 3))
FIX = json.loads(gzip.open(f'{os.path.dirname(LANES)}/roadfix.json.gz').read()); H = lambda x, z: map_coordinates(dt, [(np.asarray(z) + HALF) / 2 - .5, (np.asarray(x) + HALF) / 2 - .5], order=1, mode='nearest')
def three(P): X, q, L = resample(P[:, [0, 2]], 2.); d = np.r_[0, np.cumsum(np.hypot(*np.diff(P[:, [0, 2]], axis=0).T))]; return np.c_[X[:, 0], np.interp(q, d, P[:, 1]), X[:, 1]]
Q, mvd = [], []
for i, (e, o) in enumerate(zip(RD['edges'], old)):
    if e[10] or e[2] > 5: continue
    A, B = three(e[-1]), three(np.array(o['p'])); hw = o['w'] / 2 + (1.8 if e[2] < 4 and not e[7] else .9 if e[2] < 4 else .3); Q.append(np.c_[A, np.full(len(A), hw)])
    if str(i) in FIX['edges']:
        d = cKDTree(B[:, [0, 2]]).query(A[:, [0, 2]])[0]; mvd.append(A[d > .8][:, [0, 2]]); d = cKDTree(A[:, [0, 2]]).query(B[:, [0, 2]])[0]; mvd.append(B[d > .8][:, [0, 2]])
from build_airport import aero
Q = np.concatenate(Q + [np.c_[np.array(s['p']), np.full(len(s['p']), s['w'] / 2 + 3)] for s in aero(H)]); mvd = np.concatenate(mvd); m = np.zeros((G, G), 'u1'); ij = np.floor((mvd + HALF) / 4).astype(int).clip(0, G - 1); m[ij[:, 1], ij[:, 0]] = 1; m = cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13))); zi, xi = np.nonzero((m > 0) & (kl != 2))
C = np.c_[xi * 4 - HALF + 2, zi * 4 - HALF + 2]; dd, ii = cKDTree(Q[:, [0, 2]]).query(C, k=6); edge = np.min(dd - Q[ii, 3], axis=1); w = 1 / np.maximum(dd, .5) ** 3; y = (Q[ii, 1] * w).sum(1) / w.sum(1); k = np.clip(1 - (edge - 2.9) / 8, 0, 1); k = k * k * (3 - 2 * k); h0 = raw[zi, xi]; new = h4.copy(); new[zi, xi] = h0 + (y - .10 - h0) * k
# farm lanes: no steeper than a loaded wagon can manage; the ground beside them follows
def grade(J):
    acc, wt = np.zeros((G, G), 'f4'), np.zeros((G, G), 'f4'); n = 0; pub = STRtree([LineString(e[-1][:, [0, 2]]) for e in RD['edges'] if e[2] < 4]); hw = [e[4] / 200 for e in RD['edges'] if e[2] < 4]; wet = cv2.dilate(np.isin(kl, (2,)).astype('u1'), np.ones((3, 3), 'u1')) > 0
    for l in J['lanes']:
        P, s, L = resample(np.array(l[4:], float).reshape(-1, 2).cumsum(0) / 10, 2.); mid = P.mean(0)
        if len(P) < 4 or 4100 < mid[0] < 6600 and 640 < mid[1] < 2450: continue
        g = .15 if l[0] == 0 else .22; y = map_coordinates(new, [(P[:, 1] + HALF) / 4 - .5, (P[:, 0] + HALF) / 4 - .5], order=1, mode='nearest')
        if np.abs(np.diff(y)).max() < g * 2.2: continue
        d = np.abs(np.arange(len(P))[:, None] - np.arange(len(P))[None]) * 2. * g; t = ((y[None] + d).min(1) + (y[None] - d).max(1)) / 2
        if np.abs(t - y).max() < .08: continue
        n += 1; r = l[2] / 20 + 1.5
        for (x, z), v, o in zip(P, t, y):
            if abs(v - o) > 3.5: continue
            i0, j0 = int((x + HALF) // 4), int((z + HALF) // 4)
            for j in range(max(0, j0 - 3), min(G, j0 + 4)):
                for i in range(max(0, i0 - 3), min(G, i0 + 4)):
                    e = np.hypot(i * 4 - HALF + 2 - x, j * 4 - HALF + 2 - z); q = np.clip(1 - (e - r) / 7, 0, 1)
                    if q > 0: q = q * q * (3 - 2 * q); acc[j, i] += (v - o) * q ** 3; wt[j, i] = max(wt[j, i], q); cntw[j, i] += q ** 3
    k = (wt > 0) & ~wet; zz, xx = np.nonzero(k)
    for j, i in zip(zz, xx):
        p = Point(i * 4 - HALF + 2, j * 4 - HALF + 2); m = pub.query(p, predicate='dwithin', distance=9)
        if any(pub.geometries[a].distance(p) < hw[a] + 3 for a in m): k[j, i] = False
    new[k] += (acc[k] / cntw[k]) * wt[k]; print('lanes graded', n, 'cells', int(k.sum()))
cntw = np.zeros((G, G), 'f4'); LJ = json.loads(gzip.open(f'{OUT}/lanes.json.gz').read())
for _ in range(2): cntw[:] = 0; grade(LJ)
print('cells reshaped', len(C), 'changed by more than 10 cm', int((np.abs(new - h4) > .1).sum()), 'max', np.abs(new - h4).max().round(1))
BOX = [int(v) for v in sys.argv[2:6]] if sys.argv[1:2] == ['only'] else None      # reshape.py only x0 z0 x1 z1: the ground in this box alone, everything else and the trees stay as they are in height.bin
if BOX:
    b = np.frombuffer(gzip.open(f'{OUT}/height.bin').read(), 'u1'); z = b[:G * G].astype('i4').reshape(G, G) | b[G * G:].astype('i4').reshape(G, G) << 8; d = (z >> 1) ^ -(z & 1); d[:, 0] = d[:, 0].cumsum(); now = (d.cumsum(1) & 65535) / 100 + 200
    c = [(v + HALF) // 4 for v in BOX]; k = np.zeros((G, G), bool); k[c[1]:c[3], c[0]:c[2]] = True; print('cells changed in the box', int((np.abs(new - now)[k] > .005).sum()), 'by at most', np.abs(new - now)[k].max().round(2)); new = np.where(k, new, now)
u = np.round((new - 200) * 100).astype('i4').astype('u2'); d = u.copy(); d[:, 1:] = u[:, 1:] - u[:, :-1]; d[0:, 0] = np.r_[u[0, 0], u[1:, 0] - u[:-1, 0]]; z = ((d.astype('i2') << 1) ^ (d.astype('i2') >> 15)).astype('u2'); open(f'{OUT}/height.bin', 'wb').write(gzip.compress(np.concatenate([(z & 255).astype('u1').ravel(), (z >> 8).astype('u1').ravel()]).tobytes(), 9, mtime=0))
if BOX: sys.exit()
# ---- trees: the lidar shows them, the first import left them out under roads and buildings
b = gzip.open(f'{OUT}/trees.bin').read(); n = SIZE // 256; cnt = np.frombuffer(b, 'u4', n * n); N = int(cnt.sum()); A = np.frombuffer(b, 'u1', N * 6, n * n * 4).reshape(6, N); cell = np.repeat(np.arange(n * n), cnt); TX = np.c_[A[0] + (cell % n) * 256, A[1] + (cell // n) * 256].astype('f8') - HALF
corn = np.load(f'{os.path.dirname(LANES)}/shots-ground/corn.npy'); inC = lambda X: corn[tuple(np.clip((np.asarray(X)[..., ::-1] + HALF) / 4, 0, G - 1).astype(int).T)]; bad = inC(TX) & (A[2] < 23); print('trees that are tops of corn', int(bad.sum())); A = A[:, ~bad]; cell = cell[~bad]        # build_land.py: standing corn
TX = np.c_[A[0] + (cell % n) * 256, A[1] + (cell // n) * 256].astype('f8') - HALF; tr = cKDTree(TX); add = []; rng = np.random.default_rng(5)
roads = STRtree([LineString(e[-1][:, [0, 2]]) for e in RD['edges'] if e[2] < 6]); rw = [e[4] / 200 for e in RD['edges'] if e[2] < 6]; real = STRtree([Polygon(BP[i]).buffer(0) for i in range(len(BP)) if i not in PH])
spots = [(BP[i].min(0) - 3, BP[i].max(0) + 3) for i in PH]; c = mvd[np.unique(np.floor(mvd / 24).astype(int), axis=0, return_index=True)[1]]; spots += [(p - 16, p + 16) for p in c]; seen = set()
for lo, hi in spots:
    lo = np.floor(lo).astype(int) - 6; w, h = map(int, np.ceil(hi).astype(int) + 6 - lo); a = ndsm(*map(int, lo), w, h)
    if a.max() < 3.2: continue
    s = gaussian_filter(a, .8)
    for zz, xx in np.argwhere((s >= 3) & (s == maximum_filter(s, size=5)) & (a < 38))[:]:
        if not (6 <= xx < w - 6 and 6 <= zz < h - 6): continue
        x, z = lo[0] + xx + .5, lo[1] + zz + .5; t = (int(x) // 3, int(z) // 3)
        if t in seen or tr.query([x, z])[0] < 2.6 or max(abs(x), abs(z)) > HALF - 5 or inC([x, z]): continue
        p = Point(x, z); q = roads.query(p.buffer(9)); 
        if any(roads.geometries[j].distance(p) < rw[j] + 2 for j in q) or len(real.query(p, predicate='dwithin', distance=1.5)): continue
        seen.add(t); hh = float(a[zz - 1:zz + 2, xx - 1:xx + 2].max()); ph = photo(x - 1, z - 1, 3, 3).mean((0, 1)); g = (ph[1] - (ph[0] + ph[2]) / 2) / (ph.mean() + 8); con = g > .055 or ph.mean() < 60; add.append((x, z, hh, np.clip(hh * .2, 1, 3.5), int(con), rng.integers(0, 256)))
print('trees put back', len(add))
if add or bad.any():
    B = np.array(add).reshape(-1, 6); B[:, :2] += HALF; ce = (B[:, 1] // 256).astype(int) * n + (B[:, 0] // 256).astype(int); f = lambda v: np.clip(v, 0, 255).astype('u1'); V = np.c_[A, np.stack([f(B[:, 0] % 256), f(B[:, 1] % 256), f(B[:, 2] * 5), f(B[:, 3] * 20), f(B[:, 4]), f(B[:, 5])])]; ce = np.r_[cell, ce]; o = np.argsort(ce, kind='stable'); open(f'{OUT}/trees.bin', 'wb').write(gzip.compress(np.bincount(ce, minlength=n * n).astype('u4').tobytes() + V[:, o].tobytes(), 7, mtime=0))
