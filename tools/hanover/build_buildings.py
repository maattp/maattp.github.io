"""Buildings: footprints (Overture + OSM + lidar-detected + hand-traced) with roofs fitted to the lidar.
Out: data/mid/buildings.json  [{p:[[x,z]..] footprint, y ground, k kind, n name, f front angle, R:[[cx,cz,w,d,ang,type,eave,ridge]..]}]
type 0 flat, 1 gable (ridge along w), 2 hip (ridge along w); w >= d for pitched wings."""
import json, math, os, re, numpy as np, rasterio, cv2
from scipy.spatial import cKDTree
from scipy.ndimage import label, find_objects, uniform_filter, binary_opening, binary_closing
from shapely.geometry import Polygon, Point, box
from shapely.strtree import STRtree
from shapely import affinity
from collections import Counter
from geo import *
nd = rasterio.open(f'{RAW}/ndsm.tif').read(1).astype('f4') / 100; hgt = np.load(f'{MID}/height.npy'); kl = np.load(f'{MID}/klass.npy')
osm = json.load(open(f'{RAW}/osm.json'))['elements']; NN = {e['id']: ll2w(e['lon'], e['lat']) for e in osm if e['type'] == 'node' and 'lat' in e}
roads = json.load(open(f'{MID}/roads.json'))
def ground(x, z): return float(hgt[int(np.clip((z + HALF) / 4, 0, len(hgt) - 1)), int(np.clip((x + HALF) / 4, 0, len(hgt) - 1))])
def mainang(p):
    """Direction (rad) that best explains the polygon's edges modulo 90 degrees."""
    c = np.array(p.exterior.coords); d = np.diff(c, axis=0); L = np.hypot(*d.T); a = np.arctan2(d[:, 1], d[:, 0]); s = (L * np.exp(4j * a)).sum(); return float(np.angle(s) / 4)
def tidy(p):
    p = p.simplify(.4); 
    if p.geom_type != 'Polygon' or p.area < 9: return None
    r = p.minimum_rotated_rectangle
    return Polygon(r.exterior) if p.area / r.area > .9 else Polygon(p.exterior)
# ------------------------------------------------ gather
B = []
for b in json.load(open(f'{RAW}/overture.json')):
    for g in ([b['g']['coordinates']] if b['g']['type'] == 'Polygon' else b['g']['coordinates']):
        p = Polygon(np.c_[ll2w(*np.array(g[0])[:, :2].T)]).buffer(0)
        if p.geom_type != 'Polygon' or p.is_empty or max(map(abs, p.bounds)) > HALF - 40: continue
        t = tidy(p)
        if t: B.append(dict(P=t, src='osm' if b['s'] == 'OpenStreetMap' else 'ml', c=b['c'] or '', n=''))
tree = STRtree([b['P'] for b in B])
for x, z, w, d, a in json.load(open(f'{HERE}/newhouses.json')) if not os.environ.get('FRAME') else []:
    p = affinity.translate(affinity.rotate(box(-w / 2, -d / 2, w / 2, d / 2), a, origin=(0, 0)), x, z)
    if all(p.intersection(B[i]['P']).area < .3 * p.area for i in tree.query(p)): B.append(dict(P=p, src='new', c='house', n='', new=1))
print('mapped', len(B), flush=True)
# ------------------------------------------------ register each footprint to the lidar (sources drift by up to 3 m, differently by area)
hi = ((nd > 2.2) & (nd < 13)).astype('f4'); D = np.arange(-4, 5); PEN = .006 * (D[None, :] ** 2 + D[:, None] ** 2); mv = []
for b in B:
    if b.get('new'): continue
    p = np.array(b['P'].exterior.coords); c = np.floor(p.mean(0)); r = int(np.abs(p - c).max()) + 4; X, Z = int(c[0] + HALF), int(c[1] + HALF); w = hi[max(Z - r - 4, 0):Z + r + 4, max(X - r - 4, 0):X + r + 4]
    if w.shape != (2 * r + 8, 2 * r + 8): continue
    m = np.zeros((2 * r, 2 * r), 'u1'); cv2.fillPoly(m, [np.round((p - c + r) * 16 - 8).astype('i4')], 1, shift=4); ring = cv2.dilate(m, np.ones((5, 5), 'u1')) - m
    a = cv2.matchTemplate(w, (m / float(m.sum()) - ring / float(ring.sum())).astype('f4'), cv2.TM_CCORR) - PEN; i, j = np.unravel_index(a.argmax(), a.shape)
    if a[i, j] < .12: continue
    f = lambda l, c, r: float(np.clip((l - r) / (2 * (l - 2 * c + r)), -.5, .5)) if l - 2 * c + r < 0 else 0
    dx = D[j] + (f(a[i, j - 1], a[i, j], a[i, j + 1]) if 0 < j < 8 else 0); dz = D[i] + (f(a[i - 1, j], a[i, j], a[i + 1, j]) if 0 < i < 8 else 0); b['P'] = affinity.translate(b['P'], dx, dz); mv.append(math.hypot(dx, dz))
print('registered', len(mv), 'median move', np.median(mv), 'p90', np.percentile(mv, 90), flush=True)
# ------------------------------------------------ lidar-detected: smooth, compact, roof-high blobs no footprint covers
mask = np.zeros(nd.shape, 'u1')
for b in B: cv2.fillPoly(mask, [np.round((np.array(b['P'].buffer(2.5).exterior.coords) + HALF) * 16 - 8).astype('i4')], 1, shift=4)
lap = np.abs(cv2.Laplacian(nd, cv2.CV_32F)); rough = cv2.blur(np.minimum(lap, 4), (3, 3))
cand = ((nd > 2.3) & (nd < 14) & (rough < 1.1) & (mask == 0)).astype('u1'); cand = cv2.morphologyEx(cand, cv2.MORPH_OPEN, np.ones((4, 4), 'u1')); 
n, lab, st, _ = cv2.connectedComponentsWithStats(cand.astype('u1'), connectivity=4); det = 0
RT = cKDTree(np.array([(q[0], q[2]) for e in roads['edges'] if e['c'] < 5 for q in e['p']]))
for i in range(1, n):
    x, y, w, h, a = st[i]
    if not 45 < a < 6000: continue
    m = (lab[y:y + h, x:x + w] == i).astype('u1'); v = nd[y:y + h, x:x + w][m > 0]; r = rough[y:y + h, x:x + w][m > 0]
    m = cv2.morphologyEx(np.pad(m, 2), cv2.MORPH_CLOSE, np.ones((3, 3), 'u1')); cs, _ = cv2.findContours(m, 0, 2); c = max(cs, key=cv2.contourArea); A = cv2.contourArea(c) + 1; (rc, (rw, rh), ra) = cv2.minAreaRect(c); rw += 1; rh += 1
    fill = A / (rw * rh); hull = A / (cv2.contourArea(cv2.convexHull(c)) + 1)
    med = float(np.median(r)); spread = np.percentile(v, 90) - np.percentile(v, 15); smooth = med < .40 and 70 < A < 1500 and spread < 5.5   # roofs are far smoother than any crown
    if min(rw, rh) < 5 or spread > 5.5 or not (smooth and fill > .55 and hull > .74 or fill > .74 and hull > .86 and med < .55): continue
    cx, cz = x - 2 + rc[0] + .5 - HALF, y - 2 + rc[1] + .5 - HALF
    if RT.query((cx, cz))[0] > 420: continue                    # far from any road: a smooth cedar clump, not a building
    p = affinity.translate(affinity.rotate(box(-rw / 2, -rh / 2, rw / 2, rh / 2), ra, origin=(0, 0)), cx, cz)
    if smooth and fill < .84:                                   # L and T plans: keep the outline, squared to its main axis
        q = Polygon(cv2.approxPolyDP(c, 1.3, True)[:, 0] + np.array([x - 2 + .5 - HALF, y - 2 + .5 - HALF])).buffer(.8, join_style=2)
        if q.is_valid and q.geom_type == 'Polygon' and q.area > 60: p = q
    B.append(dict(P=p, src='lidar', c='', n='')); det += 1
print('lidar-detected', det, flush=True)
# ------------------------------------------------ names, kinds, addresses
ob, named = [], []
for e in osm:
    t = e.get('tags', {})
    if e['type'] == 'way' and 'building' in t and len(e['nodes']) > 3: ob.append((Polygon([NN[i] for i in e['nodes'] if i in NN]).buffer(0), t))
    if e['type'] == 'node' and e['id'] in NN and ('shop' in t or 'amenity' in t or 'addr:housenumber' in t): named.append((NN[e['id']], t))
ob = [o for o in ob if not o[0].is_empty]; ot = STRtree([o[0] for o in ob]); bt = STRtree([b['P'] for b in B])
for b in B:
    b['t'] = {}; c = b['P'].representative_point()
    for i in ot.query(c):
        if ob[i][0].contains(c): b['t'] = dict(ob[i][1])
    b['shops'] = []
for q, t in named:
    p = Point(q); i = bt.query_nearest(p, max_distance=14)
    if len(i):
        b = B[i[0]]
        if 'name' in t: b['shops'].append((t['name'], t.get('shop') or t.get('amenity')))
        if 'addr:housenumber' in t and 'addr:housenumber' not in b['t']: b['t']['addr:housenumber'] = t['addr:housenumber']; b['t']['addr:street'] = t.get('addr:street', '')
S, SE = [], []
for e in roads['edges']:
    if e['c'] > 4: continue
    P = np.array(e['p'])[:, [0, 2]]
    for a, c in zip(P, P[1:]):
        L = np.linalg.norm(c - a); k = max(1, int(L // 4))
        for s in range(k): S.append(a + (c - a) * (s + .5) / k); SE.append((e['c'], e['n']))
S = np.array(S); main = np.array([c[0] < 4 for c in SE]); RS = cKDTree(S[main]); near10 = np.array([c[1] == '10th Street' for c in SE])[main]
CT = cKDTree(np.array([(b['P'].centroid.x, b['P'].centroid.y) for b in B])); AR = np.array([b['P'].area for b in B])
def kind(b, dens, dr, hmed):
    t, a = b['t'], b['P'].area; k = t.get('building', b['c'] or ''); am = t.get('amenity', ''); mind = min(b['P'].minimum_rotated_rectangle.exterior.length / 4, 999)
    if k in ('church', 'chapel') or am == 'place_of_worship': return 'church'
    if k in ('school', 'hospital') or am in ('school', 'hospital'): return 'school'
    if k == 'hangar': return 'hangar'
    if k in ('retail', 'commercial', 'supermarket') or b['shops'] or 'shop' in t or am: return 'shop'
    if k in ('industrial', 'warehouse'): return 'industrial'
    if k == 'apartments': return 'apartment'
    if k in ('barn', 'farm_auxiliary', 'silo', 'greenhouse'): return 'barn'
    if b.get('new') or k in ('house', 'detached', 'residential', 'semidetached_house', 'terrace'): return 'house'
    if a < 48: return 'shed'
    if dens < 5: return 'barn' if a > 210 or (a > 95 and dr > 55) else 'house'
    if a > 900: return 'industrial'
    if a > 420: return 'shop' if dr < 60 else 'industrial'
    return 'house' if a > 62 else 'shed'
# ------------------------------------------------ wings and roofs
def wings(p, ang):
    q = affinity.rotate(p, -ang, origin=(0, 0), use_radians=True); c = np.array(q.exterior.coords)
    xs = np.unique(np.round(c[:, 0] / .6) * .6); ys = np.unique(np.round(c[:, 1] / .6) * .6)
    if len(xs) < 2 or len(ys) < 2 or len(xs) > 40 or len(ys) > 40: x0, y0, x1, y1 = q.bounds; return [(x0, y0, x1, y1)]
    mx, my = (xs[1:] + xs[:-1]) / 2, (ys[1:] + ys[:-1]) / 2; M = np.array([[q.contains(Point(x, y)) for x in mx] for y in my]); left = M.copy(); out = []
    for _ in range(5):
        best = None
        for i0 in range(len(my)):
            row = np.ones(len(mx), bool)
            for i1 in range(i0, len(my)):
                row &= M[i1]; j = 0
                while j < len(mx):
                    if row[j]:
                        k = j
                        while k + 1 < len(mx) and row[k + 1]: k += 1
                        w, h = xs[k + 1] - xs[j], ys[i1 + 1] - ys[i0]; new = (left[i0:i1 + 1, j:k + 1] * np.outer(np.diff(ys)[i0:i1 + 1], np.diff(xs)[j:k + 1])).sum(); s = new * min(1, min(w, h) / 3)
                        if best is None or s > best[0] + .01: best = (s, xs[j], ys[i0], xs[k + 1], ys[i1 + 1], i0, i1, j, k)
                        j = k + 1
                    else: j += 1
        if best is None or best[0] < max(5, .05 * p.area): break
        out.append(best[1:5]); left[best[5]:best[6] + 1, best[7]:best[8] + 1] = False
        if not left.any(): break
    return out or [q.bounds]
def fit(cx, cz, w, d, ang, kindof, fresh):
    """Trimmed least squares of eave + rise * shape(u, v) over the lidar cells inside the wing."""
    ca, sa = math.cos(ang), math.sin(ang); nu, nv = max(3, int(w / .8)), max(3, int(d / .8)); u, v = np.meshgrid((np.arange(nu) + .5) / nu * 2 - 1, (np.arange(nv) + .5) / nv * 2 - 1); X, Z = u * w / 2 * .93, v * d / 2 * .93
    gx, gz = cx + X * ca - Z * sa + HALF, cz + X * sa + Z * ca + HALF; h = nd[np.clip(gz, 0, SIZE - 1).astype(int), np.clip(gx, 0, SIZE - 1).astype(int)].ravel(); hw, hd = w / 2, d / 2
    au, av = np.abs(u).ravel() * hw, np.abs(v).ravel() * hd; mh = min(hw, hd)
    shp = {(1, 0): 1 - av / hd, (1, 1): 1 - au / hw, (2, 0): np.minimum(hd - av, hw - au) / mh, (0, 0): np.zeros(len(h))}
    ok = h > 1.8; res = []
    if fresh or ok.sum() < 6 or np.median(h) < 1.8: return None
    for (ty, sw), s in shp.items():
        k = ok.copy()
        for _ in range(4):
            A = np.c_[np.ones(k.sum()), s[k]] if ty else np.ones((k.sum(), 1)); c, *_ = np.linalg.lstsq(A, h[k], rcond=None); r = np.abs(h - (c[0] + (c[1] * s if ty else 0))); lim = np.percentile(r[ok], 72); k = ok & (r <= max(lim, .15))
        res.append((np.mean(np.minimum(r[ok], 2)) + (.03 if ty == 0 else 0), ty, sw, c[0], c[0] + (c[1] if ty else 0)))
    res.sort(); ERR.append(res[0][0]); return res[0]
ERR = []; out = []; kinds = Counter(); types = Counter(); taken = []; order = sorted(range(len(B)), key=lambda i: ({'osm': 0, 'new': 1, 'ml': 2, 'lidar': 3}[B[i]['src']], -AR[i])); OK = []; grid = {}
def clash(p):
    x0, y0, x1, y1 = p.bounds; c = {j for gx in range(int(x0 // 50), int(x1 // 50) + 1) for gy in range(int(y0 // 50), int(y1 // 50) + 1) for j in grid.get((gx, gy), ())}
    return any(p.intersection(taken[j]).area > .25 * min(p.area, taken[j].area) for j in c)
for i in order:
    b = B[i]; p = b['P']; c = p.centroid
    if clash(p): continue
    x0, y0, x1, y1 = p.bounds
    for gx in range(int(x0 // 50), int(x1 // 50) + 1):
        for gy in range(int(y0 // 50), int(y1 // 50) + 1): grid.setdefault((gx, gy), []).append(len(taken))
    taken.append(p); dens = len(CT.query_ball_point((c.x, c.y), 130)) - 1; dr, j = RS.query((c.x, c.y)); k = kind(b, dens, dr, 0); ang = mainang(p); R = []; miss = 0
    for a0, b0, a1, b1 in wings(p, ang):
        w, d = a1 - a0, b1 - b0; mx, my = (a0 + a1) / 2, (b0 + b1) / 2; cx, cz = mx * math.cos(ang) - my * math.sin(ang), mx * math.sin(ang) + my * math.cos(ang); f = fit(cx, cz, w, d, ang, k, b.get('new'))
        big = {'house': 10.5, 'shed': 4.5, 'barn': 15, 'shop': 12, 'church': 17}.get(k, 14); A = ang
        if f is None: miss += 1; f = (0, 0 if k in ('shop', 'industrial', 'school') else 2 if k == 'house' else 1, 0, 0, 0); e = {'house': 3.0, 'shed': 2.4, 'barn': 5, 'industrial': 7, 'shop': 4.6}.get(k, 5); r = e + min(w, d) / 2 * .5; f = (0, f[1], 0, e, r if f[1] else e)
        _, ty, sw, e, r = f; rise = r - e; md = min(w, d) if ty == 2 else (w if sw else d)
        if ty and (rise < .55 or rise / (md / 2) < .10): ty = 0; e = (e + r) / 2 if rise > 0 else e; r = e
        if ty and rise / (md / 2) > 1.3: r = e + 1.3 * md / 2
        if ty and k == 'house': r = e + max(r - e, md / 2 * .33)
        e = float(np.clip(e, 2.1 if k in ('shed',) else 2.5, big)); r = float(np.clip(r, e, big + 3))
        if ty == 1 and sw or ty == 2 and d > w: w, d, A = d, w, ang + math.pi / 2
        R.append([round(cx, 2), round(cz, 2), round(w, 2), round(d, 2), round(A, 4), ty, round(e, 2), round(r, 2)]); types[ty] += 1
    ps = np.array(p.exterior.coords)[:-1]; gy = [ground(*q) for q in ps]; s = S[main][j]; fr = math.atan2(s[1] - c.y, s[0] - c.x); kinds[k] += 1
    t = b['t']; out.append(dict(p=[[round(float(v), 2) for v in q] for q in ps], y=round(float(np.median(gy)), 2), lo=round(min(gy), 2), k=k, f=round(fr, 3), dr=round(float(dr), 1), dt=int(near10[j] and dr < 32 and -760 < c.x < 700), u=int(dens >= 7), R=R, s=b['src'][0],
        **({'n': t['name']} if 'name' in t else {}), **({'shops': b['shops']} if b['shops'] else {}), **({'no': t['addr:housenumber']} if 'addr:housenumber' in t else {}), **({'lv': t['building:levels']} if 'building:levels' in t else {}), **({'mat': t['building:material']} if 'building:material' in t else {})))
json.dump(out, open(f'{MID}/buildings.json', 'w'), separators=(',', ':'))
print('kept', len(out), kinds, 'roofs', types, 'src', Counter(o['s'] for o in out), 'downtown', sum(o['dt'] for o in out), 'shops', sum('shops' in o for o in out))

print('roof fit error, m: median %.2f p90 %.2f' % (np.median(ERR), np.percentile(ERR, 90)), 'house main wings', Counter(o['R'][0][5] for o in out if o['k'] == 'house'))
