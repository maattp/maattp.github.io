"""Lays the country roads on the road in the aerial photo (OpenStreetMap is up to 25 m off out here). Town streets are aligned in build_surfaces.py by the cover map.
In: the present roads.json.gz, the probability maps of maps.py, lidar. Out: tools/hanover/roadfix.json.gz, absolute positions of nodes and edges, which build_surfaces.py puts in. It measures the roads as they are now, so a second run only refines.
Along every edge the best sideways path through 'looks like a road of this width' is found; nodes are then solved so that all their roads agree."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ent import *
import scipy.sparse as sp_, scipy.sparse.linalg as sl_
R = 25.; T = np.arange(-R, R + .1, .5); BAD = {1083, *range(1991, 1997)}                            # looked at: jumps to a side street
TL = [[4383.3, 2050], [4392.7, 2100], [4405, 2118.3], [4430, 2141.5], [4443.3, 2153.3], [4450, 2173.3], [4456.7, 2200], [4464.3, 2220], [4478.3, 2266.7], [4486.7, 2286.7], [4495, 2316.7], [4500, 2346.7], [4503.5, 2363]]       # the Townline's bend, bridge and junction, read off the photo: trees hide it from the finder
HAND = {1236: TL[1:9]}; SET = {1198: TL[8:][::-1]}; PIN = {1011: TL[-1], 1012: TL[8], 1022: TL[7]}
# Mill Street in Neustadt, read off the photo (its asphalt is as pale as the walks and lots beside it, so the search follows the wrong edge). `align_roads.py hand` writes only the roads in ONLY and leaves every other road as it is
SET |= {1289: [[2061.5, 8340.9], [2055, 8300], [2049.8, 8257], [2043, 8205], [2040.2, 8181]], 1380: [[2072.3, 8427.3], [2070, 8400], [2063, 8350], [2061.5, 8340.9]], 1274: [[2086.16, 8495.6], [2084.8, 8485.7], [2081.9, 8464], [2078, 8445], [2072.3, 8427.3]], 1297: [[2043.6, 8507.6], [2047.8, 8495], [2053, 8480], [2059.6, 8460], [2067.5, 8440], [2072.3, 8427.3]]}
MILL = {1085: SET[1289][0], 1086: SET[1289][-1], 1060: SET[1380][0]}; PIN |= MILL; ONLY = {*MILL} if 'hand' in sys.argv else None
FAR = lambda i, e: 24 if RD['names'][e[3]] == '10th Sideroad Sdr' and 4100 < e[-1][:, 0].mean() < 4600 and e[-1][:, 2].mean() > 1000 else 14.5
NEW, NOLD = (json.load(open(f'{MID}/new.json'))['first'], json.load(open(f'{MID}/new.json'))['nodes']) if os.environ.get('FRAME') else (0, 0)      # FRAME=south: only the roads of the strip, tied to the old ones; result in data/south/mid/fix.json, which south.py roads puts in
if NEW: BAD, HAND, SET, PIN = set(), {}, {}, {}
if os.environ.get('FRAME') == 'east': SET, PIN = {2730: [[4438.4, -8248.7], [4452.1, -8251.7], [4471.6, -8256.0], [4494.9, -8261.6], [4518.3, -8267.1], [4541.7, -8272.5], [4565.1, -8277.8], [4588.5, -8283.0], [4611.9, -8288.4], [4635.3, -8293.7], [4658.7, -8299.1], [4682.1, -8304.6], [4705.5, -8310.0], [4728.8, -8315.4], [4752.2, -8320.8], [4775.6, -8326.2], [4799.0, -8331.6], [4822.4, -8337.0], [4845.7, -8342.5], [4869.1, -8347.9], [4892.5, -8353.3], [4913.9, -8358.3], [4940, -8367.2], [4955, -8368], [4970, -8365.5], [4982.5, -8361.3], [4993.7, -8357.5]], 2727: [[4993.7, -8357.5], [5002.5, -8351], [5012.5, -8340], [5021.3, -8325], [5027.5, -8310], [5038.3, -8262.4], [5042.2, -8244.9], [5045.5, -8229.2], [5049.4, -8209.6], [5054.2, -8186.1], [5059.1, -8162.6], [5064.1, -8139.1], [5069.0, -8115.6], [5073.2, -8096.1], [5076.9, -8078.4], [5080.6, -8060.8], [5084.7, -8041.2], [5088.6, -8021.6], [5091.5, -8005.9], [5093.5, -7996.1], [5094.6, -7992.2], [5095.9, -7988.5], [5097.5, -7984.8], [5099.4, -7981.3], [5101.7, -7978.1], [5105.7, -7973.6], [5109.3, -7969.9]], 3454: [[9423.8, -4718.86], [9417.15, -4785.58], [9410.5, -4856.0]]}, {2181: [9410.5, -4856.0], 2117: [4993.7, -8357.5]}      # a bend the import cuts wide, 30 m off at its middle; a street under construction, 15 m beside its line
if os.environ.get('FRAME') == 'west': SET, PIN = {3543: [[-14869.1, 9332.2], [-14874.3, 9303.5], [-14879.9, 9274.8], [-14885.5, 9246.1], [-14890.5, 9217.5], [-14895.4, 9188.8], [-14900.3, 9160.1], [-14904.4, 9131.4], [-14908.5, 9102.7], [-14912.6, 9074]], 3550: [[-14488.7, 11341], [-14494.3, 11311.5], [-14499.8, 11282.1], [-14505.2, 11252.7], [-14510.6, 11223.2], [-14516, 11193.8], [-14521.4, 11164.4], [-14527, 11134.9], [-14532.5, 11105.5], [-14538.1, 11076.1], [-14543.7, 11046.7], [-14549.3, 11017.2], [-14554.9, 10987.8], [-14560.4, 10958.4], [-14566, 10928.9], [-14571.6, 10899.5], [-14577.2, 10870.1], [-14582.7, 10840.6]], 3571: [[-14687.3, 10284], [-14692.8, 10254.9], [-14698.3, 10225.9], [-14703.8, 10196.9], [-14709.3, 10167.9], [-14714.8, 10138.9], [-14720.4, 10109.9], [-14725.9, 10080.8], [-14731.5, 10051.8], [-14736.9, 10022.8], [-14742.2, 9993.8], [-14747.5, 9964.8], [-14752.8, 9935.8], [-14758.2, 9906.8], [-14763.6, 9877.7], [-14769, 9848.7], [-14774.4, 9819.7], [-14779.9, 9790.7], [-14785.3, 9761.7], [-14790.8, 9732.7], [-14796.3, 9703.6], [-14801.7, 9674.6], [-14807.2, 9645.6], [-14812.7, 9616.6]], 3577: [[-14847.4, 9434.4], [-14853.9, 9400.3], [-14861.5, 9366.2], [-14869.1, 9332.2]], 3579: [[-14676.1, 10345], [-14681.7, 10314.4], [-14687.3, 10284]], 3587: [[-14812.7, 9616.6], [-14818.5, 9586.2], [-14824.3, 9555.9], [-14830.1, 9525.5], [-14835.8, 9495.1], [-14841.6, 9464.8], [-14847.4, 9434.4]], 3588: [[-14582.7, 10840.6], [-14587.9, 10811.5], [-14593.4, 10782.3], [-14599, 10753.2], [-14604.5, 10724], [-14610.1, 10694.9], [-14615.7, 10665.7], [-14621.3, 10636.5], [-14627, 10607.4], [-14632.6, 10578.2], [-14638.2, 10549.1], [-14643.5, 10519.9], [-14648.9, 10490.7], [-14654.3, 10461.6], [-14659.7, 10432.4], [-14665.1, 10403.3], [-14670.6, 10374.1], [-14676.1, 10345]], 3595: [[-14912.6, 9074], [-14918.2, 9044.9], [-14923.7, 9015.8], [-14929.3, 8986.7], [-14934.8, 8957.5], [-14940.4, 8928.4], [-14945.9, 8899.3], [-14951.5, 8870.1], [-14957.1, 8841], [-14962.7, 8811.9], [-14968.3, 8782.7], [-14973.9, 8753.6], [-14979.2, 8724.5], [-14984.5, 8695.3], [-14989.9, 8666.2], [-14995.2, 8637.1], [-15000.5, 8608], [-15005.9, 8578.8], [-15011.4, 8549.7], [-15016.8, 8520.6], [-15022.3, 8491.4], [-15027.7, 8462.3], [-15033.2, 8433.2], [-15038.6, 8404], [-15044.1, 8374.9]]}, {2761: [-14869.1, 9332.2], 2762: [-14912.6, 9074], 2728: [-14488.7, 11341], 2769: [-14582.7, 10840.6], 2785: [-14687.3, 10284], 2786: [-14812.7, 9616.6], 2790: [-14847.4, 9434.4], 2792: [-14676.1, 10345], 2799: [-15044.1, 8374.9]}      # Formosa's main street (Bruce Road 12), read off the photo every 40 to 100 m: middle of the pavement from edge to edge. The map had it up to 8 m to the east on the hill and 4 m at the creek
if os.environ.get('FRAME') == 'west': SET, PIN = {i: [[x + 3584, z - 1536] for x, z in p] for i, p in SET.items()}, {n: [x + 3584, z - 1536] for n, (x, z) in PIN.items()}      # written down in map coordinates; everything here is in those of the square
def measure(i, e):
    if i < NEW: return None
    ls = LineString(e[-1][:, [0, 2]])
    if ls.length < 16 or 2150 <= i < 2172 or i in BAD: return None              # 2150..: the roundabout is right
    X, q, L = resample(np.asarray(ls.coords), 4.)
    if np.abs(X).max() > HALF - 40 or np.abs(X).max() < 2540: return None
    n = dirs(gaussian_filter1d(X, 2, axis=0, mode='nearest')) if len(X) > 2 else dirs(X); lo = np.floor(X.min(0) - 30).astype(int); w, h = map(int, np.ceil(X.max(0) + 30).astype(int) - lo); p, s = probs(*map(int, lo), w, h); V = np.maximum(p, s); ph = photo(*map(int, lo), w, h).max(2).astype('f4')
    g = X[:, None] + n[:, None] * T[None, :, None] - lo - .5; at = lambda a: map_coordinates(a, [g[..., 1], g[..., 0]], order=1, mode='nearest'); v = at(V); v[at(ph) < 8] = .3
    hw = 7.6 if NEW and e[2] == 0 else 5.2 if not e[6] or e[2] < 3 else max(e[4] / 200, 3.4); k = int(hw / .5); K = np.r_[-np.ones(4) / 6, np.ones(2 * k + 1) / (2 * k + 1), -np.ones(4) / 6]; a = np.array([np.convolve(np.pad(r, (k + 4, k + 4)), K, 'valid') for r in v]) - .006 * np.abs(T); a[:, np.abs(T) > FAR(i, e)] -= 9; a = gaussian_filter1d(a, 3.5, axis=0, mode='nearest')
    m = len(T); D = np.abs(np.arange(m)[:, None] - np.arange(m)[None]); C = np.where(D <= 2, .18 * D, 1e3); c = -a[0].copy(); B = []
    for r in a[1:]: t = c[None] + C; b = t.argmin(1); c = t[np.arange(m), b] - r; B.append(b)
    j = int(c.argmin()); o = [j]
    for b in B[::-1]: j = int(b[j]); o.append(j)
    o = np.array(o[::-1]); c = a[np.arange(len(o)), o]; good = c > .22
    if good.mean() < .15: return None
    t = np.interp(q, q[good], T[o][good]); return X, n, q, gaussian_filter1d(t, 3, mode='nearest'), float(good.mean())
if __name__ == '__main__':
    N = RD['nodes']; M = {i: measure(i, e) for i, e in enumerate(RD['edges']) if e[2] < 4 and not ONLY}; M = {i: m for i, m in M.items() if m}
    for i, W in ({} if ONLY else HAND).items():
        ls = LineString(W); X, q, L = resample(RD['edges'][i][-1][:, [0, 2]], 4.); n = dirs(X); X0, n0, q0, t0, c0 = M.get(i, (X, n, q, np.zeros(len(q)), 1.)); t = t0.copy()
        for k, (a, b) in enumerate(zip(X0, n0)):
            z = ls.intersection(LineString([a - b * 40, a + b * 40]))
            if not z.is_empty: z = np.array(getattr(z, 'geoms', [z])[0].coords[0]); t[k] = (z - a) @ b
        M[i] = (X0, n0, q0, t, 1.)
    rw, cl, vl, rh = [], [], [], []; k = 0
    def eq(ix, v, r):
        global k; rw.extend([k] * len(ix)); cl.extend(ix); vl.extend(v); rh.append(r); k += 1
    for i, (X, n, q, t, c) in M.items():
        e = RD['edges'][i]; w = 1.5 * math.sqrt(c * min(len(q), 12) / 12) + .02
        for nd, j in ((e[0], 0), (e[1], -1)): eq([2 * nd, 2 * nd + 1], [w * n[j, 0], w * n[j, 1]], w * t[j])
    for i, e in enumerate(RD['edges']):
        if e[2] < 4:
            b = .4 if i not in M or e[10] or LineString(e[-1][:, [0, 2]]).length < 16 else .1                  # a bridge moves as a whole
            for j in (0, 1): eq([2 * e[0] + j, 2 * e[1] + j], [b, -b], 0)
    for n, p in PIN.items(): eq([2 * n], [30.], 30 * (p[0] - N[n][0] / 100)); eq([2 * n + 1], [30.], 30 * (p[1] - N[n][2] / 100))
    road = {n for e in RD['edges'] if e[2] < 4 for n in e[:2]}; fixed = {*range(NOLD)} | {n for e in RD['edges'][2150:2172] for n in e[:2]} | {i for i, n in enumerate(N) if max(abs(n[0]), abs(n[2])) < 254000 or max(abs(n[0]), abs(n[2])) > (HALF - 45) * 100}
    for i in range(len(N)): b = 30. if i in fixed or i not in road else .04; eq([2 * i], [b], 0); eq([2 * i + 1], [b], 0)
    DN = sl_.lsqr(sp_.csr_matrix((vl, (rw, cl)), (k, 2 * len(N))), np.array(rh), iter_lim=4000)[0].reshape(-1, 2); DN[np.hypot(*DN.T) < .15] = 0
    if ONLY: DN[:] = 0; DN[[*MILL]] = [[p[0] - N[n][0] / 100, p[1] - N[n][2] / 100] for n, p in MILL.items()]; SET = {i: W for i, W in SET.items() if {*RD['edges'][i][:2]} & ONLY}
    dt = rasterio.open(f'{RAW}/dtm.tif').read(1).astype('f4') / 100; Hh = lambda P: map_coordinates(dt, [(P[:, 1] + HALF) / 2 - .5, (P[:, 0] + HALF) / 2 - .5], order=1, mode='nearest')
    P0 = np.array([[n[0], n[2]] for n in N]) / 100; P1 = P0 + DN; NY = np.array([n[1] for n in N]) / 100; mv = np.hypot(*DN.T) > 0; edges = {}; bn = {n for e in RD['edges'] if e[10] for n in e[:2]}
    PL = {}
    for i, e in enumerate(RD['edges']):
        X = e[-1][:, [0, 2]]; q = np.r_[0, np.cumsum(np.hypot(*np.diff(X, axis=0).T))]; L = q[-1]; a, b = DN[e[0]], DN[e[1]]
        if i in M and not e[10]:
            Xs, n, qs, t, c = M[i]
            if np.abs(t).max() < .4 and not mv[e[0]] and not mv[e[1]]: continue
            Xs = np.r_[Xs, X[-1:]]; n = np.r_[n, n[-1:]]; t = np.r_[t, t[-1:]]; qs = np.r_[qs, L]; Y = Xs + n * t[:, None]; f = lambda d: (lambda u: u * u * (3 - 2 * u))(np.clip(1 - d / min(40, L * .5), 0, 1))[:, None]; Y = Y + f(qs) * (P1[e[0]] - Y[0]) + f(L - qs) * (P1[e[1]] - Y[-1])
        elif mv[e[0]] or mv[e[1]]: t = (q / max(L, .01))[:, None]; Y = X + a * (1 - t) + b * t
        else: continue
        PL[i] = Y
    for i, W in SET.items():
        W = np.array(W, float); X, q, L = resample(W, 1.); X = np.r_[X, W[-1:]]; PL[i] = np.c_[tuple(np.r_[W[0, k], gaussian_filter1d(X[:, k], 6, mode='nearest')[1:-1], W[-1, k]] for k in (0, 1))]
    def back(n):                                   # height of a bridge end: the road 8 to 24 m back, clear of the lidar's cut
        h = []
        for i, e in enumerate(RD['edges']):
            if n in e[:2] and not e[10] and e[2] < 6: Y = PL.get(i, e[-1][:, [0, 2]]); Y = Y if e[0] == n else Y[::-1]; Z, q, _ = resample(Y, 2.); m = (q >= 8) & (q <= 24); h += list(Hh(Z[m]))
        return h
    for n in np.flatnonzero(mv):
        o = np.array([(0, 0), (3, 0), (-3, 0), (0, 3), (0, -3)]) + P1[n]; NY[n] = np.median(Hh(o))
        if n in bn: h = back(n); NY[n] = max(NY[n], np.median(h)) if h else NY[n]
    for i, Y in PL.items():
        e = RD['edges'][i]; Z, q, L = resample(Y, 2.); Z = np.r_[Z, Y[-1:]] if L - q[-1] > .3 else np.r_[Z[:-1], Y[-1:]]; q = np.r_[0, np.cumsum(np.hypot(*np.diff(Z, axis=0).T))]; L = q[-1]; A, B = NY[e[0]], NY[e[1]]
        if e[10]: y = np.interp(q, [0, L], [A, B])
        else: y = gaussian_filter1d(Hh(Z), {0: 6, 1: 6, 2: 5, 3: 4, 4: 2.5}.get(e[2], 2), mode='nearest'); r0 = min(L / 2, 30.); f = lambda d: (lambda u: u * u * (3 - 2 * u))(np.clip(1 - d / max(r0, .1), 0, 1)); y = y + (A - y[0]) * f(q) + (B - y[-1]) * f(L - q)
        P = np.c_[Z[:, 0], y, Z[:, 1]]; keep = [0]; a = 0
        while a < len(P) - 1:                                                  # as in build_ground.py: drop what a straight piece explains
            j = a + 1; best = j
            while j < len(P) and q[j] - q[a] <= 24:
                t = ((q[a:j + 1] - q[a]) / max(q[j] - q[a], 1e-6))[:, None]; d = np.abs(P[a] + (P[j] - P[a]) * t - P[a:j + 1])
                if d[:, [0, 2]].max() < .06 and d[:, 1].max() < .04: best = j
                elif j > a + 2: break
                j += 1
            keep.append(best); a = best
        edges[i] = P[keep].round(2).tolist()
    out = f'{MID}/fix.json.gz' if NEW else f'{os.path.dirname(LANES)}/roadfix.json.gz'; old = json.loads(gzip.open(out).read()) if os.path.exists(out) else dict(nodes={}, edges={})
    old['nodes'].update({str(n): [round(float(P1[n, 0]), 2), round(float(NY[n]), 2), round(float(P1[n, 1]), 2)] for n in np.flatnonzero(mv)}); old['edges'].update({str(i): p for i, p in edges.items()})
    open(out, 'wb').write(gzip.compress(json.dumps(old, separators=(',', ':')).encode(), 9, mtime=0)); mg = np.hypot(*DN.T); print('nodes moved', int(mv.sum()), 'mean', mg[mv].mean().round(2), 'max', mg.max().round(1), 'edges', len(edges), os.path.getsize(out) // 1024, 'KB')
    if ONLY: sys.exit()
    w = np.concatenate([np.abs(m[3]) for m in M.values()]); print('road length with a photo', round(len(w) * 4 / 1000), 'km; off by more than 2, 4, 6, 8 m:', [round(float((w > v).sum() * 4 / 1000), 1) for v in (2, 4, 6, 8)], 'km')
