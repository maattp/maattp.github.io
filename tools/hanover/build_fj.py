"""Toyota FJ Cruiser (2007-2014), modelled here from scratch, in the vehicle format of build_cars.py: python build_fj.py -> apps/hanover/cars/fj.bin
How: the body is one smooth hull (a few surfaces joined with fillets). A panel is a flat outline (shapely) in a `Dom`, a way to shoot rays from inside the car; its points are lifted onto the hull, take the hull's normal, and the rim is rolled over and folded in, so gaps between panels are real.
Frame: nose -z, x right, y up, metres, origin on the ground midway between the axles. The right half is built and mirrored (`m.flip`)."""
import sys, json, gzip, math, os, numpy as np, shapely
from shapely.geometry import Polygon, LineString, Point, box as rect
from shapely.ops import unary_union
from shapely import affinity
from scipy.spatial import Delaunay
from scipy.interpolate import PchipInterpolator as Pch
from build_atv import Mesh as Base, APP, GEN, PAINT, CHROME, GLASS, HEAD, TAIL, BLINK, TYRE, ALLOY, LENS, PLATE, MIRROR, DISC, unit, l2s, V, pi
REV, IN = 15, 32
BLK, CLAD, TRIM, SILVER, WHITE, RIM = (.016, .016, .017), (.030, .030, .032), (.026, .027, .030), (.30, .305, .315), (.80, .80, .77), (.46, .47, .49)
AMBER, RED = (.62, .20, .02), (.30, .008, .008)
ZW, RT = 1.345, .400
# ---------------------------------------------------------------- the hull
smax = lambda a, b, r: np.minimum(np.maximum(a, b), -r) + np.hypot(np.maximum(a + r, 0), np.maximum(b + r, 0))
sst = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
def P1(*k): f = Pch(*zip(*k)); lo, hi = k[0][0], k[-1][0]; return lambda t: f(np.clip(t, lo, hi))
X0 = P1((.20, .815), (.45, .853), (.62, .872), (.86, .884), (1.02, .880), (1.11, .866), (1.18, .838), (1.235, .808), (1.30, .786), (1.45, .738), (1.60, .690), (1.90, .585))
ZR = P1((.20, 1.95), (.60, 1.975), (.93, 1.985), (1.14, 1.978), (1.24, 1.950), (1.34, 1.900), (1.60, 1.752), (1.70, 1.690), (1.95, 1.530))
ZF = P1((.20, -2.10), (.80, -2.120), (.96, -2.118), (1.08, -2.100), (1.20, -2.060), (1.40, -1.95))
HC = P1((-2.40, 1.050), (-2.12, 1.128), (-1.95, 1.160), (-1.70, 1.193), (-1.30, 1.226), (-.90, 1.246), (-.60, 1.256))
RC = P1((-.70, 1.600), (-.42, 1.712), (-.20, 1.752), (.10, 1.784), (.50, 1.806), (.90, 1.806), (1.30, 1.784), (1.60, 1.738), (1.90, 1.660))
def side(p): x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]; up = sst(1.0, 1.32, y); return x - X0(y) + up * .060 * np.clip(-z / .7, 0, 1.4) ** 2 + (.035 + .02 * up) * np.clip((z - .8) / 1.1, 0, 2) ** 2 + .012 * np.clip((-z - 1.1) / .7, 0, 2) ** 2
def rear(p): return (p[:, 2] + .050 * (np.abs(p[:, 0]) / .75) ** 2 - ZR(p[:, 1])) / np.where(p[:, 1] > 1.24, 1.13, 1)
def front(p): return ZF(p[:, 1]) + .30 * np.minimum(np.abs(p[:, 0]) / .87, 1.3) ** 3.3 - p[:, 2]
BW = lambda z: .405 + .20 * sst(-1.70, -.80, z) ** 1.3
def bulge(x, z): w = BW(z); return .030 * sst(w + .040, w - .030, x) * sst(-1.825, -1.80, z)
def hoodY(x, z, raised=1): x = np.abs(x); return HC(z) - .040 * (x / .8) ** 2 - .035 * np.clip((x - .60) / .25, 0, 2) ** 2 + bulge(x, z) * raised
def ws(p): return (-.735 + .735 * (p[:, 1] - 1.235) + .050 * (np.abs(p[:, 0]) / .7) ** 2 - p[:, 2]) / 1.24
def roofY(x, z): return RC(z) - .085 * (np.abs(x) / .64) ** 2.5
def low(p, raised=1): y = p[:, 1]; b = smax(side(p), rear(p), .155 - .06 * sst(1.15, 1.35, y)); b = smax(b, front(p), .13); r = .035 + .055 * sst(-.75, -1.4, p[:, 2]); return smax(b, np.where(p[:, 2] < -.45, (y - hoodY(p[:, 0], p[:, 2], raised)) / 1.05, -1.), r)
def cab(p): b = smax(side(p), rear(p), .155 - .06 * sst(1.15, 1.35, p[:, 1])); b = smax(b, ws(p), .050); return smax(b, p[:, 1] - roofY(p[:, 0], p[:, 2]), .075)
def door(p): return smax(side(p), rear(p), .155 - .06 * sst(1.15, 1.35, p[:, 1]))
def bumpF(p): x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]; f = -2.238 + .30 * np.minimum(x / .90, 1.3) ** 3.6 + .10 * np.clip((.62 - y) / .3, 0, 1) ** 2 + .016 * sst(.70, .80, y) - z; return smax(f, x - .930 + .05 * np.clip((.58 - y) / .25, 0, 1) ** 2, .11)
def bumpR(p): x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]; f = z - 2.205 + .13 * np.minimum(x / .90, 1.3) ** 3.4 + .06 * np.clip((.56 - y) / .2, 0, 1) ** 2; return smax(f, x - .918 + .03 * np.clip((.52 - y) / .2, 0, 1), .13)
# ---------------------------------------------------------------- ways to shoot rays
class Dom:
    rows = None
    def __init__(s, hull, **o): s.f = hull; s.__dict__.update(o)
    def lift(s, uv, off=0.):
        uv = np.asarray(uv, float).reshape(-1, 2); o, d = s.ray(uv[:, 0], uv[:, 1]); a, b = np.zeros(len(uv)), np.full(len(uv), 1.7)
        for _ in range(38): t = (a + b) / 2; k = s.f(o + d * t[:, None]) < 0; a, b = np.where(k, t, a), np.where(k, b, t)
        p = o + d * a[:, None]; e = 6e-4; n = unit(np.stack([s.f(p + q) - s.f(p - q) for q in np.eye(3) * e], 1)); return p + n * off if np.isscalar(off) else p + n * off[:, None], n
    def __call__(s, uv): return s.lift(uv)[0]
class Ring(Dom):                                       # round the car at height v; u is z along the side, then an arc, then along x
    def __init__(s, hull, zf, zb, xf, xb, R=.5): super().__init__(hull); s.zf, s.zb, s.xf, s.xb, s.R = zf, zb, xf, xb, R; s.F = zf - pi / 2 * R; s.B = zb + pi / 2 * R
    def ray(s, u, v):
        o = np.zeros((len(u), 3)); d = np.zeros((len(u), 3)); o[:, 1] = v; k = (u >= s.zf) & (u <= s.zb); o[k, 0] = .42; o[k, 2] = u[k]; d[k, 0] = 1
        k = (u < s.zf) & (u > s.F); a = (s.zf - u[k]) / s.R; o[k, 0] = s.xf; o[k, 2] = s.zf; d[k, 0], d[k, 2] = np.cos(a), -np.sin(a); k = (u > s.zb) & (u < s.B); a = (u[k] - s.zb) / s.R; o[k, 0] = s.xb; o[k, 2] = s.zb; d[k, 0], d[k, 2] = np.cos(a), np.sin(a)
        k = u <= s.F; o[k, 0] = s.xf - (s.F - u[k]); o[k, 2] = s.zf; d[k, 2] = -1; k = u >= s.B; o[k, 0] = s.xb - (u[k] - s.B); o[k, 2] = s.zb; d[k, 2] = 1; return o, d
    def inv(s, p):
        x, z = p[:, 0], p[:, 2]; u = z.copy(); k = z < s.zf; u[k] = np.where(x[k] >= s.xf, s.zf - s.R * np.arctan2(s.zf - z[k], x[k] - s.xf), s.F - (s.xf - x[k])); k = z > s.zb; u[k] = np.where(x[k] >= s.xb, s.zb + s.R * np.arctan2(z[k] - s.zb, x[k] - s.xb), s.B + s.xb - x[k]); return np.stack([u, p[:, 1]], 1)
    def ux(s, x, end): return s.F - (s.xf - x) if end < 0 else s.B + s.xb - x
class End(Dom):                                        # straight at the front (e -1) or rear face: u = x, v = y
    def __init__(s, hull, e, z): super().__init__(hull); s.e, s.z = e, z
    def ray(s, u, v): return np.stack([u, v, np.full(len(u), s.z)], 1), np.tile(V(0, 0, s.e), (len(u), 1))
    def inv(s, p): return p[:, :2]
class Top(Dom):                                        # straight up: u = x, v = z
    def __init__(s, hull, y): super().__init__(hull); s.y = y
    def ray(s, u, v): return np.stack([u, np.full(len(u), s.y), v], 1), np.tile(V(0, 1, 0), (len(u), 1))
    def inv(s, p): return p[:, [0, 2]]
class Roof(Dom):                                       # up in the middle, fanning out over the edge; u across, v = z
    X, Y, R = .36, 1.40, .34
    def ray(s, u, v): g, a = np.sign(u), np.maximum(np.abs(u) - s.X, 0) / s.R; return np.stack([np.clip(u, -s.X, s.X), np.full(len(u), s.Y), v], 1), np.stack([g * np.sin(a), np.cos(a), a * 0], 1)
    def inv(s, p): x = np.abs(p[:, 0]); return np.stack([np.sign(p[:, 0]) * np.where(x <= s.X, x, s.X + s.R * np.arctan2(x - s.X, p[:, 1] - s.Y)), p[:, 2]], 1)
class Fn(Dom):                                         # any function (u, v) -> point, with the side its normal is on
    def __init__(s, f, out): s.fn, s.out = f, out
    def lift(s, uv, off=0.):
        uv = np.asarray(uv, float).reshape(-1, 2); g = lambda a: np.stack(s.fn(a[:, 0], a[:, 1]), 1).astype(float); e = 5e-4; p = g(uv); n = unit(np.cross(g(uv + [e, 0]) - g(uv - [e, 0]), g(uv + [0, e]) - g(uv - [0, e]))); o = np.asarray(s.out(p) if callable(s.out) else s.out, float); n *= np.where((n * o).sum(1) < 0, -1, 1)[:, None]; return p + n * off, n
LOW, CAB, DOOR = Ring(low, -1.45, 1.50, .50, .45), Ring(cab, -.10, 1.50, .38, .45), Ring(door, -1.45, 1.50, .50, .45); BF, BR = Ring(bumpF, -1.55, 1.50, .55, .45), Ring(bumpR, -1.45, 1.55, .50, .50)
FR, RE, HOOD, ROOF, RC2 = End(low, -1, -1.45), End(door, 1, 1.5), Top(low, .95), Roof(cab), End(cab, -1, .1); BFE, BRE = End(bumpF, -1, -1.5), End(bumpR, 1, 1.5)
for d in (LOW, DOOR, CAB): d.rows = [.40, .55, .70, .82, .90, .96, 1.01, 1.05, 1.085, 1.115, 1.14, 1.165, 1.19, 1.215, 1.24, 1.27, 1.32, 1.40, 1.50, 1.60, 1.70]
def conv(g, a, b, h=.03):                              # an outline of one domain in another
    f = lambda c: b.inv(a(np.array(shapely.segmentize(LineString(c), h).coords)))
    if g.geom_type == 'LineString': return LineString(f(g.coords))
    return Polygon(f(g.exterior.coords), [f(r.coords) for r in g.interiors])
rnd = lambda g, r, q=6: g.buffer(-r, quad_segs=q).buffer(2 * r, quad_segs=q).buffer(-r, quad_segs=q)
def poly(*p, r=0., q=6): g = Polygon(p); g = g if g.is_valid else g.buffer(0); return rnd(g, r, q) if r else g
def parts(g): return [q for q in getattr(g, 'geoms', [g]) if q.geom_type == 'Polygon' and q.area > 2e-5]
class Mesh(Base):
    flip = False
    def tube(s, pts, r, k=GEN, col=(.022, .022, .024), seg=None, **o): super().tube(pts, r, k, col, seg or [9, 4, 3][s.l], **o)
    def tri(s, p, n, uv, k, col, me=0., ro=.6, part=None):
        i = len(s.T); super().tri(p, n, uv, k, col, me, ro, part)
        if s.flip and len(s.T) > i: t = s.T[i]; s.T[i] = (t[0][:, ::-1] * [-1, 1, 1], t[1][:, ::-1] * [-1, 1, 1], t[2][:, ::-1], *t[3:])
    def panel2(s, D, g, k=PAINT, col=(.04, .04, .04), off=0., r=.004, depth=0, h=None, eh=None, open_=None, uvb=None, rim=None, extra=None, flat=None, lod=2, back=False, **o):
        """outline g in the domain D: a skin, a rolled edge of radius r, a flange going `depth` in. open_: lines where the panel goes on in a neighbour, without a rim"""
        if s.l > lod: return
        h = h or .100; h *= [1, 3.2, 6][s.l]; eh = (eh or .062) * [1, 3.55, 9.7][s.l]
        for g in parts(g):
            if s.l: g = (g if open_ is not None or r < .003 else (parts(g.buffer(.004, join_style=2)) or [g])[0]) if s.l == 1 else (parts(g.buffer(max(r, .004) + .006, join_style=2)) or [g])[0]; t = g if open_ is not None and s.l < 2 else g.simplify([0, .010, .024][s.l]); g = t if t.is_valid and t.area else g
            g = shapely.segmentize(shapely.geometry.polygon.orient(g), eh); R = [np.array(q.coords)[:-1] for q in (g.exterior, *g.interiors)]
            w = np.array(D.rows) if D.rows else None; W = (lambda q: q) if w is None else (lambda q: np.stack([q[:, 0], np.interp(q[:, 1], w, np.arange(len(w)) * .055)], 1)); U = (lambda q: q) if w is None else (lambda q: np.stack([q[:, 0], np.interp(q[:, 1], np.arange(len(w)) * .055, w)], 1))
            B = np.concatenate(R); q = W(B); lo, hi = q.min(0), q.max(0); a, b = np.meshgrid(np.arange(lo[0] + h * .5, hi[0], h), np.arange(lo[1] + h * .43, hi[1], h * .866), indexing='ij'); a = a + (np.arange(a.shape[1]) % 2) * h / 2; I = np.stack([a.ravel(), b.ravel()], 1)
            wg = Polygon(W(R[0]), [W(x) for x in R[1:]]); wg = wg if wg.is_valid else wg.buffer(0); I = I[shapely.contains_xy(wg.buffer(-h * .42), I[:, 0], I[:, 1])] if len(I) and not wg.buffer(-h * .42).is_empty else I[:0]
            if extra is not None and s.l < 2: X_ = W(np.asarray(extra)); X_ = X_[shapely.contains_xy(wg.buffer(-.030), X_[:, 0], X_[:, 1])]; I = I[shapely.distance(shapely.points(I), shapely.multipoints(X_)) > .035] if len(I) else I; I = np.concatenate([I, X_])
            Q = np.concatenate([q, I]); T = Delaunay(Q).simplices; c = Q[T].mean(1); T = T[shapely.contains_xy(wg, c[:, 0], c[:, 1])]; e1, e2 = Q[T[:, 1]] - Q[T[:, 0]], Q[T[:, 2]] - Q[T[:, 0]]; T = T[np.abs(e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]) > 1e-9]
            X = np.concatenate([B, U(I)]); p, n = D.lift(X, off); lo, hi = uvb or (X.min(0), X.max(0)); uv = (X - lo) / (np.asarray(hi) - lo + 1e-9)
            if flat: uv[:, 1] = flat
            s.tri(p[T], n[T], uv[T], k, col, **o)
            if back: s.tri(p[T] - n[T] * .003, -n[T], uv[T], k, col, **o)
            if s.l == 2 or r == 0 and depth == 0 or s.l and r < .010 and depth < .05: continue
            i = 0; rk = rim or {}; ko = {**o, **{a_: b_ for a_, b_ in rk.items() if a_ not in ('k', 'col')}}
            for ring in R:
                m = len(ring); j = np.arange(i, i + m); i += m; P, N = p[j], n[j]; t = unit(np.roll(P, -1, 0) - P) + unit(P - np.roll(P, 1, 0)); O = unit(np.cross(unit(t), N)); f = D.lift(ring + 0, off)[0]; ta = np.roll(ring, -1, 0) - np.roll(ring, 1, 0); ou = np.stack([ta[:, 1], -ta[:, 0]], 1); ou = ou / (np.linalg.norm(ou, axis=1, keepdims=True) + 1e-9); q_ = D.lift(ring + ou * 1e-3, off)[0]; O *= np.where((O * (q_ - f)).sum(1) < 0, -1, 1)[:, None]
                L = [(P, N)]; A = [45, 90] if s.l == 0 and r > .0055 else [90]
                if r: L += [(P + O * r * math.sin(math.radians(x)) - N * r * (1 - math.cos(math.radians(x))), unit(N * math.cos(math.radians(x)) + O * math.sin(math.radians(x)))) for x in A]
                else: L = [(P, O)]
                if depth and s.l == 0 or depth > .03: L += [(L[-1][0] - N * depth, O)]
                on = np.zeros(m, bool)
                if open_ is not None: d_ = shapely.distance(shapely.points(ring), open_) < 1e-5; on = d_ & np.roll(d_, -1)
                for (pa, na), (pb, nb) in zip(L[:-1], L[1:]):
                    x = np.arange(m)[~on]; y = (x + 1) % m
                    s.tri(np.concatenate([np.stack([pa[x], pa[y], pb[y]], 1), np.stack([pa[x], pb[y], pb[x]], 1)]), np.concatenate([np.stack([na[x], na[y], nb[y]], 1), np.stack([na[x], nb[y], nb[x]], 1)]), np.zeros((2 * len(x), 3, 2)), rk.get('k', k), rk.get('col', col), **ko)
    def ribbon(s, D, lines, w, t, off, k=GEN, col=BLK, **o):      # thin bars lying on a surface: front and two flanks
        for L in lines:
            for q in getattr(L, 'geoms', [L]):
                if q.length < .004: continue
                c = np.array(q.coords); p, n = D.lift(c, off); d = unit(p[-1] - p[0]); a = unit(np.cross(d, n)) * w / 2
                for i in range(len(c) - 1): x, y, na, nb = p[i], p[i + 1], a[i], a[i + 1]; u, v = n[i] * t, n[i + 1] * t; s.quad([x - na, y - nb, y - nb * .5 + v, x - na * .5 + u], k, col, n=-na * 40 + n[i] * .7, **o); s.quad([x + na, y + nb, y + nb * .5 + v, x + na * .5 + u], k, col, n=na * 40 + n[i] * .7, **o); s.quad([x - na * .5 + u, y - nb * .5 + v, y + nb * .5 + v, x + na * .5 + u], k, col, n=n[i], **o)
    def sweep(s, secs, k=GEN, col=CLAD, out=None, **o): s.grid(np.array(secs), k, col, out=out, **o)      # rows of points
# ---------------------------------------------------------------- lettering, drawn with strokes of a square pen
def glyph(c, w=.8, t=.20):
    B = lambda *p: LineString(p).buffer(t / 2, cap_style=2, join_style=2); a, b, h = t / 2, w - t / 2, 1 - t / 2; R = lambda: Polygon([(0, 0), (w, 0), (w, 1), (0, 1)]).buffer(-.26).buffer(.26, quad_segs=5)
    if c == 'O': g = R(); return g.difference(g.buffer(-t))
    if c in 'CU': g = R(); g = g.difference(g.buffer(-t)); return g.difference(rect(w * .5, .33, w + 1, .67)) if c == 'C' else unary_union([g.intersection(rect(0, 0, w, .5)), rect(0, .4, t, 1), rect(w - t, .4, w, 1)])
    return {'T': lambda: unary_union([rect(0, 1 - t, w, 1), rect(w / 2 - a, 0, w / 2 + a, 1)]), 'Y': lambda: unary_union([Polygon([(0, 1), (t * 1.2, 1), (w / 2 + a, .45), (w / 2 + a, 0), (w / 2 - a, 0), (w / 2 - a, .45)]), Polygon([(w, 1), (w - t * 1.2, 1), (w / 2 - a, .45), (w / 2, .3), (w / 2 + a, .45)])]).buffer(.001),
            'A': lambda: Polygon([(0, 0), (w / 2 - t * .6, 1), (w / 2 + t * .6, 1), (w, 0), (w - t * 1.15, 0), (w * .68, .24), (w * .32, .24), (t * 1.15, 0)]).difference(Polygon([(w * .385, .42), (w * .615, .42), (w * .5, .78)])), 'F': lambda: unary_union([rect(0, 0, t, 1), rect(0, 1 - t, w, 1), rect(0, .42, w * .8, .42 + t)]), 'J': lambda: unary_union([rect(w - t, .1, w, 1), rect(0, 0, w, t), rect(0, 0, t, .42)]),
            'I': lambda: rect(0, 0, t, 1), 'E': lambda: unary_union([rect(0, 0, t, 1), rect(0, 1 - t, w, 1), rect(0, 0, w, t), rect(0, .5 - a, w * .9, .5 + a)]), 'S': lambda: unary_union([rect(0, 0, w, t), rect(0, 1 - t, w, 1), rect(0, .5 - a, w, .5 + a), rect(0, .5, t, 1), rect(w - t, 0, w, .5)]),
            'R': lambda: unary_union([rect(0, 0, t, 1), rect(0, 1 - t, w, 1), rect(w - t, .45, w, 1), rect(0, .42, w, .42 + t), Polygon([(w * .42, .45), (w * .75, .45), (w, 0), (w - t * 1.2, 0)])])}[c]()
def word(t, x, y, h, w=.8, gap=.22, sx=1, pen=.20):   # centred on x, foot at y; sx -1 mirrors it for the rear, which is seen from behind
    W = [.2 if c == 'I' else w for c in t]; L = sum(W) + gap * (len(t) - 1); u = -L / 2; g = []
    for c, a in zip(t, W): g += [affinity.scale(affinity.translate(glyph(c, w, pen), u, 0), h * sx, h, origin=(0, 0))]; u += a + gap
    return [affinity.translate(q, x, y) for q in g]
# ---------------------------------------------------------------- wheel arches
def arch(p, r):                                        # an open line (z, y) with its corners rounded -> points and outward normals
    o = [p[0]]
    for a, b, c in zip(p[:-2], p[1:-1], p[2:]): a, b, c = map(np.array, (a, b, c)); u, v = b + unit(a - b) * r, b + unit(c - b) * r; o += [tuple((1 - t) ** 2 * u + 2 * t * (1 - t) * b + t * t * v) for t in np.linspace(0, 1, 6)]
    return np.array(o + [p[-1]], float)
AR = arch([(.862, .345), (1.085, .885), (1.612, .885), (1.815, .345)], .10); AF = arch([(-.872, .345), (-1.005, .872), (-1.640, .872), (-1.835, .60), (-1.835, .36)], .10)
AFF = arch([(-.872, .345), (-1.005, .872), (-1.640, .872), (-1.735, .765)], .10)      # the front flare stops on the bumper
OPEN = [Polygon([*AR, (1.815, .1), (.862, .1)]), Polygon([*AF, (-1.835, .1), (-.872, .1)])]
# ---------------------------------------------------------------- lines of the body, (z, y) seen from the side, (x, y) from the ends
GUT = P1((-.50, 1.628), (-.30, 1.636), (.20, 1.645), (.90, 1.632), (1.45, 1.590), (1.85, 1.545))
FL = P1((.40, -.650), (.60, -.688), (.95, -.712), (1.12, -.706), (1.20, -.680)); RL = P1((.40, .660), (.585, .785), (.72, .862), (.85, .912), (1.0, .942), (1.2, .955), (1.6, .950)); BL = .415
XT = P1((.50, .700), (.93, .705), (1.20, .690), (1.62, .575))      # the edge of the tailgate
BELT, CL, CT = 1.218, .925, .585; G = .0055                        # G: half a gap between two outlines
def fu(D, v, k, val, a, b):                            # u in the ring D at height v where coordinate k of the hull is val
    for _ in range(40):
        m = (a + b) / 2; q = D([(m, v)])[0, k] - val
        if (D([(a, v)])[0, k] - val) * q <= 0: b = m
        else: a = m
    return (a + b) / 2
def tg(ys, dx=0.): return DOOR.inv(RE(np.stack([XT(np.asarray(ys)) + dx, ys], 1)))      # the tailgate edge in the ring
SHUT = P1((-2.3, .655), (-1.9, .672), (-1.3, .700), (-.74, .728))
PLAIN = Ring(lambda p: low(p, 0), -1.45, 1.50, .50, .45)
def shoulder():                                        # where the body turns from side to top: the join between fender and fender top
    u = np.r_[np.arange(-.708, -1.45, -.04), np.linspace(-1.45, LOW.F, 26), np.linspace(LOW.F, LOW.ux(0, -1), 11)[1:], LOW.inv(FR([(SHUT(-1.98) + s * G, 1.115) for s in (-1, 1)]))[:, 0]]; u = np.sort(u)[::-1]; a, b = np.full(len(u), .90), np.full(len(u), 1.30)
    for _ in range(26): m = (a + b) / 2; n = PLAIN.lift(np.stack([u, m], 1))[1][:, 1]; a, b = np.where(n < .66, m, a), np.where(n < .66, b, m)
    p = PLAIN(np.stack([u, a], 1)); return u, a, p
NONE = LineString([(9, 9), (9, 9.1)]); SH = shoulder(); EDGE = LineString(np.stack([SH[0], SH[1]], 1)); EDGET = LineString(SH[2][:, [0, 2]])
cowl = lambda x: -.765 + .052 * (np.abs(x) / .7) ** 2
def corner():
    y = 1.56
    for _ in range(12): y = float(GUT(DOOR(tg([y]))[0, 2]))
    return y
YE = corner()
def gutter(n=26):                                      # the seam under the roof, along the side and round the rear corner to the tailgate: ring coordinates
    e = tg([YE])[0, 0]; u = np.r_[np.arange(-.345, 1.5, .09), np.linspace(1.5, e, 12)]; y = np.full(len(u), 1.6)
    for _ in range(6): y = GUT(DOOR(np.stack([u, y], 1))[:, 2])
    return np.stack([u, y], 1)
GU = gutter()
def body(m):                                           # one side
    l = m.l; P2 = m.panel2; K = dict(ro=.62)
    # flares and wheel houses
    for A, z0, B_ in ((AR, 1.34, None), (AF, -1.35, AFF)):
        def path(A): t = unit(np.gradient(A, axis=0)); e = np.stack([-t[:, 1], t[:, 0]], 1); e *= np.sign((e * (A - [z0, .4])).sum(1))[:, None]; n = len(A); k = [np.arange(n), np.arange(n), np.unique(np.r_[0, 1:n - 1:3, n - 1])][l]; return A[k], e[k]
        a, e = path(A if B_ is None else B_); rows = []
        hull = lambda d: np.maximum(DOOR.lift(np.stack([(a + e * d)[:, 0].clip(-1.45, 1.5), (a + e * d)[:, 1]], 1))[0][:, 0], .70) - .035 * np.clip(-1.45 - (a + e * d)[:, 0], 0, 1) ** 1.2
        W = .945 - .012 * (a[:, 1] < .40); pr = [(.092, lambda h: h - .010), (.088, lambda h: h + .012), (.062, lambda h: W - .012), (.052, lambda h: W - .003), (.040, lambda h: W), (.010, lambda h: W), (.002, lambda h: W - .004), (0, lambda h: W - .014), (0, lambda h: W - .045)]
        if l == 1: pr = [pr[i] for i in (0, 1, 3, 5, 8)]
        if l == 2: pr = [pr[i] for i in (0, 3, 7)]
        for d, f in pr: h = hull(d); q = a + e * d; rows.append(np.stack([f(h), q[:, 1], q[:, 0]], 1))
        rows = np.array(rows); m.grid(rows, GEN, CLAD, out=np.tile([.3, .6, z0], (len(rows), 1)), ro=.62)
        for i, s in ((0, -1), (-1, 1)):                # the ends of the flare are closed
            q = rows[:, i]; c = q.mean(0); c[0] = .80; m.tri(np.stack([np.repeat(c[None], len(q) - 1, 0), q[:-1], q[1:]], 1), np.tile([0, -1, 0], (len(q) - 1, 3, 1)), np.zeros((len(q) - 1, 3, 2)), GEN, CLAD, ro=.7)
        a, e = path(A)
        lin = [np.stack([np.full(len(a), x), (a + e * d)[:, 1], (a + e * d)[:, 0]], 1) for x, d in ((.905, 0.), (.885, .045), (.50, .055))]; m.grid(np.array(lin), GEN, BLK, out=np.tile([.7, 9, z0], (3, 1)), ro=.95)
        w = lin[-1]; c = V(.50, .55, z0); m.tri(np.stack([np.repeat(c[None], len(w) - 1, 0), w[:-1], w[1:]], 1), np.tile([1., 0, 0], (len(w) - 1, 3, 1)), np.zeros((len(w) - 1, 3, 2)), GEN, BLK, ro=.95); m.quad([c, w[0], (.50, .30, z0), w[-1]], GEN, BLK, n=(1, 0, 0), ro=.95)
    cut = unary_union([o.buffer(.066, join_style=1) for o in OPEN])
    ys = lambda a, b, n=8: np.linspace(a, b, n); ln = lambda f, y: [(f(t), t) for t in y]
    # front door
    y = ys(CT + G, 1.195, 10); P2(DOOR, poly(*[(q + G, t) for q, t in ln(FL, y)], (-.612, BELT - G), (BL - G, BELT + .003 - G), (BL - G, CT + G)))
    P2(DOOR, poly(*[(q + G, t) for q, t in ln(FL, ys(.462, CT - G, 3))], (BL - G, CT - G), (BL - G, .462)), GEN, CLAD, **K)
    # rear half door: hinged at the back, no handle
    y = ys(CT + G, BELT + .003 - G, 12); P2(DOOR, poly((BL + G, CT + G), (BL + G, BELT + .003 - G), *[(q - G, t) for q, t in ln(RL, y[::-1])]))
    P2(DOOR, poly((BL + G, .462), (BL + G, CT - G), *[(q - G, t) for q, t in ln(RL, ys(CT - G, .462, 4))]), GEN, CLAD, **K)
    P2(DOOR, poly(*[(q + G, t) for q, t in ln(RL, ys(.462, CT - G, 4))], (.99, CT - G), (.99, .462)).difference(cut), GEN, CLAD, **K); P2(DOOR, poly((-.99, .462), (-.99, CT - G), *[(q - G, t) for q, t in ln(FL, ys(CT - G, .462, 4))]).difference(cut), GEN, CLAD, **K)
    # window frames and side glass
    ff = poly((-.600, BELT + G), (-.349, 1.588), (-.10, 1.600), (BL - G, 1.606), (BL - G, BELT + .004 + G)); fr = poly((BL + G, BELT + .004 + G), (BL + G, 1.606), (.60, 1.604), (.80, 1.594), (.885, 1.565), (.927, 1.50), (.944, 1.38), (.950, BELT + .006 + G))
    wf = rnd(poly((-.520, BELT + .030), (-.318, 1.548), (-.10, 1.562), (BL - .052, 1.567), (BL - .030, BELT + .033)), .012); wr = rnd(poly((BL + .058, BELT + .034), (BL + .052, 1.566), (.62, 1.564), (.78, 1.553), (.852, 1.525), (.885, 1.45), (.900, BELT + .036)), .02)
    for f, w in ((ff, wf), (fr, wr)): P2(DOOR, f.difference(w), GEN, BLK, off=-.003, ro=.40); P2(DOOR, w.buffer(.004), GLASS, (.5, .5, .5), off=-.013, r=0, depth=0, h=.09, ro=.03)
    if l == 0: m.ribbon(DOOR, [LineString([(-.605, BELT + .001), (BL - .008, BELT + .004)]), LineString([(BL + .008, BELT + .004), (.945, BELT + .007)])], .010, .005, .0, CHROME, (.5, .5, .52), me=.8, ro=.25)
    # A pillar
    lo_, hi_ = 1.160, 1.618; dl = DOOR(np.array([(-.700, lo_), (-.686, 1.192), (-.612, BELT + .001), (-.360, 1.590), (-.345, hi_)])); wl = RC2(np.array([(.610, hi_), (.659, 1.42), (.698, 1.235), (.704, lo_)])); ap = Polygon(CAB.inv(np.concatenate([dl, wl]))); ap = Polygon([*shapely.segmentize(LineString(CAB.inv(dl)), .05).coords, *shapely.segmentize(LineString(CAB.inv(wl)), .05).coords]); P2(CAB, ap, h=.045)
    # quarter panel with its window and lamp
    qr = lambda y, z: fu(DOOR, y, 2, z, 1.3, 2.2); qw = poly((1.465, BELT + .022), (1.430, 1.40), (1.398, 1.542), (1.56, 1.530), (qr(1.51, 1.712), 1.51), (qr(1.36, 1.812), 1.36), (qr(BELT + .022, 1.884), BELT + .022)); qw = rnd(qw, .016)
    ty = ys(CL + G, YE - G, 14); y = ys(CT + G, 1.585, 14); top = [(u, v - G) for u, v in GU if u > .955 and u < tg([YE])[0, 0] - .02]; q = poly(*[(a + G, t) for a, t in ln(RL, y)], *top, *(tg(ty[::-1], .008)), (1.62, CL + G), (1.62, .60))
    x1 = DOOR.inv(RE([(.722, 1.06)]))[0, 0]; x2 = qr(1.06, 1.735); tl = rnd(poly((x1, .980), (x1, 1.156), (x2 + .085, 1.156), (x2 + .026, 1.134), (x2, 1.075), (x2 + .006, 1.015), (x2 + .045, .980)), .012)
    P2(DOOR, q.difference(cut).difference(qw).difference(tl)); P2(DOOR, qw.buffer(-.004), GEN, (.010, .010, .011), off=-.004, r=.003, ro=.30) if l > 1 else P2(DOOR, qw.buffer(-.004).difference(qw.buffer(-.032)), GEN, (.010, .010, .011), off=-.004, r=.003, ro=.30)
    if l < 2: P2(DOOR, qw.buffer(-.028), GLASS, (.5, .5, .5), off=-.006, r=0, depth=0, h=.07, ro=.03)
    P2(DOOR, poly((1.62, .56), (1.62, CL - G), *tg(ys(CL - G, .56, 4), .008)).difference(cut), GEN, CLAD, off=.004, **K)
    # tail lamp: red wrap, round red signal, clear reverse lamp next to the tailgate
    ti = tl.buffer(-.004); u0, u1 = ti.bounds[0], ti.bounds[2]; rv = ti.intersection(rect(u1 - .058, 0, 9, 9)); c = Point(u1 - .155, 1.068).buffer(.073, quad_segs=[8, 4, 2][l]); P2(DOOR, tl.buffer(.0), GEN, BLK, off=-.022, r=0, depth=0, lod=1)
    P2(DOOR, ti.difference(rv).difference(c if l < 2 else Point(9, 9).buffer(.1)), TAIL, RED, flat=.5625, r=.005, depth=.02, ro=.16); P2(DOOR, rv.buffer(-.001), REV, (.62, .63, .65), r=.005, depth=.02, ro=.18); P2(DOOR, c.buffer(-.003), BLINK, RED, flat=1 / 12, off=.007 if l < 2 else .010, r=.006, depth=.02, ro=.18, h=.03)
    # fender, its top, the turn lamp
    k = SH[2][:, 0] > SHUT(-1.98) + G - .001; e = np.stack([SH[0], SH[1]], 1)[k]; xe = lambda y: LOW.inv(FR([(.668 + G, y)]))[0]; fl_ = [(a - G, t) for a, t in ln(FL, ys(1.165, CT + G, 10))]; tu = xe(.95)[0] - .012; tz = fu(LOW, .955, 2, -1.735, LOW.F, -1.3)
    tlamp = rnd(poly((tu, .886), (tu, 1.024), (tz - .055, 1.018), (tz - .012, .998), (tz, .955), (tz - .012, .915), (tz - .055, .890)), .014); f = Polygon([*e, xe(1.06), xe(.95), xe(.80), (-1.86, .79), (-1.60, .79), (-.95, CT + G), *fl_[::-1]])
    P2(LOW, f.buffer(0).difference(cut).difference(tlamp), open_=EDGE); P2(LOW, tlamp.buffer(-.003), BLINK, AMBER, flat=1 / 12, off=.003, r=.006, depth=.03, ro=.18, h=.045); P2(LOW, tlamp, GEN, BLK, off=-.024, r=0, depth=0, lod=1)
    et = SH[2][k][:, [0, 2]]; zs = np.linspace(et[-1][1] + .012, cowl(.73) + .0, 14); P2(HOOD, Polygon([*et, *[(SHUT(t) + G, t) for t in zs], (.79, -.700)]).buffer(0), open_=EDGET)
    # bumper corners in bare metal
    b = BF.inv(BFE([(.640, .6)]))[0, 0]; P2(BF, poly((b, .575), (b, .698), (-1.795, .698), (-1.795, .575), (-1.85, .520), (b + .07, .505), r=.012), ALLOY, SILVER, off=.024 + .008 * l, r=.018, depth=.045, h=.05, eh=.022, me=.45, ro=.38)
    b = BR.inv(BRE([(.560, .6)]))[0, 0]; P2(BR, poly((1.835, .515), (1.835, .690), (b, .690), (b, .565), (b - .05, .500), r=.014), ALLOY, SILVER, off=.012 + .010 * l, r=.014, depth=.09, h=.05, eh=.022, me=.45, ro=.38)
    # mirror: a tall housing on a stalk
    c = V(.982, 1.335, -.455); m.loft([(c[2] - .062, c[1], .045, .062, 4, c[0]), (c[2] - .054, c[1], .066, .090, 5, c[0]), (c[2] - .030, c[1], .080, .106, 6, c[0]), (c[2] + .046, c[1], .083, .109, 6, c[0])], ALLOY, SILVER, n=[25, 13, 9][l], me=.35, ro=.35)
    if l < 2: m.tube([(.86, 1.165, -.47), (.915, 1.185, -.468), (.945, 1.235, -.460)], [.030, .024, .022], ALLOY, SILVER, me=.35, ro=.35, round_=.03); m.box((.868, 1.150, -.47), (.022, .040, .055), GEN, BLK, b=.012); m.box(c + V(0, 0, .044), (.075, .101, .004), GEN, BLK, b=.003, ro=.4)
    q = [c + V(a * .069, b_ * .094, .0512) for a, b_ in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; m.quad(q, MIRROR, (.8, .82, .84), n=(0, 0, 1), me=1, ro=.03)
    # door handle (front door only), step rail, inner shell
    if l < 2:
        h = DOOR([(.185, 1.105), (.355, 1.107)]); m.tube([h[1] + (-.004, 0, 0), h[1] + (.030, 0, -.012), h[0] + (.032, 0, .012), h[0] + (-.004, 0, 0)], [.015, .013, .013, .015], ALLOY, SILVER, me=.5, ro=.3, round_=.018); m.box(h[1] + (.008, -.0, .0), (.010, .020, .020), ALLOY, SILVER, b=.006, me=.5, ro=.3)
    m.box((.80, .405, -.015), (.075, .060, .87), GEN, BLK, b=[.02, 0, 0][l], ro=.8); l < 2 and m.tube([(.78, .40, -.80), (.905, .365, -.70), (.915, .36, -.55), (.915, .36, .52), (.905, .365, .66), (.78, .40, .76)], .028, GEN, BLK, round_=.05, ro=.5)
    if l < 2:
        W3 = unary_union([wf.buffer(-.004), wr.buffer(-.004), qw.buffer(-.028)]); s_ = poly((-.700, .46), (-.690, 1.21), (-.590, BELT), (-.335, 1.61), *[(u, v + .02) for u, v in GU if u > -.33], *tg(ys(YE, .60, 8), .0)).difference(cut).difference(W3); P2(DOOR, s_, GEN | IN, TRIM, off=-.034, r=0, depth=0, h=.12, eh=.06, ro=.9)
        P2(CAB, ap.buffer(-.003), GEN | IN, TRIM, off=-.030, r=0, depth=0, h=.09, ro=.9)
def centre(m):                                         # everything that crosses the middle, and both ends
    l = m.l; P2 = m.panel2; K = dict(ro=.62); mir = lambda p: [*p, *[(-x, y) for x, y in p[::-1]]]
    # bonnet: the top, its front lip, the slot in front of the raised middle
    k = SH[2][:, 0] < SHUT(-1.98) - G + .001; et = SH[2][k]; et = et[:-1] if abs(et[-1][0]) < 1e-3 else et; xs = np.linspace(SHUT(-.75) - G, 0, 9)[:-1]; rt = [(SHUT(t) - G, t) for t in np.linspace(cowl(.72), et[0][2] + .02, 14)]; fe = np.concatenate([et, et[::-1] * [-1, 1, 1]])
    top = Polygon([(0, cowl(0)), *[(x, cowl(x)) for x in xs[::-1]], *rt, *(fe[:, [0, 2]] + [0, G]), *[(-x, z) for x, z in rt[::-1]], *[(-x, cowl(x)) for x in xs]]); slot = rnd(poly((-.335, -1.862), (.335, -1.862), (.352, -1.806), (-.352, -1.806)), .006)
    P2(HOOD, top.buffer(0).difference(slot) if l < 1 else top.buffer(0), open_=NONE, extra=np.array([(s * (BW(z) + d), z) for s in (-1, 1) for z in np.arange(-1.80, -.78, [.05, .16, 1][l]) for d in (-.030, .005, .040)])); P2(HOOD, slot, GEN, BLK, off=[-.012, .007, .010][l], r=0, depth=0, ro=.8)
    # front panel, bezel, grille, lamps
    st = lambda h, w, y=.957: LineString([(-w + h, y), (w - h, y)]).buffer(h, quad_segs=[10, 5, 3][l]); bz = st(.136, .672); fp = Polygon([(.668 - G, .795), *(fe[:, :2] - [0, .003]), (-.668 + G, .795)]).buffer(0); P2(FR, fp.difference(st(.125, .655)), off=[0, -.012, -.02][l], open_=NONE, eh=.045)
    gr = rnd(rect(-.385, .872, .385, 1.040), .022); L = [Point(s * .536, .957).buffer(.107, quad_segs=[9, 5, 2][l]) for s in (-1, 1)]; P2(FR, bz.difference(unary_union([gr, *L])) if l < 2 else bz, ALLOY, SILVER, off=[.016, .020, .028][l], r=.012, depth=.055, h=.055, eh=.04, me=.45, ro=.38)
    for s, c in zip((-1, 1), L):
        P2(FR, c.buffer(-.030) if l < 2 else c, HEAD, (.72, .74, .78), off=-.040 if l < 2 else .046, r=0, depth=0, me=.3, ro=.14, h=.04); P2(FR, c.buffer(-.001), LENS, (.8, .8, .8), off=.002, r=.006, depth=.01, h=.05, ro=.04, lod=1)
        if l < 2:
            n = [18, 10][l]; a = np.linspace(0, 2 * pi, n + 1); f = lambda r, o: FR.lift(np.stack([s * .536 + r * np.cos(a), .957 + r * np.sin(a)], 1), o)[0]; m.grid(np.array([f(.076, -.044), f(.094, -.022), f(.109, .004)]), ALLOY, (.62, .63, .66), out=np.tile([s * .536, .957, -9], (3, 1)), flat=True, me=.35, ro=.2)
            if l == 0: P2(FR, Point(s * .536, .957).buffer(.017), CHROME, (.6, .6, .62), off=-.024, r=.006, depth=.016, me=1, ro=.12, eh=.02)
    P2(FR, gr.buffer(.006), GEN, (.010, .010, .011), off=-.030 if l < 2 else .046, r=0, depth=0, ro=.7); dia = lambda g, d, k: [LineString([(x, 0), (x + s * 2 * k, 2)]).intersection(g) for s in (-1, 1) for x in np.arange(-6, 6, d)]
    if l == 0: m.ribbon(FR, dia(gr.buffer(.004), .040, 1.7), .0055, .005, -.018, col=(.034, .034, .036), ro=.45)
    if l < 2: m.ribbon(FR, [LineString([(s * .392, .826), (s * .392, 1.088)]) for s in (-1, 1)], .006, -.002, .0165, GEN, (.12, .12, .13)) if l == 0 else None; [P2(FR, g, ALLOY, (.66, .67, .69), off=.002, r=.0018 if l == 0 else 0, depth=.018, me=.7, ro=.25, h=.05, eh=.05) for g in word('TOYOTA', 0, .957 - .029, .058, .86, .20, -1)]
    # bumper: black, a mesh slot, the skid plate in bare metal
    sl = rnd(rect(-.470, .598, .470, .692), .016); q = Polygon([(BF.ux(0, -1), .800), (-1.80, .800), (-1.775, .770), (-1.772, .530), (-1.84, .490), (BF.F + .35, .450), (BF.F, .432), (BF.ux(0, -1), .432)]); hs = Polygon([(BF.ux(x, -1), y) for x, y in ((0, .598), (0, .692), (.470, .692), (.470, .598))]) if l < 2 else Point(9, 9).buffer(.1)
    for m.flip in (False, True): P2(BF, q.buffer(-.018).buffer(.018).difference(hs).union(Polygon([(BF.ux(0, -1), .74), (BF.ux(.1, -1), .74), (BF.ux(.1, -1), .80), (BF.ux(0, -1), .80)])).union(Polygon([(BF.ux(0, -1), .432), (BF.ux(.1, -1), .432), (BF.ux(.1, -1), .5), (BF.ux(0, -1), .5)])), GEN, CLAD, r=.020, depth=.17, h=.07, eh=.034, open_=LineString([(BF.ux(0, -1), 0), (BF.ux(0, -1), 2)]), **K)
    m.flip = False; P2(BFE, sl.buffer(.01), GEN, (.010, .010, .011), off=-.040 if l < 2 else .004, r=0, depth=0, ro=.8)
    if l == 0: m.ribbon(BFE, dia(sl.buffer(.008), .042, 1.7), .0055, .005, -.026, col=(.034, .034, .036), ro=.45)
    P2(BFE, poly((-.472, .588), (.472, .588), (.470, .432), (-.470, .432), r=.012).difference(unary_union([poly((a - .045, .43), (a - .033, .475), (a + .033, .475), (a + .045, .43)) for a in (-.27, 0, .27)]) if l < 2 else Point(9, 9).buffer(.1)), ALLOY, SILVER, off=[.008, .020, .012][l], r=.010, depth=.03, h=.09, eh=.04, me=.45, ro=.38)
    m.box((0, .392, -1.98), (.62, .035, .16), GEN, BLK, b=.03, ro=.8); pl = lambda D, x, y, off: m.quad([q for q in D.lift([(x - .152, y - .076), (x + .152, y - .076), (x + .152, y + .076), (x - .152, y + .076)], off)[0]], PLATE, (.8, .8, .8))
    w = BFE([(0, .60)])[0, 2] - .020; m.quad([(.152, .540, w), (-.152, .540, w), (-.152, .692, w), (.152, .692, w)], PLATE, (.8, .8, .8), n=(0, 0, -1)); m.box((0, .616, w + .010), (.158, .082, .007), GEN, BLK, b=.003)
    if l < 1: [m.tube([(s * .40, .375, -2.02), (s * .40, .368, -2.165), (s * .455, .366, -2.19), (s * .51, .368, -2.165), (s * .51, .375, -2.02)], .011, GEN, BLK, round_=.04, ro=.5) for s in (-1, 1)]
    # windscreen, its black edge, the cowl and three wipers
    wo = Polygon(mir([(.700, 1.205), (.694, 1.235), (.655, 1.42), (.606, 1.618)])); wi = rnd(Polygon(mir([(.662, 1.252), (.627, 1.42), (.576, 1.592)])), .02)
    P2(RC2, wo.difference(wi), GEN, (.010, .010, .011), off=-.006, r=0, depth=.012, ro=.38); P2(RC2, wi.buffer(.003), GLASS, (.5, .5, .5), off=-.007, r=0, depth=0, h=.12, ro=.03)
    c = [(x, 1.228 - .040 * (abs(x) / .7) ** 2, cowl(x)) for x in np.linspace(-.76, .76, [17, 9, 5][l])]; m.grid(np.array([np.array(c) + (0, -.010, -.03), np.array(c) + (0, -.008, .06)]), GEN, BLK, out=np.tile([0, -5, -.7], (2, 1)), ro=.8)
    if l < 2:
        b_ = np.array([HOOD([(x, -.83)])[0] - (0, .007, 0) for x in np.linspace(-SHUT(-.83) + G, SHUT(-.83) - G, 9)]); m.grid(np.array([b_ * (1, 0, 1) + (0, .55, 0), b_]), GEN, BLK, out=np.tile([0, .8, 0], (2, 1)), ro=.95)      # the wall behind the engine: from the seat it closes the gap under the cut bonnet
        for x0, dx in ((-.46, .37), (-.05, .37), (.36, .33)):
            f = lambda x, y, o: RC2.lift([(x, y)], o)[0][0]; a, b, c_ = f(x0, 1.232, .012), f(x0 + dx * .55, 1.262, .030), f(x0 + dx, 1.262, .024) ; m.rod(a - (0, .012, 0), a + (0, .014, 0), .014, col=BLK); m.tube([a, b], [.008, .005], col=BLK, ro=.45); m.tube([f(x0 + dx * .55 - .22, 1.250, .012), f(x0 + dx * .55, 1.268, .018), f(x0 + dx * .55 + .22, 1.262, .012)], .0055, col=BLK, ro=.6)
    # roof: a white cap over the windscreen, the side seam and the tailgate
    fr_ = RC2(np.array([(x, 1.627) for x in np.linspace(0, .605, 9)[1:]])); gu = DOOR(GU + [0, G]); re_ = RE(np.array([(float(XT(y)) + .006, y) for y in np.linspace(YE + .004, 1.590, 4)] + [(x, 1.612 - .010 * (x / .57) ** 2) for x in np.linspace(.565, 0, 9)[:-1]])); q = ROOF.inv(np.concatenate([fr_, gu[1:-1], re_])); q = np.array([(0, ROOF.inv(RC2([(0, 1.627)]))[0, 1]), *q, (0, ROOF.inv(RE([(0, 1.612)]))[0, 1])]); g = Polygon([*q, *[(-u, v) for u, v in q[1:-1][::-1]]]).buffer(0)
    P2(ROOF, g, ALLOY, WHITE, me=0, ro=.40, depth=.02, h=.075)
    if l < 2: P2(ROOF, g.buffer(-.01), GEN | IN, (.13, .13, .13), off=-.032, r=0, depth=0, h=.16, eh=.08, ro=.95)
    if l == 0: [m.ribbon(ROOF, [LineString([(s * .455, -.10), (s * .455, 1.52)])], .016, .003, .0, GEN, (.30, .30, .29)) for s in (-1, 1)]
    # tailgate: paint, black foot, one sheet of glass, high brake lamp, spare wheel
    ed = lambda a, b, n, d=.006: [(float(XT(y)) - d, y) for y in np.linspace(a, b, n)]; wl = 1.252; tp = Polygon(mir([(float(XT(CL)) - .006, CL + G), *ed(CL + .04, wl - .008, 7), (.44, wl - .006), (.33, wl + .026)])); tp = tp.buffer(-.012).buffer(.012, quad_segs=3); P2(RE, tp)
    P2(RE, poly(*mir([(.694, .60), *ed(.64, CL - G, 4)]), r=.01), GEN, CLAD, off=-.006, **K); gl = Polygon(mir([(.33, wl + .036), (.44, wl + .004), *ed(wl + .002, 1.602, 8)])); gi = Polygon(mir([(.35, wl + .068), (.45, wl + .038), *ed(wl + .034, 1.535, 6, .046)])); gi = rnd(gi, .02)
    P2(RE, gl.difference(gi) if l < 2 else gl, GEN, (.010, .010, .011), off=-.002, r=.004, ro=.30); P2(RE, gi.buffer(.003), GLASS, (.5, .5, .5), off=-.004, r=0, depth=0, h=.12, ro=.03, lod=1)
    P2(RE, poly(*mir([(.520, 1.556), (.512, 1.600)]), r=.012), GEN, (.012, .012, .013), off=.020, r=.010, depth=.03, ro=.2, lod=1); P2(RE, rnd(rect(-.115, 1.566, .115, 1.592), .006), TAIL, RED, flat=.5625, off=.024 if l < 2 else .006, r=.003, depth=.008, me=1, ro=.16)
    if l < 2: P2(RE, Polygon(mir([(.68, .62), *ed(.7, 1.24, 6, .02), (.44, wl), (.33, wl + .03)])), GEN | IN, TRIM, off=-.034, r=0, depth=0, h=.16, ro=.9)
    sx, sy = -.105, .972; sz = RE([(sx, sy)])[0, 2]; m.box((sx, sy, sz + .080), (.10, .10, .092), GEN, BLK, b=.02); tyre(m, V(sx, sy, sz + .160 + .1325), spare=True)
    if l < 2:
        for y in (1.215, .985): m.box((-.700, y, RE([(-.70, y)])[0, 2] + .012), (.030, .052 if y > 1.1 else .035, .022), GEN, BLK, b=.010, ro=.5)
        m.tube([RE.lift([(.30, 1.268)], .015)[0][0], RE.lift([(.12, 1.30)], .024)[0][0], RE.lift([(-.10, 1.285)], .018)[0][0]], .006, col=BLK, ro=.5); m.box(RE.lift([(.30, 1.262)], .016)[0][0], (.034, .016, .018), GEN, BLK, b=.008); m.box(RE([(.655, 1.055)])[0] + (0, 0, .004), (.012, .012, .008), CHROME, STL_, b=.004, me=1, ro=.2)
        f = word('FJ', .385, .967, .040, .95, .16, 1, .24) + word('CRUISER', .505, .968, .021, 1.0, .22, 1, .22); [P2(RE, g, ALLOY, SILVER, off=.001, r=0, depth=.005, h=.05, eh=.05, me=.6, ro=.35, lod=0) for i, g in enumerate(f)]
    x, y = .455, .762; w = RE([(x, y)])[0, 2] + .016; m.quad([(x - .152, y - .076, w), (x + .152, y - .076, w), (x + .152, y + .076, w), (x - .152, y + .076, w)], PLATE, (.8, .8, .8), n=(0, 0, 1)); m.box((x, y, w - .010), (.158, .082, .007), GEN, BLK, b=.003); l < 2 and m.box((x, y + .096, w + .004), (.09, .014, .022), GEN, BLK, b=.006)
    # rear bumper: a step with a deep black tread
    q = Polygon([(BR.ux(0, 1), .625), (1.80, .625), (1.80, .52), (1.90, .475), (BR.ux(.4, 1), .462), (BR.ux(0, 1), .462)]); xo = LineString([(BR.ux(0, 1), 0), (BR.ux(0, 1), 2)])
    for m.flip in (False, True): P2(BR, q, GEN, CLAD, r=.020, depth=.27, h=.07, eh=.034, open_=xo, **K); P2(BR, rnd(Polygon([(BR.ux(x, 1), y) for x, y in ((.36, .515), (.50, .515), (.50, .565), (.36, .565))]), .008), GEN, (.33, .012, .010), off=.003, r=.003, depth=.006, ro=.2, lod=1)
    m.flip = False
    if l < 2: m.box((0, .455, 2.10), (.055, .038, .10), GEN, BLK, b=.008); m.tube([(.42, .43, 1.75), (.47, .425, 2.02), (.52, .42, 2.17)], .030, CHROME, STL_, me=.9, ro=.3)
    if l == 0: [m.box((q_ * .10, .628, 2.115), (.035, .003, .045), GEN, BLK, b=.002, ro=.8) for q_ in range(-4, 5)]
STL_ = (.42, .42, .43)
# ---------------------------------------------------------------- wheels
def tyre(m, c, i=None, spare=False):                   # 265/70R17 on a six-spoke alloy; turned round the axle at c.  The spare lies with its axle along the car
    l = m.l; s = 1. if spare else np.sign(c[0]); hw, rr = .1325, .2240; seg = [36, 16, 9][l]; i0 = len(m.T); o = V(0, 0, 0); Rc = RT - (.0105 if l == 0 else .001); kt = GEN if spare else TYRE; h = Rc - rr
    prof = [(-hw * .78, rr + .002), (-hw * .94, rr + .014), (-hw, rr + h * .45), (-hw * .97, rr + h * .78), (-hw * .86, Rc - .012), (-hw * .70, Rc - .002), (hw * .70, Rc - .002), (hw * .86, Rc - .012), (hw * .97, rr + h * .78), (hw, rr + h * .45), (hw * .94, rr + .014), (hw * .78, rr + .002)]
    prof = prof if l == 0 else [prof[j] for j in ((0, 2, 4, 7, 9, 11) if l == 1 else (0, 4, 7, 11))]
    if l == 0: m.lathe(prof[:5], o, kt, BLK, seg, ro=.86); m.lathe(prof[4:8], o, GEN, (.013, .013, .014), seg, ro=.92); m.lathe(prof[7:], o, kt, BLK, seg, ro=.86)
    else: m.lathe(prof, o, kt, BLK, seg, ro=.88)
    if l == 0:                                         # tread blocks: two staggered middle rows, two of shoulder lugs that reach down the side
        N = 27
        for q in range(N):
            for x, wx, lz, dz, tw, dr in ((-.030, .025, .0245, .0, .45, 0), (.030, .025, .0245, .5, .45, 0), (-.079, .020, .027, .45, -.30, 0), (.079, .020, .027, .95, -.30, 0), (-.112, .017, .0255, .1, 0, 1), (.112, .017, .0255, .6, 0, 1)):
                a = (q + dz) / N * 2 * pi; er, et, ex = V(0, math.cos(a), math.sin(a)), V(0, -math.sin(a), math.cos(a)), V(1, 0, 0); ct, st = math.cos(tw), math.sin(tw); u, v, w = ex * ct + et * st, et * ct - ex * st, er
                if dr: t = .50 * np.sign(x); u, w = u * math.cos(t) - er * math.sin(t), er * math.cos(t) + u * math.sin(t)
                b = ex * x + er * (Rc - (.0145 if dr else .003)); H = .0165 if dr else RT - Rc + .003; T0 = [b + u * i_ * wx * 1.06 + v * j_ * lz * 1.05 for i_, j_ in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; T1 = [b + w * H + u * i_ * wx * .94 + v * j_ * lz * .92 for i_, j_ in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; m.quad(T1, GEN, BLK, n=w, ro=.88)
                for j in ([0, 1, 2, 3] if not dr else [0, 2, 1 if x > 0 else 3]): e = (j + 1) % 4; m.quad([T0[j], T0[e], T1[e], T1[j]], GEN, BLK, n=(T0[j] + T0[e]) / 2 - b, ro=.9)
    # rim: a lip, a barrel, and a face with six windows between broad spokes
    xo = s * hw * .80; face = s * .062; A = dict(me=.6, ro=.34); m.lathe([(xo, rr + .004), (xo + s * .006, rr - .006), (xo - s * .004, rr - .016), (xo - s * .030, rr - .024), (face - s * .03, rr - .028)][::[1, 2, 4][l]], o, ALLOY, RIM, seg, **A)
    l < 2 and m.lathe([(face - s * .03, rr - .028), (-xo, rr + .004)], o, ALLOY, (.16, .16, .17), seg, me=.5, ro=.5)
    cone = P1((0, .010), (.05, .012), (.10, .016), (.15, .010), (.19, .006), (.215, .016))
    if l < 2:
        sp = lambda r0, r1, w0, w1, a: affinity.rotate(Polygon([(r0, -w0), (r1, -w1), (r1, w1), (r0, w0)]), a, origin=(0, 0)); disc = Point(0, 0).buffer(rr - .018, quad_segs=[8, 3][l]); wn = []
        for q in range(6): a = q * 60 + 30; wn.append(sp(.088, .182, .012, .056, a).intersection(Point(0, 0).buffer(.181, quad_segs=9)).buffer(-.008).buffer(.008, quad_segs=2) if l == 0 else sp(.092, .176, .014, .052, a))
        D = Fn(lambda u, v: (face + s * cone(np.hypot(u, v)), u, v), (s, 0, 0)); m.panel2(D, disc.difference(unary_union(wn)), ALLOY, RIM, r=.004, depth=.030, h=.09, eh=.055, rim=dict(col=(.30, .31, .32)), **A)
        m.lathe([(face + s * .040, .002), (face + s * .039, .030), (face + s * .034, .037), (face + s * .012, .040)][::[1, 3][l]], o, ALLOY, (.40, .41, .42), [16, 8][l], **A)
        if l == 0: [m.rod(p_, p_ + V(s * .014, 0, 0), .0095, k=CHROME, col=STL_, seg=6, me=1, ro=.25) for a in range(6) for p_ in [V(face + s * .010, .064 * math.cos(a * pi / 3), .064 * math.sin(a * pi / 3))]]
        if not spare: m.lathe([(face - s * .055, .02), (face - s * .055, .160), (face - s * .075, .160)], o, DISC, (.40, .39, .38), [20, 10][l], me=.9, ro=.34)
        else: m.lathe([(face - s * .06, .001), (face - s * .06, rr - .02)], o, GEN, BLK, [20, 12][l], ro=.9)
    else:
        m.lathe([(face + s * .02, .002), (face, rr - .02)], o, ALLOY, tuple(v * .62 for v in RIM), 9, me=.5, ro=.4)
    if not spare: m.lathe([(-xo * .5, .02), (-xo * .5, rr - .01)], o, GEN, BLK, [16, 8, 5][l], ro=.95)
    for j in range(i0, len(m.T)):
        t = m.T[j]; p, n = t[0], t[1]
        if spare: R = np.array([[0, 0, -1], [0, 1, 0], [1, 0, 0]], float); p, n = p @ R.T, n @ R.T      # axle x -> z
        m.T[j] = (p + c, n, t[2], *t[3:7], i + 1 if i is not None else t[7])
    if i is not None and l < 2: m.part = 120 + i; m.box(c + V(face - s * .062, .055, .118 * (1 if c[2] < 0 else -1)), (.032, .070, .036), GEN, (.10, .10, .10), b=.012, me=.4, ro=.5); m.part = 0
# ---------------------------------------------------------------- inside and underneath
def seat(m, x, z, w=.25, back=.62, head=True):
    l = m.l; o = dict(k=GEN | IN, ro=.9); a, c = (.020, .022, .025), (.034, .036, .040); m.loft([(z - .27, .79, w * .80, .050, 3.4, x), (z - .22, .80, w * .98, .078, 3.6, x), (z + .10, .785, w, .080, 3.6, x), (z + .26, .78, w * .9, .07, 3.4, x)], col=a, **o); l == 0 and m.loft([(z - .24, .835, w * .55, .040, 3.4, x), (z + .16, .822, w * .58, .045, 3.4, x)], col=c, **o); t = np.linspace(0, 2 * pi, [17, 9, 7][l])
    f = lambda W, D, dz, ys: np.array([[(x + W * q * np.sign(math.cos(i)) * abs(math.cos(i)) ** .5, y, z + .20 + (y - .82) * .30 + dz + D * d * np.sign(math.sin(i)) * abs(math.sin(i)) ** .6) for i in t] for y, q, d in ys]); m.grid(f(w, .07, 0, [(.78, .85, .9), (.86, 1, 1), (1.05, 1.0, 1), (.82 + back * .80, .92, .85), (.82 + back * .97, .72, .6), (.82 + back, .3, .3)]), GEN | IN, a, closed=True, ro=.9); l == 0 and m.grid(f(w * .56, .03, -.055, [(.84, .9, .8), (.9, 1, 1), (.82 + back * .75, .95, .9), (.82 + back * .85, .6, .5)]), GEN | IN, c, closed=True, ro=.9)
    if head: y = .82 + back; m.loft([(z + .345, y + .115, .125, .075, 3, x), (z + .385, y + .120, .150, .100, 3, x), (z + .445, y + .120, .140, .090, 3, x), (z + .465, y + .118, .10, .06, 3, x)], col=a, **o); l == 0 and [m.rod((x + s * .05, y - .03, z + .375), (x + s * .05, y + .05, z + .395), .006, k=GEN | IN, col=STL_, me=.8, ro=.3) for s in (-1, 1)]
def inside(m):
    l = m.l; o = dict(k=GEN | IN, ro=.9)
    if l == 2: m.box((0, .95, .55), (.62, .30, .95), GEN, BLK); return      # far away: something dark behind the glass
    m.box((0, .560, .62), (.76, .03, 1.33), GEN | IN, BLK, ro=.95); m.quad([(-.74, .5, -.69), (.74, .5, -.69), (.72, 1.20, -.70), (-.72, 1.20, -.70)], GEN | IN, BLK, n=(0, 0, 1))
    for s in (-1, 1): m.box((s * .585, .84, 1.36), (.075, .26, .50), GEN | IN, TRIM, b=[.05, 0][l], ro=.9); seat(m, s * .37, .10)
    [seat(m, x, .92, .27, .52, False) for x in (-.27, .27)] if l == 0 else (m.box((0, .80, .88), (.53, .07, .24), GEN | IN, (.03, .03, .032)), m.box((0, 1.08, 1.16), (.53, .25, .06), GEN | IN, (.03, .03, .032))); m.box((0, .72, -.16), (.115, .11, .48), GEN | IN, TRIM, b=.03, ro=.85)
    # the dash: a boxy top, a flat face in the body colour with the radio and three big knobs, vents, a grab bar
    m.loft([(-.74, 1.155, .70, .050, 6), (-.60, 1.160, .70, .062, 6), (-.47, 1.145, .69, .060, 6), (-.44, 1.120, .68, .035, 6)], col=(.035, .035, .036), **o); m.box((0, .93, -.56), (.69, .19, .11), GEN | IN, TRIM, b=.03, ro=.85); m.box((0, 1.00, -.440), (.150, .160, .022), PAINT | IN, BLK, b=.012); m.box((.40, 1.02, -.438), (.215, .085, .020), PAINT | IN, BLK, b=.010)
    if l: return
    m.box((0, 1.055, -.415), (.100, .055, .006), GEN | IN, (.010, .011, .013), b=.003, ro=.2); [m.rod((x, .905, -.418), (x, .905, -.392), .029, k=GEN | IN, col=(.03, .03, .03), ro=.5) for x in (-.085, 0, .085)]
    [m.box((x, 1.185, -.445), (.052, .030, .012), GEN | IN, BLK, b=.006, ro=.5) for x in (-.62, -.07, .07, .62)]; m.box((-.37, 1.165, -.435), (.165, .058, .035), GEN | IN, BLK, b=.02); [m.rod((x, 1.165, -.402), (x, 1.165, -.398), .042, k=GEN | IN, col=(.32, .32, .33), ro=.4) for x in (-.425, -.315)]
    c, t = V(-.37, 1.085, -.285), .42; X, U, ax = V(1, 0, 0), V(0, math.cos(t), -math.sin(t)), V(0, math.sin(t), math.cos(t)); m.rod(c - ax * .02, c - ax * .22, .030, k=GEN | IN, col=BLK); m.tube([c + .185 * (X * math.cos(a) + U * math.sin(a)) for a in np.linspace(0, 2 * pi, [29, 15][l])], .0155, GEN | IN, BLK, seg=[8, 5][l], cap=False, ro=.7); m.rod(c - ax * .03, c + ax * .012, .058, k=GEN | IN, col=BLK, ro=.6)
    for a in (.0, pi, 1.5 * pi - .35, 1.5 * pi + .35): m.rod(c - ax * .006, c + .18 * (X * math.cos(a) + U * math.sin(a)), [.018, .011], k=GEN | IN, col=(.25, .25, .26), me=.4, ro=.4)
    m.rod((0, .82, -.27), (0, .965, -.235), .010, k=GEN | IN, col=STL_, me=.8, ro=.3); m.box((0, .985, -.232), (.024, .034, .024), GEN | IN, BLK, b=.012); m.box((0, 1.585, -.38), (.115, .032, .012), GEN | IN, BLK, b=.008, ro=.5)
def under(m):
    l = m.l; b = lambda c, h, **o: m.box(c, h, GEN, BLK, ro=.9, **o); b((0, .435, .0), (.80, .040, .86)); b((0, .440, .05), (.51, .045, 2.02)); b((0, .47, 1.93), (.84, .05, .13)); b((0, .47, -1.90), (.76, .06, .12))
    if l: m.rod((-.72, RT, ZW), (.72, RT, ZW), .045, col=BLK, seg=6)
    if l: return
    for s in (-1, 1): b((s * .42, .375, .1), (.040, .045, 1.95)); m.tube([(s * .30, .36, -ZW), (s * .70, .33, -ZW - .02)], .020, col=BLK); m.tube([(s * .28, .33, -ZW + .22), (s * .72, .30, -ZW), (s * .28, .33, -ZW - .20)], .022, col=BLK, round_=.05); m.rod((s * .62, .33, -ZW + .04), (s * .54, .84, -ZW + .05), .030, col=(.10, .10, .11)); m.rod((s * .55, .36, ZW + .10), (s * .50, .82, ZW - .05), .026, col=(.10, .10, .11)); m.rod((s * .58, .42, ZW), (s * .58, .62, ZW), .060, col=BLK)
    m.rod((-.72, RT, ZW), (.72, RT, ZW), .042, col=BLK); m.lathe([(-.13, .03), (-.08, .11), (.06, .135), (.13, .06), (.16, .03)], V(.04, RT - .01, ZW), GEN, BLK, [16, 8][l], ro=.7); m.rod((.04, .37, ZW - .1), (.02, .37, -.35), .030, col=BLK); b((-.22, .345, .55), (.17, .055, .34), b=.02); b((.10, .345, -.55), (.17, .05, .38), b=.03); m.tube([(.30, .35, -.4), (.30, .335, .55), (.34, .42, 1.05), (.42, .44, 1.5), (.42, .43, 1.76)], .028, col=(.16, .15, .14), me=.6, ro=.5, round_=.1); m.loft([(.62, .335, .10, .055, 2.6, .30), (1.0, .345, .10, .055, 2.6, .31)], col=(.16, .15, .14), me=.5, ro=.5)
    m.panel(lambda u, v: V((u - .5) * 1.0, .345 + .085 * (1 - v) ** 2, -2.02 + .55 * v), 3, 5, GEN, (.20, .20, .21), out=V(0, 3, -1.8), me=.5, ro=.5)
def rack(m):
    l = m.l; o = dict(col=BLK, ro=.42)
    for s in (-1, 1):
        m.tube([(s * .53, 1.712, -.13), (s * .565, 1.80, .09), (s * .575, 1.868, .36), (s * .580, 1.878, .90), (s * .575, 1.862, 1.36), (s * .565, 1.80, 1.56), (s * .55, 1.728, 1.585)], .0165, round_=.09, seg=[8, 4, 3][l], **o)
        if l < 1: m.tube([(s * .575, 1.845, .24), (s * .572, 1.792, .40), (s * .575, 1.795, .92), (s * .570, 1.780, 1.555)], .013, round_=.05, seg=[8, 5][l], **o); [m.rod((s * .574, 1.79, z), (s * .578, 1.872, z), .009, **o) for z in (.55, .80, 1.05, 1.30)]; [m.box((s * .545, 1.752, z), (.022, .040, .035), GEN, BLK, b=.01, ro=.5) for z in (.42, 1.02, 1.50)]
    if l < 2: [m.tube([(-.572, 1.800, z), (-.40, 1.834, z), (.40, 1.834, z), (.572, 1.800, z)], .011, seg=[7, 4][l], **o) for z in (.42, .72, 1.02, 1.28, 1.52)]
WHEELS = [(-.800, -ZW), (.800, -ZW), (-.800, ZW), (.800, ZW)]; EYE = [-.37, 1.50, .06]
def fj(l):
    m = Mesh(l)
    for m.flip in (False, True): body(m)
    m.flip = False; centre(m)
    for i, (x, z) in enumerate(WHEELS): tyre(m, V(x, RT, z), i)
    inside(m); under(m); rack(m)
    if l == 0:
        c = DOOR([(1.60, 1.055)])[0]; m.flip = True; m.panel2(DOOR, Point(1.355, 1.055).buffer(.082, quad_segs=10), PAINT, off=.0035, r=.003, depth=.004, h=.05); m.flip = False
        from build_cars import person
        for p, n, col in person(EYE, [0, 1.085, -.285]): m.tri(p, n, np.zeros((len(p), 3, 2)), GEN | IN, col, ro=.8, part=110)
    return m
def write(name='fj', make=fj, head=None):         # build_c10.py writes with this too: `head` replaces entries of the file's header
    recs, spans, base = [], [], 0
    for l in range(3):
        m = make(l); rows = []
        for p, n, uv, k, col, me, ro, part in m.T: q = np.zeros((len(p) * 3, 15)); q[:, :3] = p.reshape(-1, 3); q[:, 3:6] = unit(n.reshape(-1, 3)); q[:, 6:8] = uv.reshape(-1, 2); q[:, 8] = k; q[:, 9:12] = l2s(np.array(col, float)); q[:, 12] = me; q[:, 13] = ro; q[:, 14] = part; rows.append(q)
        Q = np.concatenate(rows); see = np.isin(Q[:, 8].astype(int) % 16, [GLASS, LENS])
        if l == 0: S = np.abs(Q[:, :3]).max() / 32767; b = Q[Q[:, 14] < 100]; lo, hi = b[:, :3].min(0), b[:, :3].max(0)
        out = []
        for w in (~see, see):
            q = Q[w]; r = np.zeros(len(q), [('p', '<i2', 3), ('pt', 'u1'), ('k', 'u1'), ('n', 'i1', 3), ('m', 'u1'), ('c', 'u1', 3), ('r', 'u1'), ('uv', '<u2', 2)]); r['p'] = np.round(q[:, :3] / S); r['pt'] = q[:, 14]; r['k'] = q[:, 8]; r['n'] = np.round(q[:, 3:6] * 127); r['m'] = q[:, 12] * 255; r['c'] = np.round(q[:, 9:12].clip(0, 1) * 255); r['r'] = q[:, 13] * 255; keep = np.isin(q[:, 8].astype(int) % 16, [HEAD, TAIL, BLINK, REV, LENS, PLATE]); r['uv'] = np.where(keep[:, None], q[:, 6:8].clip(0, 1) * 65535, 0)
            u, inv = np.unique(np.frombuffer(r.tobytes(), 'V20'), return_inverse=True); T = inv.ravel().reshape(-1, 3); T = T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])]; recs.append(u.tobytes()); out.append((base + T.ravel()).astype('<u4')); base += len(u)
        spans.append(out)
    lods, at = [], 0
    for q in spans: lods.append([[at, len(q[0])], [at + len(q[0]), len(q[1])], [0, 0]]); at += len(q[0]) + len(q[1])
    I = np.concatenate([x for q in spans for x in q]); f3 = lambda a: [round(float(v), 3) for v in a]; tl = RE([(.80, 1.07)])[0]
    h = dict(n=name, s=S, nv=base, ni=len(I), lods=lods, wheels=[[x, RT, z, RT, .265] for x, z in WHEELS], lo=[f3(lo)[0], 0., f3(lo)[2]], hi=f3(hi), tex=False, ground=[.945, -2.235, 2.30], ws=[-.760, 1.290, -.455, 1.615, .690], eye=EYE, mir=[[s * .982, 1.335, -.403, .069, .094] for s in (-1, 1)], lamp=dict(h=[[s * .536, .957, -2.06, .095] for s in (-1, 1)], t=[[s * .83, 1.07, 1.86, .06] for s in (-1, 1)], r=[[s * .74, 1.07, 1.95, .035] for s in (-1, 1)]))
    h.update(head or {})
    j = json.dumps(h, default=float).encode(); j += b' ' * (-(len(j) + 4) % 4); f = f'{APP}/cars/{name}.bin'; open(f, 'wb').write(gzip.compress(len(j).to_bytes(4, 'little') + j + b''.join(recs) + I.tobytes(), 9, mtime=0)); print(f"{name}: {np.round(hi - lo, 3).tolist()} m, tris {[(len(q[0]) + len(q[1])) // 3 for q in spans]}, verts {base}, {os.path.getsize(f) // 1024} kB, low point {lo[1]:.3f}")
if __name__ == '__main__': write()
