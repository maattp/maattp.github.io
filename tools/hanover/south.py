"""The strip south of the first, square map (z HALF..SOUTH), joined to it without touching what is there.
The usual builders run on the same square moved 3072 m south (FRAME=south, see geo.py; working files in data/south), and this script then appends their rows and records to the old ones:
new roads, junctions, buildings and lanes go to the END of the lists, because seeds, corrections and styles count on their numbers. Old rows change only along the few roads that now run on through the old edge.
  python south.py prep       rasters and map data of the moved square, and a copy of the present game data (data/south/base) that every later step starts from
  python south.py roads      new roads joined to the old network: roads.json.gz"""
from datadir import DATA
import sys, os, json, gzip, math, numpy as np
import geo
from geo import HALF, SIZE, SIZEZ, SOUTH, SHIFT, HERE, RAW, OUT, MID, E0, N0, CRS
D = f'{DATA}/south'; SR, SM, SO, BASE = f'{D}/raw', f'{D}/mid', f'{D}/out', f'{D}/base'
def base(n): return gzip.open(f'{BASE}/{n}').read() if not n.endswith('.json') else open(f'{BASE}/{n}').read()
def out(n, b, lv=9): open(f'{OUT}/{n}', 'wb').write(gzip.compress(b, lv, mtime=0)); print(n, os.path.getsize(f'{OUT}/{n}') >> 10, 'KB (was', os.path.getsize(f'{BASE}/{n}') >> 10, end=')\n', flush=True)
cm = lambda v: int(round(float(v) * 100))
def prep():
    import rasterio; from rasterio.windows import Window; from rasterio.transform import from_origin; from south_osm import osm
    import shutil
    for d in (SR, SM, SO): os.makedirs(d, exist_ok=True)
    if not os.path.exists(BASE): shutil.copytree(OUT, BASE, ignore=shutil.ignore_patterns('land', 'town.bin', 'cloud.bin', 'people*', 'plants.bin'))
    for n in ('dtm', 'ndsm', 'ortho1'):
        a = rasterio.open(f'{RAW}/{n}.tif'); f = f"{RAW}/south/{'ortho' if n == 'ortho1' else n}.tif"; b = rasterio.open(f) if os.path.exists(f) else None; res = SIZE // a.width; T = 512
        if b is None: print(n, 'has no southern part yet'); continue
        k = dict(compress='jpeg', jpeg_quality=92, photometric='ycbcr') if a.count == 3 else dict(compress='zstd', zstd_level=3, predictor=2)
        with rasterio.open(f'{SR}/{n}.tif', 'w', driver='GTiff', width=a.width, height=a.width, count=a.count, dtype=a.dtypes[0], crs=CRS, transform=from_origin(E0 - HALF, N0 - SHIFT + HALF, res, res), tiled=True, blockxsize=512, blockysize=512, **k) as o:
            for r in range(0, a.width, T):
                w = Window(0, r, a.width, T); z = r + SHIFT // res; q = a.read(window=Window(0, z, a.width, T)) if z < a.width else b.read(window=Window(0, z - a.width, a.width, T)); assert q.shape[1:] == (T, a.width), (n, r, q.shape); o.write(q, window=w)
        print(n, a.width, os.path.getsize(f'{SR}/{n}.tif') >> 20, 'MB', flush=True)
    # crops: smoothed on its own 22 m grid, as build_ground.py does with the square, then in 4 m cells, so that classes meet at the old edge
    import cv2; a = rasterio.open(f'{RAW}/crops.tif').read(1); b = rasterio.open(f'{RAW}/south/crops.tif').read(1); c = np.r_[a, b[50:]]; c = np.r_[c, np.repeat(c[-1:], 24, 0)]; n = len(c); up = lambda q: cv2.resize(q, (5632, n * 11 // 2), interpolation=cv2.INTER_NEAREST)[SHIFT // 4:][:5632]
    C = {147: 4, 158: 5, 145: 6, 146: 6, 133: 6, 136: 6, 137: 6, 138: 6, 139: 6, 134: 6, 122: 7, 110: 8, 50: 14, 80: 3, 210: 1, 220: 1, 230: 1, 34: 9, 20: 2, 30: 10}; lut, inv = np.zeros(256, 'u1'), np.zeros(16, 'u1')
    for k, v in C.items(): lut[k] = v; inv[v] = k
    s = cv2.medianBlur(lut[c], 5); full = up(np.where(lut[c] == s, c, inv[s])); assert full.shape == (5632, 5632)
    with rasterio.open(f'{SR}/crops.tif', 'w', driver='GTiff', width=5632, height=5632, count=1, dtype='uint8', compress='deflate') as o: o.write(full, 1)
    from scipy.ndimage import shift as sh; a = rasterio.open(f'{RAW}/s2.tif'); m = 1140; r0 = 4096 - m; f = SHIFT / 10; k = int(f); q = a.read(window=((r0 + k, r0 + k + 2 * m + 2), (r0, r0 + 2 * m))).astype('f4'); q = q[:, :-2] * (1 - (f - k)) + q[:, 1:-1] * (f - k)
    with rasterio.open(f'{SR}/s2.tif', 'w', driver='GTiff', width=8192, height=8192, count=4, dtype='uint16', compress='zstd', tiled=True) as o: o.write(np.round(q).astype('u2'), window=Window(r0, r0, 2 * m, 2 * m))
    json.dump(dict(elements=osm()), open(f'{SR}/osm.json', 'w'))
    seen, L = set(), []
    for f in ('overture.json', 'south/overture.json'):
        for b in json.load(open(f'{RAW}/{f}')):
            if b['id'] not in seen: seen.add(b['id']); L.append(b)
    json.dump(L, open(f'{SR}/overture.json', 'w')); print('buildings', len(L), 'done', flush=True)
def roads():
    """Edges of the moved square that the old network lacks, tied to the old junctions where those lie now (they were slid onto the photo after the first import)"""
    from scipy.spatial import cKDTree
    old = json.loads(base('roads.json.gz')); O = json.load(open(f'{MID}/roads.json')); S = json.load(open(f'{SM}/roads.json')); nO = len(old['nodes']); P = np.array([[n[0], n[2]] for n in S['nodes']]) + [0, SHIFT]
    d, j = cKDTree(np.array([[n[0], n[2]] for n in O['nodes']])).query(P); same = {i: int(j[i]) for i in range(len(P)) if d[i] < .05}; have = {(e['id'], e['a'], e['b']) for e in O['edges']}; new = []
    for e in S['edges']:
        a, b = same.get(e['a'], -1), same.get(e['b'], -1); z = max(q[2] for q in e['p']) + SHIFT
        if (e['id'], a, b) in have: continue
        if z < HALF - 24: print('  not taken, inside the old square:', e['n'], e['c'], round(e['p'][0][0]), round(e['p'][0][2] + SHIFT)); continue
        new.append(e)
    N, ix = [list(n) for n in old['nodes']], {}
    def node(i):
        if i in same: return same[i]
        if i not in ix: n = S['nodes'][i]; ix[i] = len(N); N.append([cm(n[0]), cm(n[1]), cm(n[2] + SHIFT), {'traffic_signals': 1, 'stop': 2}.get(n[3], 0)])
        return ix[i]
    fix = json.loads(gzip.open(f'{SM}/fix.json.gz').read()) if os.path.exists(f'{SM}/fix.json.gz') else dict(nodes={}, edges={})      # lanes/align_roads.py: the roads as the photo has them
    names = list(old['names']); E = list(old['edges']); rec = []; tied = []; twice = set()
    for e in new:
        ln = round(float(np.hypot(*np.diff(np.array(e['p'])[:, [0, 2]], axis=0).T).sum())); k = (*sorted((e['a'], e['b'])), ln, e['c'])      # the same piece twice: once is enough
        if k in twice: print('  dropped, there already:', e['c'], ln, 'm'); continue
        twice.add(k)
        a, b = node(e['a']), node(e['b']); p = np.array(e['p'], float); p[:, 2] += SHIFT; s = np.r_[0, np.cumsum(np.hypot(*np.diff(p[:, [0, 2]], axis=0).T))]; L = s[-1]; r = min(L * .5, 200.); f = lambda d: (lambda u: u * u * (3 - 2 * u))(np.clip(1 - d / r, 0, 1))[:, None]
        da, db = np.array(N[a][:3]) / 100 - p[0], np.array(N[b][:3]) / 100 - p[-1]
        for n, q in ((a, da), (b, db)): (tied.append((e['n'], round(float(np.hypot(q[0], q[2])), 1), round(float(q[1]), 2))) if n < nO else None)
        p = p + da * f(s) + db * f(L - s)
        if e['n'] not in names: names.append(e['n'])
        e = {**e, 'a': a, 'b': b, 'p': p.round(2).tolist()}; rec.append(e); q = [[cm(v) for v in c] for c in e['p']]
        if (k := fix['edges'].get(str(len(E)))): e['p'] = [[x, y, round(z + SHIFT, 2)] for x, y, z in k]; rec[-1] = e; q = [[cm(v) for v in c] for c in e['p']]
        E.append([a, b, e['c'], names.index(e['n']), cm(e['w']), e['l'], e['g'], e['u'], e['v'], e['o'], e['br'], e['s'], q[0] + [y - x for g, h in zip(q, q[1:]) for x, y in zip(g, h)]])
    for n, p in fix['nodes'].items(): N[int(n)][:3] = [cm(p[0]), cm(p[1]), cm(p[2] + SHIFT)]
    print(len(N) - nO, 'junctions and', len(rec), 'roads added,', round(sum(np.hypot(*np.diff(np.array(e['p'])[:, [0, 2]], axis=0).T).sum() for e in rec) / 1000, 1), 'km,', len(names) - len(old['names']), 'new names; tied to the old network:', tied)
    seen = {}
    for i, e in enumerate(E): L = round(float(np.hypot(*(np.array(e[12]).reshape(-1, 3)[1:, [0, 2]]).T).sum()) / 100); seen.setdefault((*sorted(e[:2]), L), []).append(i)
    d = [v for v in seen.values() if len(v) > 1]; print('pieces lying twice: old', [v for v in d if v[0] < len(old['edges'])], 'new', [v for v in d if v[-1] >= len(old['edges'])]); assert not [v for v in d if v[-1] >= len(old['edges'])]
    json.dump(dict(first=len(old['edges']), nodes=nO, edges=rec), open(f'{SM}/new.json', 'w')); out('roads.json.gz', json.dumps(dict(names=names, nodes=N, edges=E), separators=(',', ':')).encode())
def houses():
    """Buildings of the moved square that the old list lacks: written to data/south/mid/newb.json in true coordinates, ground heights come later (land)"""
    from shapely.geometry import Polygon, Point, LineString; from shapely import STRtree; from collections import Counter
    old = json.loads(base('buildings.json.gz')); T = STRtree([Polygon(np.array(b[7]).reshape(-1, 2) / 100).buffer(0) for b in old]); L = []; out_ = 0
    gone = np.array(json.load(open(f'{HERE}/lanes/gone_south.json'))); ph = 0      # looked at one by one on the photo: bare field, scrub, bridge decks
    for b in json.load(open(f'{SM}/buildings.json')):
        P = np.array(b['p']) + [0, SHIFT]; p = Polygon(P).buffer(0)
        if np.hypot(*(gone - P.mean(0)).T).min() < 2.5: ph += 1; continue
        if P[:, 1].max() <= HALF - 40: continue                      # the first import has looked there
        if P[:, 1].max() > SOUTH - 40 or np.abs(P[:, 0]).max() > HALF - 40 or any(p.intersection(T.geometries[i]).area > .1 * min(p.area, T.geometries[i].area) for i in T.query(p)): out_ += 1; continue
        b['p'] = P.round(2).tolist(); b['R'] = [[r[0], round(r[1] + SHIFT, 2), *r[2:]] for r in b['R']]; b['dt'] = 0; L.append(b)
    # newer than the lidar and the map, measured on the photo: kind, x, z, width, depth, angle in degrees
    E = STRtree(RL := [LineString(np.array(e[12], 'i8').reshape(-1, 3).cumsum(0)[:, [0, 2]] / 100) for e in json.loads(gzip.open(f'{OUT}/roads.json.gz').read())['edges'] if e[2] < 4])
    for k, x, z, w, d, a in json.load(open(f'{HERE}/lanes/added_south.json')):
        L = [b for b in L if not (k == b['k'] and Polygon(b['p']).centroid.distance(Point(x, z)) < 8)]; a = np.radians(a); a, w, d = (a, w, d) if w >= d else (a + np.pi / 2, d, w); u, v = np.array([np.cos(a), np.sin(a)]), np.array([-np.sin(a), np.cos(a)]); c = Point(x, z); q = RL[E.nearest(c)]; r = q.interpolate(q.project(c)); hi = {'barn': 4.4, 'industrial': 6.5}.get(k, 2.9)
        L.append(dict(p=[(np.array([x, z]) + i * u * w / 2 + j * v * d / 2).round(2).tolist() for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))], y=0, lo=0, k=k, f=round(math.atan2(r.y - z, r.x - x), 3), dr=round(q.distance(c), 1), dt=0, u=0, R=[[x, z, w, d, round(a, 4), 1, hi, round(hi + (.9 if k == 'industrial' else d * (.12 if k == 'barn' else .22)), 2)]], s='p'))
    # silos and grain bins, picked by eye from lanes/silos.py; one that came through as a small square building is left to farms.js
    S = json.load(open(f'{HERE}/lanes/silos_south.json')); json.dump(json.loads(base('silos.json')) + S, open(f'{OUT}/silos.json', 'w'), separators=(',', ':'))
    L = [b for b in L if not (len(b['R']) == 1 and any(math.hypot(b['R'][0][0] - x, b['R'][0][1] - z) < D * .5 and b['R'][0][2] * b['R'][0][3] < 1.7 * D * D for x, z, D, H, l in S))]
    json.dump(L, open(f'{SM}/newb.json', 'w')); print(len(L), 'new buildings', Counter(b['k'] for b in L), out_, 'left out at the edges,', ph, 'that are not there')
def frame():
    """The joined roads and houses as the moved square sees them, for build_trees, build_land, build_fields and lanes/"""
    J = json.loads(gzip.open(f'{OUT}/roads.json.gz').read())
    for n in J['nodes']: n[2] -= SHIFT * 100
    for e in J['edges']: e[12][2] -= SHIFT * 100
    open(f'{SO}/roads.json.gz', 'wb').write(gzip.compress(json.dumps(J, separators=(',', ':')).encode(), 5, mtime=0)); B = json.loads(gzip.open(f'{OUT}/buildings.json.gz').read())
    for b in B:
        for w in b[6]: w[1] -= SHIFT * 100
        b[7] = [v - SHIFT * 100 * (i & 1) for i, v in enumerate(b[7])]
    open(f'{SO}/buildings.json.gz', 'wb').write(gzip.compress(json.dumps(B, separators=(',', ':')).encode(), 5, mtime=0)); print('frame: roads', len(J['edges']), 'buildings', len(B))
    f = f'{OUT}/lanes.json.gz'      # build_land cuts the farmyards of the map data down to the traced ones
    if os.path.exists(f):
        J = json.loads(gzip.open(f).read())
        for l in J['lanes']: l[5] -= SHIFT * 10
        for y in J['yards']: y[2] -= SHIFT * 10
        open(f'{SO}/lanes.json.gz', 'wb').write(gzip.compress(json.dumps(J, separators=(',', ':')).encode(), 1, mtime=0))
def surf(line=970000):
    """After build_surfaces.py pin: sidewalks and lots that lie wholly north of `line` (cm) stay byte for byte as they were; only the kerb outline is one piece over the whole map and is taken new"""
    T = {'u8': 'u1', 'u16': 'u2', 'u32': 'u4', 'i16': 'i2', 'i32': 'i4'}
    def rd(b): n = int(np.frombuffer(b[:4], 'u4')[0]); return {k: np.frombuffer(b, T[t], c, 4 + n + o) for k, (t, o, c) in json.loads(b[4:4 + n]).items()}
    A, B = rd(base('surf.bin')), rd(gzip.open(f'{OUT}/surf.bin').read())
    for x, n, more in (('walkX', 'walkN', 'walkW'), ('lotX', 'lotN', None)):
        L = []
        for o, old in ((A, 1), (B, 0)):
            X = o[x].reshape(2, -1).cumsum(1).T; c = np.r_[0, np.cumsum(o[n])]
            for j, (a, b) in enumerate(zip(c, c[1:])):
                if (X[a:b, 1].max() < line) == bool(old): L.append((X[a:b], o[more][a:b] if more else o['lotK'][j:j + 1]))
        P = np.concatenate([q[0] for q in L]); B[x] = np.diff(P, axis=0, prepend=np.zeros((1, 2), 'i4')).T.astype('i4').ravel(); B[n] = np.array([len(q[0]) for q in L], 'u4'); B[more or 'lotK'] = np.concatenate([q[1] for q in L]).astype('u1'); print(x, len(A[n]), '->', len(L))
    head, blob, at = {}, [], 0
    for k, a in B.items(): b = np.ascontiguousarray(a).tobytes(); head[k] = [str(a.dtype)[0] + str(a.dtype.itemsize * 8), at, int(a.size)]; b += b'\0' * (-len(b) % 4); blob.append(b); at += len(b)
    h = json.dumps(head).encode(); h += b' ' * (-len(h) % 4); out('surf.bin', np.array([len(h)], 'u4').tobytes() + h + b''.join(blob))
G, NZ = SIZE // 4, SIZEZ // 4
def grade(h, J, first, water):
    """Farm lanes of the strip no steeper than a loaded wagon can manage, the ground beside them follows (as in lanes/reshape.py). Not in the village: its lots keep the ground of the lidar"""
    from shapely.geometry import LineString, Point; from shapely import STRtree; from scipy.ndimage import map_coordinates
    f = f'{OUT}/lanes.json.gz'; L = json.loads(gzip.open(f).read())['lanes'][len(json.loads(base('lanes.json.gz'))['lanes']):] if os.path.exists(f) else []
    E = [(LineString(np.array(e[12], 'i8').reshape(-1, 3).cumsum(0)[:, [0, 2]] / 100), e[4] / 200) for e in J['edges'] if e[2] < 4]; T = STRtree([q[0] for q in E]); n = c = 0
    for _ in range(2):
        acc, wt, sm = ({} for _ in 'abc'); n = 0
        for l in L:
            p = np.array(l[4:], float).reshape(-1, 2).cumsum(0) / 10; s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
            if s[-1] < 8 or -8000 < p[:, 0].mean() < -6250 and 11500 < p[:, 1].mean() < 13150: continue
            q = np.linspace(0, s[-1], int(s[-1] / 2) + 1); P = np.c_[np.interp(q, s, p[:, 0]), np.interp(q, s, p[:, 1])]; g = .15 if l[0] == 0 else .22; y = map_coordinates(h, [(P[:, 1] + HALF) / 4 - .5, (P[:, 0] + HALF) / 4 - .5], order=1, mode='nearest')
            if np.abs(np.diff(y)).max() < g * 2.2: continue
            d = np.abs(np.arange(len(P))[:, None] - np.arange(len(P))[None]) * 2. * g; t = ((y[None] + d).min(1) + (y[None] - d).max(1)) / 2
            if np.abs(t - y).max() < .08: continue
            n += 1; r = l[2] / 20 + 1.5
            for (x, z), v in zip(P, t - y):
                if abs(v) > 3.5: continue
                i0, j0 = int((x + HALF) // 4), int((z + HALF) // 4)
                for j in range(max(G - 8, j0 - 3), min(NZ, j0 + 4)):
                    for i in range(max(0, i0 - 3), min(G, i0 + 4)):
                        e = np.hypot(i * 4 - HALF + 2 - x, j * 4 - HALF + 2 - z); k = min(1, max(0, 1 - (e - r) / 7)); k = k * k * (3 - 2 * k); o = (j, i)
                        if k > 0: acc[o] = acc.get(o, 0) + v * k ** 3; sm[o] = sm.get(o, 0) + k ** 3; wt[o] = max(wt.get(o, 0), k)
        c = 0
        for (j, i), v in acc.items():
            p = Point(i * 4 - HALF + 2, j * 4 - HALF + 2)
            if water[j, i] or any(E[a][0].distance(p) < E[a][1] + 3 for a in T.query(p, predicate='dwithin', distance=12)): continue
            h[j, i] += v / sm[j, i] * wt[j, i]; c += 1
    print('lanes', len(L), 'graded in the last pass', n, 'cells', c)
def height():
    """Lidar ground for the strip, bent to the new roads as build_ground.py does it; in the old square only cells beside a new road change. Then the new houses, on that ground, go to the end of buildings.json.gz"""
    import rasterio, cv2; from scipy.spatial import cKDTree
    b = np.frombuffer(base('height.bin'), 'u1'); n = G * G; z = b[:n].astype('i4').reshape(G, G) | b[n:].astype('i4').reshape(G, G) << 8; d = (z >> 1) ^ -(z & 1); d[:, 0] = d[:, 0].cumsum(); u0 = (d.cumsum(1) & 65535).astype('u2'); del z, d
    a = rasterio.open(f'{RAW}/south/dtm.tif').read(1).astype('f4') / 100; a = a.reshape(NZ - G, 2, G, 2).mean((1, 3)); sh = np.load(f'{SM}/height.npy', mmap_mode='r')[G - SHIFT // 4:]; wet = np.load(f'{SM}/klass.npy', mmap_mode='r')[G - SHIFT // 4:] == 2; a[wet] = sh[wet]
    h = np.concatenate([u0 / np.float32(100) + 200, a]).astype('f4'); water = np.zeros((NZ, G), bool); water[G:] = wet; water[:G] = np.frombuffer(base('klass.bin'), 'u1').reshape(G, G) == 2; h0 = h.copy()
    J = json.loads(gzip.open(f'{OUT}/roads.json.gz').read()); first = json.load(open(f'{SM}/new.json'))['first']; Q, near = [], []
    for i, e in enumerate(J['edges']):
        if e[10] or e[2] > 5: continue
        P = np.array(e[12], 'i8').reshape(-1, 3).cumsum(0) / 100
        if P[:, 2].max() < 8000: continue
        s = np.r_[0, np.cumsum(np.hypot(*np.diff(P[:, [0, 2]], axis=0).T))]; q = np.linspace(0, s[-1], max(2, int(s[-1] / 2) + 1)); X = np.c_[[np.interp(q, s, P[:, k]) for k in range(3)]].T; r = e[4] / 200 + (1.8 if e[2] < 4 and not e[7] else .9 if e[2] < 4 else .3); Q.append(np.c_[X, np.full(len(X), r), np.full(len(X), 4. if e[7] else 8.)]); near += [X] if i >= first else []
    Q, near = np.concatenate(Q), np.concatenate(near); m = np.zeros((NZ, G), 'u1'); ij = np.floor((near[:, [0, 2]] + HALF) / 4).astype(int); m[ij[:, 1].clip(0, NZ - 1), ij[:, 0].clip(0, G - 1)] = 1; m = cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13)))
    zi, xi = np.nonzero((m > 0) & ~water); C = np.c_[xi * 4 - HALF + 2, zi * 4 - HALF + 2]; dd, ii = cKDTree(Q[:, [0, 2]]).query(C, k=6, workers=-1); edge = np.min(dd - Q[ii, 3], axis=1); w = 1 / np.maximum(dd, .5) ** 3; y = (Q[ii, 1] * w).sum(1) / w.sum(1); k = np.clip(1 - (edge - 2.9) / Q[ii[:, 0], 4], 0, 1); k = k * k * (3 - 2 * k); g = h[zi, xi]; h[zi, xi] = g + (y - .10 - g) * k
    grade(h, J, first, water)
    ch = np.abs(h - h0); print('old square: cells changed', int((ch[:G] > .005).sum()), 'by at most', ch[:G].max().round(2), 'm; strip: by roads', int((ch[G:] > .005).sum()), 'at most', ch[G:].max().round(2))
    s = np.abs(h[G] - h[G - 1]); print('step across the old edge: median', np.median(s).round(3), 'max', s.max().round(2), '; the row before: max', np.abs(h[G - 1] - h[G - 2]).max().round(2))
    u = np.round((h - 200) * 100).astype('i4').astype('u2'); u[:G][ch[:G] <= .005] = u0[ch[:G] <= .005]; assert (u[:G] != u0).sum() <= (ch[:G] > .004).sum(); d = u.copy(); d[:, 1:] = u[:, 1:] - u[:, :-1]; d[1:, 0] = u[1:, 0] - u[:-1, 0]; z = ((d.astype('i2') << 1) ^ (d.astype('i2') >> 15)).astype('u2'); np.save(f'{SM}/full.npy', u)
    out('height.bin', np.concatenate([(z & 255).astype('u1').ravel(), (z >> 8).astype('u1').ravel()]).tobytes())
    H = u.astype('f4') / 100 + 200; B = json.loads(base('buildings.json.gz')); at = lambda x, z: float(H[int(np.clip((z + HALF) / 4, 0, NZ - 1)), int(np.clip((x + HALF) / 4, 0, G - 1))])
    PO = json.load(open(f'{HERE}/lanes/porch_south.json'))
    for b in json.load(open(f'{SM}/newb.json')):
        gy = [at(*q) for q in b['p']]; o = [b['k'], cm(np.median(gy)), cm(min(gy)), cm(b['f']), cm(b['dr']), b['dt'] | b['u'] << 1 | (b['s'] == 'n') << 2, [[cm(v) for v in w[:4]] + [int(round(w[4] * 1e4)), w[5], cm(w[6]), cm(w[7])] for w in b['R']], [cm(v) for p in b['p'] for v in p]]
        x = {k: b[k] for k in ('n', 'shops', 'lv', 'mat', 'rc') if k in b}; m = next((q for q in PO if math.hypot(q[0] - b['R'][0][0], q[1] - b['R'][0][1]) < .1), None)
        if m:      # its porch reached over the street (porchroad.mjs): a shallow one, or the house a little further back
            dx, dz = cm(m[2]), cm(m[3]); o[6] = [[w[0] + dx, w[1] + dz, *w[2:]] for w in o[6]]; o[7] = [v + (dz if i & 1 else dx) for i, v in enumerate(o[7])]; x.update({'np': 1} if m[4] else {})
        B.append(o + ([x] if x else []))
    out('buildings.json.gz', json.dumps(B, separators=(',', ':')).encode())
def land():
    """Classes, field maps, crops, bales, water, current, trees and signs of the strip. A field that lies on both sides of the old edge keeps what the old square says it is"""
    import cv2; from scipy.ndimage import label, find_objects; from scipy.spatial import cKDTree
    r0 = G - SHIFT // 4; fr = lambda n: gzip.open(f'{SO}/{n}').read(); mode = lambda v: int(np.bincount(v).argmax()) if len(v) else -1
    lab = np.load(f'{SM}/lab.npy', mmap_mode='r'); K0 = np.frombuffer(base('klass.bin'), 'u1').reshape(G, G); K = np.concatenate([K0, np.frombuffer(fr('klass.bin'), 'u1').reshape(G, G)[r0:]]); S = np.asarray(lab[r0 - 1:]).copy(); FARM = (4, 5, 6, 7, 8); n = 0
    cross = {}                                   # field of the strip -> columns where it goes on north of the edge
    for l in np.unique(S[1]):
        c = np.flatnonzero((S[1] == l) & (S[0] == l) & np.isin(K0[-1], FARM) & np.isin(K[G], FARM)) if l > 1 else []
        if len(c) > 2: cross[int(l)] = c
    for l, c in cross.items(): v = mode(K0[-1][c]); m = (S[1:] == l) & np.isin(K[G:], FARM); n += int((K[G:][m] != v).any()); K[G:][m] = v
    # the old square knew nothing of the roads and houses that run on through its edge: their verges and yards, and the last 48 m
    F0 = np.frombuffer(fr('klass.bin'), 'u1').reshape(G, G)[:r0]; o = SHIFT // 4; near = np.zeros((G, G), 'u1'); near[-12:] = 1; px = lambda p: np.round((np.asarray(p) + HALF) / 4 * 16 - 8).astype('i4')
    for e in json.load(open(f'{SM}/new.json'))['edges']: cv2.polylines(near, [px(np.array(e['p'])[:, [0, 2]])], False, 1, max(1, round((e['w'] + 24) / 4)), shift=4) if e['c'] < 5 else None
    for b in json.load(open(f'{SM}/newb.json')): cv2.fillPoly(near, [px(np.array(b['p']) + (np.array(b['p']) - np.mean(b['p'], 0)) * 2)], 1, shift=4)
    N0 = K[:G]; f = np.zeros((G, G), 'u1'); f[o:] = F0; take = (near > 0) & ~(np.isin(f, FARM) & np.isin(N0, FARM)) & (f != N0) & (np.arange(G)[:, None] >= o); take[:G - 12] &= ~np.isin(f, FARM)[:G - 12]; N0[take] = f[take]; print('old square: class changed beside new roads and houses', int(take.sum()), 'cells, northernmost z', int(np.flatnonzero(take.any(1))[0]) * 4 - HALF)
    print(len(cross), 'fields cross the old edge,', n, 'took the crop of the northern part; classes alike across it', (K[G] == K[G - 1]).mean().round(3))
    # buildings newer than the lidar: a yard instead of the crop, and none of the trees and bales that were there
    from shapely.geometry import Polygon, Point; from shapely import STRtree
    AD = [Polygon(b['p']) for b in json.load(open(f'{SM}/newb.json')) if b['s'] == 'p']; AT = STRtree(AD); m = np.zeros((NZ, G), 'u1')
    for p in AD: cv2.fillPoly(m, [px(np.array(p.buffer(16).exterior.coords))], 1, shift=4)
    K[(m > 0) & np.isin(K, FARM)] = 9; free = lambda x, z, r: np.array([len(AT.query(Point(a, b), predicate='dwithin', distance=r)) == 0 for a, b in zip(x, z)], bool)
    out('klass.bin', K.tobytes())
    yard = m
    # 8 m field map
    P0 = np.frombuffer(base('field.bin'), 'u1').reshape(4, G // 2, G // 2).cumsum(2).astype('u1'); P1 = np.frombuffer(fr('field.bin'), 'u1').reshape(4, G // 2, G // 2).cumsum(2).astype('u1'); s0 = r0 // 2; P = np.concatenate([P0, P1[:, s0:]], 1); H2 = G // 2; S2 = S[1:][::2, ::2]
    for l, c in cross.items():
        c = np.unique(c // 2); v = P0[2, -1][c]; k = mode(v[v > 0])
        if k > 0: a = mode(P0[0, -1][c][v == k]); m = (S2 == l) & (P1[2, s0:] > 0); P[2, H2:][m] = k; P[0, H2:][m] = a
    band = 80; q = P[2, H2 - band:H2 + band]; ins = np.zeros(q.shape, 'u1'); ins[1:-1, 1:-1] = (q[1:-1, 1:-1] > 0) & (q[1:-1, 1:-1] == q[:-2, 1:-1]) & (q[1:-1, 1:-1] == q[2:, 1:-1]) & (q[1:-1, 1:-1] == q[1:-1, 2:]) & (q[1:-1, 1:-1] == q[1:-1, :-2]); ins[0] = ins[-1] = 1; dt = cv2.distanceTransform(ins, cv2.DIST_L2, 5) * 8
    for j in range(1, 33): row = H2 - j; lim = (j - .5) * 8; m = (P[2, row] > 0) & (np.abs(P0[1, row] - lim) < 9); P[1, row][m] = np.clip(np.maximum(P0[1, row], dt[band - j])[m], 0, 255)
    for j in range(1, 41): t = 1 - (j - .5) / 40; P[3, H2 - j] = np.round((P0[3, H2 - j] * (1 - t) + P1[3, s0 - j] * t) / 8).clip(0, 31) * 8
    t2 = np.isin(K[:G], FARM); lo = (int(np.flatnonzero(take.any(1))[0]) - 80) // 2 * 2; dt = cv2.distanceTransform(t2[lo:].astype('u1'), cv2.DIST_L2, 5) * 4; dt = dt.reshape(-1, 2, H2, 2).min((1, 3)); w = cv2.dilate(take[lo:].astype('u1'), np.ones((129, 129), 'u1'))[::2, ::2] > 0; q = P[1, lo // 2:H2]; q[w] = np.minimum(q[w], np.clip(dt[w], 0, 255).astype('u1')); P[2, lo // 2:H2][take[lo:][::2, ::2] & ~t2[lo:][::2, ::2]] = 0
    y = yard[::2, ::2] | yard[1::2, ::2] | yard[::2, 1::2] | yard[1::2, 1::2]; P[2][y > 0] = 0; P[1] = np.minimum(P[1], np.clip(cv2.distanceTransform(1 - y, cv2.DIST_L2, 5) * 8, 0, 255)).astype('u1')
    out('field.bin', np.diff(P.astype('i2'), axis=2, prepend=0).astype('u1').tobytes())
    # crops, rows, bales
    n2 = G * G; h2 = H2 * H2; sp = lambda b: (np.frombuffer(b, 'u1', n2).reshape(G, G), np.frombuffer(b, 'u1', h2, n2).reshape(H2, H2), np.frombuffer(b, 'u1', h2, n2 + h2).reshape(H2, H2), np.frombuffer(b, '<f4', -1, n2 + 2 * h2 + 4).reshape(-1, 3)); A, B = sp(base('fields.bin')), sp(fr('fields.bin'))
    C, an, hs = (np.concatenate([A[k], B[k][(r0 if k == 0 else s0):]]) for k in (0, 1, 2)); f = B[0][:r0]; m = take[o:] & np.isin(K[o:G], FARM); C[o:G][m] = f[m]; C[:G][take & ~np.isin(K[:G], FARM)] = 0; X = B[3].copy(); X[:, 1] += SHIFT; X = X[X[:, 1] >= HALF]; cl = {1: 4, 2: 5, 3: 6, 4: 6, 5: 7, 6: 7}; kb = np.ones(len(X), bool); ch = 0; big, m = label(C[G:] > 0); hb = np.repeat(np.repeat(hs[H2:], 2, 0), 2, 1); key = C[G:].astype('i4') * 256 + hb; bi = ((X[:, :2] - [-HALF, HALF]) // 4).astype(int)
    for v in np.unique(key[0][C[G] > 0]):
        L, _ = label(key == v)
        for l in np.unique(L[0][L[0] > 0]):
            m = L == l; c = np.flatnonzero(m[0] & (A[0][-1] > 0)); w = A[0][-1][c]; q = mode(w)
            if len(c) < 3 or q < 1: continue
            u = c[w == q] // 2; was = int(v) >> 8; C[G:][m] = q; m2 = m[::2, ::2]; an[H2:][m2] = mode(A[1][-1][u]); hs[H2:][m2] = mode(A[2][-1][u]); ch += 1
            if q != was or q not in (4, 6): kb &= ~m[bi[:, 1].clip(0, NZ - G - 1), bi[:, 0].clip(0, G - 1)]
    for k in np.unique(C[G:]):                   # what stands there and what the class says must agree
        if k: bad = (C[G:] == k) & (K[G:] != cl[int(k)]); (print('  crop', k, 'on another class:', int(bad.sum())) if bad.sum() > 500 else None)
    b0 = ((A[3][:, :2] + HALF) // 4).astype(int); A = (*A[:3], A[3][~take[b0[:, 1].clip(0, G - 1), b0[:, 0].clip(0, G - 1)]]); N = np.concatenate([A[3], X[kb]]).astype('<f4'); N = N[(N[:, 1] < HALF) | free(N[:, 0], N[:, 1], 3)]; print(ch, 'fields carried on, bales', len(A[3]), '->', len(N)); C[yard > 0] = 0; out('fields.bin', C.tobytes() + an.tobytes() + hs.tobytes() + np.uint32(len(N)).tobytes() + N.tobytes())
    # water and its current
    w0 = np.frombuffer(base('water.bin'), 'u1').reshape(2, G, G); wl = np.load(f'{SM}/wl.npy', mmap_mode='r'); w1 = np.asarray(wl[r0:]); a, b = w0[0, -1].astype(int) | w0[1, -1].astype(int) << 8, w1[0].astype(int); k = (a > 0) & (b > 0); print('water across the old edge: cells', int(k.sum()), 'largest step', int(np.abs(a - b)[k].max()) if k.any() else 0, 'cm; wet on one side only', int(((a > 0) != (b > 0)).sum()))
    out('water.bin', np.concatenate([w0[0], (w1 & 255).astype('u1')]).tobytes() + np.concatenate([w0[1], (w1 >> 8).astype('u1')]).tobytes()); f0, f1 = (np.frombuffer(b, 'u1').reshape(3, G, G) for b in (base('flow.bin'), fr('flow.bin'))); out('flow.bin', np.concatenate([f0, f1[:, r0:]], 1).tobytes())
    # trees: whole rows of 256 m cells; none on the new roads
    n = SIZE // 256; k = SHIFT // 256; q = []
    for b, a0, a1 in ((base('trees.bin'), 0, n), (fr('trees.bin'), n - k, n)):
        c = np.frombuffer(b, 'u4', n * n); T = np.frombuffer(b, 'u1', int(c.sum()) * 6, n * n * 4).reshape(6, -1); ce = np.repeat(np.arange(n * n), c); u = (ce >= a0 * n) & (ce < a1 * n); q.append((T[:, u], ce[u] + (0 if a0 == 0 else k * n)))
    T, ce = np.concatenate([a[0] for a in q], 1), np.concatenate([a[1] for a in q]); x, z = T[0] + (ce % n) * 256. - HALF, T[1] + (ce // n) * 256. - HALF; corn = np.load(f'{SM}/corn.npy', mmap_mode='r')[r0:]; s = z >= HALF; bad = np.zeros(len(x), bool); bad[s] = corn[((z[s] - HALF) // 4).astype(int), ((x[s] + HALF) // 4).astype(int)] & (T[2][s] < 23); print('tops of corn', int(bad.sum())); R = []
    for e in json.load(open(f'{SM}/new.json'))['edges']:
        if e['c'] > 4 or e['br']: continue
        p = np.array(e['p'])[:, [0, 2]]; L = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; t = np.arange(0, L[-1], 1.); R.append(np.c_[np.interp(t, L, p[:, 0]), np.interp(t, L, p[:, 1]), np.full(len(t), e['w'] / 2 + 1.2)])
    nl = len(json.loads(base('lanes.json.gz'))['lanes'])       # nor on the new farm lanes, nor where a silo stands (the lidar takes one for a tree)
    for l in json.loads(gzip.open(f'{OUT}/lanes.json.gz').read())['lanes'][nl:]:
        p = np.array(l[4:], float).reshape(-1, 2).cumsum(0) / 10; L = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; t = np.arange(0, L[-1] + .5, 1.); R.append(np.c_[np.interp(t, L, p[:, 0]), np.interp(t, L, p[:, 1]), np.full(len(t), max(1.6, l[2] / 20 + .5))])
    R += [np.array([[q[0], q[1], q[2] / 2 + 1.]]) for q in json.load(open(f'{HERE}/lanes/silos_south.json'))]
    R = np.concatenate(R); i = np.flatnonzero(z > 9000); d, j = cKDTree(R[:, :2]).query(np.c_[x[i], z[i]] + .5, distance_upper_bound=8); on = np.isfinite(d); on[on] = d[on] < R[j[on], 2]; bad[i[on]] = True; print('trees off the new roads', int(on.sum()), 'of them in the old square', int((z[i[on]] < HALF).sum())); c0 = np.array([p.centroid.coords[0] for p in AD]); w = i[cKDTree(c0).query(np.c_[x[i], z[i]])[0] < 70]; bad[w[~free(x[w], z[w], 2.5)]] = True; T, ce = T[:, ~bad], ce[~bad]
    c = np.bincount(ce, minlength=n * (n + k)).astype('u4'); assert (np.diff(ce) >= 0).all(); out('trees.bin', c.tobytes() + T.tobytes(), 7); print('trees', T.shape[1], 'in the strip', int(c[n * n:].sum()))
    from south_osm import osm; J = json.loads(base('air.json')); had = {(c[0], c[1]) for c in J['ctl']}; KIND = {'traffic_signals': 1, 'stop': 2, 'give_way': 3, 'street_lamp': 4}
    for e in osm():
        if e['type'] == 'node' and e.get('tags', {}).get('highway') in KIND:
            x, z = (round(float(v), 1) for v in geo.ll2w(e['lon'], e['lat']))
            if (x, z) not in had and abs(x) < HALF and HALF - 1500 < z < SOUTH: J['ctl'].append([x, z, KIND[e['tags']['highway']]])
    open(f'{OUT}/air.json', 'w').write(json.dumps(J, separators=(',', ':'))); print('signs and signals', len(had), '->', len(J['ctl']))
def roofs():
    """Roof colours of the new buildings, from the 20 cm photo of the village where it reaches; 0 = not measured, as everywhere outside the towns"""
    import cv2, rasterio; from rasterio.windows import Window
    n0 = len(json.loads(base('buildings.json.gz'))); B = json.loads(gzip.open(f'{OUT}/buildings.json.gz').read()); o = np.zeros((len(B), 4), 'u1'); o[:n0] = np.frombuffer(open(f'{BASE}/roofs.bin', 'rb').read(), 'u1').reshape(-1, 4); f = rasterio.open(f'{RAW}/south/town.tif'); S = 5; x0, z0 = -8192, 11264
    for i, b in enumerate(B[n0:], n0):
        px = []
        for w in b[6]:
            x, z, ww, d, a = w[0] / 100, w[1] / 100, w[2] / 100, w[3] / 100, w[4] / 1e4; r = math.hypot(ww, d) / 2 + 1; u, v, m = int((x - r - x0) * S), int((z - r - z0) * S), int(2 * r * S)
            if u < 0 or v < 0 or u + m > f.width or v + m > f.height: continue
            k = np.zeros((m, m), 'u1'); cv2.fillPoly(k, [cv2.boxPoints((((x - x0) * S - u, (z - z0) * S - v), (max(1, ww - 1.6) * S, max(1, d - 1.6) * S), math.degrees(a))).astype('i4')], 1); px.append(f.read(window=Window(u, v, m, m)).transpose(1, 2, 0)[k > 0])
        p = np.concatenate(px).astype('f4') if px else []
        if len(p) < 40: continue
        l = p.sum(1); lo, hi = np.percentile(l, [45, 88]); o[i, :3] = np.median(p[(l >= lo) & (l <= hi)], 0); o[i, 3] = 1
    o.tofile(f'{OUT}/roofs.bin'); print('roofs measured', int(o[n0:, 3].sum()), 'of', len(B) - n0)
def builders(*l):
    import subprocess
    for f in l: print('---', f, flush=True); subprocess.run([sys.executable, '-W', 'ignore', *f.split()], check=True, cwd=HERE, env={**os.environ, 'FRAME': 'south'})
def all():
    """Everything after prep, in order: about ten minutes"""
    import subprocess; here = lambda f: subprocess.run([sys.executable, '-W', 'ignore', *f.split()], check=True, cwd=HERE)
    if not os.path.exists(f'{SM}/newb.json'): builders('build_ground.py', 'build_buildings.py')
    builders('build_ground.py', 'build_buildings.py'); roads(); houses(); here('build_surfaces.py pin'); surf(); height(); here('clear_roads.py'); roofs(); frame(); builders('build_trees.py', 'build_land.py', 'build_flow.py', 'build_fields.py'); land()
if __name__ == '__main__': globals()[sys.argv[1]](*sys.argv[2:])
