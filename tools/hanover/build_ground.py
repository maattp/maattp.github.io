"""Roads (graph + profiles), water and the 4 m heightfield.
Out: data/mid/roads.json (graph), data/mid/{height,klass,water}.npy, apps/hanover/data/{height,klass}.bin.gz"""
import json, math, gzip, numpy as np, rasterio, cv2
from collections import defaultdict, Counter
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter1d, gaussian_filter, map_coordinates, binary_dilation
from shapely.geometry import Polygon, LineString
from shapely.ops import polygonize, unary_union
from geo import *
MID = f'{HERE}/data/mid'; G = SIZE // 4                      # 5632 cells, 4 m, cell centres at -HALF+2+4i
osm = json.load(open(f'{RAW}/osm.json'))['elements']
N = {}; W = {}; R = []
for e in osm:
    if e['type'] == 'node' and 'lat' in e: N[e['id']] = e
    elif e['type'] == 'way' and (e['id'] not in W or 'tags' in e): W[e['id']] = e
    elif e['type'] == 'relation': R.append(e)
ids = list(N); XZ = dict(zip(ids, zip(*ll2w(np.array([N[i]['lon'] for i in ids]), np.array([N[i]['lat'] for i in ids])))))
dtm = rasterio.open(f'{RAW}/dtm.tif').read(1).astype('f4') / 100       # 2 m
def H(x, z): return map_coordinates(dtm, [(np.asarray(z) + HALF) / 2 - .5, (np.asarray(x) + HALF) / 2 - .5], order=1, mode='nearest')
def line(w): return np.array([XZ[i] for i in w['nodes'] if i in XZ])
def polys(pred):
    """Closed ways and multipolygon relations whose tags satisfy pred, as shapely polygons."""
    out = []
    for w in W.values():
        if pred(w.get('tags', {})) and len(w['nodes']) > 3 and w['nodes'][0] == w['nodes'][-1]:
            p = Polygon(line(w)).buffer(0)
            if not p.is_empty: out.append((p, w['tags']))
    for r in R:
        if not pred(r.get('tags', {})): continue
        parts = {'outer': [], 'inner': []}
        for m in r['members']:
            if m['type'] == 'way' and m['ref'] in W:
                l = line(W[m['ref']])
                if len(l) > 1: parts['inner' if m.get('role') == 'inner' else 'outer'].append(LineString(l))
        o = unary_union(list(polygonize(unary_union(parts['outer'])))) if parts['outer'] else None
        if o is None or o.is_empty: continue
        if parts['inner']: o = o.difference(unary_union(list(polygonize(unary_union(parts['inner'])))))
        out.append((o.buffer(0), r['tags']))
    return out
def raster(ps, val=1, n=G, res=4, out=None, dtype='u1'):
    out = np.zeros((n, n), dtype) if out is None else out
    for p in ps:
        for g in getattr(p, 'geoms', [p]):
            if g.geom_type != 'Polygon': continue
            f = lambda c: np.round((np.asarray(c)[:, :2] + HALF) / res * 16 - 8).astype('i4')
            m = [f(g.exterior.coords)] + [f(i.coords) for i in g.interiors]
            cv2.fillPoly(out, m, val, shift=4)
    return out

# ---------------------------------------------------------------- roads
BJ = f'{MID}/buildings.json'                              # after the first pass this includes lidar-found and traced houses
if __import__('os').path.exists(BJ): bl = [Polygon(b['p']).centroid for b in json.load(open(BJ))]
else: bl = [Polygon(np.c_[ll2w(*np.array(b['g']['coordinates'][0] if b['g']['type'] == 'Polygon' else b['g']['coordinates'][0][0])[:, :2].T)]).centroid for b in json.load(open(f'{RAW}/overture.json'))]
BT = cKDTree(np.array([(p.x, p.y) for p in bl]))
CLS = {'primary': 0, 'secondary': 1, 'secondary_link': 1, 'tertiary': 2, 'unclassified': 3, 'residential': 3, 'service': 4, 'track': 5, 'path': 6, 'footway': 6, 'cycleway': 6}
ways = [w for w in W.values() if w.get('tags', {}).get('highway') in CLS and w['tags'].get('area') != 'yes']
use = Counter()
for w in ways:
    for k, i in enumerate(w['nodes']): use[i] += 2 if k in (0, len(w['nodes']) - 1) else 1
nodes, nid, edges = [], {}, []
def node(i):
    if i not in nid: nid[i] = len(nodes); nodes.append([*XZ[i], 0.0, N[i].get('tags', {}).get('highway', '')])
    return nid[i]
IN = HALF - 24
for w in ways:
    t = w['tags']; seq = [i for i in w['nodes'] if i in XZ]; cut = [0]
    for k in range(1, len(seq)):
        if k == len(seq) - 1 or use[seq[k]] > 1: cut.append(k)
    for a, b in zip(cut, cut[1:]):
        s = seq[a:b + 1]; p = np.array([XZ[i] for i in s])
        if (np.abs(p) > IN).any(): continue
        L = np.hypot(*np.diff(p, axis=0).T).sum()
        if L < .5: continue
        q = p[np.linspace(0, len(p) - 1, 5).astype(int)]; dens = np.mean([len(BT.query_ball_point(c, 110)) for c in q])
        c = CLS[t['highway']]; urban = dens >= 7
        sf = t.get('surface', ''); gravel = sf in ('unpaved', 'gravel', 'fine_gravel', 'dirt', 'sand', 'compacted', 'ground')
        if c == 3 and not sf and not urban: gravel = True
        if c == 5 and sf != 'asphalt': gravel = True
        if c == 6: gravel = not urban or gravel
        lanes = int(t.get('lanes', 2 if c < 4 else 1)) if str(t.get('lanes', '2')).isdigit() else 2
        if t['highway'] == 'service' and t.get('service') != 'driveway' and 'lanes' not in t: lanes = 2
        w2 = {0: 3.7, 1: 3.5, 2: 3.4, 3: 3.2, 4: 2.7, 5: 1.6, 6: 1.2}[c] * (lanes if c < 5 else 1)
        if c == 3 and urban: w2 = max(w2, 8.4)
        if c == 4: w2 = min(max(w2, 3.4), 6.4)
        sp = t.get('maxspeed', ''); v = int(sp) if sp.isdigit() else (50 if urban else 80) if c < 4 else 20
        edges.append(dict(a=node(s[0]), b=node(s[-1]), c=c, n=t.get('name', ''), r=t.get('ref', ''), w=round(w2, 2), l=lanes, g=int(gravel), u=int(urban), v=v,
                          o={'yes': 1, '-1': -1}.get(t.get('oneway'), 1 if t.get('junction') == 'roundabout' else 0), br=int(t.get('bridge') not in (None, 'no')), s=t.get('service', ''), p=p, id=w['id']))
def resample(p, step):
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    n = max(2, int(round(d[-1] / step)) + 1); s = np.linspace(0, d[-1], n)
    return np.c_[np.interp(s, d, p[:, 0]), np.interp(s, d, p[:, 1])], s
def chaikin(p):
    """Round OSM's corners without moving the ends; long straights keep their shape."""
    if len(p) < 3: return p
    o = [p[0]]
    for i in range(1, len(p) - 1):
        a, b, c = p[i - 1], p[i], p[i + 1]; la, lc = np.linalg.norm(b - a), np.linalg.norm(c - b); r = min(la * .45, lc * .45, 14)
        if la < .1 or lc < .1: o.append(b); continue
        A, C = b + (a - b) / la * r, b + (c - b) / lc * r
        o += [(1 - t) ** 2 * A + 2 * t * (1 - t) * b + t * t * C for t in (0, .25, .5, .75, 1)]
    return np.array(o + [p[-1]])
nh = defaultdict(list); inc = defaultdict(list)
for k, e in enumerate(edges): inc[e['a']].append(k); inc[e['b']].append(k)
bridge_nodes = {n for e in edges if e['br'] for n in (e['a'], e['b'])}
for i, n in enumerate(nodes):
    o = np.array([(0, 0), (3, 0), (-3, 0), (0, 3), (0, -3)]) + n[:2]; n[2] = float(np.median(H(o[:, 0], o[:, 1])))
    if i in bridge_nodes:                                     # abutment height from the road 12-25 m back, off the lidar's bridge cut
        hs = []
        for k in inc[i]:
            e = edges[k]
            if e['br']: continue
            q, s = resample(e['p'] if e['a'] == i else e['p'][::-1], 2); m = (s >= 8) & (s <= 24)
            if m.any(): hs += list(H(q[m, 0], q[m, 1]))
        if hs: n[2] = max(n[2], float(np.median(hs)))
for e in edges:
    q, s = resample(chaikin(e['p']), 2.0); A, B = nodes[e['a']][2], nodes[e['b']][2]
    if e['br']: y = np.interp(s, [0, s[-1]], [A, B])
    else:
        y = H(q[:, 0], q[:, 1]); y = gaussian_filter1d(y, {0: 6, 1: 6, 2: 5, 3: 4, 4: 2.5}.get(e['c'], 2), mode='nearest'); L = s[-1]; R0 = min(L / 2, 30.)
        f = lambda d: np.clip(1 - d / max(R0, .1), 0, 1) ** 2 * (3 - 2 * np.clip(1 - d / max(R0, .1), 0, 1))
        y = y + (A - y[0]) * f(s) + (B - y[-1]) * f(L - s); y[0], y[-1] = A, B
    keep = [0]                                                # drop samples that a straight 3D segment already explains
    P = np.c_[q[:, 0], y, q[:, 1]]; i = 0
    while i < len(P) - 1:
        j = i + 1; best = j
        while j < len(P) and s[j] - s[i] <= 24:
            t = ((s[i:j + 1] - s[i]) / (s[j] - s[i]))[:, None]; d = np.abs(P[i] + (P[j] - P[i]) * t - P[i:j + 1])
            if d[:, [0, 2]].max() < .06 and d[:, 1].max() < .04: best = j
            elif j > i + 2: break
            j += 1
        keep.append(best); i = best
    e['P'] = P[keep]; e['Q'] = P; del e['p']
print('nodes', len(nodes), 'edges', len(edges), 'pts', sum(len(e['P']) for e in edges), 'gravel km', round(sum(np.hypot(*np.diff(e['Q'][:, [0, 2]], axis=0).T).sum() for e in edges if e['g'] and e['c'] < 5) / 1000), flush=True)
json.dump(dict(nodes=[[round(float(n[0]), 2), round(n[2], 2), round(float(n[1]), 2), n[3]] for n in nodes],
               edges=[{**{k: v for k, v in e.items() if k not in 'PQ'}, 'p': [[round(float(v), 2) for v in q] for q in e['P']]} for e in edges]), open(f'{MID}/roads.json', 'w'), separators=(',', ':'))

# ---------------------------------------------------------------- water
wp = [p for p, t in polys(lambda t: t.get('natural') == 'water' or t.get('landuse') == 'reservoir' or t.get('waterway') == 'riverbank')]
h4 = dtm.reshape(G, 2, G, 2).mean((1, 3)); water = raster(wp)
streams = [LineString(line(w)).buffer(1.6) for w in W.values() if w.get('tags', {}).get('waterway') in ('stream', 'river') and len(w['nodes']) > 1]
small = raster(streams) & ~water & 1
m = water.astype('f4'); lvl = gaussian_filter(np.where(water, h4, 0) * m, 5) / np.maximum(gaussian_filter(m, 5), 1e-4)
near = binary_dilation(water, iterations=3); wl = np.where(near & (gaussian_filter(m, 5) > 1e-3), lvl, 0).astype('f4')
dep = cv2.distanceTransform(water, cv2.DIST_L2, 5) * 4
h4 = np.where(water > 0, np.minimum(h4, wl - .25 - np.minimum(dep * .12, 1.8)), h4)

# ---------------------------------------------------------------- conform ground to roads
Q = np.concatenate([np.c_[e['Q'], np.full(len(e['Q']), e['w'] / 2 + (1.8 if e['c'] < 4 and not e['u'] else .9 if e['c'] < 4 else .3))] for e in edges if not e['br'] and e['c'] < 6])
from build_airport import aero
Q = np.concatenate([Q] + [np.c_[np.array(s['p']), np.full(len(s['p']), s['w'] / 2 + 3)] for s in aero(H)])      # runways and taxiways too
T = cKDTree(Q[:, [0, 2]]); rm = np.zeros((G, G), 'u1'); ij = np.floor((Q[:, [0, 2]] + HALF) / 4).astype(int).clip(0, G - 1); rm[ij[:, 1], ij[:, 0]] = 1
rm = cv2.dilate(rm, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13))); zi, xi = np.nonzero(rm)
C = np.c_[xi * 4 - HALF + 2, zi * 4 - HALF + 2]; num = np.zeros(len(C)); den = np.zeros(len(C)); dd, ii = T.query(C, k=6, workers=-1)
edge = np.min(dd - Q[ii, 3], axis=1); wgt = 1 / np.maximum(dd, .5) ** 3; y = (Q[ii, 1] * wgt).sum(1) / wgt.sum(1)
k = np.clip(1 - (edge - 2.9) / 8, 0, 1); k = k * k * (3 - 2 * k)            # full conform to half a cell past the shoulder
h0 = h4[zi, xi]; h4[zi, xi] = np.where(water[zi, xi] > 0, h0, h0 + (y - .10 - h0) * k)
klass = np.zeros((G, G), 'u1')
print('height', h4.min(), h4.max(), 'water cells', int(water.sum()), 'road-shaped cells', len(C), flush=True)

# ---------------------------------------------------------------- land class (4 m)
# 0 grass 1 wood 2 water 3 wetland 4 corn 5 soy 6 grain 7 hay 8 pasture 9 urban 10 quarry/dirt 11 cemetery/park lawn 12 stream 13 farmyard 14 scrub
cr = rasterio.open(f'{RAW}/crops.tif').read(1); lut = np.zeros(256, 'u1')
for a, b in {147: 4, 158: 5, 145: 6, 146: 6, 133: 6, 136: 6, 137: 6, 138: 6, 139: 6, 134: 6, 122: 7, 110: 8, 50: 14, 80: 3, 210: 1, 220: 1, 230: 1, 34: 9, 20: 2, 30: 10}.items(): lut[a] = b
kl = cv2.resize(cv2.medianBlur(lut[cr], 5), (G, G), interpolation=cv2.INTER_NEAREST); kl[kl == 2] = 0; kl[kl == 9] = 0
def put(pred, v): raster([p for p, _ in polys(pred)], v, out=kl)
put(lambda t: t.get('landuse') in ('residential', 'retail', 'commercial', 'industrial'), 9); put(lambda t: t.get('landuse') == 'farmyard', 13)
put(lambda t: t.get('natural') == 'wood' or t.get('landuse') == 'forest', 1); put(lambda t: t.get('natural') == 'wetland', 3); put(lambda t: t.get('natural') == 'scrub', 14)
put(lambda t: t.get('landuse') in ('quarry', 'landfill', 'construction'), 10)
put(lambda t: t.get('landuse') in ('cemetery', 'grass', 'recreation_ground', 'religious') or t.get('leisure') in ('park', 'pitch', 'golf_course', 'playground') or t.get('aeroway') == 'aerodrome', 11)
if __import__('os').path.exists(BJ):                     # yards: mown grass around every house, whatever canopy hangs over it
    yard = np.zeros((G, G), 'u1'); raster([Polygon(b['p']).buffer(24 if b['k'] == 'house' else 12) for b in json.load(open(BJ)) if b['k'] in ('house', 'shop', 'church', 'school', 'apartment')], 1, out=yard); kl[(yard > 0) & (kl != 10) & (kl != 13)] = 9
kl[small > 0] = 12; kl[water > 0] = 2
print('classes', dict(zip(*[v.tolist() for v in np.unique(kl, return_counts=True)])), flush=True)
np.save(f'{MID}/height.npy', h4.astype('f4')); np.save(f'{MID}/klass.npy', kl); np.save(f'{MID}/water.npy', wl)
def pack(n, a):
    b = gzip.compress(a.tobytes(), 9, mtime=0); open(f'{OUT}/{n}.bin', 'wb').write(b); print(n, round(len(b) / 1e6, 1), 'MB', flush=True)
u = np.round((h4 - 200) * 100).astype('i4').astype('u2'); d = u.copy(); d[:, 1:] = u[:, 1:] - u[:, :-1]; d[0:, 0] = np.r_[u[0, 0], u[1:, 0] - u[:-1, 0]]
z = ((d.astype('i2') << 1) ^ (d.astype('i2') >> 15)).astype('u2'); pack('height', np.concatenate([(z & 255).astype('u1').ravel(), (z >> 8).astype('u1').ravel()]))
pack('klass', kl); v = np.where(wl > 0, np.round((wl - 200) * 100), 0).astype('u2'); np.save(f'{MID}/wl.npy', v)
