"""Gives every road vehicle its working lamps, in place: python lamps.py [name...]   Run after build_cars.py and floor_pans.py; running it again starts afresh. Check with lampcheck.py
Each lamp is the piece of the vehicle's own skin inside an outline, cut out at every level of detail and laid just above it. Outlines were read off ortho.py's pictures (metres, x > 0 is the vehicle's right).
T tail and brake, C high brake lamp (brake only), X red signal that is also tail and brake (North American cars), B amber signal, R reverse, H head.
Flags: p keeps the picture (it holds the photographed lamp), n not mirrored, e ellipse in the box, o only skin that is already a tail lamp, f flat, level with the skin around it, + only at levels of detail where the model's own lamp has been lost"""
import sys, gzip, json, struct, numpy as np
from ortho import read, cast, C as DIR
GEN, GLASS, HEAD, TAIL, BLINK, OPT, LENS, REV = 0, 3, 4, 5, 6, 8, 10, 15
K = dict(T=TAIL, C=TAIL, X=BLINK, B=BLINK, R=REV, H=HEAD)
e = lambda x, y, r, r2=None: [x - r, x + r, y - (r2 or r), y + (r2 or r)]
def two(k, xs, y, r, fl='pne'): return [(k, e(x, y, r), fl) for x in xs]
# rear, front, lens: window glass over a lamp is made clear; off: photographed lamps that are warning lights, not tail lamps; up: see below; bare: markings over a lamp are taken off
W = dict(
 camaro=dict(r=[('T', [.30, .50, .83, .95], 'p'), ('X', [.55, .77, .83, .95], 'p'), ('R', [.40, .55, .585, .625], ''), ('C', [-.15, .15, 1.275, 1.30], 'n')], f=[('H', [.58, .79, .62, .775], 'p'), ('B', [.48, .575, .62, .775], '')]),
 compact=dict(r=[('T', [.58, .72, .86, 1.0], 'p'), ('B', [.58, .72, .785, .86], 'p'), ('R', [.61, .71, .70, .77], ''), ('C', [-.14, .14, 1.49, 1.515], 'n')], f=[('H', e(.545, .695, .055), 'pe'), ('B', e(.60, .76, .048), 'pe')]),
 hatch=dict(r=[('T', [.32, .75, .795, .94], 'p'), ('R', [.355, .575, .86, .905], ''), ('B', [.58, .69, .86, .905], ''), ('C', [-.14, .14, 1.315, 1.34], 'n')], f=[('H', [.40, .655, .655, .80], 'p'), ('B', [.655, .74, .69, .83], 'p')]),
 minivan=dict(r=[('T', [.63, .88, .80, 1.13], 'p'), ('B', [.79, .88, .90, 1.01], ''), ('R', [.665, .785, .90, 1.01], ''), ('C', [-.15, .15, 1.735, 1.765], 'n')], f=[('H', [.62, .87, .72, .85], 'p'), ('B', [.64, .88, .855, .915], '')]),
 sprinter=dict(r=[('T', [.785, .98, .77, 1.33], 'p'), ('R', [.79, .97, 1.05, 1.18], ''), ('B', [.79, .97, .83, .925], ''), ('C', [-.15, .19, 2.44, 2.478], 'n')], f=[('H', e(.76, .93, .085), 'e'), ('B', [.80, .89, 1.055, 1.105], '')], lens=[['f', .55, .97, .78, 1.14]]),
 f150=dict(r=[('T', [.75, .88, .83, 1.14], '+'), ('X', [.75, .88, 1.02, 1.15], 'o'), ('R', [.765, .86, .86, .945], '')], high=[-.2, .2, 1.65, 1.8], f=[('H', [.625, .775, .99, 1.055], ''), ('H', [.625, .745, .82, .875], ''), ('B', [.78, .815, .80, 1.07], '')]),
 cascadia=dict(r=[('T', e(.308, .50, .075), 'e'), ('R', e(.308, .235, .07), 'e'), ('B', e(.345, .73, .04), 'e')], f=[('H', [[.93, 1.10], [1.16, 1.02], [1.19, 1.30], [1.06, 1.33]], ''), ('B', [.95, 1.14, .92, .985], '')]),
 dump=dict(r=[('T', e(-.267, .725, .062), 'pne'), ('T', e(.195, .725, .062), 'pne'), ('R', e(-.036, .725, .05), 'ne'), ('T', e(1.02, 1.15, .045), 'e'), ('B', e(.89, 1.15, .045), 'e'), ('R', e(.76, 1.15, .045), 'e')], f=[('H', [.67, 1.07, .98, 1.12], 'p'), ('B', [.96, 1.10, 1.41, 1.505], 'p')]),
 tractor=dict(r=[('T', [1.15, 1.30, 2.485, 2.555], ''), ('B', [1.02, 1.13, 2.485, 2.555], ''), ('R', [.91, 1.0, 2.485, 2.555], '')], f=[('H', e(0, 2.325, .10), 'pne'), ('H', e(.288, 2.12, .075), 'pe'), ('B', [1.14, 1.28, 2.44, 2.52], '')]),
 ambulance=dict(r=two('T', [-1.065, 1.0], .48, .055) + two('B', [-.94, .88], .48, .055) + two('R', [-.81, .755], .48, .055), f=[('H', [.63, .89, .89, 1.02], 'p'), ('B', [.63, .89, .785, .885], 'p')], off=1.5),
 garbage=dict(r=[('B', e(1.112, .71, .085), 'pe'), ('T', e(.885, .71, .085), 'pe'), ('R', e(.665, .71, .078), 'e')], f=[('H', [.62, .85, .95, 1.09], 'p'), ('H', [.86, 1.09, .95, 1.09], 'p'), ('B', [1.18, 1.285, .97, 1.07], 'p')]),
 firetruck=dict(r=[('T', [-1.09, -.96, .585, .76], 'pn'), ('T', [.93, 1.06, .585, .76], 'pn'), ('B', [-.93, -.81, .59, .755], 'n'), ('B', [.785, .905, .59, .755], 'n'), ('R', [-.79, -.655, .585, .76], 'pn'), ('R', [.625, .76, .585, .76], 'pn')], f=[('H', e(.89, 1.26, .13), 'pe'), ('B', [1.13, 1.23, 1.2, 1.32], 'p')], off=1.5),
 schoolbus=dict(r=two('T', [-.845, -.6, .77, 1.01], 1.595, .10) + two('T', [-.915, 1.085], 1.2, .065) + two('B', [-.73, .896], 1.2, .065) + two('R', [-.545, .71], 1.2, .065), f=two('H', [-.94, -.735, .694, .9], 1.0, .075) + [('B', [-1.155, -1.045, .91, 1.09], 'pn'), ('B', [.995, 1.11, .91, 1.09], 'pn')], off=2.4),
 service=dict(r=two('T', [-.985, .53], 1.305, .08) + two('R', [-.985, .53], 1.10, .075) + two('B', [-.985, .53], .90, .055, 'ne'), f=[('H', [-.71, -.42, 1.05, 1.16], 'pn'), ('H', [.72, .985, 1.05, 1.16], 'pn'), ('B', [-.73, -.425, .86, .975], 'pn'), ('B', [.735, 1.02, .86, .975], 'pn')]),
 towtruck=dict(r=[('B', [.925, 1.11, .585, .725], 'p'), ('T', [.72, .905, .585, .725], 'p'), ('R', [.515, .70, .585, .725], 'p')], f=[('H', [.565, .885, .91, 1.05], 'p'), ('B', [.89, .99, .91, 1.05], 'p')]),
 postvan=dict(r=[('R', [[.735, 1.84], [.83, 1.62], [.90, 1.62], [.80, 1.84]], ''), ('T', [[.845, 1.33], [.93, 1.33], [.90, 1.61], [.80, 1.61]], 'p'), ('B', [[.75, 1.77], [.845, 1.44], [.865, 1.47], [.80, 1.76]], 'p'), ('C', [-.12, .12, 2.10, 2.125], 'n')], f=[('H', [.61, .875, .96, 1.17], 'p'), ('B', [.88, .97, 1.0, 1.16], 'p')]),
 pickup90=dict(r=[('T', [.78, .885, .81, 1.11], 'p'), ('B', [.78, .885, .915, .965], ''), ('R', [.78, .885, .86, .91], ''), ('C', [-.12, .12, 2.03, 2.055], 'n')], f=[('H', [.515, .775, .89, 1.04], ''), ('B', [.79, .885, .90, 1.06], 'p')]),
 crownvic=dict(r=[('T', [[.55, .72], [.87, .72], [.87, .87], [.74, .98], [.69, .97]], 'p'), ('X', [[.74, .80], [.87, .80], [.87, .87], [.76, .96]], ''), ('R', [.59, .72, .73, .775], ''), ('C', [-.12, .12, 1.40, 1.42], 'n')], f=[('H', [.40, .80, .62, .78], 'p'), ('B', [.805, .89, .62, .78], 'p')]),
 cruze=dict(r=[('X', [.58, .83, .86, .99], 'o'), ('R', [.46, .60, .80, .84], '')], f=[('B', [.70, .78, .64, .72], '')]),
 mustang=dict(high=[-.25, .25, 1.2, 1.35], r=[('X', [.45, .77, .82, .91], 'o'), ('R', [-.125, .125, .315, .36], 'n'), ('C', [-.13, .13, 1.29, 1.31], 'n')], f=[('B', [.78, .88, .655, .705], '')]),
 tucson=dict(r=[('B', e(.73, 1.06, .042), 'e'), ('R', [.55, .67, 1.05, 1.09], '')], high=[-.2, .2, 1.45, 1.55], lens=[['r', .33, .9, .57, 1.25], ['r', -1, .2, 1.47, 1.53]], f=[('B', [.52, .58, .84, .90], '')]),
 q7=dict(r=[('B', [.42, .86, 1.03, 1.06], '+'), ('C', [-.2, .2, 1.585, 1.605], 'n+'), ('R', [.42, .60, .655, .695], '')], high=[-.25, .25, 1.55, 1.65], lens=[['r', .3, .95, .6, 1.15]], f=[('B', [.62, .87, .845, .87], '')]),
 corvette=dict(r=[('C', [-.29, .28, .845, .87], 'n+'), ('T', [[.42, .72], [.90, .70], [.92, .82], [.44, .80]], '+'), ('X', [.74, .92, .70, .84], 'o'), ('R', [.46, .57, .625, .66], '')], high=[-.35, .35, .8, .9], f=[('B', [.82, .90, .62, .68], '')]),
 bronco=dict(r=[('T', [.675, .785, .97, 1.075], 'f'), ('R', [.675, .785, 1.08, 1.15], 'f'), ('X', [.675, .785, 1.155, 1.275], 'f'), ('C', [-.085, .085, 1.575, 1.61], 'n')], f=[('B', [.43, .56, 1.015, 1.055], '')]),
 civic=dict(r=[('T', [[.66, .775], [.79, .81], [.81, .90], [.70, .97], [.66, .95]], '+'), ('X', [.55, .83, .82, .96], 'o'), ('R', [[.59, .765], [.70, .79], [.70, .83], [.60, .80]], ''), ('C', [-.14, .14, 1.295, 1.312], 'n')], f=[('B', [.67, .80, .68, .75], '')]),
 compass=dict(r=[('T', [.62, .80, .98, 1.14], '+'), ('X', [.60, .82, 1.05, 1.15], 'o'), ('R', [.42, .58, 1.035, 1.075], ''), ('C', [-.15, .15, 1.495, 1.52], 'n')], f=[('B', [.76, .83, .88, .96], '')]),
 explorer=dict(up=[.6, 1.0, .88, 1.22], r=[('T', [.65, .93, .92, 1.17], ''), ('X', [.65, .93, 1.06, 1.17], ''), ('R', [.79, .915, .955, 1.01], ''), ('C', [-.15, .15, 1.60, 1.625], 'n')], f=[('B', [.80, .92, .92, .985], '')], bare=[.62, .96, .90, 1.2]),
 model3=dict(up=[.38, .95, .74, .98], r=[('T', [.64, .82, .775, .94], '+'), ('X', [.62, .83, .77, .835], 'o'), ('R', [.47, .61, .83, .868], ''), ('C', [-.13, .13, 1.015, 1.035], 'n')], f=[('B', [.76, .83, .63, .68], '')]),
 passat=dict(up=[.3, .9, .68, .95], r=[('C', [-.27, .27, 1.25, 1.285], 'n+'), ('T', [[.38, .80], [.46, .745], [.775, .755], [.775, .87], [.40, .865]], '+'), ('X', [.57, .77, .80, .86], ''), ('R', [.43, .56, .775, .81], '')], high=[-.3, .3, 1.24, 1.3], f=[('B', [.74, .84, .53, .575], '')]),
 ram=dict(r=[('T', [.875, .955, .89, 1.16], '+'), ('X', [.86, .97, 1.06, 1.18], 'o'), ('R', [.875, .96, .955, 1.03], ''), ('C', [-.13, .13, 1.79, 1.815], 'n')], f=[('B', [.86, .93, .90, 1.0], '')]),
 sedan10=dict(r=[('T', [.38, .76, .72, .98], 'p'), ('X', [.60, .74, .85, .96], ''), ('R', [.47, .60, .80, .85], ''), ('C', [-.14, .14, 1.01, 1.04], 'pn')], lens=[['r', .3, .8, .7, 1.0]], f=[('H', e(.615, .68, .04), 'e'), ('H', e(.52, .65, .035), 'e'), ('B', e(.68, .71, .05), 'pe')]),
 suburban=dict(r=[('C', [-.24, .24, 1.715, 1.745], 'n+'), ('X', [.70, .91, 1.10, 1.28], 'o'), ('R', [.735, .87, .98, 1.05], '')], high=[-.3, .3, 1.7, 1.76], f=[('B', [.81, .885, .80, .90], '')]),
 harley=dict(r=two('B', [-.155, .2], .69, .03, 'ne'), f=[]),
 suvgen=dict(r=[('T', [.555, .71, .825, 1.155], 'p'), ('X', [.60, .70, .955, 1.02], ''), ('R', [[.58, 1.10], [.58, 1.02], [.64, 1.06], [.645, 1.10]], ''), ('R', [[.62, .88], [.67, .88], [.675, .95], [.655, .95]], ''), ('C', [-.12, .12, 1.49, 1.51], 'n')], f=[('H', [.42, .62, .745, .86], 'p'), ('B', [.35, .66, .845, .885], 'p')]),
)
look = lambda t: (255 if t == 'C' else 0, *((150, 6, 5) if t in 'TCX' else (190, 90, 10) if t == 'B' else (200, 203, 208)), 50)      # metal, colour, rough
def shape(b, fl):
    if len(b) == 4 and not hasattr(b[0], '__len__'):
        x0, x1, y0, y1 = b
        if 'e' in fl: a = np.arange(14) * 2 * np.pi / 14; return np.c_[(x0 + x1) / 2 + np.cos(a) * (x1 - x0) / 2, (y0 + y1) / 2 + np.sin(a) * (y1 - y0) / 2]
        r = min(.012, (x1 - x0) * .25, (y1 - y0) * .25); return np.array([(x0 + r, y0), (x1 - r, y0), (x1, y0 + r), (x1, y1 - r), (x1 - r, y1), (x0 + r, y1), (x0, y1 - r), (x0, y0 + r)])
    q = np.array(b, float); a = (q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1]).sum(); return q if a > 0 else q[::-1]
def inside(q, x, y):
    m = np.ones(np.shape(x), bool)
    for a, b in zip(q, np.roll(q, -1, 0)): m &= (b[0] - a[0]) * (y - a[1]) - (b[1] - a[1]) * (x - a[0]) >= 0
    return m
def clip(poly, q):                                   # poly: rows of [x, y, ...]; cut by a convex outline
    for a, b in zip(q, np.roll(q, -1, 0)):
        d = (b[0] - a[0]) * (poly[:, 1] - a[1]) - (b[1] - a[1]) * (poly[:, 0] - a[0]); out = []
        for i in range(len(poly)):
            j = (i + 1) % len(poly)
            if d[i] >= 0: out.append(poly[i])
            if (d[i] >= 0) != (d[j] >= 0): out.append(poly[i] + (poly[j] - poly[i]) * d[i] / (d[i] - d[j]))
        if len(out) < 3: return None
        poly = np.array(out)
    return poly
def save(n, h, R, I): j = json.dumps(h, separators=(',', ':')).encode(); j += b' ' * (-(4 + len(j)) % 4); open(f'{DIR}/{n}.bin', 'wb').write(gzip.compress(struct.pack('<I', len(j)) + j + R.tobytes() + I.astype('<u4').tobytes(), 9, mtime=0))
def segs(h, I): return [[I[r[0]:r[0] + r[1]].reshape(-1, 3) for r in L] for L in h['lods']]
def put(h, S):
    o, lods, out = 0, [], []
    for l, L in enumerate(S):
        lods.append([])
        for m, F in enumerate(L): lods[-1].append([o, F.size, *h['lods'][l][m][2:]]); o += F.size; out.append(F.reshape(-1))
    h['lods'] = lods; h['ni'] = o; return np.concatenate(out)
def work(n):
    h, R, I = read(n); c = W[n]; S = segs(h, I)
    if h.get('lamps'):                               # take our own work off again
        a, m = h['lamps']; S = [[F[~((F[:, 0] >= a) & (F[:, 0] < a + m))] for F in L] for L in S]; S = [[np.where(F >= a + m, F - m, F).astype('<u4') for F in L] for L in S]; R = np.delete(R, slice(a, a + m), 0)
    P = R[:, :6].copy().view('<i2').astype('f8') * h['s']; far = abs(P).max()
    if far + .05 > h['s'] * 32767: h['s'] = (far + .06) / 32767; R[:, :6] = np.round(P / h['s']).astype('<i2').view('u1').reshape(-1, 6); P = R[:, :6].copy().view('<i2').astype('f8') * h['s']      # room for a lamp on the very end of the vehicle
    mz = (h['lo'][2] + h['hi'][2]) / 2
    def tri(F, box, end, k): t = P[F].mean(1); return np.isin(R[F[:, 0], 7] % 16, k) & (abs(t[:, 0]) > box[0]) & (abs(t[:, 0]) < box[1]) & (t[:, 1] > box[2]) & (t[:, 1] < box[3]) & ((t[:, 2] - mz) * end > 0)
    for L in S:
        for i, F in enumerate(L):
            for q in c.get('lens', []): s = tri(F, q[1:], 1 if q[0] == 'r' else -1, [GLASS]); v = np.unique(F[s]); R[v, 7] = R[v, 7] // 16 * 16 + LENS
            if c.get('off'): s = tri(F, [0, 9, c['off'], 9], 1, [OPT]) | tri(F, [0, 9, max(c['off'], 1.5), 9], -1, [OPT]); v = np.unique(F[s]); R[v, 7] -= OPT
            if c.get('high'): q = c['high']; s = tri(F, [-1, q[1], q[2], q[3]], 1, [TAIL]) | tri(F, [-1, q[1], q[2], q[3]], -1, [TAIL]); R[np.unique(F[s]), 11] = 255
            if n == 'cruze': s = tri(F, [-1, .3, 1.0, 1.3], 1, [REV]); v = np.unique(F[s]); R[v, 7] = TAIL; R[v, 11] = 255      # the brake lamp on its rear shelf
            if c.get('bare') and i == 2: L[i] = F[~tri(F, c['bare'], 1, range(16))]
    if c.get('up'):                                  # the lamp's face is missing up close but not at the next level: use that one
        U = S[1][0]; U = U[tri(U, c['up'], 1, [TAIL, REV])]; have = {tuple(f) for f in U.tolist()}; S[0][0] = np.concatenate([S[0][0][[tuple(f) not in have for f in S[0][0].tolist()]], U])
    nv, new = len(R), []; h['nv'] = nv; I = put(h, S); at = nv; Z = {}; lamp = dict(h=[], t=[], r=[]); miss = []
    for l in range(3):
        add = []
        for side, end in (('r', 1), ('f', -1)):
            D, J, B, F, w, H, res = cast(h, R, I, end, .004, l, (GLASS, LENS)); yy, xx = np.mgrid[0:J.shape[0], 0:J.shape[1]]; X, Y = xx * res - w, H - yy * res; below = []
            for t, b, fl in c[side]:
                for sg in ((1,) if 'n' in fl else (1, -1)):
                    q = shape(b, fl) * [sg, 1]; q = q if sg > 0 else q[::-1]; m = inside(q, X, Y) & (J >= 0)
                    was = m & (R[F[J][..., 0], 7] % 16 == (TAIL if 'o' in fl else K[t])); key = side + t + str(b) + str(sg)
                    if 'o' in fl and (l == 0 or was.sum() > .5 * Z[key][1]): m = was
                    if '+' in fl and (l == 0 or was.sum() > .5 * Z[key][1]): Z.setdefault(key, (0, was.sum())); continue
                    if l == 0 and m.any(): Z[key] = np.median(D[m]), was.sum()
                    if l and m.any() and '+' not in fl and key in Z and (Z[key][0] - np.median(D[m])) * end > .06: m[:] = False
                    if 'f' in fl: bx = q.min(0) - .035, q.max(0) + .035; w_ = (X > bx[0][0]) & (X < bx[1][0]) & (Y > bx[0][1]) & (Y < bx[1][1]) & (J >= 0); Z[key] = np.percentile(D[w_] * end, 85) * end, 0; m[:] = False
                    zf = [z for v, u, z in below if z is not None and ((q.min(0) < u) & (q.max(0) > v)).all()]
                    if zf and l: m[:] = False; Z[key] = Z.get(key, (zf[0], 0))
                    if m.sum() < 6:                  # the part it sits on is gone at this level: a flat lamp in its place
                        if key not in Z: miss.append(f'{t}{side}{sg}@{l}'); continue
                        k = len(q); lo, hi = q.min(0), q.max(0); z0 = max([Z[key][0] * end, *(z + .004 for z in zf)]) + .002; below.append((lo, hi, z0)); o = np.zeros((k, 20), 'u1'); o[:, :6] = np.round(np.c_[q, np.full(k, z0 * end)] / h['s']).astype('<i2').view('u1').reshape(-1, 6); o[:, 7] = K[t]; o[:, 10] = np.array([127 * end], 'i1').view('u1'); o[:, 11:16] = look(t); o[:, 16:20] = np.round(np.c_[(q[:, 0] - lo[0]) / (hi[0] - lo[0]), (hi[1] - q[:, 1]) / (hi[1] - lo[1])] * 65535).astype('<u2').view('u1').reshape(-1, 4); ix = np.array([(0, i, i + 1) if end > 0 else (0, i + 1, i) for i in range(1, k - 1)]); add.append((ix + at).astype('<u4')); new.append(o); at += k; continue
                    d = D * end; near = np.percentile(d[m], 90); m &= d > near - .3; ids, cn = np.unique(J[m], return_counts=True); lo, hi = q.min(0), q.max(0); rank = sum(((lo < u) & (hi > v)).all() for v, u, _ in below); lift = (.003, .007, .016)[l] + rank * (.002, .003, .004)[l]; got = 0
                    for f in F[ids]:
                        v = R[f]; rec = np.c_[P[f], v[:, 8:11].copy().view('i1'), v[:, 16:20].copy().view('<u2')].astype('f8'); g = clip(rec, q)
                        if g is None: continue
                        nr = g[:, 3:6] / np.maximum(np.linalg.norm(g[:, 3:6], axis=1, keepdims=True), 1e-6); a = np.cross(P[f[1]] - P[f[0]], P[f[2]] - P[f[0]]); a /= np.linalg.norm(a) + 1e-12; a *= np.sign(a[2] * end) or 1; nr = np.where((nr * a).sum(1, keepdims=True) < .2, a, nr); pos = g[:, :3] + nr * lift; o = np.zeros((len(g), 20), 'u1'); o[:, :6] = np.round(pos / h['s']).astype('<i2').view('u1').reshape(-1, 6); pic = 'p' in fl and v[0, 7] % 32 >= 16
                        o[:, 7] = K[t] + 16 * pic; o[:, 8:11] = np.round(nr * 127).astype('i1').view('u1'); o[:, 11:16] = look(t); uv = g[:, 6:8] if pic else np.c_[(g[:, 0] - lo[0]) / (hi[0] - lo[0]), (hi[1] - g[:, 1]) / (hi[1] - lo[1])] * 65535; o[:, 16:20] = np.round(uv).clip(0, 65535).astype('<u2').view('u1').reshape(-1, 4)
                        k = len(g); ix = np.array([(0, i, i + 1) for i in range(1, k - 1)]); wind = np.cross(P[f[1]] - P[f[0]], P[f[2]] - P[f[0]])[2]; u1, u2 = g[1, :2] - g[0, :2], g[2, :2] - g[0, :2]; w2 = u1[0] * u2[1] - u1[1] * u2[0]; ix = ix if wind * w2 >= 0 else ix[:, ::-1]; add.append((ix + at).astype('<u4')); new.append(o); at += k; got += 1
                    below.append((lo, hi, None))
                    if not l and t in 'HTXR': z = D[m]; lamp['h' if t == 'H' else 'r' if t == 'R' else 't'].append([round(float(v), 3) for v in (*(lo + hi) / 2, z.mean(), max(min(hi - lo) / 2, .03))])
        S[l][0] = np.concatenate([S[l][0], *add]) if add else S[l][0]
    if new: R = np.concatenate([R, *new])
    old = h.get('lamp') or {}; h['lamp'] = {k: lamp[k] or [q for q in old.get(k, [])] for k in lamp}; h['nv'] = len(R); h['lamps'] = [nv, len(R) - nv]; I = put(h, S); save(n, h, R, I); print(f'{n:10s} {len(R) - nv:6d} vertices', 'NOTHING THERE: ' + ' '.join(miss) if miss else '')
if __name__ == '__main__':
    for n in sys.argv[1:] or W: work(n)
