"""Paved surfaces as real outlines: kerb returns, cul-de-sac bulbs, tapers, lots, sidewalks.
Reads data/mid/roads.json, data/mid/buildings.json and data/raw/osm.json; writes apps/hanover/data/surf.bin (gz).
Pavement = union of the road strips, closed around every junction, so a kerb return is a true arc whatever the angle.
Edges keep their strips (they carry lane coordinates) between ja and L - jb; the rest of the pavement is cut into pads.
`build_surfaces.py pin`: the roads stay exactly where roads.json.gz has them (south.py put new ones at the end); only the outlines are made again. `pin east`: the same with the strip in the east (east.py), `pin east west` with the one in the west as well (west.py).
surf.bin: u32 header length, header JSON, then the arrays it lists (see add())."""
from datadir import DATA
import json, gzip, math, sys, zlib, numpy as np
from collections import defaultdict
from shapely.geometry import Polygon, Point, LineString, MultiPolygon, box
from shapely.ops import unary_union
from shapely import STRtree, prepare, contains_xy, make_valid, set_precision
import mapbox_earcut as earcut
from geo import *
PIN = 'pin' in sys.argv; ES = 'east' in sys.argv; WS = 'west' in sys.argv; XW = 16384 if WS else HALF; r = json.load(open(f'{DATA}/mid/roads.json')); N = r['nodes']; E = r['edges']; BLD = json.load(open(f'{DATA}/mid/buildings.json'))
if PIN:
    from south_osm import osm as _osm
    if ES: from east_osm import whole as _osm
    if WS: from west_osm import whole as _osm
    osm = _osm(); BLD += json.load(open(f'{DATA}/south/mid/newb.json')) + (json.load(open(f'{DATA}/east/mid/newb.json')) if ES else []) + (json.load(open(f'{DATA}/west/mid/newb.json')) if WS else [])
else: osm = json.load(open(f'{RAW}/osm.json'))['elements']
XZ = {e['id']: ll2w(e['lon'], e['lat']) for e in osm if e['type'] == 'node' and 'lat' in e}
h32 = lambda s: zlib.crc32(s.encode())
# ---------------------------------------------------------------- widths
import road10; FIXW = road10.prep(N, E); W0, PK = [], []            # 10th Street east of downtown, surveyed
nOLD = len(E); E += json.load(open(f'{DATA}/south/mid/new.json'))['edges'] if PIN else []
if ES: nOLD = len(E); E += json.load(open(f'{DATA}/east/mid/new.json'))['edges']      # the ones before are finished
if WS: nOLD = len(E); E += json.load(open(f'{DATA}/west/mid/new.json'))['edges']
for i, e in enumerate(E):
    w, pk = e['w'], 0; P = e['P'] = np.round(np.array(e['p']), 2); e['X'] = P[:, [0, 2]]; e['S'] = np.r_[0, np.cumsum(np.hypot(*np.diff(e['X'], axis=0).T))]; e['L'] = e['S'][-1]; m = e['X'][len(P) // 2]
    if e['u'] and not e['g'] and not e['br']:
        if e['c'] <= 2 and e['l'] == 2: w = 9.6
        if e['n'] == '10th Street' and -330 < m[0] < 345 and abs(m[1]) < 260: w, pk = 13.2, 2.3       # downtown: a parking lane on each side
        elif e['n'] == 'Elora Street' and -7345 < m[0] < -7060 and 12030 < m[1] < 12290: w, pk = 14.7, 2.4       # Mildmay's main street: the same, kerbs measured on the photo
        elif e['n'].startswith('Garafraxa Street') and m[0] > 16700 and -2836 < m[1] < -2220: w, pk = 12.4, 2.2 if m[1] < -2540 else 0       # Durham's main street, from the photo: walls 18.7 m apart, walks of 3 m, cars along both sides between the shops
        elif e['n'] == 'Bruce Road 12' and -15100 < m[0] < -14300: w, pk = (12.6, 2.2) if 9336 < m[1] < 10290 else (9.8, 0)       # Formosa, from the photo: two lanes, a flat concrete gutter and a strip to park on at each side; on the hills 9.8 m from kerb to kerb
        elif e['n'] in ('Community Drive', 'Concession 12 Road') and -15500 < m[0] < -14600 and m[1] > 9200: w = 7       # Formosa: narrower than a town street
        elif e['c'] <= 2 and e['l'] == 3: w = 11.4
    if e['c'] == 5: w = max(w, 2.6)
    if e['c'] == 3 and e['l'] == 1 and not e['u'] and w < 4: w = 5.4 if e['br'] else 6.2       # a one-lane tag out here is a gravel road two cars can pass on; measured on the photo
    if i in FIXW: w, pk = FIXW[i]
    e['w'] = w; W0.append(w); PK.append(pk)
# ---------------------------------------------------------------- slide the town's centrelines onto the road in the aerial photo
cov = np.frombuffer(gzip.open(f'{OUT}/cover.bin.gz').read(), 'u1').reshape(2, 5120, 5120)[0].astype('f4') / 16 - 8; bim = np.zeros((5120, 5120), 'u1')
import cv2; from scipy.ndimage import map_coordinates
for b in BLD: cv2.fillPoly(bim, [np.round((np.array(b['p']) + 2560) * 16 - 8).astype('i4')], 1, shift=4)
sm = lambda a, p, o=1: map_coordinates(a, [p[..., 1] + 2559.5, p[..., 0] + 2559.5], order=o, mode='nearest'); TT = np.arange(-6, 6.01, .5); RA, RB, WT = [], [], []; bimf = bim.astype('f4')
for i, e in enumerate(E):
    if PIN or e['c'] > 3 or e['br'] or e['L'] < 14 or np.abs(e['X']).max() > 2540: continue
    q = np.arange(min(9, e['L'] / 3), e['L'] - min(9, e['L'] / 3) + .1, 6); P = np.c_[np.interp(q, e['S'], e['X'][:, 0]), np.interp(q, e['S'], e['X'][:, 1])]; d = np.gradient(P, axis=0) if len(P) > 1 else (e['X'][-1] - e['X'][0])[None]; d = d / np.maximum(np.hypot(*d.T), 1e-6)[:, None]; n = np.c_[-d[:, 1], d[:, 0]]; h = e['w'] / 2
    o = np.linspace(-h, h, 9); g = P[:, None, None] + n[:, None, None] * (TT[:, None] + o)[None, ..., None]; v = np.clip(sm(cov, g), -1, 1).mean(2) - 2.5 * sm(bimf, g).mean(2)
    out = P[:, None, None] + n[:, None, None] * (TT[:, None] + np.array([-h - 2.2, h + 2.2]))[None, ..., None]; v = v - .3 * np.clip(sm(cov, out), -1, 1).mean(2); sc = v.mean(0) - .006 * TT ** 2; k = int(np.argmax(sc)); c = (sc[k] - np.median(sc)) * min(len(q), 12)
    RA.append((i, n.mean(0), TT[k], max(c, 0)))
ed = {}
import scipy.sparse as sp, scipy.sparse.linalg as sl
rw, cl, vl, rh = [], [], [], []; m = 0
for i, n, t, c in RA:
    e = E[i]; w = math.sqrt(c)
    for nd in (e['a'], e['b']): rw += [m, m]; cl += [2 * nd, 2 * nd + 1]; vl += [w * n[0], w * n[1]]; rh.append(w * t); m += 1
for nd in range(len(N)): rw += [m, m + 1]; cl += [2 * nd, 2 * nd + 1]; vl += [.35, .35]; rh += [0, 0]; m += 2
for e in E:
    if e['c'] < 6:
        for k in (0, 1): rw += [m, m]; cl += [2 * e['a'] + k, 2 * e['b'] + k]; vl += [.45, -.45]; rh.append(0); m += 1
DL = np.zeros((len(N), 2)) if PIN else sl.lsqr(sp.csr_matrix((vl, (rw, cl)), (m, 2 * len(N))), np.array(rh))[0].reshape(-1, 2); mg = np.hypot(*DL.T); DL *= np.minimum(1, 6 / np.maximum(mg, 1e-6))[:, None]; DL = DL.round(2); 0 if PIN else road10.pin(N, E, DL); PIN or print('centrelines moved: mean', round(float(mg[mg > .3].mean()), 2), 'max', round(float(mg.max()), 2), 'nodes', int((mg > .3).sum()), flush=True)
for e in [] if PIN else E:
    t = (e['S'] / max(e['L'], .01))[:, None]; e['X'] = np.round(e['X'] + DL[e['a']] * (1 - t) + DL[e['b']] * t, 2); road10.bend(e) if e.get('main') else 0; e['P'][:, [0, 2]] = e['X']; e['S'] = np.r_[0, np.cumsum(np.hypot(*np.diff(e['X'], axis=0).T))]; e['L'] = e['S'][-1]
for n, d in zip(N, DL): n[0] = round(n[0] + d[0], 2); n[2] = round(n[2] + d[1], 2)
# country roads as measured on the photo by lanes/align_roads.py: absolute positions
FIX = json.loads(gzip.open(f'{HERE}/roadfix.json.gz').read()) if not PIN else dict(nodes={}, edges={})
for n, p in FIX['nodes'].items(): N[int(n)][:3] = p
for i, p in FIX['edges'].items(): e = E[int(i)]; e['P'] = np.array(p); e['X'] = e['P'][:, [0, 2]].copy(); e['S'] = np.r_[0, np.cumsum(np.hypot(*np.diff(e['X'], axis=0).T))]; e['L'] = e['S'][-1]
if PIN:
    G0 = json.loads(gzip.open(f'{OUT}/roads.json.gz').read()); N = [[n[0] / 100, n[1] / 100, n[2] / 100, ['', 'traffic_signals', 'stop'][n[3]]] for n in G0['nodes']]
    for e, g in zip(E, G0['edges'], strict=True): e['a'], e['b'], e['br'] = g[0], g[1], g[10]; e['P'] = np.array(g[12], 'i8').reshape(-1, 3).cumsum(0) / 100; e['X'] = e['P'][:, [0, 2]].copy(); e['S'] = np.r_[0, np.cumsum(np.hypot(*np.diff(e['X'], axis=0).T))]; e['L'] = e['S'][-1]
    # Mildmay's main street, both kerbs read off the photo: [metres along, metres to the right] in the frame of its buildings (mildmay.js). Absolute, so a second run changes nothing
    ca, sa = math.cos(math.radians(35.75)), math.sin(math.radians(35.75)); MM = [[-115, -.7], [-98, .3], [-40, 1.], [165, 1.1], [190, 2.3]]; mov = {}
    for e in E:
        if e['n'] != 'Elora Street': continue
        d = e['X'] - [-7247.5, 12137]; u, v = d[:, 0] * ca + d[:, 1] * sa, d[:, 1] * ca - d[:, 0] * sa
        if u.max() < -115 or u.min() > 190: continue
        t = e['S']; q = np.unique(np.r_[t, [np.interp(k, *((u, t) if u[-1] > u[0] else (u[::-1], t[::-1]))) for k, _ in MM if u.min() < k < u.max()]]); u, v, y = (np.interp(q, t, k) for k in (u, v, e['P'][:, 1])); v = np.where((u > -115) & (u < 190), np.interp(u, *zip(*MM)), v)
        e['P'] = np.round(np.c_[u * ca - v * sa - 7247.5, y, u * sa + v * ca + 12137], 2); mov[e['a']], mov[e['b']] = e['P'][0], e['P'][-1]
        e['X'] = e['P'][:, [0, 2]].copy(); e['S'] = np.r_[0, np.cumsum(np.hypot(*np.diff(e['X'], axis=0).T))]; e['L'] = e['S'][-1]
    for n, p in mov.items(): N[n][:3] = [float(k) for k in p]
    for e in E:
        for n, k in ((e['a'], 0), (e['b'], -1)):
            if n in mov: e['P'][k] = mov[n]; e['X'] = e['P'][:, [0, 2]].copy(); e['S'] = np.r_[0, np.cumsum(np.hypot(*np.diff(e['X'], axis=0).T))]; e['L'] = e['S'][-1]
# a road tagged as a bridge for hundreds of metres, while the bare ground of the lidar lies above the deck: only a culvert there, so it is a road on the ground
import rasterio; from scipy.ndimage import gaussian_filter1d as _g1; _dt = rasterio.open(f'{RAW}/dtm.tif').read(1); _dt = np.r_[_dt, rasterio.open(f'{RAW}/south/dtm.tif').read(1)] if PIN else _dt; _dt = (np.c_[_dt, rasterio.open(f'{RAW}/east/dtm.tif').read(1)] if ES else _dt); _dt = (np.c_[rasterio.open(f'{RAW}/west/dtm.tif').read(1), _dt] if WS else _dt).astype('f4') / 100
for i, e in enumerate(E):
    if not e['br'] or e['L'] < 60 or PIN and i < nOLD: continue
    q = np.r_[np.arange(0, e['L'] - 2, 4.), e['L']]; Z = np.c_[[np.interp(q, e['S'], e['P'][:, k]) for k in range(3)]].T; g = map_coordinates(_dt, [(Z[:, 2] + HALF) / 2 - .5, (Z[:, 0] + XW) / 2 - .5], order=1, mode='nearest')
    if (g - Z[:, 1]).max() < 1.5: continue
    y = _g1(g, 3, mode='nearest'); t = q / e['L']; f = lambda d: np.clip(1 - d / 40, 0, 1) ** 2; y += (Z[0, 1] - y[0]) * f(q) + (Z[-1, 1] - y[-1]) * f(e['L'] - q); Z[:, 1] = y; e['P'] = Z; e['X'] = Z[:, [0, 2]].copy(); e['S'] = np.r_[0, np.cumsum(np.hypot(*np.diff(e['X'], axis=0).T))]; e['L'] = e['S'][-1]; e['br'] = 0; print('not a bridge', i, e['n'], round(e['L']))
# the lidar has the bridges cut out, which leaves a dip or a hump up to a metre deep in the first metres of road beyond each end: draw those smoothly from the deck to the sound road
bent = 0
for i, e in enumerate(E):
    if e['br'] or e['c'] > 5 or PIN and i < nOLD: continue
    for end in (0, 1):
        nd = e['b'] if end else e['a']; br = [b for b in E if b['br'] and b['c'] < 6 and nd in (b['a'], b['b'])]
        if not br: continue
        P = e['P'][::-1] if end else e['P']; s = np.r_[0, np.cumsum(np.hypot(*np.diff(P[:, [0, 2]], axis=0).T))]; L = s[-1]; other = e['a'] if end else e['b']
        if any(b['br'] and other in (b['a'], b['b']) for b in E) and L < 60: R = L
        else: R = L if L < 40 else 28.
        b = br[0]; Q = b['P'] if b['a'] == nd else b['P'][::-1]; q = np.r_[0, np.cumsum(np.hypot(*np.diff(Q[:, [0, 2]], axis=0).T))]; g0 = -(np.interp(min(12, q[-1]), q, Q[:, 1]) - Q[0, 1]) / min(12, max(q[-1], .1)); y1 = np.interp(R, s, P[:, 1]); g1 = (np.interp(min(L, R + 10), s, P[:, 1]) - y1) / 10 if L > R + 10 else (y1 - P[0, 1]) / R
        g0 = np.clip(g0, -.08, .08); g1 = np.clip(g1, -.1, .1); t = np.unique(np.r_[s, np.arange(0, R, 4.)]); t = t[(t <= L)]; Z = np.c_[[np.interp(t, s, P[:, k]) for k in range(3)]].T; u = np.clip(t / R, 0, 1); H1 = (2 * u ** 3 - 3 * u ** 2 + 1) * N[nd][1] + (u ** 3 - 2 * u ** 2 + u) * R * g0 + (3 * u ** 2 - 2 * u ** 3) * y1 + (u ** 3 - u ** 2) * R * g1
        d = np.where(t < R, H1 - Z[:, 1], 0); bent += np.abs(d).max() > .1; Z[:, 1] += d; Z = Z[::-1] if end else Z; e['P'] = Z; e['X'] = Z[:, [0, 2]].copy(); e['S'] = np.r_[0, np.cumsum(np.hypot(*np.diff(e['X'], axis=0).T))]; e['L'] = e['S'][-1]
print('bridge approaches smoothed', bent, flush=True)
names = G0['names'] if PIN else sorted({e['n'] for e in E}); ix = {n: i for i, n in enumerate(names)}; cm = lambda v: int(round(float(v) * 100)); EO = []      # same layout as pack_city.py, which must run first
for e in E: q = [[cm(v) for v in p] for p in e['P']]; EO.append([e['a'], e['b'], e['c'], ix[e['n']], cm(e['w']), e['l'], e['g'], e['u'], e['v'], e['o'], e['br'], e['s'], q[0] + [b - a for p, s in zip(q, q[1:]) for a, b in zip(p, s)]])
open(f'{OUT}/roads.json.gz', 'wb').write(gzip.compress(json.dumps(dict(names=names, nodes=[[cm(n[0]), cm(n[1]), cm(n[2]), {'traffic_signals': 1, 'stop': 2}.get(n[3], 0)] for n in N], edges=EO), separators=(',', ':')).encode(), 9, mtime=0))
inc = defaultdict(list)
for i, e in enumerate(E):
    if e['c'] < 4: inc[e['a']].append((i, 0)); inc[e['b']].append((i, 1))
def tan(e, end):                              # unit direction leaving the node
    d = e['X'][1] - e['X'][0] if end == 0 else e['X'][-2] - e['X'][-1]; return d / (np.hypot(*d) or 1)
JT = {}; END = {}                             # joints of two edges: shared normal, shared width
for n, l in inc.items():
    if len(l) == 2 and l[0][0] != l[1][0]:
        (i, a), (j, b) = l; t = tan(E[j], b) - tan(E[i], a); q = np.hypot(*t)
        if q > 1.75: JT[n] = t / q
        END[(i, a)] = END[(j, b)] = max(E[i]['w'], E[j]['w']) if not (E[i]['br'] or E[j]['br']) else min(E[i]['w'], E[j]['w'])
def hw(i, s):                                 # half width, tapered to the joint width
    e = E[i]; w = e['w']; o = w
    for end, d in ((0, s), (1, e['L'] - s)):
        v = END.get((i, end))
        if v and abs(v - w) > .05: T = min(e['L'] * .45, 12 * abs(v - w)); k = min(max(d / T, 0), 1); o += (v - w) * (1 - k * k * (3 - 2 * k))
    return o / 2
def at(e, s):
    k = int(np.clip(np.searchsorted(e['S'], s, 'right') - 1, 0, len(e['S']) - 2)); l = e['S'][k + 1] - e['S'][k] or 1; d = (e['X'][k + 1] - e['X'][k]) / l; return e['X'][k] + d * (s - e['S'][k]), np.array([-d[1], d[0]])
def rows(i, s0, s1, step=6):                  # left and right edge points along an edge
    e = E[i]; ss = [s for s in e['S'] if s0 + .05 < s < s1 - .05]; ss = [s0] + ss + [s1]; o = []
    for a, b in zip(ss, ss[1:]): k = max(1, math.ceil((b - a) / step)); o += [a + (b - a) * t / k for t in range(k)]
    o.append(s1); out = []
    for s in o:
        p, n = at(e, s); m = 1
        k = np.searchsorted(e['S'], s); k = min(max(k, 0), len(e['S']) - 1)
        if 0 < k < len(e['S']) - 1 and abs(e['S'][k] - s) < 1e-6: d = e['X'][k + 1] - e['X'][k - 1]; d /= np.hypot(*d) or 1; n = np.array([-d[1], d[0]])
        for end, sv, nd in ((0, 0, e['a']), (1, e['L'], e['b'])):
            if abs(s - sv) < 1e-6 and nd in JT: q = JT[nd]; q = np.array([-q[1], q[0]]); n = q if q @ n > 0 else -q
        h = hw(i, s) * m; out.append((p - n * h, p + n * h, p, n, s))
    return out
def strip(i, s0=0, s1=None):
    R = rows(i, s0, E[i]['L'] if s1 is None else s1); return unary_union([Polygon([a[0], b[0], b[1], a[1]]).buffer(0) for a, b in zip(R, R[1:])])
A = [i for i, e in enumerate(E) if e['c'] < 4]; ST = {i: strip(i) for i in A}; U = unary_union(list(ST.values())); tree = STRtree([ST[i] for i in A])
print('strips', round(U.area / 1e6, 2), 'km2', flush=True)
# ---------------------------------------------------------------- kerb returns and bulbs
turn = np.array([XZ[e['id']] for e in osm if e['type'] == 'node' and e.get('tags', {}).get('highway') == 'turning_circle' and e['id'] in XZ]); bl = [Polygon(b['p']).buffer(0) for b in BLD]; BT = STRtree(bl)
adds, junc, bulbs = [], set(), []
def close(g, q): return g.buffer(q, quad_segs=14).buffer(-q, quad_segs=14)
for n, l in inc.items():
    c = np.array([N[n][0], N[n][2]]); es = [E[i] for i, _ in l]
    if len(l) >= 3:
        junc.add(n); wm = max(e['w'] for e in es) / 2; urb = sum(e['u'] for e in es) * 2 >= len(es); rr = (6 if any(PK[i] for i, _ in l) else 7.5) if urb else 12 if min(e['c'] for e in es) <= 2 else 9; reach = 2.6 * wm + 1.9 * rr
        d = Point(c).buffer(reach + 25); g = unary_union([ST[A[k]] for k in tree.query(d)]).intersection(d); q = close(g, rr).difference(g).intersection(Point(c).buffer(reach)); adds.append(q)
    elif len(l) == 1 and es[0]['c'] == 3 and l[0][0] != 1807 and not es[0]['br'] and 40 - XW < c[0] < (EAST if ES else HALF) - 40 and -HALF + 40 < c[1] < (SOUTH if PIN else HALF) - 40:
        t = len(turn) and np.hypot(*(turn - c).T).min() < 12
        if es[0]['u'] and es[0]['L'] > 25 or t:
            near = BT.query(Point(c).buffer(16)); f = min([bl[k].distance(Point(c)) for k in near] + [20]); R = float(np.clip(f - 3.5, 0, 11.5 if es[0]['u'] else 9))
            if R > es[0]['w'] / 2 + 1.5: b = Point(c - tan(es[0], l[0][1]) * 0).buffer(R, quad_segs=16); g = ST[l[0][0]]; adds.append(close(unary_union([b, g.intersection(Point(c).buffer(60))]), 8).difference(g.difference(b))); junc.add(n); bulbs.append(n)
    elif len(l) == 2 and n not in JT: junc.add(n); d = Point(c).buffer(30); g = unary_union([ST[i] for i, _ in l] + [Point(c).buffer(min(e['w'] for e in es) / 2)]).intersection(d); adds.append(close(g, 6))
PV = unary_union([U] + adds + [Polygon(w) for w in road10.wedges()]).buffer(.04, join_style='mitre').buffer(-.04, join_style='mitre').simplify(.008); PV = set_precision(PV, .001); parts = list(PV.geoms); PT = STRtree(parts)
for p in parts: prepare(p)
def inside(p, tr=None, ps=None):
    P = Point(p); return any(parts[k].contains(P) for k in PT.query(P))
print('junctions', len(junc), 'bulbs', len(bulbs), 'pavement parts', len(parts), flush=True)
JA, JB = np.zeros(len(E)), np.zeros(len(E)); trimmed = []
for i in A:
    e = E[i]; L = e['L']
    for end, n in ((0, e['a']), (1, e['b'])):
        if n not in junc: continue
        last = -.25; s = 0.
        while s <= min(L, 90):
            p, nn = at(e, s if end == 0 else L - s); h = hw(i, s if end == 0 else L - s) + .07
            if inside(p + nn * h) or inside(p - nn * h): last = s
            elif s - last > 9: break
            s += .25
        (JA if end == 0 else JB)[i] = min(L, last + .25)
    if JA[i] + JB[i] > L - 1: JA[i], JB[i] = L, 0
    else: trimmed.append(strip(i, JA[i], L - JB[i]))
JA = JA.round(2); JB = JB.round(2)
pads = PV.difference(unary_union(trimmed).buffer(.002)); pads = [p for p in getattr(pads, 'geoms', [pads]) if p.area > .3]; print('pads', len(pads), round(sum(p.area for p in pads)), 'm2', flush=True)
# ---------------------------------------------------------------- lots: service lanes, tracks, parking
# country lanes are not in here, they come from lanes/build_lanes.py
B4 = [i for i, e in enumerate(E) if e['c'] in (4, 5) and not e['br'] and (e['u'] or np.abs(e['X']).max() < 2540)]; S4 = {i: strip(i) for i in B4}; bu = unary_union([b.buffer(.15) for b in bl]); lots = {}
park = [(Polygon([XZ[k] for k in w['nodes'] if k in XZ]).buffer(0), w['tags'].get('surface', '') in ('gravel', 'unpaved', 'fine_gravel', 'dirt', 'compacted')) for w in osm if w['type'] == 'way' and w.get('tags', {}).get('amenity') == 'parking' and w['tags'].get('parking', 'surface') == 'surface' and len(w['nodes']) > 3]
inc4 = defaultdict(list)
for i in B4: inc4[E[i]['a']].append(i); inc4[E[i]['b']].append(i)
for g in (0, 1):
    L4 = [S4[i] for i in B4 if E[i]['g'] == g] + [p.buffer(.6).buffer(-.6) for p, q in park if q == bool(g)]; f = []
    for n, l in inc4.items():
        if not any(E[i]['g'] == g for i in l): continue
        c = Point(N[n][0], N[n][2]); d = c.buffer(26); a = [S4[i] for i in l] + [ST[i] for i, _ in inc.get(n, [])]
        if len(a) < 2: f.append(c.buffer(max(E[l[0]]['w'] / 2, 1.3)).intersection(d)); continue
        q = unary_union(a).intersection(d); f.append(close(q, 5 if E[l[0]]['c'] == 4 else 3).difference(q).intersection(c.buffer(15)))
    u = unary_union(L4 + f).buffer(.04, join_style='mitre').buffer(-.04, join_style='mitre'); lots[g] = u
lots[1] = lots[1].difference(lots[0]); L0 = {g: set_precision(lots[g].difference(PV).difference(bu).simplify(.02), .001) for g in lots}; LOT = {g: [p for p in getattr(L0[g], 'geoms', [L0[g]]) if p.area > 1] for g in L0}
print('lots', {g: (len(p), round(sum(q.area for q in p))) for g, p in LOT.items()}, flush=True)
# ---------------------------------------------------------------- cut into cells
def cells(polys, C):
    X, F, ix = [], [], {}
    def vid(p):
        k = (round(p[0] * 100), round(p[1] * 100)); i = ix.get(k)
        if i is None: i = ix[k] = len(X); X.append(k)
        return i
    own = []
    for p in polys:
        x0, y0, x1, y1 = p.bounds; prepare(p)
        for a in range(math.floor(x0 / C), math.floor(x1 / C) + 1):
            for b in range(math.floor(y0 / C), math.floor(y1 / C) + 1):
                q = p.intersection(box(a * C, b * C, a * C + C, b * C + C))
                for t in getattr(q, 'geoms', [q]):
                    if t.geom_type != 'Polygon' or t.area < .002: continue
                    rg = [np.array(t.exterior.coords)[:-1]] + [np.array(i.coords)[:-1] for i in t.interiors]; v = np.concatenate(rg); I = earcut.triangulate_float64(v, np.cumsum([len(q) for q in rg]).astype('u4')).reshape(-1, 3); id = [vid(q) for q in v]
                    for t3 in I:
                        q = [id[k] for k in t3]
                        if len(set(q)) == 3:
                            a2 = np.array([X[k] for k in q], 'i8'); cr = (a2[1] - a2[0])[0] * (a2[2] - a2[0])[1] - (a2[1] - a2[0])[1] * (a2[2] - a2[0])[0]
                            if cr: F.append(q if cr < 0 else q[::-1])        # seen from above with z to the south
    return np.array(X, 'i4').reshape(-1, 2), np.array(F, 'u4').reshape(-1, 3)
padX, padF = cells(pads, 2.5); print('tris', len(padF), flush=True)
# ---------------------------------------------------------------- outlines with what lies along them
S4u = unary_union([lots[0], lots[1]]); s4p = list(getattr(S4u, 'geoms', [S4u])); s4t = STRtree(s4p); [prepare(p) for p in s4p]
def near(P):                                  # nearest edge of each point: index, signed offset beyond the pavement edge, side
    pts = [Point(p) for p in P]; ix, k = tree.query(pts, predicate='dwithin', distance=14); best = np.full(len(P), 1e9); bi = np.full(len(P), -1); pr = np.array(pts, dtype=object)
    import shapely as sh; d = sh.distance(pr[ix], np.array([ST[A[q]] for q in range(len(A))], dtype=object)[k])
    ls = np.array([LineString(E[i]['X']) for i in A], dtype=object); d = d + sh.distance(pr[ix], ls[k]) * 1e-3
    for a, b, v in zip(ix, k, d):
        if v < best[a]: best[a] = v; bi[a] = A[b]
    return bi
def side(i, p):
    e = E[i]; X = e['X']; d = X[1:] - X[:-1]; L2 = (d ** 2).sum(1) + 1e-9; t = np.clip(((p - X[:-1]) * d).sum(1) / L2, 0, 1); q = p - X[:-1] - d * t[:, None]; k = np.argmin((q ** 2).sum(1)); return 1 if d[k][0] * q[k][1] - d[k][1] * q[k][0] > 0 else -1
way = {w['id']: w['tags'] for w in osm if w['type'] == 'way' and 'tags' in w}
def walk(i, sd):                              # (offset of the near edge from the kerb face, width) or None
    e = E[i]
    if e.get('main'): k = len(e['X']) // 2; d = e['X'][k] - e['X'][k - 1]; return road10.walk(e, sd, e['X'][k] + np.array([-d[1], d[0]]) / np.hypot(*d) * sd * 8)
    if not e['u'] or e['g'] or e['br']: return None
    if -15500 < e['X'][:, 0].mean() < -14300 and 8700 < e['X'][:, 1].mean() < 11000:       # Formosa, seen from the road: the main street has its only walk on the east side, from Concession 12 to just past Council Road, Concession 12 one on the south, Community Drive none
        k = len(e['X']) // 2; d = e['X'][k] - e['X'][k - 1]; nx, nz = -d[1] * sd, d[0] * sd; m = e['X'][k]
        if e['n'] == 'Bruce Road 12': return (.16 if PK[i] else 1.9, 1.5) if nx > 0 and 9336 < m[1] < 10600 else None
        if e['n'] == 'Concession 12 Road': return (3, 1.5) if nz > 0 and m[0] < -14870 else None
        if e['n'] == 'Council Road': return (2.1, 1.5) if nz > 0 else None
        if e['n'] in ('Community Drive', 'Willmar Drive', 'Kuntz Drive', 'Weiss Drive', 'Doris Drive', 'St. Joseph Street', 'Maple Street'): return None
    if PK[i]: return .16, 3.1
    t = way.get(e['id'], {}); k = t.get('sidewalk') or ('both' if t.get('sidewalk:both') == 'yes' else None); sg = {'left': -1, 'right': 1}.get(k)
    if k in ('no', 'none') or sg and sg != sd: return None
    if e['c'] <= 1: return (.16 if h32(e['n']) & 1 else 1.3), 1.6
    if e['c'] == 2: return 1.5, 1.5
    q = h32(e['n'] or str(e['id'])); s = 1 if q & 2 else -1
    if not k and s != sd and (q >> 3) % 4: return None
    return (.16 if (q >> 6) % 3 == 0 else 2.1), 1.5
ring_xy, ring_f, ring_n, wk_xy, wk_w, wk_n = [], [], [], [], [], []
def simp(P, tol, mx):                         # indices kept by a greedy straight fit
    keep = [0]; i = 0
    while i < len(P) - 1:
        j = i + 1; best = j
        while j < len(P) and np.hypot(*(P[j] - P[i])) <= mx:
            v = P[j] - P[i]; l = np.hypot(*v) or 1
            if l > 1e-6 and np.abs((P[i:j + 1] - P[i]) @ np.array([-v[1], v[0]]) / l).max() < tol: best = j
            elif j > i + 3: break
            j += 1
        keep.append(best); i = best
    return keep
KEYS = [(i, s) for i in A for s in (-1, 1)]; WK = {k: walk(*k) for k in KEYS}
def runs(v):
    c = np.nonzero(np.r_[True, v[1:] != v[:-1], True])[0]; return [(a, b, v[a]) for a, b in zip(c, c[1:])]
for part in parts:
    for ri, rg in enumerate([part.exterior] + list(part.interiors)):
        L = rg.length
        if L < 6: continue
        n = max(8, int(L / .5)); P = np.array([rg.interpolate(L * k / n).coords[0] for k in range(n)]) if L < 400 else None
        if P is None:                         # vectorised for the long ones
            c = np.array(rg.coords); s = np.r_[0, np.cumsum(np.hypot(*np.diff(c, axis=0).T))]; q = np.linspace(0, s[-1], n, endpoint=False); P = np.c_[np.interp(q, s, c[:, 0]), np.interp(q, s, c[:, 1])]
        c = np.array(rg.coords)[:-1]; cs = np.r_[0, np.cumsum(np.hypot(*np.diff(np.array(rg.coords), axis=0).T))][:-1]; s = np.r_[np.arange(n) * L / n, cs]; o = np.argsort(s, kind='stable'); P = np.r_[P, c][o]; s = s[o]; k = np.r_[True, np.diff(s) > .02]; P = P[k]; s = s[k]; n = len(P)
        if (rg.is_ccw) != (ri == 0): P = P[::-1]     # solid pavement always on the same hand (z south)
        bi = near(P); ok = bi >= 0; sd = np.array([side(i, p) if i >= 0 else 1 for i, p in zip(bi, P)])
        u = np.array([i >= 0 and E[i]['u'] and not E[i]['g'] and not E[i]['br'] for i in bi]); br = np.array([i >= 0 and E[i]['br'] for i in bi]); gv = np.array([i >= 0 and E[i]['g'] for i in bi]); c3 = np.array([i >= 0 and E[i]['c'] == 3 for i in bi])
        mouth = np.zeros(n, bool); q = s4t.query([Point(p) for p in P]); a, b = q
        import shapely as sh; hit = sh.dwithin(np.array([Point(p) for p in P], dtype=object)[a], np.array(s4p, dtype=object)[b], .25); mouth[a[hit]] = True
        f = u * 1 + br * 2 + gv * 4 + mouth * 8 + c3 * 16
        cut = [0] + [a for a, b, _ in runs(f)[1:]] + [n]; keep = []
        for a, b in zip(cut, cut[1:]): e2 = min(b, n - 1); keep += [a + k for k in simp(P[a:e2 + 1], .012, 9)[:-1]]
        keep = np.array(keep + ([n - 1] if keep[-1] != n - 1 and np.hypot(*(P[0] - P[keep[-1]])) > 9 else [])); ring_xy.append(np.round(P[keep] * 100).astype('i4')); ring_f.append(f[keep].astype('u1')); ring_n.append(len(keep))
        # sidewalks ride on the outline, offset outwards
        if not u.any(): continue
        T = np.roll(P, -1, 0) - np.roll(P, 1, 0); T /= np.maximum(np.hypot(*T.T), 1e-6)[:, None]; NN = np.c_[T[:, 1], -T[:, 0]]
        if inside(P[n // 3] + NN[n // 3] * .3): NN = -NN
        w = [WK.get((i, q)) if i >= 0 else None for i, q in zip(bi, sd)]; has = np.array([v is not None for v in w]); off = np.array([v[0] if v else np.nan for v in w]); wd = np.array([v[1] if v else np.nan for v in w])
        if not has.any(): continue
        ds = L / n
        for a, b, v in runs(has):             # close short gaps between two walks (corners), drop crumbs
            if v and (b - a) * ds < 7 and n * ds > 40: has[a:b] = False
        ids = np.nonzero(has)[0]
        if not len(ids): continue
        ff = np.interp(np.arange(n), ids, off[ids]); fw = np.interp(np.arange(n), ids, wd[ids]); g = max(1, int(1.6 / ds)); kx = np.exp(-.5 * (np.arange(-3 * g, 3 * g + 1) / g) ** 2); kx /= kx.sum()
        sm = lambda v: np.convolve(np.r_[v[-3 * g:], v, v[:3 * g]], kx, 'valid') if n > 6 * g else v
        ff, fw = sm(ff), sm(fw)
        hitb = BT.query([Point(p) for p in P + NN * (ff + fw)[:, None]], predicate='dwithin', distance=.25)[0]
        for a in np.unique(hitb):
            p = P[a]; q = LineString([p + NN[a] * .1, p + NN[a] * 6]); d = min([bl[k].distance(Point(p)) for k in BT.query(q)] + [9]); 
            if d < ff[a] + fw[a]: t = max(d - .05, .9); fw[a] = min(fw[a], t - .16); ff[a] = min(ff[a], t - fw[a])
        dn = np.array([i >= 0 and PK[i] > 0 for i in bi])
        for a in np.nonzero(dn)[0]:           # downtown the concrete runs to the storefront
            q = LineString([P[a] + NN[a] * .2, P[a] + NN[a] * 6]); k = BT.query(q, predicate='intersects')
            if len(k): fw[a] = np.clip(min(bl[j].distance(Point(P[a])) for j in k) - .2, .8, 5.6)
        from scipy.ndimage import minimum_filter1d, gaussian_filter1d as g1
        ff, fw = g1(minimum_filter1d(ff, 2 * g + 1, mode='wrap'), g, mode='wrap'), g1(minimum_filter1d(fw, 2 * g + 1, mode='wrap'), g, mode='wrap')
        M = P + NN * (ff + fw / 2)[:, None]; bad = np.array([inside(m) for m in M]); has &= ~bad
        rot = int(np.argmin(has)) if not has.all() else 0; idx = (np.arange(n) + rot) % n; hr = has[idx]
        for a, b, v in runs(hr):
            if not v or (b - a) < 6: continue
            j = idx[a:b]; j = np.r_[j, j[0]] if has.all() else j; Q = M[j]
            if np.hypot(*np.diff(Q, axis=0).T).sum() < 6: continue
            kp = simp(np.c_[Q], .015, 9); kp = [k for q, k in enumerate(kp) if q == 0 or np.hypot(*(Q[k] - Q[kp[q - 1]])) > .15]; wk_xy.append(np.round(Q[kp] * 100).astype('i4')); wk_w.append(np.round(fw[j][kp] * 50).astype('u1')); wk_n.append(len(kp))
print('outline', sum(ring_n), 'points in', len(ring_n), 'rings; walks', len(wk_n), 'km', round(sum(np.hypot(*np.diff(q, axis=0).T).sum() for q in wk_xy) / 1e5, 1), flush=True)
PA = unary_union([strip(i) for i, e in enumerate(E) if e['c'] == 6 and not e['br']] + [Point(N[n][0], N[n][2]).buffer(.8) for e in E if e['c'] == 6 for n in (e['a'], e['b'])]); lr_xy, lr_n, lr_k = [], [], []
for g, G in ((0, lots[0]), (1, lots[1]), (2, PA)):       # not cut at the kerb: the field takes whatever lies outside the pavement
    for p in getattr(G, 'geoms', [G]):
        if p.area < 1: continue
        p = p.simplify(.03)
        for rg in [p.exterior] + list(p.interiors):
            c = np.array(rg.coords)[:-1]
            if len(c) > 2: lr_xy.append(np.round((c if rg.is_ccw == (rg is p.exterior) else c[::-1]) * 100).astype('i4')); lr_n.append(len(c)); lr_k.append(g)
# how pale each road is in the photo: old asphalt bleaches, new asphalt is dark
import rasterio; from rasterio.enums import Resampling
PH = rasterio.open(f'{RAW}/orthotown.tif').read(out_shape=(3, 5120, 5120), resampling=Resampling.average).mean(0)
def ph(x, z): return PH[int(np.clip(z + 2560, 0, 5119)), int(np.clip(x + 2560, 0, 5119))]
TN = np.zeros(len(E), 'u1')
for i, e in enumerate(E):
    if e['c'] > 3 or e['g'] or np.abs(e['X']).max() > 2550: continue
    v = [ph(*(np.array([np.interp(q, e['S'], e['X'][:, 0]), np.interp(q, e['S'], e['X'][:, 1])]) + at(e, q)[1] * o)) for q in np.arange(2, e['L'], 4) for o in (-1.5, 0, 1.5)]
    if v: TN[i] = np.clip(np.median(v), 1, 255)
print('tone', np.percentile(TN[TN > 0], [5, 25, 50, 75, 95]))
head, blob = {}, []
def add(n, a): a = np.ascontiguousarray(a); head[n] = [str(a.dtype)[0] + str(a.dtype.itemsize * 8 if a.dtype.itemsize > 1 else 8), sum(len(b) for b in blob), int(a.size)]; b = a.tobytes(); blob.append(b + b'\0' * (-len(b) % 4))
def dl(X): X = np.asarray(X).reshape(-1, 2); return np.diff(X, axis=0, prepend=np.zeros((1, 2), X.dtype)).T.astype('i4').ravel()
add('w', np.round(np.array(W0) * 100).astype('u2')); add('pk', np.round(np.array(PK) * 10).astype('u1')); add('ja', np.round(JA * 100).astype('u4')); add('jb', np.round(JB * 100).astype('u4'))
END2 = np.array([[END.get((i, k), W0[i]) for k in (0, 1)] for i in range(len(E))]); add('we', np.round(END2 * 100).astype('u2'))
jn = np.full((len(N), 2), 0.); 
for n, t in JT.items(): jn[n] = t
add('tone', TN); add('jt', np.round(jn * 30000).astype('i2')); add('bulb', np.array(bulbs, 'u2'))
add('padX', dl(padX)); add('padF', np.diff(padF.ravel().astype('i4'), prepend=0).astype('i4'))
add('ringX', dl(np.concatenate(ring_xy))); add('ringF', np.concatenate(ring_f)); add('ringN', np.array(ring_n, 'u4')); add('walkX', dl(np.concatenate(wk_xy))); add('walkW', np.concatenate(wk_w)); add('walkN', np.array(wk_n, 'u4'))
add('lotX', dl(np.concatenate(lr_xy))); add('lotN', np.array(lr_n, 'u4')); add('lotK', np.array(lr_k, 'u1'))
hj = json.dumps(head).encode(); hj += b' ' * (-len(hj) % 4); raw = np.array([len(hj)], 'u4').tobytes() + hj + b''.join(blob); z = gzip.compress(raw, 9, mtime=0); open(f'{OUT}/surf.bin', 'wb').write(z); print('surf', round(len(z) / 1e6, 2), 'MB', flush=True)
C = set()
for q in ring_xy:
    for a, b in zip(q, np.roll(q, -1, 0)):
        for t in np.linspace(0, 1, 2 + int(np.hypot(*(b - a)) // 800)):
            x, z = (a + (b - a) * t) / 100 + HALF
            for dx in (-9, 0, 9):
                for dz in (-9, 0, 9): C.add((int((x + dx) // 16), int((z + dz) // 16)))
print('fine tiles', len(C))
import pickle; pickle.dump(dict(PV=PV, pads=pads, LOT=LOT, W=wk_xy, R=ring_xy, F=ring_f), open(f"{DATA}/{'west/' if WS else 'east/' if ES else ''}mid/surf.pkl", 'wb'))
