"""Vehicle models -> apps/hanover/cars/<name>.bin(.gz) + <name>.webp atlas. One vertex format, wheels tagged per vertex, 3 LODs.
usage: build_cars.py [names]   Frame: metres, y up, nose at -z, x right, origin on the ground midway between the axles.
Vertex (20 bytes): pos i16x3 (scaled by hdr.s) part u8 (0 body, i wheel i-1, 100+ moving part) cls u8 | nrm i8x3 metal u8 | rgb u8x3 rough u8 | uv u16x2"""
import sys, re, io, json, gzip, math, numpy as np, meshoptimizer as mo
from multiprocessing import Pool
from PIL import Image
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from glbinfo import load, mats
from matinfo import acc
from geo import *
import ctypes as ct_; from meshoptimizer._loader import lib
_v, _s, _f = ct_.c_void_p, ct_.c_size_t, ct_.c_float
lib.meshopt_simplifyWithAttributes.argtypes = [_v, _v, _s, _v, _s, _s, _v, _s, _v, _s, _v, _s, _f, ct_.c_uint, _v]; lib.meshopt_simplifyWithAttributes.restype = _s   # the wrapper forgets these
G = f'{HERE}/data/obja/glb'; O = f'{APP}/cars'; os.makedirs(O, exist_ok=True)
GEN, PAINT, CHROME, GLASS, HEAD, TAIL, BLINK, TYRE = range(8)
# file, real length m, wheelbase m, yaw deg applied so the nose ends at -z, paint materials, and overrides {material regex: class}
C = {
 'f150': dict(tol=.006, L=5.89, wb=3.68, yaw=180, paint='beige_ford|ford_blue'), 'ram': dict(L=5.82, wb=3.57, yaw=180, paint='^Base$|0-body'), 'model3': dict(L=4.69, wb=2.875, yaw=0, paint='^primary$'),
 'civic': dict(L=4.63, wb=2.70, yaw=90, paint='main_material'), 'tucson': dict(L=4.48, wb=2.67, yaw=180, paint='varnish'), 'q7': dict(L=5.05, wb=2.994, yaw=180, paint='varnish'), 'bronco': dict(L=4.81, wb=2.95, yaw=180, paint='Carbonized'),
 'suburban': dict(L=5.70, wb=3.302, yaw=90, paint='^default$'), 'compass': dict(L=4.40, wb=2.636, yaw=180, paint='mat_13_'), 'passat': dict(L=4.77, wb=2.79, yaw=0, paint='pri', drop='Default_Mat|Platform|platforma'), 'camaro': dict(L=4.84, wb=2.852, yaw=180, paint='Yellow', drop='Asphalt'),
 'corvette': dict(L=4.63, wb=2.722, yaw=0, paint='Body_Color', drop='Invisible|Engine'), 'cruze': dict(L=4.60, wb=2.685, yaw=180, paint='material_0$'), 'mustang': dict(L=4.79, wb=2.72, yaw=180, paint='^Paint$|paint1', drop='engine'), 'sprinter': dict(L=5.91, wb=3.665, yaw=180, paint=''),
 'cascadia': dict(L=9.1, wb=0, yaw=180, paint='Material__26'), 'dump': dict(L=8.0, wb=0, yaw=180, paint='', pca=1), 'crownvic': dict(L=5.4, wb=2.913, yaw=180, paint=''), 'explorer': dict(L=5.05, wb=3.025, yaw=0, paint='', pca=1),
 'tractor': dict(L=5.2, wb=0, yaw=270, paint=''), 'sedan10': dict(L=4.75, wb=2.8, yaw=90, paint='solar_body'), 'suvgen': dict(L=4.75, wb=2.75, yaw=90, paint='dust_body'), 'pickup90': dict(L=5.4, wb=3.34, yaw=90, paint='^body$'),
 'cessna': dict(L=7.85, wb=0, yaw=180, paint='', plane=1), 'piper': dict(L=7.25, wb=0, yaw=90, paint='', plane=1), 'harley': dict(L=2.4, wb=0, yaw=180, paint='body_color', drop='wingblack'),
}
for n, k, L in [('schoolbus', 'school_bus', 9.6), ('firetruck', 'fire_truck', 9.6), ('ambulance', 'ambulance', 6.9), ('garbage', 'garbage_truck', 9.2), ('towtruck', 'towtruck', 7.9), ('postvan', 'postvan', 5.9), ('service', 'rdservtruck', 5.6)]: C[n] = dict(f='civil', nodes='^' + k, L=L, wb=0, yaw=180 if n in ('schoolbus', 'firetruck', 'garbage', 'towtruck') else 0, paint='', pca=1)
for n, k, w, L in [('minivan', 'minivan', 'D', 4.95), ('hatch', 'Hatchback', 'B', 4.1), ('compact', 'Compact', 'C', 3.9)]: C[n] = dict(f='pack', nodes=f'^{k}|^Wheel_{w}\\d*_', L=L, wb=0, yaw=180 if n == 'hatch' else 0, paint='', pca=1)
s2l = lambda c: np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4); l2s = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * np.maximum(c, 1e-9) ** (1 / 2.4) - .055)
def weld(p, q): _, i = np.unique(np.round(p / q).astype('i8') @ np.array([1, 2097169, 4398050705407]), return_inverse=True); return i.ravel()
def comps(p, t, q=1e-4): i = weld(p, q); a = i[t]; n = i.max() + 1; _, l = connected_components(coo_matrix((np.ones(len(a) * 2), (np.r_[a[:, 0], a[:, 1]], np.r_[a[:, 1], a[:, 2]])), shape=(n, n)), directed=False); return l[a[:, 0]]
def visible(P, T, glass, L, single, tol=.035):
    """Triangles seen from around and above (glass does not hide anything)."""
    a, b, c = P[T[:, 0]], P[T[:, 1]], P[T[:, 2]]; gn = np.cross(b - a, c - a); ar = np.linalg.norm(gn, axis=1) / 2; k = np.clip((ar / .0006).astype(int) + 2, 2, 4000); ti = np.repeat(np.arange(len(T)), k); r = np.random.default_rng(1); u, v = r.random((2, len(ti))); m = u + v > 1; u[m], v[m] = 1 - u[m], 1 - v[m]
    S = a[ti] + (b - a)[ti] * u[:, None] + (c - a)[ti] * v[:, None]; vis = np.zeros(len(T), bool); op = ~glass[ti]; res = L / 260
    for el in (-4, 12, 35, 65, 89):
        for az in (range(0, 360, 30) if el < 80 else [0]):
            e, z = math.radians(el), math.radians(az + el); d = np.array([math.cos(e) * math.sin(z), math.sin(e), math.cos(e) * math.cos(z)]); x = np.array([math.cos(z), 0, -math.sin(z)]); y = np.cross(d, x)
            i = ((S @ x) / res + 400).astype(int) * 1024 + ((S @ y) / res + 400).astype(int); h = S @ d; D = np.full(1024 * 1024, -1e9); np.maximum.at(D, i[op], h[op]); vis[ti[(h > D[i] - tol) & (~single | (gn @ d > 0))[ti]]] = True   # single-sided faces only count from the front: SketchUp exports both skins
    return vis
def simp(V, T, n, err, at, lock=False):
    if len(T) <= n: return T
    ix = T.astype('u4').ravel().copy(); d = np.empty_like(ix); k = mo.simplify_with_attributes(d, ix, V.astype('f4'), at.astype('f4'), np.full(at.shape[1], .35, 'f4'), target_index_count=n * 3, target_error=err, options=mo.SIMPLIFY_PRUNE | (mo.SIMPLIFY_LOCK_BORDER if lock else 0)); o = d[:k].reshape(-1, 3)
    if not lock and len(o) > n * 1.5 and err > .02: d = np.empty_like(ix); k = mo.simplify_sloppy(d, ix, V.astype('f4'), target_index_count=n * 3, target_error=err * 2.5); o = d[:k].reshape(-1, 3)
    return o.astype('i8')
def one(name):
    c = C[name]; g, b = load(f"{G}/{c.get('f', name)}.glb"); W = mats(g); P, N, UV, T, M, ND = [], [], [], [], [], []; off = 0
    for i, nd in enumerate(g['nodes']):
        if 'mesh' not in nd or i not in W or (c.get('nodes') and not re.search(c['nodes'], nd.get('name', ''))): continue
        for p in g['meshes'][nd['mesh']]['primitives']:
            m = p.get('material', -1); mn = g['materials'][m].get('name', '') if m >= 0 else ''
            if p.get('mode', 4) != 4 or c.get('drop') and re.search(c['drop'], mn): continue
            v = acc(g, b, p['attributes']['POSITION']).astype('f8'); t = (acc(g, b, p['indices']).ravel() if 'indices' in p else np.arange(len(v))).reshape(-1, 3).astype('i8'); A = W[i]; v = v @ A[:3, :3].T + A[:3, 3]
            if np.linalg.det(A[:3, :3]) < 0: t = t[:, ::-1]
            if 'NORMAL' in p['attributes']: n = acc(g, b, p['attributes']['NORMAL']).astype('f8') @ np.linalg.inv(A[:3, :3])
            else: n = np.zeros_like(v); f = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]); [np.add.at(n, t[:, k], f) for k in range(3)]
            n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12; u = acc(g, b, p['attributes']['TEXCOORD_0']).astype('f8') if 'TEXCOORD_0' in p['attributes'] else np.zeros((len(v), 2))
            P.append(v); N.append(n); UV.append(u); T.append(t + off); M.append(np.full(len(t), m)); ND.append(np.full(len(t), i)); off += len(v)
    P, N, UV, T, M, ND = (np.concatenate(a) for a in (P, N, UV, T, M, ND))
    # ---- orient and scale
    if c.get('pca'): q = P[:, [0, 2]] - P[:, [0, 2]].mean(0); w, e = np.linalg.eigh(q.T @ q); a = math.atan2(e[0, 1], e[1, 1])
    else: a = 0
    def rot(a): r = np.array([[math.cos(a), 0, -math.sin(a)], [0, 1, 0], [math.sin(a), 0, math.cos(a)]]); return r
    R = rot(math.radians(c['yaw'])) @ rot(a); P, N = P @ R.T, N @ R.T; lo, hi = np.percentile(P, .05, 0), np.percentile(P, 99.95, 0); P -= [(lo[0] + hi[0]) / 2, P[:, 1].min(), (lo[2] + hi[2]) / 2]; P *= c['L'] / (hi[2] - lo[2])
    # ---- wheels: tyre-shaped components near the ground
    cp = comps(P, T); nc = cp.max() + 1; lo, hi = np.full((nc, 3), 1e9), np.full((nc, 3), -1e9)
    for k in range(3): np.minimum.at(lo, cp, P[T[:, k]]); np.maximum.at(hi, cp, P[T[:, k]])
    sz, ct = hi - lo, (lo + hi) / 2; big = 2.1 if name == 'tractor' else 1.2; mr = .28 if not c.get('plane') else .25; ty = (abs(sz[:, 1] - sz[:, 2]) < .07 * sz[:, 1].clip(.3)) & (sz[:, 1] > mr * 1.6) & (sz[:, 1] < big) & (sz[:, 0] < (.75 if c['wb'] else 1.1) * sz[:, 1]) & (sz[:, 0] > .05) & (lo[:, 1] < .14); wh = []
    for i in sorted(np.where(ty)[0], key=lambda i: -sz[i, 1]):
        if not any(abs(ct[i, 2] - w[2]) < .3 * sz[i, 1] and abs(ct[i, 0] - w[0]) < .45 for w in wh): wh.append([*ct[i], sz[i, 1] / 2, sz[i, 0]])
    for w in list(wh):                                 # a tyre fused to other parts: trust its mirror twin
        if abs(w[0]) > .4 and not c.get('plane') and not any(abs(v[2] - w[2]) < .25 and v[0] * w[0] < 0 for v in wh): wh.append([-w[0], *w[1:]])
    if wh and c['wb']:
        z = np.array([w[2] for w in wh]); s = c['wb'] / (z.max() - z.min()) if z.max() - z.min() > 1 else 1
        if .85 < s < 1.18: P *= s; lo *= s; hi *= s; ct *= s; sz *= s; wh = [[v * s for v in w] for w in wh]
    if name == 'tractor': f = wh[0][2]; wh += [[x, 1.05, f + 3.15, 1.05, .6] for x in (-1.45, 1.45)]        # rear tyres are fused to the fenders
    zc = (max(w[2] for w in wh) + min(w[2] for w in wh)) / 2 if wh and not c.get('plane') else 0; gy = min(w[1] - w[3] for w in wh) if wh else 0; P -= [0, gy, zc]; lo -= [0, gy, zc]; hi -= [0, gy, zc]; ct -= [0, gy, zc]; wh = [[w[0], w[1] - gy, w[2] - zc, w[3], w[4]] for w in wh]; wh.sort(key=lambda w: (round(w[2]), w[0]))
    part = np.zeros(len(T), 'i8')
    for k, w in enumerate(wh):
        r = np.maximum(np.hypot(lo[:, 1] - w[1], lo[:, 2] - w[2]), np.hypot(hi[:, 1] - w[1], hi[:, 2] - w[2])); e = np.maximum(abs(lo[:, 1:] - [w[1], w[2]]), abs(hi[:, 1:] - [w[1], w[2]])).max(1); ok = (e < w[3] * 1.02) & (np.hypot(ct[:, 1] - w[1], ct[:, 2] - w[2]) < w[3] * .75) & (abs(ct[:, 0] - w[0]) < w[4] * .5 + .16) & (sz[:, 0] < w[4] + .15); part[ok[cp]] = k + 1
    # ---- materials
    mats_, cls, col, rm, tex = g.get('materials', []), {}, {}, {}, {}
    for m in np.unique(M):
        d = mats_[m] if m >= 0 else {}; n = d.get('name', ''); p = d.get('pbrMetallicRoughness', {}); f = p.get('baseColorFactor', [1, 1, 1, 1]); me, ro = p.get('metallicFactor', 1 if 'metallicRoughnessTexture' not in p else 0), p.get('roughnessFactor', 1); tx = p.get('baseColorTexture'); sg = d.get('extensions', {}).get('KHR_materials_pbrSpecularGlossiness')
        if sg: f = sg.get('diffuseFactor', [1, 1, 1, 1]); sp = max(sg.get('specularFactor', [1, 1, 1])); me, ro = float(sp > .5), 1 - sg.get('glossinessFactor', 1); tx = sg.get('diffuseTexture'); f = [*(np.array(sg.get('specularFactor', f)) if me else np.array(f[:3])), f[3]]
        al = f[3]; h = np.array(f[:3]); red = h[0] > .25 and h[1] < .25 * h[0] and h[2] < .3 * h[0]; amb = h[0] > .5 and .2 < h[1] < .75 * h[0] and h[2] < .2 * h[0]; k = GEN
        blend = d.get('alphaMode') == 'BLEND'
        if c['paint'] and re.search(c['paint'], n): k = PAINT
        elif re.search(r'^chrome1$|0-flares_chr', n): k = CHROME; me, ro = 1, .12; h = np.array([.55, .56, .57])
        elif re.search(r'(?i)decal|sticker|logo|plate|badge', n): k = GEN
        elif (re.search(r'(?i)red', n) or red) and (blend or re.search(r'(?i)tail|brake|lampu|emit|light|tembus|glassred', n)): k = TAIL
        elif amb and (blend or re.search(r'(?i)blink|signal|kuning|turn', n)): k = BLINK
        elif re.search(r'(?i)glass|kaca|vitre|windsh|transparent', n) and not re.search(r'(?i)rim|tex_', n) or blend and al < .97: k = GLASS
        elif re.search(r'(?i)headl|phare|front_lamp|hl_lamp|^lights$|frlight|emiter$', n): k = HEAD
        elif re.search(r'(?i)tire|tyre|rubber', n): k = TYRE
        elif re.search(r'(?i)chrom', n) and h.mean() > .3 or me > .8 and h.mean() > .45 and not tx: k = CHROME; me, ro = 1, .12
        cls[m], col[m], rm[m] = k, h, (me if k in (CHROME, PAINT) else min(me, .6) if not tx else 0, np.clip(ro, .08 if k in (GLASS, CHROME) else .3, 1)); 
        if tx is not None and 'images' in g: tex[m] = tx['index']
    if name == 'cessnab': pass
    K = np.array([cls[m] for m in M]); glass = K == GLASS
    # ---- keep what can be seen
    if not c.get('plane') and len(T) > 9000: keep = visible(P, T, glass, c['L'], np.array([m >= 0 and not mats_[m].get('doubleSided') for m in M]), c.get('tol', .035)); T, M, ND, K, part, glass = T[keep], M[keep], ND[keep], K[keep], part[keep], glass[keep]
    # ---- atlas: textures whose uv stays inside one tile; others collapse to their mean colour
    im = {}; use = []
    def img(ti):
        if ti not in im: q = g['images'][g['textures'][ti].get('source', g['textures'][ti].get('extensions', {}).get('EXT_texture_webp', {}).get('source', 0))]; v = g['bufferViews'][q['bufferView']]; o = v.get('byteOffset', 0); im[ti] = Image.open(io.BytesIO(b[o:o + v['byteLength']])).convert('RGBA')
        return im[ti]
    cp = comps(np.c_[P[:, 0], P[:, 1], P[:, 2]], T); flags = np.zeros(len(T), bool); uvt = UV[T].copy()
    for m in tex:
        s = M == m
        if not s.any(): continue
        t = uvt[s]; f = np.floor(t.mean(1) + 1e-6); t -= f[:, None]; inside = ((t > -.02) & (t < 1.02)).all((1, 2)); I = np.asarray(img(tex[m]), 'f4') / 255; std = I[..., :3].std((0, 1)).max(); area = np.linalg.norm(np.cross(P[T[s, 1]] - P[T[s, 0]], P[T[s, 2]] - P[T[s, 0]]), axis=1).sum() / 2
        if inside.mean() > .85 and std > .02 and area > .004 and K[s][0] not in (PAINT,): uvt[s] = np.clip(t, 0, 1); use.append((area, m)); flags[np.where(s)[0][inside]] = True
        a = I[..., 3:].clip(.02); col[m] = col[m] * s2l((I[..., :3] * a).sum((0, 1)) / a.sum((0, 1)))
    use.sort(reverse=True); S = 2048 if c.get('plane') or name in ('crownvic', 'explorer', 'sprinter') else 1024; atlas = Image.new('RGB', (S, S), (128, 128, 128)); rect = {}; bytex = {}
    for a, m in use: bytex.setdefault(tex[m], 0); bytex[tex[m]] += a
    order = sorted(bytex, key=lambda t: -bytex[t]); free = [(0, 0, S)]; tot = sum(bytex.values()) or 1
    for t in order:                                    # buddy allocation, big textures first
        w = min(max(img(t).size), S); want = min(w, S if len(order) == 1 else S // 2 if bytex[t] / tot > .10 else S // 4 if bytex[t] / tot > .02 else S // 8); want = 2 ** int(math.log2(max(want, 32))); r = None
        while want >= 16 and r is None:
            f = [q for q in free if q[2] >= want]
            if not f: want //= 2; continue
            q = min(f, key=lambda q: q[2]); free.remove(q); x, y, s = q
            while s > want: s //= 2; free += [(x + s, y, s), (x, y + s, s), (x + s, y + s, s)]
            r = (x, y, s)
        if not r: continue
        rect[t] = r; i = img(t); bg = Image.new('RGBA', i.size, tuple(int(v) for v in np.asarray(i.resize((1, 1)))[0, 0][:3]) + (255,)); bg.alpha_composite(i) if 'decal' not in str(name) else None; atlas.paste(bg.convert('RGB').resize((r[2], r[2]), Image.LANCZOS), r[:2])
    for a, m in use:
        s = (M == m) & flags; r = rect.get(tex[m])
        if not r: flags[M == m] = False; continue
        e = .6 / r[2]; uvt[s] = (np.array(r[:2]) + (uvt[s] * (1 - 2 * e) + e) * r[2]) / S
    # ---- flat vertex records, then weld
    n = len(T) * 3; vi = T.ravel(); rep = np.repeat(np.arange(len(T)), 3); base = {m: (np.array(mats_[m].get('pbrMetallicRoughness', {}).get('baseColorFactor', [1, 1, 1, 1])[:3]) if m >= 0 else np.ones(3)) for m in np.unique(M)}
    rgb = np.array([col[m] for m in M]); 
    for m in np.unique(M):
        if m in tex: rgb[(M == m) & flags] = 1
    rgb = np.clip(l2s(np.clip(rgb, 0, 1)) * 255, 0, 255).round().astype('i8')[rep]; met = np.array([rm[m][0] for m in M])[rep]; rou = np.array([rm[m][1] for m in M])[rep]; p = P[vi]; nn = N[vi]; uv = np.where(flags[rep][:, None], uvt.reshape(-1, 2), 0); kk = (K + flags * 16)[rep]; pt = part[rep]
    key = np.c_[np.round(p * 2000), np.round(nn * 2.2), np.round(uv * 2048), M[rep], pt, kk].astype('i8'); _, fi, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); inv = inv.ravel(); nv = len(fi); q = np.zeros((nv, 3)); np.add.at(q, inv, nn); q /= np.linalg.norm(q, axis=1, keepdims=True) + 1e-9
    V = dict(p=p[fi], n=q, uv=uv[fi], rgb=rgb[fi], met=met[fi], rou=rou[fi], k=kk[fi], pt=pt[fi]); T2 = inv.reshape(-1, 3); good = (T2[:, 0] != T2[:, 1]) & (T2[:, 1] != T2[:, 2]) & (T2[:, 0] != T2[:, 2]); T2 = T2[good]; gl = glass[good]; pt2 = part[good]
    ix, lods = [], []; at = np.c_[V['n'], V['rgb'] / 255 * .6]
    for li, (tb, tw, err) in enumerate([(62000, 2600, .004), (11000, 420, .03), (1500, 60, .12)]):
        if c.get('plane'): tb = [90000, 20000, 3000][li]
        sg = []; pos = V['p']
        for G2 in (False, True):
            o = []
            for w in range(len(wh) + 1):
                whole = T2[(gl == G2) & (pt2 == w)]; pk = (V['k'][whole] & 15 == PAINT).all(1) if len(whole) else np.zeros(0, bool)
                for t in (whole[pk], whole[~pk]):      # paint is simplified on its own so it never bleeds into trim
                  if len(t):
                    n_, e_, t0 = (tb if w == 0 else tw) if not G2 else tb // 8, err if w == 0 else err * 1.5, t; n_ = max(int(n_ * (.5 if 0 < pk.sum() < len(pk) else 1)), 12); lk = li == 0 and w == 0; t = simp(pos, t0, n_, e_, at, lk)      # panel edges stay put close up, or the shut lines tear open
                    while li == 0 and len(t) > n_ * 1.35 and e_ < .03: e_ *= 2; t = simp(pos, t0, n_, e_, at, lk)
                  o.append(t)
            o = np.concatenate(o); sg.append((sum(len(a) for a in ix) * 3, len(o) * 3)); ix.append(o)
        lods.append(sg)
    I = np.concatenate(ix); used, I = np.unique(I, return_inverse=True); I = I.reshape(-1, 3); V = {k: v[used] for k, v in V.items()}; nv = len(used); s = np.abs(V['p']).max() / 32767
    r = np.zeros(nv, [('p', '<i2', 3), ('pt', 'u1'), ('k', 'u1'), ('n', 'i1', 3), ('m', 'u1'), ('c', 'u1', 3), ('r', 'u1'), ('uv', '<u2', 2)]); r['p'] = np.round(V['p'] / s); r['pt'] = V['pt']; r['k'] = V['k']; r['n'] = np.round(V['n'] * 127); r['m'] = np.round(V['met'] * 255); r['c'] = V['rgb']; r['r'] = np.round(V['rou'] * 255); r['uv'] = np.round(V['uv'] * 65535)
    lo, hi = V['p'].min(0), V['p'].max(0); hdr = dict(n=name, s=s, nv=nv, ni=int(I.size), lods=lods, wheels=[[round(v, 4) for v in w] for w in wh], lo=lo.round(3).tolist(), hi=hi.round(3).tolist(), tex=bool(rect)); j = json.dumps(hdr).encode(); j += b' ' * (-(len(j) + 4) % 4)
    raw = len(j).to_bytes(4, 'little') + j + r.tobytes() + I.astype('<u4').tobytes(); open(f'{O}/{name}.bin', 'wb').write(gzip.compress(raw, 9, mtime=0))
    if rect: atlas.save(f'{O}/{name}.webp', quality=84, method=6)
    cl = {['gen', 'paint', 'chrome', 'glass', 'head', 'tail', 'blink', 'tyre'][k]: int((K == k).sum()) for k in np.unique(K)}
    return f"{name}: {np.round(hi - lo, 2).tolist()} m, wheels {[tuple(float(round(w[k], 2)) for k in (0, 2, 3)) for w in wh]}, tris {[(l[0][1] // 3, l[1][1] // 3) for l in lods]}, verts {nv}, {os.path.getsize(f'{O}/{name}.bin') // 1024} kB, tex {len(rect)}, {cl}"
def safe(n):
    try: return one(n)
    except Exception as e: import traceback; return f'{n}: FAILED {' | '.join(l.strip()[:160] for l in traceback.format_exc().splitlines()[-3:])}'
if __name__ == '__main__':
    with Pool(4) as p:
        for r in p.imap_unordered(safe, sys.argv[1:] or list(C), 1): print(r, flush=True)
