"""The strip west of the older map (x -WEST..-HALF), with Formosa, joined to what was there without touching it: east.py the other way round (FRAME=west, see geo.py; working files in data/west).
Every grid gains 1280 columns of 4 m at the START of its rows. New roads, junctions, buildings and lanes go to the END of the lists, because seeds, corrections and styles count on their numbers. Old cells change only beside a road or a house that crosses the old edge.
  python west.py prep       rasters and map data of the square, and a copy of the present game data (data/west/base) that every later step starts from
  python west.py all        everything after that, in order; run it again after a change to one of the lists in lanes/*_west.json"""
from datadir import DATA
import sys, os, json, gzip, math, numpy as np
import geo, east
from geo import HALF, SIZEZ, SOUTH, EAST, WEST, HERE, RAW, OUT, MID, CRS
from east import packed, heights, cm
D = f'{DATA}/west'; SR, SM, SO, BASE = f'{D}/raw', f'{D}/mid', f'{D}/out', f'{D}/base'; FH, MX, MZ = 12800, -3584, 1536      # half the square, and where its middle lies on the map
OX, NX, NZ = (HALF + EAST) // 4, (WEST + EAST) // 4, SIZEZ // 4; NC = NX - OX      # 4 m cells: columns of the old map and of the new one, rows, new columns: the first ones of the map and of the square, whose rows are the map's rows
hand = lambda n: json.load(open(f'{HERE}/lanes/{n}_west.json')) if os.path.exists(f'{HERE}/lanes/{n}_west.json') else []
def base(n): b = open(f'{BASE}/{n}', 'rb').read(); return gzip.decompress(b) if b[:2] == b'\x1f\x8b' else b
def out(n, b, lv=9): open(f'{OUT}/{n}', 'wb').write(gzip.compress(b, lv, mtime=0)); print(n, os.path.getsize(f'{OUT}/{n}') >> 10, 'KB (was', os.path.getsize(f'{BASE}/{n}') >> 10, end=')\n', flush=True)
cm = lambda v: int(round(float(v) * 100))
def prep():
    import rasterio, cv2, shutil; from rasterio.windows import Window; from rasterio.transform import from_origin; from west_osm import frame, LIM
    for d in (SR, SM, SO): os.makedirs(d, exist_ok=True)
    if not os.path.exists(BASE): shutil.copytree(OUT, BASE, ignore=shutil.ignore_patterns('land', 'town.bin', 'cloud.bin', 'people*', 'plants.bin', 'block.bin', 'cover.bin.gz'))
    for n in ('dtm', 'ndsm', 'ortho1'):      # east of LIM only the ground is needed: the rest stays black there, which saves the builders time and memory
        f = f"{RAW}/west/{'ortho' if n == 'ortho1' else n}.tif"
        if not os.path.exists(f): print(n, 'has no western part yet'); continue
        a, s, b = rasterio.open(f'{RAW}/{n}.tif'), rasterio.open(f"{RAW}/south/{'ortho' if n == 'ortho1' else n}.tif"), rasterio.open(f); res = 2 * HALF // a.width; N, T = 2 * FH // res, 512; k = dict(compress='jpeg', jpeg_quality=92, photometric='ycbcr') if a.count == 3 else dict(compress='zstd', zstd_level=3, predictor=2); cut = NC * 4 // res; have = N - cut if n == 'dtm' else (LIM + HALF) // res
        with rasterio.open(f'{SR}/{n}.tif', 'w', driver='GTiff', width=N, height=N, count=a.count, dtype=a.dtypes[0], crs=CRS, transform=from_origin(geo.E0 + MX - FH, geo.N0 - MZ + FH, res, res), tiled=True, blockxsize=512, blockysize=512, sparse_ok=True, **k) as o:
            for r in range(0, N, T):
                old, z = (a, r) if r < a.height else (s, r - a.height); q = np.zeros((a.count, T, N), a.dtypes[0]); q[:, :, :cut] = b.read(window=Window(0, r, cut, T)); q[:, :, cut:cut + have] = old.read(window=Window(0, z, have, T)); o.write(q, window=Window(0, r, N, T))
        print(n, N, os.path.getsize(f'{SR}/{n}.tif') >> 20, 'MB', flush=True)
    # crops: smoothed on their own 22 m grid, as build_ground.py does with the square, then in 4 m cells, so that classes meet at the old edge
    a, s, b = (rasterio.open(f'{RAW}/{d}crops.tif').read(1) for d in ('', 'south/', 'west/')); c = np.r_[a, s[50:]]; n = min(len(c), len(b)); c = np.c_[b[:n, :-50], c[:n]]; x0 = -HALF - (b.shape[1] - 50) * 22; c = np.pad(c, ((0, max(0, 1166 - n)), (0, 0)), mode='edge')
    C = {147: 4, 158: 5, 145: 6, 146: 6, 133: 6, 136: 6, 137: 6, 138: 6, 139: 6, 134: 6, 122: 7, 110: 8, 50: 14, 80: 3, 210: 1, 220: 1, 230: 1, 34: 9, 20: 2, 30: 10}; lut, inv = np.zeros(256, 'u1'), np.zeros(16, 'u1')
    for k, v in C.items(): lut[k] = v; inv[v] = k
    s = cv2.medianBlur(lut[c], 5); q = np.where(lut[c] == s, c, inv[s]); i = np.arange(6400) * 4; full = q[(i // 22)[:, None], ((i - WEST - x0) // 22)[None]]; assert full.shape == (6400, 6400)
    with rasterio.open(f'{SR}/crops.tif', 'w', driver='GTiff', width=6400, height=6400, count=1, dtype='uint8', compress='deflate') as o: o.write(full, 1)
    m = 1300; r0 = 4096 - m; x, z = MX / 10, MZ / 10; i, j = math.floor(x), math.floor(z); u, v = x - i, z - j; q = rasterio.open(f'{RAW}/s2.tif').read(window=((r0 + j, r0 + j + 2 * m + 1), (r0 + i, r0 + i + 2 * m + 1))).astype('f4'); q = (q[:, :-1] * (1 - v) + q[:, 1:] * v); q = q[:, :, :-1] * (1 - u) + q[:, :, 1:] * u
    with rasterio.open(f'{SR}/s2.tif', 'w', driver='GTiff', width=8192, height=8192, count=4, dtype='uint16', compress='zstd', tiled=True) as o: o.write(np.round(q).astype('u2'), window=Window(r0, r0, 2 * m, 2 * m))
    json.dump(dict(elements=frame()), open(f'{SR}/osm.json', 'w')); seen, L = set(), []
    for f in ('overture.json', 'south/overture.json', 'west/overture.json'):
        for b in json.load(open(f'{RAW}/{f}')):
            p = np.array(b['g']['coordinates'][0] if b['g']['type'] == 'Polygon' else b['g']['coordinates'][0][0])[0]
            if b['id'] not in seen and geo.ll2w(p[0], p[1])[0] < LIM: seen.add(b['id']); L.append(b)
    json.dump(L, open(f'{SR}/overture.json', 'w')); print('buildings', len(L), 'done', flush=True)
def known():
    """Where each junction of the present network lay when it was imported (they were slid onto the photo afterwards); what the strip in the east added lies too far away to matter"""
    K = east.known(); return np.r_[K, np.full((len(json.loads(base('roads.json.gz'))['nodes']) - len(K), 2), 1e9)]
def roads():
    """Edges of the square that the old network lacks, tied to the old junctions where those lie now"""
    from scipy.spatial import cKDTree
    old = json.loads(base('roads.json.gz')); S = json.load(open(f'{SM}/roads.json')); nO = len(old['nodes']); K = known(); assert len(K) == nO, (len(K), nO); far = np.hypot(*(K - np.array([[n[0], n[2]] for n in old['nodes']]) / 100).T); print('old junctions found again, moved since then by', np.percentile(far[far < 1e6], [50, 99, 100]).round(1), 'made later', int((far > 1e6).sum()))
    P = np.array([[n[0], n[2]] for n in S['nodes']]) + [MX, MZ]; d, j = cKDTree(K).query(P); same = {i: int(j[i]) for i in range(len(P)) if d[i] < .05}; ln = lambda p: float(np.hypot(*np.diff(np.asarray(p, float), axis=0).T).sum()); have = {}; new = []
    for e in old['edges']: have.setdefault(tuple(sorted(e[:2])), []).append(ln(np.array(e[12], 'i8').reshape(-1, 3).cumsum(0)[:, [0, 2]] / 100))
    ends = [i for i, n in enumerate(old['nodes']) if abs(n[0] / 100 + HALF - 24.5) < .1 and n[2] > HALF * 100]; print('stubs at the old edge', len(ends), 'found again', len(set(same.values()) & set(ends)))
    for e in S['edges']:
        a, b = same.get(e['a'], -1), same.get(e['b'], -1); p = np.array(e['p'])[:, [0, 2]] + [MX, MZ]; L = ln(p)
        if a >= 0 and b >= 0 and any(abs(v - L) < max(12, .08 * L) for v in have.get((min(a, b), max(a, b)), ())): continue
        if p[:, 0].min() > 24.6 - HALF: (print('  not taken, inside the old map:', e['n'], e['c'], p[0].round(), round(L)) if p[:, 0].min() < -9400 and e['c'] < 5 else None); continue
        new.append(e)
    N, ix = [list(n) for n in old['nodes']], {}
    def node(i):
        if i in same: return same[i]
        if i not in ix: n = S['nodes'][i]; ix[i] = len(N); N.append([cm(n[0] + MX), cm(n[1]), cm(n[2] + MZ), {'traffic_signals': 1, 'stop': 2}.get(n[3], 0)])
        return ix[i]
    fix = json.loads(gzip.open(f'{SM}/fix.json.gz').read()) if os.path.exists(f'{SM}/fix.json.gz') else dict(nodes={}, edges={})      # lanes/align_roads.py: the roads as the photo has them
    names = list(old['names']); E = list(old['edges']); rec = []; tied = []; twice = set()
    for e in new:
        k = (*sorted((e['a'], e['b'])), round(ln(np.array(e['p'])[:, [0, 2]])), e['c'])      # the same piece twice: once is enough
        if k in twice: print('  dropped, there already:', e['c'], k[2], 'm'); continue
        twice.add(k)
        a, b = node(e['a']), node(e['b']); p = np.array(e['p'], float) + [MX, 0, MZ]; s = np.r_[0, np.cumsum(np.hypot(*np.diff(p[:, [0, 2]], axis=0).T))]; L = s[-1]; r = min(L * .5, 200.); f = lambda d: (lambda u: u * u * (3 - 2 * u))(np.clip(1 - d / r, 0, 1))[:, None]; da, db = np.array(N[a][:3]) / 100 - p[0], np.array(N[b][:3]) / 100 - p[-1]
        for n, q in ((a, da), (b, db)): (tied.append((e['n'], round(float(np.hypot(q[0], q[2])), 1), round(float(q[1]), 2))) if n < nO else None)
        p = p + da * f(s) + db * f(L - s)
        if e['n'] not in names: names.append(e['n'])
        e = {**e, 'a': a, 'b': b, 'p': p.round(2).tolist()}
        if e['n'] in ('Willmar Drive', 'Kuntz Drive') and -15100 < p[0][0] < -14500: e['g'] = 0       # Formosa: asphalt, seen from the road
        if e['n'] == 'Bruce Road 12' and 10300 < p[len(p) // 2][2] < 10800: e['u'] = 1       # and its south hill has kerbs up to Weiss Drive
        if (k := fix['edges'].get(str(len(E)))): e['p'] = [[round(x + MX, 2), y, round(z + MZ, 2)] for x, y, z in k]
        rec.append(e); q = [[cm(v) for v in c] for c in e['p']]; E.append([a, b, e['c'], names.index(e['n']), cm(e['w']), e['l'], e['g'], e['u'], e['v'], e['o'], e['br'], e['s'], q[0] + [y - x for g, h in zip(q, q[1:]) for x, y in zip(g, h)]])
    for n, p in fix['nodes'].items(): assert int(n) >= nO; N[int(n)][:3] = [cm(p[0] + MX), cm(p[1]), cm(p[2] + MZ)]
    print(len(N) - nO, 'junctions and', len(rec), 'roads added,', round(sum(ln(np.array(e['p'])[:, [0, 2]]) for e in rec) / 1000, 1), 'km, easternmost x', round(max(q[0] for e in rec for q in e['p'])), ',', len(names) - len(old['names']), 'new names; tied to the old network:', tied)
    seen = {}
    for i, e in enumerate(E): seen.setdefault((*sorted(e[:2]), round(ln(np.array(e[12], 'i8').reshape(-1, 3)[1:, [0, 2]].cumsum(0) / 100)) if len(e[12]) > 6 else 0), []).append(i)
    d = [v for v in seen.values() if len(v) > 1 and v[-1] >= len(old['edges'])]; print('pieces lying twice', d)
    json.dump(dict(first=len(old['edges']), nodes=nO, edges=rec), open(f'{SM}/new.json', 'w')); out('roads.json.gz', json.dumps(dict(names=names, nodes=N, edges=E), separators=(',', ':')).encode())
def houses():
    """Buildings of the square that the old list lacks: written to data/west/mid/newb.json in true coordinates, ground heights come later (height)"""
    from shapely.geometry import Polygon, Point, LineString; from shapely import STRtree; from collections import Counter
    old = json.loads(base('buildings.json.gz')); T = STRtree([Polygon(np.array(b[7]).reshape(-1, 2) / 100).buffer(0) for b in old]); L = []; out_ = 0; gone = np.array(hand('gone') or [[1e9, 1e9]]); ph = 0      # looked at one by one on the photo: standing corn, scrub, bridge decks
    mv = np.array(hand('moved') or [[1e9, 1e9, 0, 0]])      # middle in the map, and how far the photo has it from there
    for b in json.load(open(f'{SM}/buildings.json')):
        P = np.array(b['p']) + [MX, MZ]
        for x, z, dx, dz in mv[np.hypot(*(mv[:, :2] - P.mean(0)).T) < 2.5]: P = P + [dx, dz]; b['p'] = (P - [MX, MZ]).tolist(); b['R'] = [[r[0] + dx, r[1] + dz, *r[2:]] for r in b['R']]
        p = Polygon(P).buffer(0)
        if P[:, 0].min() >= 40 - HALF: continue                      # the first import has looked there
        if np.hypot(*(gone - P.mean(0)).T).min() < 2.5: ph += 1; continue
        if P[:, 0].min() < 40 - WEST or P[:, 1].max() > SOUTH - 40 or P[:, 1].min() < 40 - HALF or any(p.intersection(T.geometries[i]).area > .1 * min(p.area, T.geometries[i].area) for i in T.query(p)): out_ += 1; continue
        b['p'] = P.round(2).tolist(); b['R'] = [[round(r[0] + MX, 2), round(r[1] + MZ, 2), *r[2:]] for r in b['R']]; b['dt'] = 0; L.append(b)
    # newer than the lidar and the map, measured on the photo: kind, x, z, width, depth, angle in degrees
    RL = [LineString(np.array(e[12], 'i8').reshape(-1, 3).cumsum(0)[:, [0, 2]] / 100) for e in json.loads(gzip.open(f'{OUT}/roads.json.gz').read())['edges'] if e[2] < 4]; E = STRtree(RL)
    for k, x, z, w, d, a in hand('added'):
        L = [b for b in L if not (k == b['k'] and Polygon(b['p']).centroid.distance(Point(x, z)) < 8)]; a = np.radians(a); a, w, d = (a, w, d) if w >= d else (a + np.pi / 2, d, w); u, v = np.array([np.cos(a), np.sin(a)]), np.array([-np.sin(a), np.cos(a)]); c = Point(x, z); q = RL[E.nearest(c)]; r = q.interpolate(q.project(c)); hi = {'barn': 4.4, 'industrial': 6.5}.get(k, 2.9)
        L.append(dict(p=[(np.array([x, z]) + i * u * w / 2 + j * v * d / 2).round(2).tolist() for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))], y=0, lo=0, k=k, f=round(math.atan2(r.y - z, r.x - x), 3), dr=round(q.distance(c), 1), dt=0, u=0, R=[[x, z, w, d, round(a, 4), 1, hi, round(hi + (.9 if k == 'industrial' else d * (.12 if k == 'barn' else .22)), 2)]], s='p'))
    # silos and grain bins, picked by eye from lanes/silos.py; one that came through as a small square building is left to farms.js
    S = hand('silos'); json.dump(json.loads(base('silos.json')) + S, open(f'{OUT}/silos.json', 'w'), separators=(',', ':'))
    L = [b for b in L if not (len(b['R']) == 1 and any(math.hypot(b['R'][0][0] - x, b['R'][0][1] - z) < D * .5 and b['R'][0][2] * b['R'][0][3] < 1.7 * D * D for x, z, D, H, l in S))]
    json.dump(L, open(f'{SM}/newb.json', 'w')); print(len(L), 'new buildings', Counter(b['k'] for b in L), out_, 'left out at the edges,', ph, 'that are not there')
def frame():
    """The joined roads, houses and lanes as the moved square sees them, for build_trees, build_land, build_fields and lanes/"""
    put = lambda n, J: open(f'{SO}/{n}', 'wb').write(gzip.compress(json.dumps(J, separators=(',', ':')).encode(), 1, mtime=0)); J = json.loads(gzip.open(f'{OUT}/roads.json.gz').read())
    for n in J['nodes']: n[0] -= MX * 100; n[2] -= MZ * 100
    for e in J['edges']: e[12][0] -= MX * 100; e[12][2] -= MZ * 100
    put('roads.json.gz', J); B = json.loads(gzip.open(f'{OUT}/buildings.json.gz').read())
    for b in B:
        for w in b[6]: w[0] -= MX * 100; w[1] -= MZ * 100
        b[7] = [v - (MZ if i & 1 else MX) * 100 for i, v in enumerate(b[7])]
    put('buildings.json.gz', B); print('frame: roads', len(J['edges']), 'buildings', len(B)); J = json.loads(gzip.open(f'{OUT}/lanes.json.gz').read())      # build_land cuts the farmyards of the map data down to the traced ones
    for l in J['lanes']: l[4] -= MX * 10; l[5] -= MZ * 10
    for y in J['yards']: y[1] -= MX * 10; y[2] -= MZ * 10
    put('lanes.json.gz', J)
def surf(line=-970000):
    """After build_surfaces.py pin east west: sidewalks and lots that lie wholly east of `line` (cm) stay byte for byte as they were; only the kerb outline is one piece over the whole map and is taken new"""
    T = {'u8': 'u1', 'u16': 'u2', 'u32': 'u4', 'i16': 'i2', 'i32': 'i4'}
    def rd(b): n = int(np.frombuffer(b[:4], 'u4')[0]); return {k: np.frombuffer(b, T[t], c, 4 + n + o) for k, (t, o, c) in json.loads(b[4:4 + n]).items()}
    A, B = rd(base('surf.bin')), rd(gzip.open(f'{OUT}/surf.bin').read()); S = [{tuple(p) for p in (lambda X: X[X[:, 0] > -1050000])(o['ringX'].reshape(2, -1).cumsum(1).T).tolist()} for o in (A, B)]; print('kerb outline east of x = -10500: points', len(S[0]), 'no longer there', len(S[0] - S[1]), 'new', len(S[1] - S[0]))
    for x, n, more in (('walkX', 'walkN', 'walkW'), ('lotX', 'lotN', None)):
        L = []
        for o, old in ((A, 1), (B, 0)):
            X = o[x].reshape(2, -1).cumsum(1).T; c = np.r_[0, np.cumsum(o[n])]
            for j, (a, b) in enumerate(zip(c, c[1:])):
                if (X[a:b, 0].min() > line) == bool(old): L.append((X[a:b], o[more][a:b] if more else o['lotK'][j:j + 1]))
        P = np.concatenate([q[0] for q in L]); B[x] = np.diff(P, axis=0, prepend=np.zeros((1, 2), 'i4')).T.astype('i4').ravel(); B[n] = np.array([len(q[0]) for q in L], 'u4'); B[more or 'lotK'] = np.concatenate([q[1] for q in L]).astype('u1'); print(x, len(A[n]), '->', len(L))
    head, blob, at = {}, [], 0
    for k, a in B.items(): b = np.ascontiguousarray(a).tobytes(); head[k] = [str(a.dtype)[0] + str(a.dtype.itemsize * 8), at, int(a.size)]; b += b'\0' * (-len(b) % 4); blob.append(b); at += len(b)
    h = json.dumps(head).encode(); h += b' ' * (-len(h) % 4); out('surf.bin', np.array([len(h)], 'u4').tobytes() + h + b''.join(blob))
TOWN = (-15700, 8600, -13900, 11100)
def grade(h, J, water):
    """Farm lanes of the strip no steeper than a loaded wagon can manage, the ground beside them follows (as in lanes/reshape.py). Not in Formosa: its lots keep the ground of the lidar"""
    from shapely.geometry import LineString, Point; from shapely import STRtree; from scipy.ndimage import map_coordinates
    L = json.loads(gzip.open(f'{OUT}/lanes.json.gz').read())['lanes'][len(json.loads(base('lanes.json.gz'))['lanes']):]; E = [(LineString(np.array(e[12], 'i8').reshape(-1, 3).cumsum(0)[:, [0, 2]] / 100), e[4] / 200) for e in J['edges'] if e[2] < 4]; T = STRtree([q[0] for q in E]); n = c = 0
    for _ in range(2):
        acc, wt, sm = ({} for _ in 'abc'); n = 0
        for l in L:
            p = np.array(l[4:], float).reshape(-1, 2).cumsum(0) / 10; s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; m = p.mean(0)
            if s[-1] < 8 or TOWN[0] < m[0] < TOWN[2] and TOWN[1] < m[1] < TOWN[3]: continue
            q = np.linspace(0, s[-1], int(s[-1] / 2) + 1); P = np.c_[np.interp(q, s, p[:, 0]), np.interp(q, s, p[:, 1])]; g = .15 if l[0] == 0 else .22; y = map_coordinates(h, [(P[:, 1] + HALF) / 4 - .5, (P[:, 0] + WEST) / 4 - .5], order=1, mode='nearest')
            if np.abs(np.diff(y)).max() < g * 2.2: continue
            d = np.abs(np.arange(len(P))[:, None] - np.arange(len(P))[None]) * 2. * g; t = ((y[None] + d).min(1) + (y[None] - d).max(1)) / 2
            if np.abs(t - y).max() < .08: continue
            n += 1; r = l[2] / 20 + 1.5
            for (x, z), v in zip(P, t - y):
                if abs(v) > 3.5: continue
                i0, j0 = int((x + WEST) // 4), int((z + HALF) // 4)
                for j in range(max(0, j0 - 3), min(NZ, j0 + 4)):
                    for i in range(max(0, i0 - 3), min(NC + 8, i0 + 4)):
                        e = np.hypot(i * 4 - WEST + 2 - x, j * 4 - HALF + 2 - z); k = min(1, max(0, 1 - (e - r) / 7)); k = k * k * (3 - 2 * k); o = (j, i)
                        if k > 0: acc[o] = acc.get(o, 0) + v * k ** 3; sm[o] = sm.get(o, 0) + k ** 3; wt[o] = max(wt.get(o, 0), k)
        c = 0
        for (j, i), v in acc.items():
            p = Point(i * 4 - WEST + 2, j * 4 - HALF + 2)
            if water[j, i] or any(E[a][0].distance(p) < E[a][1] + 3 for a in T.query(p, predicate='dwithin', distance=12)): continue
            h[j, i] += v / sm[j, i] * wt[j, i]; c += 1
    print('lanes', len(L), 'graded in the last pass', n, 'cells', c)
def height():
    """Lidar ground for the strip, bent to the new roads as build_ground.py does it; in the old map only cells beside a new road change. Then the new houses, on that ground, go to the end of buildings.json.gz"""
    import rasterio, cv2; from scipy.spatial import cKDTree
    u0 = heights(base('height.bin'), OX); a = rasterio.open(f'{RAW}/west/dtm.tif').read(1).astype('f4') / 100; void = a > 655; a = a.reshape(NZ, 2, NC, 2).mean((1, 3)); assert not void.any(); wet = np.load(f'{SM}/klass.npy', mmap_mode='r')[:, :NC] == 2; a[wet] = np.load(f'{SM}/height.npy', mmap_mode='r')[:, :NC][wet]
    h = np.concatenate([a, u0 / np.float32(100) + 200], 1).astype('f4'); water = np.concatenate([wet, np.frombuffer(base('klass.bin'), 'u1').reshape(NZ, OX) == 2], 1); h0 = h.copy(); J = json.loads(gzip.open(f'{OUT}/roads.json.gz').read()); first = json.load(open(f'{SM}/new.json'))['first']; Q, near = [], []
    for i, e in enumerate(J['edges']):
        if e[10] or e[2] > 5: continue
        P = np.array(e[12], 'i8').reshape(-1, 3).cumsum(0) / 100
        if P[:, 0].min() > -8000: continue
        s = np.r_[0, np.cumsum(np.hypot(*np.diff(P[:, [0, 2]], axis=0).T))]; q = np.linspace(0, s[-1], max(2, int(s[-1] / 2) + 1)); X = np.c_[[np.interp(q, s, P[:, k]) for k in range(3)]].T; r = e[4] / 200 + (1.8 if e[2] < 4 and not e[7] else .9 if e[2] < 4 else .3); Q.append(np.c_[X, np.full(len(X), r), np.full(len(X), 4. if e[7] else 8.)]); near += [X] if i >= first else []
    Q, near = np.concatenate(Q), np.concatenate(near); m = np.zeros((NZ, NX), 'u1'); ij = np.floor((near[:, [0, 2]] + [WEST, HALF]) / 4).astype(int); m[ij[:, 1].clip(0, NZ - 1), ij[:, 0].clip(0, NX - 1)] = 1; m = cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13)))
    zi, xi = np.nonzero((m > 0) & ~water); C = np.c_[xi * 4 - WEST + 2, zi * 4 - HALF + 2]; dd, ii = cKDTree(Q[:, [0, 2]]).query(C, k=6, workers=-1); edge = np.min(dd - Q[ii, 3], axis=1); w = 1 / np.maximum(dd, .5) ** 3; y = (Q[ii, 1] * w).sum(1) / w.sum(1); k = np.clip(1 - (edge - 2.9) / Q[ii[:, 0], 4], 0, 1); k = k * k * (3 - 2 * k); g = h[zi, xi]; h[zi, xi] = g + (y - .10 - g) * k
    grade(h, J, water); ch = np.abs(h - h0); c = np.flatnonzero((ch[:, NC:] > .005).any(0)); print('old map: cells changed', int((ch[:, NC:] > .005).sum()), 'by at most', ch[:, NC:].max().round(2), 'm, easternmost x', int(c[-1]) * 4 - HALF if len(c) else None, '; strip: by roads', int((ch[:, :NC] > .005).sum()), 'at most', ch[:, :NC].max().round(2))
    s = np.abs(h[:, NC] - h[:, NC - 1]); print('step across the old edge: median', np.median(s).round(3), 'max', s.max().round(2), '; the column before: max', np.abs(h[:, NC - 1] - h[:, NC - 2]).max().round(2), '; ground from', h[:, :NC].min().round(1), 'to', h[:, :NC].max().round(1))
    u = np.round((h - 200) * 100).astype('i4').astype('u2'); k = ch[:, NC:] <= .005; u[:, NC:][k] = u0[k]; b = packed(u); assert (heights(b, NX) == u).all(); np.save(f'{SM}/full.npy', u); out('height.bin', b)
    H = u.astype('f4') / 100 + 200; B = json.loads(base('buildings.json.gz')); at = lambda x, z: float(H[int(np.clip((z + HALF) / 4, 0, NZ - 1)), int(np.clip((x + WEST) / 4, 0, NX - 1))]); PO = hand('porch')
    for b in json.load(open(f'{SM}/newb.json')):
        gy = [at(*q) for q in b['p']]; o = [b['k'], cm(np.median(gy)), cm(min(gy)), cm(b['f']), cm(b['dr']), b['dt'] | b['u'] << 1 | (b['s'] == 'n') << 2, [[cm(v) for v in w[:4]] + [int(round(w[4] * 1e4)), w[5], cm(w[6]), cm(w[7])] for w in b['R']], [cm(v) for p in b['p'] for v in p]]
        x = {k: b[k] for k in ('n', 'shops', 'lv', 'mat', 'rc') if k in b}; m = next((q for q in PO if math.hypot(q[0] - b['R'][0][0], q[1] - b['R'][0][1]) < .1), None)
        if m:      # its porch reached over the street (porchroad.mjs): a shallow one, or the house a little further back
            dx, dz = cm(m[2]), cm(m[3]); o[6] = [[w[0] + dx, w[1] + dz, *w[2:]] for w in o[6]]; o[7] = [v + (dz if i & 1 else dx) for i, v in enumerate(o[7])]; x.update({'np': 1} if m[4] else {})
        B.append(o + ([x] if x else []))
    out('buildings.json.gz', json.dumps(B, separators=(',', ':')).encode())
def land():
    """Classes, field maps, crops, bales, water, current, trees and signs of the strip. A field that lies on both sides of the old edge keeps what the old map says it is.
    All grids are turned on their side here, a row for every x, from east to west: then the strip is more rows at the end, and this is east.land over again. A row lies at u = -x, the first at u = -EAST"""
    import cv2; from scipy.ndimage import label; from scipy.spatial import cKDTree
    FW = 2 * FH // 4; A0, W, r0, o = OX, NZ, FW - NC, OX - FW + NC; t = lambda a: np.ascontiguousarray(np.swapaxes(a, -1, -2)[..., ::-1, :]); fr = lambda n: gzip.open(f'{SO}/{n}').read(); mode = lambda v: int(np.bincount(v).argmax()) if len(v) else -1; ti = lambda a: np.ascontiguousarray(np.swapaxes(a[..., ::-1, :], -1, -2)); tb = lambda a: ti(a).tobytes()
    lab = np.load(f'{SM}/lab.npy', mmap_mode='r'); K0 = t(np.frombuffer(base('klass.bin'), 'u1').reshape(NZ, OX)); FK = t(np.frombuffer(fr('klass.bin'), 'u1').reshape(FW, FW)); K = np.concatenate([K0, FK[r0:]]); S = t(np.asarray(lab[:, :NC + 1])); FARM = (4, 5, 6, 7, 8); n = 0; cross = {}      # field of the strip -> cells along the edge where it goes on east of it
    for l in np.unique(S[1]):
        c = np.flatnonzero((S[1] == l) & (S[0] == l) & np.isin(K0[-1], FARM) & np.isin(K[A0], FARM)) if l > 1 else []
        if len(c) > 2: cross[int(l)] = c
    for l, c in cross.items(): v = mode(K0[-1][c]); m = (S[1:] == l) & np.isin(K[A0:], FARM); n += int((K[A0:][m] != v).any()); K[A0:][m] = v
    # the old map knew nothing of the roads and houses that run on through its edge: their verges and yards, and the last 48 m
    near = np.zeros((A0, W), 'u1'); near[-12:] = 1; px = lambda p: np.round((np.asarray(p)[:, ::-1] * [1, -1] + [HALF, EAST]) / 4 * 16 - 8).astype('i4')
    for e in json.load(open(f'{SM}/new.json'))['edges']: cv2.polylines(near, [px(np.array(e['p'])[:, [0, 2]])], False, 1, max(1, round((e['w'] + 24) / 4)), shift=4) if e['c'] < 5 else None
    NB = json.load(open(f'{SM}/newb.json'))
    for b in NB: cv2.fillPoly(near, [px(np.array(b['p']) + (np.array(b['p']) - np.mean(b['p'], 0)) * 2)], 1, shift=4)
    N0 = K[:A0]; f = np.zeros((A0, W), 'u1'); f[o:] = FK[:r0]; take = (near > 0) & ~(np.isin(f, FARM) & np.isin(N0, FARM)) & (f != N0) & (np.arange(A0)[:, None] * 4 - EAST >= 9300); take[:A0 - 12] &= ~np.isin(f, FARM)[:A0 - 12]; N0[take] = f[take]; lo = int(np.flatnonzero(take.any(1))[0]); print('old map: class changed beside new roads and houses', int(take.sum()), 'cells, easternmost x', EAST - lo * 4)
    print(len(cross), 'fields cross the old edge,', n, 'took the crop of the eastern part; classes alike across it', (K[A0] == K[A0 - 1]).mean().round(3))
    # buildings newer than the lidar: a yard instead of the crop, and none of the trees and bales that were there
    from shapely.geometry import Polygon, Point; from shapely import STRtree
    AD = [Polygon(b['p']) for b in NB if b['s'] == 'p']; AT = STRtree(AD); yard = np.zeros((NX, W), 'u1')
    for p in AD: cv2.fillPoly(yard, [px(np.array(p.buffer(16).exterior.coords))], 1, shift=4)
    K[(yard > 0) & np.isin(K, FARM)] = 9; free = lambda x, z, r: np.array([len(AT.query(Point(a, b), predicate='dwithin', distance=r)) == 0 for a, b in zip(x, z)], bool); out('klass.bin', tb(K))
    # 8 m field map
    pl = lambda b, w, n: np.stack([t(q) for q in np.frombuffer(b, 'u1').reshape(4, NZ // 2, w // 2).cumsum(2).astype('u1')]); P0, P1 = pl(base('field.bin'), OX, 4), pl(fr('field.bin'), FW, 4); s0 = r0 // 2; H2 = A0 // 2; W2 = W // 2; P = np.concatenate([P0, P1[:, s0:]], 1); S2 = S[1:][::2, ::2]
    for l, c in cross.items():
        c = np.unique(c // 2); v = P0[2, -1][c]; k = mode(v[v > 0])
        if k > 0: a = mode(P0[0, -1][c][v == k]); m = (S2 == l) & (P1[2, s0:] > 0); P[2, H2:][m] = k; P[0, H2:][m] = a
    band = 80; q = P[2, H2 - band:H2 + band]; ins = np.zeros(q.shape, 'u1'); ins[1:-1, 1:-1] = (q[1:-1, 1:-1] > 0) & (q[1:-1, 1:-1] == q[:-2, 1:-1]) & (q[1:-1, 1:-1] == q[2:, 1:-1]) & (q[1:-1, 1:-1] == q[1:-1, 2:]) & (q[1:-1, 1:-1] == q[1:-1, :-2]); ins[0] = ins[-1] = 1; dt = cv2.distanceTransform(ins, cv2.DIST_L2, 5) * 8
    for j in range(1, 33): row = H2 - j; lim = (j - .5) * 8; m = (P[2, row] > 0) & (np.abs(P0[1, row] - lim) < 9); P[1, row][m] = np.clip(np.maximum(P0[1, row], dt[band - j])[m], 0, 255)
    for j in range(1, 41): u = 1 - (j - .5) / 40; P[3, H2 - j] = np.round((P0[3, H2 - j] * (1 - u) + P1[3, s0 - j] * u) / 8).clip(0, 31) * 8
    t2 = np.isin(K[:A0], FARM); lo = max(0, lo - 80) // 2 * 2; dt = cv2.distanceTransform(t2[lo:].astype('u1'), cv2.DIST_L2, 5) * 4; dt = dt.reshape(-1, 2, W2, 2).min((1, 3)); w = cv2.dilate(take[lo:].astype('u1'), np.ones((129, 129), 'u1'))[::2, ::2] > 0; q = P[1, lo // 2:H2]; q[w] = np.minimum(q[w], np.clip(dt[w], 0, 255).astype('u1')); P[2, lo // 2:H2][take[lo:][::2, ::2] & ~t2[lo:][::2, ::2]] = 0
    y = yard[::2, ::2] | yard[1::2, ::2] | yard[::2, 1::2] | yard[1::2, 1::2]; P[2][y > 0] = 0
    if y.any(): P[1] = np.minimum(P[1], np.clip(cv2.distanceTransform(1 - y, cv2.DIST_L2, 5) * 8, 0, 255)).astype('u1')
    out('field.bin', np.diff(np.stack([ti(q) for q in P]).astype('i2'), axis=2, prepend=0).astype('u1').tobytes())
    # crops, rows, bales
    def sp(b, w): n2, h2 = NZ * w, NZ * w // 4; g = lambda n, o, s: t(np.frombuffer(b, 'u1', n, o).reshape(NZ // s, w // s)); return g(n2, 0, 1), g(h2, n2, 2), g(h2, n2 + h2, 2), np.frombuffer(b, '<f4', -1, n2 + 2 * h2 + 4).reshape(-1, 3)
    A, B = sp(base('fields.bin'), OX), sp(fr('fields.bin'), FW); C, an, hs = (np.concatenate([A[k], B[k][(r0 if k == 0 else s0):]]) for k in (0, 1, 2)); f = B[0][:r0]; m = take[o:] & np.isin(K[o:A0], FARM); C[o:A0][m] = f[m]; C[:A0][take & ~np.isin(K[:A0], FARM)] = 0; X = B[3].copy(); X[:, :2] += [MX, MZ]; X = X[X[:, 0] < -HALF]; cl = {1: 4, 2: 5, 3: 6, 4: 6, 5: 7, 6: 7}; kb = np.ones(len(X), bool); ch = 0; hb = np.repeat(np.repeat(hs[H2:], 2, 0), 2, 1); key = C[A0:].astype('i4') * 256 + hb; bi = ((X[:, :2] * [-1, 1] + [-HALF, HALF]) // 4).astype(int)
    for v in np.unique(key[0][C[A0] > 0]):
        L, _ = label(key == v)
        for l in np.unique(L[0][L[0] > 0]):
            m = L == l; c = np.flatnonzero(m[0] & (A[0][-1] > 0)); w = A[0][-1][c]; q = mode(w)
            if len(c) < 3 or q < 1: continue
            u = c[w == q] // 2; was = int(v) >> 8; C[A0:][m] = q; m2 = m[::2, ::2]; an[H2:][m2] = mode(A[1][-1][u]); hs[H2:][m2] = mode(A[2][-1][u]); ch += 1
            if q != was or q not in (4, 6): kb &= ~m[bi[:, 0].clip(0, NX - A0 - 1), bi[:, 1].clip(0, W - 1)]
    for k in np.unique(C[A0:]):                   # what stands there and what the class says must agree
        if k: bad = (C[A0:] == k) & (K[A0:] != cl[int(k)]); (print('  crop', k, 'on another class:', int(bad.sum())) if bad.sum() > 500 else None)
    b0 = ((A[3][:, :2] * [-1, 1] + [EAST, HALF]) // 4).astype(int); A = (*A[:3], A[3][~take[b0[:, 0].clip(0, A0 - 1), b0[:, 1].clip(0, W - 1)]]); N = np.concatenate([A[3], X[kb]]).astype('<f4'); N = N[(N[:, 0] >= -HALF) | free(N[:, 0], N[:, 1], 3)]; print(ch, 'fields carried on, bales', len(A[3]), '->', len(N)); C[yard > 0] = 0; out('fields.bin', tb(C) + tb(an) + tb(hs) + np.uint32(len(N)).tobytes() + N.tobytes())
    # water and its current: more columns, as they are
    w0 = np.frombuffer(base('water.bin'), 'u1').reshape(2, NZ, OX); w1 = np.asarray(np.load(f'{SM}/wl.npy', mmap_mode='r')[:, :NC]); a, b = w0[0, :, 0].astype(int) | w0[1, :, 0].astype(int) << 8, w1[:, -1].astype(int); k = (a > 0) & (b > 0); print('water across the old edge: cells', int(k.sum()), 'largest step', int(np.abs(a - b)[k].max()) if k.any() else 0, 'cm; wet on one side only', int(((a > 0) != (b > 0)).sum()))
    out('water.bin', np.concatenate([np.stack([w1 & 255, w1 >> 8]).astype('u1'), w0], 2).tobytes()); f0, f1 = np.frombuffer(base('flow.bin'), 'u1').reshape(3, NZ, OX), np.frombuffer(fr('flow.bin'), 'u1').reshape(3, FW, FW); out('flow.bin', np.concatenate([f1[:, :, :NC], f0], 2).tobytes())
    # trees: whole columns of 256 m cells; none on the new roads
    q = []; cz = NZ // 64; cw = NX // 64
    for b, w, a1, dx in ((base('trees.bin'), OX // 64, OX // 64, NC // 64), (fr('trees.bin'), FW // 64, NC // 64, 0)):
        c = np.frombuffer(b, 'u4', w * cz); T = np.frombuffer(b, 'u1', int(c.sum()) * 6, w * cz * 4).reshape(6, -1); ce = np.repeat(np.arange(w * cz), c); u = ce % w < a1; q.append((T[:, u], ce[u] // w * cw + ce[u] % w + dx))
    T, ce = np.concatenate([a[0] for a in q], 1), np.concatenate([a[1] for a in q]); k = np.argsort(ce, kind='stable'); T, ce = T[:, k], ce[k]; x, z = T[0] + (ce % cw) * 256. - WEST, T[1] + (ce // cw) * 256. - HALF; corn = np.load(f'{SM}/corn.npy', mmap_mode='r'); s = x < -HALF; bad = np.zeros(len(x), bool); bad[s] = corn[((z[s] + HALF) // 4).astype(int), ((x[s] + WEST) // 4).astype(int)] & (T[2][s] < 23); print('tops of corn', int(bad.sum())); R = []
    for e in json.load(open(f'{SM}/new.json'))['edges']:
        if e['c'] > 4 or e['br']: continue
        p = np.array(e['p'])[:, [0, 2]]; L = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; u = np.arange(0, L[-1], 1.); R.append(np.c_[np.interp(u, L, p[:, 0]), np.interp(u, L, p[:, 1]), np.full(len(u), e['w'] / 2 + 1.2)])
    for l in json.loads(gzip.open(f'{OUT}/lanes.json.gz').read())['lanes'][len(json.loads(base('lanes.json.gz'))['lanes']):]:      # nor on the new farm lanes, nor where a silo stands (the lidar takes one for a tree)
        p = np.array(l[4:], float).reshape(-1, 2).cumsum(0) / 10; L = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; u = np.arange(0, L[-1] + .5, 1.); R.append(np.c_[np.interp(u, L, p[:, 0]), np.interp(u, L, p[:, 1]), np.full(len(u), max(1.6, l[2] / 20 + .5))])
    R += [np.array([[q[0], q[1], q[2] / 2 + 1.]]) for q in hand('silos')]; R = np.concatenate(R); i = np.flatnonzero(x < -9000); d, j = cKDTree(R[:, :2]).query(np.c_[x[i], z[i]] + .5, distance_upper_bound=8); on = np.isfinite(d); on[on] = d[on] < R[j[on], 2]; bad[i[on]] = True; print('trees off the new roads', int(on.sum()), 'of them in the old map', int((x[i[on]] >= -HALF).sum()))
    if AD: c0 = np.array([p.centroid.coords[0] for p in AD]); w = i[cKDTree(c0).query(np.c_[x[i], z[i]])[0] < 70]; bad[w[~free(x[w], z[w], 2.5)]] = True
    T, ce = T[:, ~bad], ce[~bad]; c = np.bincount(ce, minlength=cw * cz).astype('u4'); assert (np.diff(ce) >= 0).all(); out('trees.bin', c.tobytes() + T.tobytes(), 7); print('trees', T.shape[1], 'in the strip', int(c.reshape(cz, cw)[:, :NC // 64].sum()))
    from west_osm import whole; J = json.loads(base('air.json')); had = {(c[0], c[1]) for c in J['ctl']}; n = len(had); KIND = {'traffic_signals': 1, 'stop': 2, 'give_way': 3, 'street_lamp': 4}
    for e in whole():
        if e['type'] == 'node' and e.get('tags', {}).get('highway') in KIND:
            x, z = (round(float(v), 1) for v in geo.ll2w(e['lon'], e['lat']))
            if (x, z) not in had and -WEST < x < 1500 - HALF and -HALF < z < SOUTH: J['ctl'].append([x, z, KIND[e['tags']['highway']]])
    open(f'{OUT}/air.json', 'w').write(json.dumps(J, separators=(',', ':'))); print('signs and signals', n, '->', len(J['ctl']))
def roofs():
    """Roof colours of the new buildings, from the 20 cm photo of Formosa; 0 = not measured, as everywhere outside the towns"""
    import cv2, rasterio; from rasterio.windows import Window
    n0 = len(json.loads(base('buildings.json.gz'))); B = json.loads(gzip.open(f'{OUT}/buildings.json.gz').read()); o = np.zeros((len(B), 4), 'u1'); o[:n0] = np.frombuffer(open(f'{BASE}/roofs.bin', 'rb').read(), 'u1').reshape(-1, 4); x0, z0, S = -16300, 7500, 5
    if os.path.exists(f'{RAW}/west/town.tif'):
        f = rasterio.open(f'{RAW}/west/town.tif')
        for i, b in enumerate(B[n0:], n0):
            px = []
            for w in b[6]:
                x, z, ww, d, a = w[0] / 100, w[1] / 100, w[2] / 100, w[3] / 100, w[4] / 1e4; r = math.hypot(ww, d) / 2 + 1; u, v, m = int((x - r - x0) * S), int((z - r - z0) * S), int(2 * r * S)
                if u < 0 or v < 0 or u + m > f.width or v + m > f.height: continue
                k = np.zeros((m, m), 'u1'); cv2.fillPoly(k, [cv2.boxPoints((((x - x0) * S - u, (z - z0) * S - v), (max(1, ww - 1.6) * S, max(1, d - 1.6) * S), math.degrees(a))).astype('i4')], 1); px.append(f.read(window=Window(u, v, m, m)).transpose(1, 2, 0)[k > 0])
            p = np.concatenate(px).astype('f4') if px else []
            if len(p) < 40: continue
            l = p.sum(1); lo, hi = np.percentile(l, [45, 88]); o[i, :3] = np.median(p[(l >= lo) & (l <= hi)], 0); o[i, 3] = 1
    else: print('no photo yet')
    o.tofile(f'{OUT}/roofs.bin'); print('roofs measured', int(o[n0:, 3].sum()), 'of', len(B) - n0)
def builders(*l):
    import subprocess
    for f in l: print('---', f, flush=True); subprocess.run([sys.executable, '-W', 'ignore', *f.split()], check=True, cwd=HERE, env={**os.environ, 'FRAME': 'west'})
def all():
    """Everything after prep, in order"""
    import subprocess, shutil; here = lambda f: subprocess.run([sys.executable, '-W', 'ignore', *f.split()], check=True, cwd=HERE)
    if not os.path.exists(f'{SM}/newb.json'): shutil.copy(f'{BASE}/lanes.json.gz', OUT); builders('build_ground.py', 'build_buildings.py')      # the first pass, before the lanes were traced; the second one knows the houses the lidar found
    builders('build_ground.py', 'build_buildings.py'); roads(); houses(); here('build_surfaces.py pin east west'); surf(); height(); here('clear_roads.py'); roofs(); frame(); builders('build_trees.py', 'build_land.py', 'build_flow.py', 'build_fields.py'); land()
if __name__ == '__main__': globals()[sys.argv[1]](*sys.argv[2:])
