"""Quads and a side-by-side, modelled here from scratch and written in the vehicle format of build_cars.py.  build_atv.py [quad sportquad sxs buggy]
Extra parts: 130+i the suspension arm of wheel i, 134 the rear axle of the sport quad; 105 what turns with the handlebars (or steering wheel); 110..118 the rider, where part - 110 over 8 says how much a point follows the bars.  119 the flames of the buggy.  Header `bar`: pivot, axis, turn per steer angle."""
import sys, gzip, json, math, os
import numpy as np
APP = os.path.abspath(os.path.dirname(os.path.abspath(__file__)) + '/../../apps/hanover')
GEN, PAINT, CHROME, GLASS, HEAD, TAIL, BLINK, TYRE, OPT, ALLOY, LENS, PLATE, MIRROR, DISC = range(14)
BAR, MAN = 105, 110; V = lambda *a: np.array(a, float); pi = math.pi
unit = lambda v: v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-9)
BLK, DRK, GRY, STL, SEAT = (.022, .022, .024), (.040, .040, .043), (.12, .12, .125), (.42, .42, .43), (.018, .018, .019)
class Mesh:
    def __init__(s, lod): s.l = lod; s.T = []; s.part = 0
    def tri(s, p, n, uv, k, col, me=0., ro=.6, part=None):
        p, n = np.asarray(p, float), np.asarray(n, float); g = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]); ok = np.linalg.norm(g, axis=1) > 1e-9; p, n, uv, g = p[ok], n[ok], np.asarray(uv, float)[ok], g[ok]; f = (g * n.sum(1)).sum(1) < 0; p[f], n[f], uv[f] = p[f][:, ::-1], n[f][:, ::-1], uv[f][:, ::-1]
        s.T.append((p, n, uv, k, col, me, ro, s.part if part is None else part))
    def grid(s, P, k=GEN, col=DRK, out=None, closed=False, flat=False, **o):
        """a sheet of points [rows, cols, 3]; normals point away from `out` (a point per row, or None: as wound)"""
        P = np.asarray(P, float); R, C = P.shape[:2]
        du = np.zeros_like(P); dv = np.zeros_like(P); dv[1:-1] = P[2:] - P[:-2]; dv[0] = P[1] - P[0]; dv[-1] = P[-1] - P[-2]
        if closed: du[:, 1:-1] = P[:, 2:] - P[:, :-2]; du[:, 0] = du[:, -1] = P[:, 1] - P[:, -2]
        else: du[:, 1:-1] = P[:, 2:] - P[:, :-2]; du[:, 0] = P[:, 1] - P[:, 0]; du[:, -1] = P[:, -1] - P[:, -2]
        n = np.cross(du, dv); bad = np.linalg.norm(n, axis=2) < 1e-10; n = unit(n); c = P.mean(1, keepdims=True) if out is None else np.asarray(out, float).reshape(-1, 1, 3); sg = np.sign((n * (P - c)).sum((1, 2)).sum()) or 1; n *= sg
        if bad.any(): n[bad] = unit((P - c)[bad])
        i, j = np.meshgrid(range(R - 1), range(C - 1), indexing='ij'); i, j = i.ravel(), j.ravel(); q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]; U = np.stack(np.meshgrid(np.linspace(0, 1, C), np.linspace(0, 1, R)), -1)
        for a, b, c_ in ((0, 1, 2), (0, 2, 3)):
            p = np.stack([P[q[a]], P[q[b]], P[q[c_]]], 1); m = np.stack([n[q[a]], n[q[b]], n[q[c_]]], 1)
            if flat: g = unit(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])); g *= np.sign((g * m.sum(1)).sum(1))[:, None]; m = np.repeat(g[:, None], 3, 1)
            s.tri(p, m, np.stack([U[q[a]], U[q[b]], U[q[c_]]], 1), k, col, **o)
    def fan(s, ring, n, **o): ring = np.asarray(ring, float); c = ring.mean(0); m = len(ring); p = np.stack([np.repeat(c[None], m, 0), ring, np.roll(ring, -1, 0)], 1); s.tri(p, np.tile(n, (m, 3, 1)), np.zeros((m, 3, 2)), o.pop('k', GEN), o.pop('col', DRK), **o)
    def tube(s, pts, r, k=GEN, col=DRK, seg=None, cap=True, round_=0, parts=None, **o):
        P = np.asarray(pts, float); seg = seg or [12, 7, 4][s.l]
        if round_ and len(P) > 2 and s.l < 2:              # soften the corners of a bent pipe
            Q = [P[0]]
            for a, b, c in zip(P[:-2], P[1:-1], P[2:]):
                d = min(round_, np.linalg.norm(a - b) * .45, np.linalg.norm(c - b) * .45); u, v = b + unit(a - b) * d, b + unit(c - b) * d; Q += [(1 - t) ** 2 * u + 2 * t * (1 - t) * b + t * t * v for t in np.linspace(0, 1, [5, 3][s.l])]
            P = np.array(Q + [P[-1]])
        r = np.interp(np.linspace(0, 1, len(P)), np.linspace(0, 1, len(np.atleast_1d(r))), np.atleast_1d(r)); d = unit(np.gradient(P, axis=0)); x = np.cross(d[0], [0, 1, 0] if abs(d[0][1]) < .9 else [1, 0, 0]); X = []
        for t in d: x = unit(x - t * (x @ t)); X.append(x)
        X = np.array(X); Y = np.cross(d, X); a = np.linspace(0, 2 * pi, seg + 1); G = P[:, None] + r[:, None, None] * (X[:, None] * np.cos(a)[None, :, None] + Y[:, None] * np.sin(a)[None, :, None]); s.grid(G, k, col, closed=True, **o)
        if cap: s.fan(G[0][:-1], -d[0], k=k, col=col, **o); s.fan(G[-1][:-1], d[-1], k=k, col=col, **o)
    def rod(s, a, b, r, **o): s.tube([a, b], r, **o)
    def limb(s, a, b, ra, rb, col, w0=0, w1=0, ro=.8, me=0):           # a capsule of the rider; w: how far it follows the bars
        a, b = V(*a), V(*b); d = b - a; L = np.linalg.norm(d); d /= L; n = [7, 4, 2][s.l]; t = np.linspace(0, 1, n); e = [3, 2, 1][s.l]; pts, rr, ww = [], [], []
        for i in range(e): q = (i + .0) / e * pi / 2; pts.append(a - d * ra * math.cos(q)); rr.append(max(ra * math.sin(q), .002)); ww.append(w0)
        for u in t: pts.append(a + d * L * u); rr.append(ra + (rb - ra) * u + math.sin(u * pi) * .006); ww.append(w0 + (w1 - w0) * u)
        for i in range(e): q = (i + 1.) / e * pi / 2; pts.append(b + d * rb * math.sin(q)); rr.append(max(rb * math.cos(q), .002)); ww.append(w1)
        P = np.array(pts); X = unit(np.cross(d, [0, 0, 1] if abs(d[2]) < .9 else [1, 0, 0])); Y = np.cross(d, X); A = np.linspace(0, 2 * pi, [13, 8, 6][s.l]); G = P[:, None] + np.array(rr)[:, None, None] * (X * np.cos(A)[:, None] + Y * np.sin(A)[:, None]); i0 = len(s.T); s.grid(G, GEN, col, closed=True, ro=ro, me=me, part=MAN)
        if w0 or w1:
            for i in range(i0, len(s.T)): q = s.T[i]; u = ((q[0] - a) @ d / L).clip(0, 1); s.T[i] = q[:7] + (np.round(MAN + 8 * (w0 + (w1 - w0) * u)).astype(int),)
    def box(s, c, h, k=GEN, col=DRK, b=.0, rot=None, taper=1., **o):           # a box with bevelled edges; h half sizes; taper narrows the top
        c, h = V(*c), V(*h); b = min(b, *(h * .9)) if s.l < 2 else 0; R = np.eye(3) if rot is None else rot; F = []
        for ax in range(3):
            for sg in (-1, 1):
                u, v = (ax + 1) % 3, (ax + 2) % 3; q = []
                for a_, b_ in ((-1, -1), (1, -1), (1, 1), (-1, 1)): p = np.zeros(3); p[ax] = sg * h[ax]; p[u] = a_ * (h[u] - b); p[v] = b_ * (h[v] - b); q.append(p)
                n = np.zeros(3); n[ax] = sg; F.append((np.array(q), n))
        def put(q, n):
            q = q.copy()
            if taper != 1: q[:, 0] *= 1 + (taper - 1) * (q[:, 1] + h[1]) / (2 * h[1]); q[:, 2] *= 1 + (taper - 1) * .5 * (q[:, 1] + h[1]) / (2 * h[1])
            q = q @ R.T + c; n = R @ n; uv = np.array([[0, 1], [1, 1], [1, 0], [0, 0]]); s.tri(np.stack([q[[0, 1, 2]], q[[0, 2, 3]]]) if len(q) == 4 else q[None], np.tile(n, (2 if len(q) == 4 else 1, 3, 1)), np.stack([uv[[0, 1, 2]], uv[[0, 2, 3]]]) if len(q) == 4 else np.zeros((1, 3, 2)), k, col, **o)
        for q, n in F: put(q, n)
        if b > 0:
            for ax in range(3):
                u, v = (ax + 1) % 3, (ax + 2) % 3
                for a_ in (-1, 1):
                    for b_ in (-1, 1):
                        q = np.zeros((4, 3)); q[:, ax] = [-(h[ax] - b), h[ax] - b, h[ax] - b, -(h[ax] - b)]; q[:, u] = [a_ * h[u], a_ * h[u], a_ * (h[u] - b), a_ * (h[u] - b)]; q[:, v] = [b_ * (h[v] - b), b_ * (h[v] - b), b_ * h[v], b_ * h[v]]; n = np.zeros(3); n[u], n[v] = a_ * .707, b_ * .707; put(q, n)
            for a_ in (-1, 1):
                for b_ in (-1, 1):
                    for c_ in (-1, 1): e = V(a_, b_, c_); q = np.stack([e * (h - V(0, b, b)), e * (h - V(b, 0, b)), e * (h - V(b, b, 0))]); put(q, unit(e))
    def loft(s, secs, k=GEN, col=DRK, n=None, cap=True, **o):                   # sections (z, y centre, half width, half height, squareness[, x]) along the car
        n = n or [21, 13, 9][s.l]; secs = secs if s.l < 2 or len(secs) < 5 else [secs[i] for i in sorted({0, len(secs) // 3, 2 * len(secs) // 3, len(secs) - 1})]; a = np.linspace(0, 2 * pi, n); G = []
        for q in secs: z, y, w, h, p = q[:5]; x = q[5] if len(q) > 5 else 0; f = lambda t: np.sign(t) * np.abs(t) ** (2 / p); G.append(np.stack([x + w * f(np.cos(a)), y + h * f(np.sin(a)), np.full(n, z)], 1))
        s.grid(np.array(G), k, col, closed=True, **o)
        if cap: s.fan(G[0][:-1], V(0, 0, -1), k=k, col=col, **o); s.fan(G[-1][:-1], V(0, 0, 1), k=k, col=col, **o)
    def lathe(s, prof, c, k, col, seg, **o):                                    # profile (x, r) turned round the axle at c
        a = np.linspace(0, 2 * pi, seg + 1); G = np.array([[(c[0] + x, c[1] + r * math.cos(t), c[2] + r * math.sin(t)) for t in a] for x, r in prof]); s.grid(G, k, col, out=np.tile(c, (len(prof), 1)), closed=True, **o)
    def panel(s, f, nu, nv, k=PAINT, col=DRK, out=None, **o): G = np.array([[f(u, v) for u in np.linspace(0, 1, nu)] for v in np.linspace(0, 1, nv)]); s.grid(G, k, col, out=np.tile(out, (nv, 1)) if out is not None else None, **o)
    def quad(s, q, k, col=DRK, n=None, **o): q = np.asarray(q, float); g = unit(np.cross(q[1] - q[0], q[3] - q[0])) if n is None else unit(V(*n)); uv = np.array([[0, 1], [1, 1], [1, 0], [0, 0]]); s.tri(np.stack([q[[0, 1, 2]], q[[0, 2, 3]]]), np.tile(g, (2, 3, 1)), np.stack([uv[[0, 1, 2]], uv[[0, 2, 3]]]), k, col, **o)
def wheel(m, i, x, z, R, w, rr, rimcol, spokes=6, rk=ALLOY):
    m.part = i + 1; c = V(x, R, z); s = np.sign(x); hw = w / 2; l = m.l; seg = [36, 18, 10][l]; Rc = R * (.945 if l == 0 else .985); h = Rc - rr
    m.lathe([(-hw * .80, rr), (-hw * .98, rr + h * .30), (-hw, rr + h * .62), (-hw * .90, rr + h * .88), (-hw * .60, Rc), (0, Rc * 1.006), (hw * .60, Rc), (hw * .90, rr + h * .88), (hw, rr + h * .62), (hw * .98, rr + h * .30), (hw * .80, rr)][::1 if l < 2 else 2], c, TYRE, BLK, seg, ro=.9)
    if l == 0:                                                                  # knobs: a chevron in the middle, a lug on each shoulder that wraps round the side
        N = 20
        for q in range(N):
            for sx in (-1, 1):
                for (cx, half, wd, dz, tw) in ((sx * .24, .22, .30, 0 if sx < 0 else .5, .55), (sx * .80, .24, .36, .25 if sx < 0 else .75, -.12)):
                    a = (q + dz) / N * 2 * pi; ca, sa = math.cos(a), math.sin(a); er, et = V(0, ca, sa), V(0, -sa, ca); ex = V(1, 0, 0); ct, st = math.cos(tw * sx), math.sin(tw * sx); u, v = ex * ct + et * st, et * ct - ex * st; drop = abs(cx) > .5; b0 = c + ex * cx * hw + er * (Rc - .012 - (.025 if drop else 0)); lx, lz, H = half * hw * 1.5, wd * 2 * pi * R / N * .72, R - Rc + (.010 if not drop else .008)
                    Rm = np.stack([u, er, v], 1)
                    if drop: t = .42 * sx; Rm = np.stack([u * math.cos(t) - er * math.sin(t), er * math.cos(t) + u * math.sin(t), v], 1)
                    m.box(b0 + er * H / 2, (lx, H, lz), TYRE, BLK, rot=Rm, taper=.86, ro=.88)
    # rim: lip, barrel, a dished face with windows between the spokes
    xo = hw * .72 * s; m.lathe([(xo * 1.04, rr * 1.02), (xo * 1.06, rr * .97), (xo * .98, rr * .92), (xo * .55, rr * .86), (-xo * .8, rr * .9), (-xo, rr)], c, rk, rimcol, seg, me=.6, ro=.35); face = xo * .62
    if l < 2:
        for q in range(spokes):
            a = q / spokes * 2 * pi; e, t = V(0, math.cos(a), math.sin(a)), V(0, -math.sin(a), math.cos(a)); X = V(s, 0, 0); f0 = c + V(face, 0, 0); w0, w1 = rr * .21, rr * .15
            A = [[f0 + e * rr * .22 + t * u * w0 + X * (.018 - .008 * abs(u)) for u in (-1.15, -1, 0, 1, 1.15)], [f0 + e * rr * .60 + t * u * w1 + X * (.006 + (.012 if abs(u) <= 1 else 0)) for u in (-1.2, -1, 0, 1, 1.2)], [f0 + e * rr * .92 + t * u * w1 * 1.35 + X * (.004 + (.022 if abs(u) <= 1 else .0)) for u in (-1.2, -1, 0, 1, 1.2)]]; m.grid(A, rk, rimcol, out=np.tile(c - X, (3, 1)), me=.6, ro=.35)
        m.lathe([(face + s * .020, .002), (face + s * .020, rr * .20), (face + s * .012, rr * .27), (face - s * .02, rr * .28)], c, rk, rimcol, [18, 10][l], me=.6, ro=.35); m.lathe([(face + s * .055, .002), (face + s * .052, rr * .10), (face + s * .018, rr * .115)], c, GEN, BLK, [14, 8][l], ro=.4)
        if l == 0:
            for q in range(4): a = (q + .5) / 4 * 2 * pi; p = c + V(face + s * .02, math.cos(a) * rr * .185, math.sin(a) * rr * .185); m.rod(p, p + V(s * .014, 0, 0), .0085, k=CHROME, col=STL, seg=6, me=1, ro=.25)
        m.lathe([(face - s * .05, .01), (face - s * .05, rr * .62)], c, DISC, (.35, .35, .36), [20, 10][l], me=.9, ro=.4)
    else: m.lathe([(face + s * .02, .002), (face, rr * .95)], c, rk, tuple(v * .75 for v in rimcol), 8, me=.5, ro=.4)
    m.part = 0
def coil(m, a, b, r, col, n=8):                                                 # spring over damper
    a, b = V(*a), V(*b); m.part = 0 if abs(a[0]) < .05 else 130 + (0 if a[2] < 0 else 2) + (a[0] > 0); d = unit(b - a); L = np.linalg.norm(b - a); m.rod(a, b, .016, col=STL, k=CHROME, me=.9, ro=.25); m.rod(a, a + (b - a) * .42, .023, col=DRK)
    if m.l == 0: x = unit(np.cross(d, [1, 0, 0])); y = np.cross(d, x); m.tube([a + d * L * (.14 + .72 * t / (n * 10)) + r * (x * math.cos(t * .628) + y * math.sin(t * .628)) for t in range(n * 10 + 1)], .0065, col=col, k=GEN, seg=6, ro=.35)
    else: m.rod(a + d * L * .14, a + d * L * .86, r * .95, col=tuple(v * .6 for v in col), ro=.5)
    m.part = 0
def fender(m, z, y, r, x0, x1, a0, a1, s, k=PAINT, lip=.05, flat=.0, ro=.4, rim=True):   # a guard over a wheel: an arc from a0 to a1 (degrees, 0 = ahead, 90 = above)
    nu, nv = [12, 5, 3][m.l], [17, 9, 5][m.l]
    def f(u, v): t = math.radians(a0 + (a1 - a0) * v); q = r * (1 + flat * (max(0, abs(math.cos(t)) - .5)) ** 2) + .020 * max(0, min(1, (u - .34) / .10)) - .012 * u; e = max(0, (u - .70) / .30); return V(s * (x0 + (x1 - x0) * u), y + math.sin(t) * (q - lip * e * e), z - math.cos(t) * (q - lip * e * e))
    m.panel(f, nu, nv, k, BLK, out=V(s * x0, y, z), ro=ro)
    if rim and m.l < 2: m.tube([f(1, v) for v in np.linspace(0, 1, nv)], .010, col=BLK, seg=[8, 5][m.l], ro=.7)
def edge(m, f):                                                                  # a rolled edge, so a thin guard does not look like paper
    if m.l < 2: n = [11, 5][m.l]; m.tube([f(u, 0) for u in np.linspace(0, 1, n)] + [f(1, v) for v in np.linspace(.03, .97, n)] + [f(u, 1) for u in np.linspace(1, 0, n)], .0075, k=PAINT, col=BLK, seg=[7, 4][m.l])
def rider(m, seat, feet, knee, hand, col, helmet, lean=.0, wheelhands=False):
    l = m.l; jc, pc, bc = col, (.028, .030, .036), (.016, .016, .017); hip = V(seat[0], seat[1] + .10, seat[2]); neck = hip + V(0, .50, -.16 - lean); cx = seat[0]; hd = neck + V(0, .160, -.050)
    for s in (-1, 1):
        h, k, f = hip + V(s * .10, 0, -.03), V(cx + s * knee[0], knee[1], knee[2]), V(cx + s * feet[0], feet[1], feet[2]); m.limb(h, k, .092, .066, pc); m.limb(k, f + V(0, .10, .03), .062, .048, pc)
        m.part = MAN; m.box(f + V(0, .035, -.07), (.048, .048, .135), col=bc, b=.022, ro=.5); m.box(f + V(0, .13, .025), (.058, .085, .062), col=bc, b=.025, ro=.5); m.part = 0
        if l < 2: m.part = MAN; m.box(k + V(0, .01, -.045), (.052, .075, .032), col=(.03, .03, .03), b=.02, ro=.45); m.part = 0
        sh = neck + V(s * .195, -.055, .03); hn = V(cx * (not wheelhands) + s * hand[0], hand[1], hand[2]) if not wheelhands else V(cx + s * hand[0], hand[1], hand[2]); el = (sh + hn) / 2 + V(s * .085, -.085, .055); m.limb(sh, el, .064, .050, jc, 0, .25); m.limb(el, hn + unit(el - hn) * .05, .049, .036, jc, .375, 1)
        m.limb(hn + unit(el - hn) * .045, hn + V(0, 0, 0), .040, .036, (.02, .02, .02), 1, 1, ro=.7)
        if l == 0:
            for q in range(4): p = hn + V(s * (-.030 + q * .022), .012, -.030); m.limb(p + V(0, .006, .012), p + V(0, -.022, -.004), .0125, .011, (.02, .02, .02), 1, 1, ro=.7)
    a = np.linspace(0, 2 * pi, [21, 13, 8][l]); G = []                          # jacket, bent forward from the hips
    for t, w, d_ in ((-.08, .150, .125), (0, .170, .135), (.18, .165, .120), (.38, .178, .125), (.62, .205, .132), (.80, .218, .130), (.92, .196, .112), (1.0, .110, .085), (1.05, .078, .076), (1.12, .072, .072)):
        p = hip + (neck - hip) * t + V(0, 0, .055 * math.sin(max(0, min(1, t)) * pi)); G.append([(p[0] + w * np.sign(math.cos(q)) * abs(math.cos(q)) ** .85, p[1] + math.sin(q) * d_ * .30, p[2] + math.sin(q) * d_ * .95) for q in a])
    G = np.array(G); dk = tuple(v * .16 for v in jc); m.grid(G[:4], GEN, dk, closed=True, ro=.75, part=MAN); m.grid(G[3:8], GEN, jc, closed=True, ro=.75, part=MAN); m.grid(G[7:], GEN, dk, closed=True, ro=.75, part=MAN)
    n = [18, 11, 7][l]; H = []                                                  # helmet: shell, peak, chin bar, goggles
    for i in range(n): t = i / (n - 1) * pi; H.append([(hd[0] + .128 * math.sin(t) * math.cos(q), hd[1] + .030 - .145 * -math.cos(t) - .01, hd[2] + .158 * math.sin(t) * math.sin(q) + .01) for q in np.linspace(0, 2 * pi, [25, 15, 9][l])])
    m.grid(np.array(H), PAINT if helmet is None else GEN, helmet or BLK, closed=True, ro=.25, part=MAN); m.part = MAN
    if l < 2:
        m.loft([(hd[2] - .215, hd[1] - .075, .050, .034, 3, hd[0]), (hd[2] - .165, hd[1] - .070, .085, .045, 3, hd[0]), (hd[2] - .08, hd[1] - .072, .112, .050, 3, hd[0])], col=helmet or BLK, ro=.3); m.panel(lambda u, v: hd + V((u - .5) * (.20 - .03 * v), .128 + .022 * math.sin(u * pi) - .006 * v, -.055 - .175 * v), [9, 5][l], [4, 3][l], GEN, helmet or BLK, out=hd, ro=.3)
        m.panel(lambda u, v: hd + V(.132 * math.sin((u - .5) * 2.1), -.032 + .088 * v, -.158 * math.cos((u - .5) * 2.1) - .004 - .010 * math.sin(v * pi)), [13, 7][l], [5, 3][l], GEN, (.012, .013, .016), out=hd, ro=.08, me=.0)
    m.part = 0
def bars(m, c, half, rise, back, grip=.055, pod=True, guard=False):             # c: the clamp; everything here turns with the wheels
    m.part = BAR; x, y, z = c; L = [(-half, y + rise, z + back), (-half * .56, y + rise + .012, z + back * .35), (-half * .20, y + .005, z), (half * .20, y + .005, z), (half * .56, y + rise + .012, z + back * .35), (half, y + rise, z + back)]; m.tube(L, .0125, col=BLK, round_=.05, ro=.45)
    for s in (-1, 1):
        e, i = V(s * half, y + rise, z + back), V(s * half * .56, y + rise + .012, z + back * .35); d = unit(e - i); m.rod(e - d * .125, e + d * .004, .0175, col=BLK, ro=.9); m.rod(e + d * .002, e + d * .010, .021, col=BLK, ro=.7); m.box(e - d * .155, (.022, .020, .024), col=BLK, b=.006, ro=.6)
        if m.l < 2: a = e - d * .15 + V(0, -.004, -.030); m.tube([a, a + V(s * .03, -.002, -.022), a + V(s * .15, -.012, -.030)], [.006, .0055, .006], col=STL, k=ALLOY, me=.8, ro=.35, round_=.02); m.tube([a, a + V(-s * .06, .05, -.04), V(s * .05, y - .02, z - .05), V(s * .02, y - .20, z - .03)], .0045, col=BLK, seg=5, round_=.06, ro=.7)
        if guard and m.l < 2: m.panel(lambda u, v: e + V(-s * (.20 - .23 * u), -.045 + .115 * v - .01 * u, -.105 + .045 * u * u * u + .012 * math.sin(v * pi)), [9, 5][m.l], [5, 3][m.l], PAINT, BLK, out=e, ro=.4)
    if pod: m.box((x, y + .038, z - .012), (.062, .030, .046), col=BLK, b=.014, ro=.5, rot=np.array([[1, 0, 0], [0, .82, .57], [0, -.57, .82]])); Rm = np.array([[1, 0, 0], [0, .82, .57], [0, -.57, .82]]); g = lambda u, v: V(x, y + .038, z - .012) + Rm @ V(u, .0312, v); m.quad([g(-.046, .032), g(.046, .032), g(.046, -.032), g(-.046, -.032)], GEN, (.10, .16, .13), n=Rm @ V(0, 1, 0), ro=.15)
    m.part = 0
def arms(m, z, R, xi, xo, y0=.36, f=False):                                     # wishbones, half shaft and hub on both sides
    for s in (-1, 1):
        m.part = 130 + (0 if z < 0 else 2) + (s > 0)
        for dy, yo in ((.0, R - .06), (.13, R + .055)):
            if m.l < 2 or dy == 0: m.tube([(s * xi, y0 + dy, z - .13), (s * xo, yo, z), (s * xi, y0 + dy, z + .13)], .013, col=BLK, round_=.03, ro=.55)
        m.rod((s * xi * .6, y0 + .07, z), (s * (xo + .02), R, z), .013, col=GRY, me=.7, ro=.4)
        if m.l == 0:
            for q in range(5): t = .12 + q * .045; m.lathe([(s * (xi + q * .014), .030 + .010 * (q % 2)), (s * (xi + q * .014 + .012), .030 + .010 * ((q + 1) % 2))], V(0, y0 + .07 + (R - y0 - .07) * t, z), GEN, BLK, 10, ro=.8)
        m.box((s * xo, R, z), (.028, .075, .04), col=GRY, b=.01, me=.6, ro=.5); m.part = 0
def lamp(m, c, w, h, s, tilt=.35, yaw=.35, k=HEAD): c = V(*c); r = V(math.cos(yaw), 0, s * math.sin(yaw)); u = V(0, math.cos(tilt), math.sin(tilt)); n = np.cross(r, u); n = n if n[2] < 0 or k != HEAD else -n; m.quad([c - r * w - u * h * .7, c + r * w - u * h, c + r * w + u * h * .8, c - r * w + u * h], k, STL, n=n); m.box(c - n * .022, (w * 1.12, h * 1.18, .018), col=BLK, b=.01, rot=np.stack([r, u, n], 1), ro=.45)
def tail(m, c, w, h): m.quad([(c[0] - w, c[1] - h, c[2]), (c[0] + w, c[1] - h, c[2]), (c[0] + w, c[1] + h, c[2]), (c[0] - w, c[1] + h, c[2])], TAIL, (.3, .01, .01), n=(0, 0, 1)); m.box((c[0], c[1], c[2] - .021), (w * 1.15, h * 1.3, .02), col=BLK, b=.008)
def plate(m, c, w=.095, up=.0): h = w / 2; m.quad([(c[0] - w, c[1] - h, c[2]), (c[0] + w, c[1] - h, c[2]), (c[0] + w, c[1] + h, c[2] - up), (c[0] - w, c[1] + h, c[2] - up)], PLATE, (.8, .8, .8), n=(0, .1, 1 if c[2] > 0 else -1))
def engine(m, z, y, w=.17):
    m.box((0, y, z), (w, .12, .20), col=GRY, b=.03, me=.5, ro=.5); m.box((0, y + .20, z - .06), (.085, .10, .085), col=GRY, b=.012, me=.5, ro=.5)
    if m.l == 0: [m.box((0, y + .125 + q * .024, z - .06), (.105, .005, .105), col=GRY, me=.5, ro=.5) for q in range(7)]
    m.lathe([(w + .035, .002), (w + .032, .085), (w, .095)], V(0, y, z + .06), GEN, BLK, [20, 12, 7][m.l], ro=.45); m.lathe([(-w - .035, .002), (-w - .032, .075), (-w, .085)], V(0, y, z + .02), ALLOY, GRY, [20, 12, 7][m.l], me=.6, ro=.4)
def quad(l):
    m = Mesh(l); Z, RF, RR = .655, .315, .315; rim = (.30, .30, .31); ZZ = [(-.475, -Z, .20), (.475, -Z, .20), (-.465, Z, .26), (.465, Z, .26)]
    for i, (x, z, w) in enumerate(ZZ): wheel(m, i, x, z, RF, w, .158, rim, 6)
    arms(m, -Z, RF, .15, .36); arms(m, Z, RR, .15, .33)
    for s in (-1, 1): coil(m, (s * .30, .36, -Z + .05), (s * .20, .74, -Z + .10), .034, (.30, .30, .31)); coil(m, (s * .28, .36, Z - .05), (s * .19, .74, Z - .12), .034, (.30, .30, .31))
    m.loft([(-.86, .44, .13, .10, 4), (-.60, .43, .16, .13, 4), (-.10, .40, .17, .13, 4), (.45, .42, .16, .13, 4), (.86, .47, .12, .10, 4)], col=BLK, ro=.75); engine(m, .02, .50); m.box((0, .285, 0), (.17, .012, .72), col=GRY, b=.008, me=.7, ro=.45)
    # nose and cowl
    m.loft([(-.985, .70, .12, .085, 3.2), (-.965, .715, .20, .125, 3.4), (-.88, .74, .245, .155, 3.4), (-.72, .77, .235, .165, 3.2), (-.50, .80, .20, .150, 3), (-.34, .84, .155, .125, 2.8), (-.22, .84, .135, .105, 2.6)], PAINT)
    m.loft([(-1.005, .60, .10, .05, 4), (-.96, .60, .18, .08, 4), (-.86, .60, .21, .09, 4)], col=BLK, ro=.8)
    if l < 2: [m.box((0, .575 + q * .028, -1.000), (.125 - q * .008, .005, .012), col=DRK, ro=.6) for q in range(4)]
    for s in (-1, 1):
        lamp(m, (s * .168, .748, -.993), .068, .036, s, .30, .50); fender(m, -Z, RF + .02, .425, .20, .60, 30, 158, s, flat=.35, lip=.065)
        m.panel(lambda u, v: V(s * (.19 + .10 * u), .80 + .02 * math.sin(v * pi) - .055 * u, -.92 + .60 * v), [4, 3, 2][l], [9, 5, 3][l], PAINT, BLK, out=V(0, .2, -.6)); fender(m, Z, RR + .02, .43, .17, .60, 24, 152, s, flat=.35, lip=.065)
        if l < 2: m.box((s * .555, .735, -Z - .02), (.012, .018, .05), BLINK, (.5, .2, .02), b=.004, ro=.3)
        # footwell: floor, front and back walls up to the guards
        m.panel(lambda u, v: V(s * (.17 + .42 * u), [.60, .36, .325, .335, .345, .37, .60][min(6, round(v * 6))], [-.30, -.245, -.18, -.04, .09, .19, .27][min(6, round(v * 6))]), [4, 3, 2][l], 7, GEN, BLK, out=V(0, -2, 0), ro=.85)
        if l == 0: [m.box((s * .39, .343, -.15 + q * .05), (.13, .006, .008), col=DRK, ro=.7) for q in range(6)]
        m.tube([(s * .585, .60, -.31), (s * .59, .36, -.23), (s * .59, .335, .0), (s * .59, .37, .18), (s * .585, .60, .28)], .014, col=BLK, round_=.06, ro=.7)
    # tank cover and seat, tail
    m.loft([(-.30, .845, .135, .10, 2.8), (-.16, .845, .130, .105, 2.6), (.02, .815, .125, .10, 2.6), (.16, .80, .15, .09, 2.8)], PAINT); m.loft([(.0, .60, .13, .16, 3), (.40, .63, .15, .16, 3), (.80, .68, .17, .12, 3)], col=BLK, ro=.8)
    m.loft([(-.09, .862, .050, .03, 2.4), (-.05, .868, .115, .060, 2.6), (.10, .865, .150, .065, 2.8), (.32, .870, .175, .070, 3), (.52, .885, .180, .075, 3), (.61, .895, .165, .065, 3), (.64, .895, .10, .035, 2.6)], col=SEAT, ro=.62); m.loft([(.50, .76, .19, .075, 3.5), (.80, .775, .25, .075, 3.5), (.96, .765, .24, .06, 3.5), (.985, .76, .20, .04, 3.5)], PAINT)
    for s in (-1, 1): tail(m, (s * .185, .762, .990), .045, .024)
    m.box((0, .52, .90), (.05, .03, .09), col=BLK, b=.01); m.loft([(.965, .555, .012, .012, 2), (.98, .565, .024, .024, 2), (1.0, .565, .012, .012, 2)], k=CHROME, col=STL, me=1, ro=.2) if l < 2 else 0; plate(m, (0, .655, .985)); m.box((0, .655, .978), (.10, .055, .005), col=BLK)
    # racks
    for z0, z1, y, wd in ((-.98, -.46, 1.005, .44), (.50, 1.03, .985, .46)):
        m.tube([(-wd, y, z0), (wd, y, z0), (wd, y, z1), (-wd, y, z1), (-wd, y, z0), (-wd + .06, y, z0)], .0135, col=BLK, round_=.07, ro=.55)
        for q in range([6, 6, 3][l]): x = -wd + 2 * wd * (q + 1) / ([6, 6, 3][l] + 1); m.rod((x, y, z0), (x, y, z1), .009, col=BLK, ro=.55, cap=False)
        for x in (-.26, .26): m.rod((x, y, z0 + .10), (x * .8, y - .17, z0 + .14), .012, col=BLK, ro=.55); m.rod((x, y, z1 - .08), (x * .8, y - .15, z1 - .12), .012, col=BLK, ro=.55)
    # bumper and winch
    m.tube([(-.27, .84, -1.03), (-.24, .64, -1.075), (-.19, .43, -1.03), (.19, .43, -1.03), (.24, .64, -1.075), (.27, .84, -1.03)], .017, col=BLK, round_=.07, ro=.5); m.rod((-.235, .66, -1.072), (.235, .66, -1.072), .014, col=BLK, ro=.5); [m.rod((s * .20, .46, -1.03), (s * .13, .42, -.82), .014, col=BLK, ro=.5) for s in (-1, 1)]
    if l < 2: m.rod((-.115, .505, -.965), (.115, .505, -.965), .043, col=GRY, me=.6, ro=.45, seg=[16, 9][l]); m.rod((-.055, .505, -.965), (.055, .505, -.965), .047, col=(.5, .5, .5), me=.3, ro=.6, seg=[16, 9][l]); m.box((0, .505, -1.03), (.085, .030, .008), col=STL, b=.006, me=.8, ro=.35); m.tube([(0, .505, -1.04), (0, .49, -1.055), (0, .455, -1.06), (.012, .44, -1.05)], [.007, .009, .008, .005], col=(.45, .02, .015), ro=.4, round_=.015)
    m.tube([(.12, .52, .05), (.20, .56, .22), (.20, .60, .45)], .019, col=GRY, me=.5, ro=.5, round_=.08); m.loft([(.42, .60, .040, .040, 2, .205), (.45, .60, .062, .062, 2.2, .205), (.80, .625, .062, .062, 2.2, .21), (.86, .628, .030, .030, 2, .21)], col=DRK, me=.4, ro=.5)
    m.rod((0, .74, -.42), (0, 1.045, -.335), .020, col=BLK); bars(m, (0, 1.06, -.33), .385, .055, .115, guard=True)
    rider(m, (0, .925, .20), (.36, .345, -.045), (.255, .84, -.20), (.315, 1.115, -.235), (.055, .085, .040), (.05, .05, .052))
    return m, ZZ, RF, dict(hood=[1.22, -.62], look=.30, eye=[0, 1.56, .22], bar=[0, 1.06, -.33, 0, .963, .268, .62], lamp=dict(h=[[s * .165, .742, -.97, .06] for s in (-1, 1)], t=[[s * .185, .762, .99, .04] for s in (-1, 1)]))
def sportquad(l):
    m = Mesh(l); Z, RF, RR = .635, .272, .255; rim = (.55, .55, .56); ZZ = [(-.505, -Z, .175), (.505, -Z, .175), (-.45, Z, .27), (.45, Z, .27)]
    for i, (x, z, w) in enumerate(ZZ): wheel(m, i, x, z, RF if i < 2 else RR, w, .130 if i < 2 else .118, rim, 5)
    fr = (.42, .42, .43); arms(m, -Z, RF, .12, .40, .31)
    for s in (-1, 1): coil(m, (s * .33, .33, -Z + .02), (s * .15, .74, -Z + .12), .036, (.75, .50, .02)); m.rod((s * .15 + s * .03, .60, -Z + .15), (s * .15 + s * .03, .73, -Z + .17), .021, col=(.75, .50, .02), ro=.35)
    # frame, swing arm and one long shock at the back
    for s in (-1, 1):
        m.tube([(s * .12, .30, -.82), (s * .15, .27, -.40), (s * .16, .27, .28), (s * .13, .52, .42), (s * .12, .70, .30), (s * .10, .72, -.30), (s * .11, .62, -.62), (s * .12, .30, -.80)], .0155, col=BLK, round_=.07, ro=.45); m.tube([(s * .12, .70, .28), (s * .13, .70, .75)], .013, col=BLK); m.part = 134; m.tube([(s * .13, .33, .22), (s * .10, .28, .50), (s * .07, RR, Z)], [.024, .022, .026], col=fr, k=ALLOY, me=.6, ro=.4); m.part = 0
        m.box((s * .39, .305, -.01), (.10, .012, .045), col=GRY, b=.006, me=.6, ro=.5); m.rod((s * .15, .30, -.01), (s * .36, .30, -.01), .014, col=GRY, me=.6, ro=.5); m.tube([(s * .30, .30, -.24), (s * .54, .30, -.20), (s * .55, .30, .16), (s * .30, .30, .24)], .015, col=fr, k=ALLOY, me=.7, ro=.35, round_=.09)
        if l < 2: m.panel(lambda u, v: V(s * (.22 + .30 * u), .295 - .012 * math.sin(u * pi), -.19 + .38 * v), 5, 5, GEN, BLK, out=V(0, -2, 0), ro=.9)
    m.part = 134; m.rod((-.36, RR, Z), (.36, RR, Z), .022, col=GRY, me=.6, ro=.4); m.part = 0; coil(m, (0, .34, .42), (0, .68, .22), .042, (.75, .50, .02)); engine(m, -.02, .42, .13); m.part = 134; m.lathe([(.09, .02), (.09, .088)], V(0, RR, Z), DISC, STL, [22, 12, 7][l], me=.9, ro=.4); m.lathe([(-.09, .02), (-.09, .075)], V(0, RR, Z), DISC, STL, [22, 12, 7][l], me=.9, ro=.4); m.part = 0
    # bodywork: sharp nose, short guards that sweep up
    m.loft([(-.99, .60, .06, .022, 3), (-.96, .625, .125, .050, 3.2), (-.86, .67, .165, .085, 3.2), (-.70, .735, .150, .100, 3), (-.50, .79, .120, .090, 2.8), (-.32, .83, .125, .085, 2.6), (-.14, .83, .135, .080, 2.6), (.02, .79, .105, .07, 2.6)], PAINT); m.loft([(-.93, .555, .10, .04, 4), (-.80, .57, .13, .055, 4)], col=BLK, ro=.7)
    sk = lambda f: f
    for s in (-1, 1):
        lamp(m, (s * .088, .700, -.945), .056, .030, s, .80, .40)
        m.panel(lambda u, v: V(s * (.12 + .44 * u ** .9), .665 + .115 * math.sin(min(1, v * 1.25) * pi / 2) - .10 * max(0, v - .62) ** 1.0 * 2 * 1.2 - .085 * u ** 2 - .02 * u, -.93 + .10 * u + (.62 - .06 * u) * v), [9, 5, 3][l], [11, 6, 4][l], PAINT, BLK, out=V(0, .2, -.6)); edge(m, lambda u, v: V(s * (.12 + .44 * u ** .9), .665 + .115 * math.sin(min(1, v * 1.25) * pi / 2) - .10 * max(0, v - .62) ** 1.0 * 2 * 1.2 - .085 * u ** 2 - .02 * u, -.93 + .10 * u + (.62 - .06 * u) * v)); m.panel(lambda u, v: V(s * (.115 + .44 * u ** .9), .655 + .115 * math.sin(min(1, v * 1.25) * pi / 2) - .24 * max(0, v - .62) - .085 * u ** 2 - .02 * u, -.92 + .10 * u + (.60 - .06 * u) * v), [5, 3, 2][l], [6, 4, 3][l], GEN, BLK, out=V(0, 1.6, -.6), ro=.8)
        m.panel(lambda u, v: V(s * (.12 + .42 * u ** .9), .70 + .115 * v ** .7 - .07 * u ** 2 + .03 * v * v, .36 + .60 * v - .10 * u * v), [9, 5, 3][l], [9, 5, 3][l], PAINT, BLK, out=V(0, .2, .6)); edge(m, lambda u, v: V(s * (.12 + .42 * u ** .9), .70 + .115 * v ** .7 - .07 * u ** 2 + .03 * v * v, .36 + .60 * v - .10 * u * v)); m.panel(lambda u, v: V(s * (.05 + .10 * v), .86 - .17 * v - .02 * u, -.40 + .34 * u), [5, 3, 2][l], [4, 3, 2][l], GEN, BLK, out=V(0, .7, -.2), ro=.6)
        m.panel(lambda u, v: V(s * (.142 + .012 * math.sin(v * pi)), .80 - .17 * v - .03 * u, -.62 + .42 * u + .06 * v), [5, 3, 2][l], [5, 3, 2][l], PAINT, BLK, out=V(0, .7, -.4))
    m.loft([(-.10, .842, .04, .02, 2.4), (-.04, .835, .098, .045, 2.6), (.12, .812, .118, .052, 2.8), (.34, .815, .135, .055, 2.8), (.60, .845, .140, .052, 2.8), (.78, .875, .115, .035, 2.6), (.82, .88, .05, .015, 2.4)], col=SEAT, ro=.62); m.loft([(.62, .80, .13, .04, 3), (.88, .845, .115, .035, 3), (.96, .862, .08, .018, 3)], PAINT); tail(m, (0, .845, .972), .062, .017)
    m.tube([(-.13, .76, .70), (-.14, .80, .99), (.14, .80, .99), (.13, .76, .70)], .014, col=BLK, round_=.07, ro=.45); m.tube([(-.13, .60, -.90), (-.12, .57, -1.03), (-.10, .36, -1.02), (.10, .36, -1.02), (.12, .57, -1.03), (.13, .60, -.90)], .0145, col=fr, k=ALLOY, me=.7, ro=.35, round_=.06)
    m.tube([(.03, .60, -.12), (.10, .60, -.22), (.17, .56, -.10), (.19, .60, .20), (.18, .66, .40)], .018, col=STL, k=CHROME, me=.9, ro=.3, round_=.08); m.loft([(.38, .66, .03, .03, 2, .185), (.42, .665, .055, .060, 2.3, .19), (.80, .715, .055, .060, 2.3, .20), (.84, .72, .042, .046, 2.2, .20), (.86, .722, .02, .02, 2, .20)], k=ALLOY, col=STL, me=.8, ro=.32)
    m.rod((0, .66, -.46), (0, .975, -.365), .018, col=BLK); bars(m, (0, .985, -.36), .385, .070, .10, pod=l < 2); m.part = BAR; m.box((0, 1.02, -.37), (.10, .016, .022), PAINT, b=.012); m.part = 0
    rider(m, (0, .865, .20), (.385, .315, .0), (.235, .80, -.19), (.315, 1.052, -.275), (.50, .50, .50), None, lean=.05)
    return m, ZZ, RF, dict(hood=[1.10, -.55], look=.30, eye=[0, 1.48, .18], bar=[0, .985, -.36, 0, .957, .289, .68], lamp=dict(h=[[s * .092, .655, -.95, .05] for s in (-1, 1)], t=[[0, .845, .972, .06]]), rr=RR)
def sxs(l):
    m = Mesh(l); Z, R = .98, .345; rim = (.035, .035, .037); ZZ = [(-.625, -Z, .23), (.625, -Z, .23), (-.615, Z, .27), (.615, Z, .27)]
    for i, (x, z, w) in enumerate(ZZ): wheel(m, i, x, z, R, w, .178, rim, 7)
    arms(m, -Z, R, .20, .50, .38); arms(m, Z, R, .20, .48, .40)
    for s in (-1, 1): coil(m, (s * .44, .42, -Z + .05), (s * .32, .86, -Z + .14), .040, (.30, .30, .31)); coil(m, (s * .42, .42, Z), (s * .34, .90, Z - .06), .040, (.30, .30, .31))
    m.loft([(-1.25, .46, .17, .09, 4), (-.9, .44, .22, .13, 4), (-.5, .40, .42, .09, 5), (.55, .40, .42, .09, 5), (.9, .46, .24, .14, 4), (1.32, .50, .18, .08, 4)], col=BLK, ro=.8); engine(m, .72, .60, .2)
    # nose: sloping bonnet between the guards
    m.loft([(-1.47, .74, .24, .06, 3.6), (-1.44, .76, .34, .105, 3.8), (-1.32, .80, .38, .135, 4), (-1.05, .86, .39, .140, 4), (-.75, .93, .42, .130, 4), (-.60, .95, .43, .110, 4)], PAINT); m.loft([(-1.485, .62, .20, .07, 4), (-1.44, .62, .31, .10, 4), (-1.25, .62, .34, .11, 4)], col=BLK, ro=.7)
    if l < 2: [m.box((0, .575 + q * .036, -1.487), (.19, .007, .012), col=DRK, ro=.5) for q in range(4)]
    for s in (-1, 1):
        lamp(m, (s * .262, .790, -1.482), .085, .040, s, .28, .42); fender(m, -Z, R + .02, .465, .34, .775, 30, 158, s, flat=.25, lip=.06); fender(m, Z, R + .02, .465, .40, .775, 22, 150, s, flat=.25, lip=.06)
        # sill, side panel, half door
        m.box((s * .66, .37, -.02), (.07, .055, .56), col=BLK, b=.03, ro=.75); m.panel(lambda u, v: V(s * (.715 + .018 * math.sin(v * pi)), .40 + .46 * v - .10 * v * math.sin(u * pi) , -.52 + 1.04 * u), [11, 6, 3][l], [6, 4, 2][l], PAINT, BLK, out=V(0, .5, 0)); m.tube([(s * .722, .86, -.52), (s * .722, .775, -.25), (s * .722, .76, .05), (s * .722, .79, .30), (s * .722, .86, .52)], .017, col=BLK, round_=.1, ro=.6)
        # cage
        c = .0235; m.tube([(s * .60, .90, -.70), (s * .575, 1.35, -.36), (s * .545, 1.82, -.12), (s * .545, 1.86, .10), (s * .55, 1.84, .50), (s * .62, 1.30, .62), (s * .64, .72, .62)], c, col=BLK, round_=.10, ro=.4); m.tube([(s * .55, 1.80, .52), (s * .55, 1.30, .95), (s * .55, .98, 1.25)], c * .9, col=BLK, ro=.4); m.box((s * .37, .285, -.02), (.02, .02, .55), col=BLK)
        # seats
        x = s * .345; m.loft([(-.02, .665, .20, .055, 3.2, x), (.02, .675, .235, .075, 3.4, x), (.25, .665, .240, .070, 3.4, x), (.42, .66, .22, .06, 3.4, x)], col=SEAT, ro=.65); q = [(.63, .235, .07, .43), (.80, .245, .075, .455), (1.02, .250, .07, .50), (1.18, .215, .06, .535), (1.24, .14, .045, .55), (1.42, .13, .04, .585), (1.47, .08, .025, .59)]
        a = np.linspace(0, 2 * pi, [19, 12, 8][l]); m.grid(np.array([[(x + w * np.sign(math.cos(t)) * abs(math.cos(t)) ** .55, y + .01 * math.sin(t), z + d * np.sign(math.sin(t)) * abs(math.sin(t)) ** .7) for t in a] for y, w, d, z in q]), GEN, SEAT, closed=True, ro=.65)
        if l < 2: m.tube([(x - .15, 1.20, .47), (x - .12, 1.0, .405), (x - .13, .76, .33)], .012, col=(.30, .02, .02) if 0 else DRK, ro=.8); m.tube([(x + .15, 1.20, .47), (x + .12, 1.0, .405), (x + .13, .76, .33)], .012, col=DRK, ro=.8); m.tube([(s * .60, 1.18, -.56), (s * .70, 1.20, -.56)], .010, col=BLK); m.box((s * .765, 1.215, -.545), (.075, .055, .020), col=BLK, b=.018, ro=.5); m.quad([(s * .765 - .065, 1.17, -.523), (s * .765 + .065, 1.17, -.523), (s * .765 + .065, 1.26, -.523), (s * .765 - .065, 1.26, -.523)], MIRROR, STL, n=(0, 0, 1), me=1, ro=.05)
    for y, z, x in ((1.822, -.12, .545), (1.84, .50, .55), (1.30, .62, .62), (1.30, .95, .55)): m.rod((-x, y, z), (x, y, z), .021, col=BLK, ro=.4)
    m.panel(lambda u, v: V((u - .5) * 1.12, 1.872 + .022 * math.sin(u * pi) + .012 * math.sin(v * pi) - .035 * max(0, 1 - v * 6), -.17 + .72 * v), [9, 5, 3][l], [9, 5, 3][l], GEN, BLK, out=V(0, 0, .2), ro=.55)
    m.panel(lambda u, v: V((u - .5) * 1.1, .40, -.56 + 1.05 * v), 3, 3, GEN, BLK, out=V(0, -2, 0), ro=.9); m.panel(lambda u, v: V((u - .5) * 1.16, .36 + .60 * v, -.60 - .05 * v), 3, 3, GEN, BLK, out=V(0, .6, -2), ro=.9); m.panel(lambda u, v: V((u - .5) * 1.2, .36 + .62 * v, .60 + .02 * v), 3, 3, GEN, BLK, out=V(0, .6, 2), ro=.9)
    # dash and its cluster, console and lever
    m.loft([(-.74, .97, .52, .07, 5), (-.60, 1.00, .57, .085, 5), (-.50, .985, .57, .085, 5), (-.46, .95, .55, .05, 5)], col=BLK, ro=.75); m.box((-.345, 1.075, -.55), (.10, .045, .05), col=BLK, b=.02, ro=.6); m.quad([(-.42, 1.045, -.4985), (-.27, 1.045, -.4985), (-.27, 1.11, -.4985), (-.42, 1.11, -.4985)], GEN, (.10, .16, .13), n=(0, 0, 1), ro=.15); m.box((0, .56, -.10), (.08, .16, .42), col=DRK, b=.03, ro=.8); m.rod((.0, .70, -.28), (.0, .85, -.31), .010, col=STL, me=.8, ro=.3); m.box((.0, .87, -.315), (.022, .032, .022), col=BLK, b=.012)
    if l < 2: [m.box((q * .07 + .18, .965, -.452), (.018, .013, .006), col=DRK, b=.004, ro=.4) for q in range(4)]
    # cargo box: painted outside, black inside, ribs on the floor
    x0, y0, y1, z0, z1 = .66, .84, 1.12, .66, 1.52; C = lambda e, y: [(-x0 + e, y, z0 + e), (x0 - e, y, z0 + e), (x0 - e, y, z1 - e), (-x0 + e, y, z1 - e)]
    for e, k, col, y in ((0, PAINT, BLK, y0), (.035, GEN, BLK, y0 + .03)):
        a, b = C(e, y), C(e, y1)
        for i in range(4): j = (i + 1) % 4; n = V(*[(0, 0, -1), (1, 0, 0), (0, 0, 1), (-1, 0, 0)][i]) * (1 if e == 0 else -1); m.quad([a[i], a[j], b[j], b[i]], k, col, n=n, ro=.5 if e == 0 else .85)
        m.quad(a, GEN, BLK, n=(0, 1 if e else -1, 0), ro=.85)
    m.tube([*C(.017, y1), C(.017, y1)[0], (-x0 + .1, y1, z0 + .017)], .022, col=BLK, round_=.04, ro=.6); [m.box((-.45 + q * .15, y0 + .035, (z0 + z1) / 2), (.03, .008, .38), col=BLK, ro=.8) for q in range(7)] if l == 0 else 0; [m.box((s * .20, 1.02, z1 + .004), (.055, .018, .012), col=BLK, b=.005) for s in (-1, 1)] if l < 2 else 0
    for s in (-1, 1): tail(m, (s * .57, .94, z1 + .024), .042, .055)
    plate(m, (0, .72, 1.40)); m.box((0, .72, 1.393), (.10, .055, .005), col=BLK); m.box((0, .52, 1.42), (.06, .035, .10), col=BLK, b=.01); m.tube([(-.44, .92, -1.40), (-.42, .70, -1.56), (-.34, .46, -1.50), (.34, .46, -1.50), (.42, .70, -1.56), (.44, .92, -1.40)], .021, col=BLK, round_=.09, ro=.45); m.rod((-.415, .69, -1.555), (.415, .69, -1.555), .018, col=BLK, ro=.45)
    if l < 2: m.rod((-.12, .53, -1.44), (.12, .53, -1.44), .048, col=GRY, me=.6, ro=.45); m.box((0, .53, -1.51), (.09, .032, .008), col=STL, b=.006, me=.8, ro=.35)
    # steering wheel
    c, ax = V(-.345, 1.02, -.30), unit(V(0, .42, .91)); X = V(1, 0, 0); U = np.cross(ax, X); m.rod(c - ax * .02, c - ax * .24, .022, col=BLK); m.part = BAR; n = [33, 19, 11][l]; m.tube([c + .165 * (X * math.cos(t) + U * math.sin(t)) for t in np.linspace(0, 2 * pi, n)], .0145, col=BLK, seg=[9, 6, 4][l], cap=False, ro=.75); m.rod(c - ax * .025, c + ax * .006, .042, col=BLK, ro=.6)
    for t in (.15, pi - .15, 1.5 * pi): e = c + .160 * (X * math.cos(t) + U * math.sin(t)); m.rod(c - ax * .008, e, [.013, .010], col=DRK, me=.3, ro=.5)
    m.part = 0; rider(m, (-.345, .72, .27), (.12, .44, -.46), (.15, .80, -.13), (.155, 1.055, -.285), (.10, .045, .02), (.42, .42, .40), lean=-.17, wheelhands=True)
    return m, ZZ, R, dict(hood=[1.25, -.80], look=.17, lean=.12, eye=[-.345, 1.46, .26], bar=[*c, *ax, 1.9], lamp=dict(h=[[s * .275, .775, -1.44, .07] for s in (-1, 1)], t=[[s * .57, .94, 1.55, .05] for s in (-1, 1)]))
def buggy(l):                                                                     # a sand rail: a bent-tube frame, two seats, a V8 behind them, a nitrous bottle and a flag on a whip
    m = Mesh(l); ZF, ZR, RF, RR = -1.32, 1.24, .345, .425; rim = (.62, .62, .63); ZZ = [(-.80, ZF, .20), (.80, ZF, .20), (-.80, ZR, .36), (.80, ZR, .36)]; S2 = (-1, 1); T = lambda q, r=.022, k=PAINT, c=BLK, **o: m.tube(q, r, k=k, col=c, **{'round_': .09, 'ro': .35, **o})
    for i, (x, z, w) in enumerate(ZZ): wheel(m, i, x, z, RF if i < 2 else RR, w, .195 if i < 2 else .200, rim, 8 if i < 2 else 5)
    arms(m, ZF, RF, .22, .64, .36); arms(m, ZR, RR, .24, .56, .40)
    for s in S2:
        coil(m, (s * .56, .43, ZF + .02), (s * .30, .90, ZF + .13), .040, (.75, .50, .02)); coil(m, (s * .54, .48, ZR + .06), (s * .36, 1.10, ZR - .02), .048, (.75, .50, .02))
        # frame: lower and upper rails, the cage with its back stays
        T([(s * .17, .36, -1.74), (s * .30, .30, -.95), (s * .47, .28, -.40), (s * .47, .28, .62), (s * .33, .34, 1.02), (s * .25, .42, 1.66)]); T([(s * .17, .36, -1.74), (s * .17, .50, -1.72), (s * .31, .64, -.98), (s * .50, .74, -.48), (s * .53, .76, .30), (s * .52, .84, .70), (s * .36, .86, 1.10), (s * .25, .74, 1.66), (s * .25, .42, 1.66)])
        T([(s * .50, .74, -.50), (s * .475, 1.20, -.22), (s * .44, 1.51, -.02), (s * .43, 1.555, .16), (s * .43, 1.55, .62), (s * .50, 1.16, .73), (s * .50, .28, .66)], .024); T([(s * .43, 1.54, .60), (s * .36, 1.13, 1.20), (s * .25, .74, 1.66)])
        if l < 2: T([(s * .47, .30, -.40), (s * .53, .76, .28)], .016, round_=0); T([(s * .50, .30, .62), (s * .53, .75, .14)], .016, round_=0); T([(s * .50, 1.16, .73), (s * .36, .86, 1.10)], .016, round_=0)
        m.panel(lambda u, v: V(s * (.475 + .045 * v + .012 * math.sin(v * pi)), .29 + .44 * v, -.42 + 1.06 * u + .02 * v), [7, 4, 2][l], [5, 3, 2][l], PAINT, BLK, out=V(0, .5, 0))
        x = s * .235; m.loft([(-.06, .425, .165, .050, 3.2, x), (-.02, .435, .195, .070, 3.4, x), (.22, .415, .200, .065, 3.4, x), (.40, .41, .185, .06, 3.4, x)], col=SEAT, ro=.65); a = np.linspace(0, 2 * pi, [19, 12, 8][l])
        m.grid(np.array([[(x + w * np.sign(math.cos(t)) * abs(math.cos(t)) ** .55, y + .01 * math.sin(t), z + d * np.sign(math.sin(t)) * abs(math.sin(t)) ** .7) for t in a] for y, w, d, z in ((.38, .190, .07, .40), (.55, .205, .080, .43), (.78, .205, .070, .48), (.94, .175, .060, .515), (1.00, .115, .045, .53), (1.16, .110, .040, .56), (1.21, .07, .025, .565))]), GEN, SEAT, closed=True, ro=.65)
        if l < 2: [m.tube([(x + e * .10, .985, .455), (x + e * .08, .80, .395), (x + e * .09, .52, .335)], .013, col=(.42, .02, .015), ro=.8) for e in S2]
    for q in ([(-.17, .36, -1.74), (.17, .36, -1.74)], [(-.17, .50, -1.72), (.17, .50, -1.72)], [(-.31, .64, -.98), (.31, .64, -.98)], [(-.50, .74, -.49), (.50, .74, -.49)], [(-.44, 1.51, -.02), (.44, 1.51, -.02)], [(-.43, 1.55, .61), (.43, 1.55, .61)], [(-.50, 1.10, .73), (.50, 1.10, .73)], [(-.25, .74, 1.66), (.25, .74, 1.66)], [(-.25, .42, 1.66), (.25, .42, 1.66)]): T(q, .020, round_=0)
    T([(-.33, .62, ZF + .10), (-.30, .93, ZF + .13), (.30, .93, ZF + .13), (.33, .62, ZF + .10)], .019); T([(-.42, 1.50, .02), (.42, 1.54, .60)], .016, round_=0); T([(-.36, 1.13, 1.20), (.36, 1.13, 1.20)], .019, round_=0)
    # nose, floor, wall behind the seats, dash
    m.loft([(-1.71, .43, .10, .035, 3.2), (-1.66, .435, .155, .060, 3.4), (-1.35, .455, .205, .105, 3.6), (-.98, .475, .285, .155, 4), (-.52, .52, .465, .215, 4.5), (-.39, .52, .478, .220, 4.5)], PAINT); m.panel(lambda u, v: V((u - .5) * .94, .30, -.56 + 1.2 * v), 3, 3, GEN, (.30, .30, .31), out=V(0, -2, 0), me=.6, ro=.5); m.panel(lambda u, v: V((u - .5) * .96, .30 + .52 * v, .66), 3, 3, GEN, (.30, .30, .31), out=V(0, .5, 2), me=.6, ro=.5)
    m.loft([(-.56, .72, .44, .05, 5), (-.46, .755, .47, .065, 5), (-.38, .745, .47, .060, 5), (-.35, .72, .45, .04, 5)], col=BLK, ro=.7); m.box((-.235, .845, -.42), (.075, .042, .035), col=BLK, b=.016, ro=.5); m.quad([(-.295, .815, -.383), (-.175, .815, -.383), (-.175, .875, -.383), (-.295, .875, -.383)], GEN, (.10, .16, .13), n=(0, 0, 1), ro=.15)
    if l < 2: [m.box((.05 + q * .07, .745, -.343), (.016, .012, .006), col=(.5, .03, .02) if q == 0 else GRY, b=.004, ro=.4) for q in range(5)]; m.rod((0, .32, .06), (0, .62, .02), .011, col=STL, k=CHROME, me=1, ro=.2); m.lathe([(-.022, .002), (-.016, .020), (.016, .020), (.022, .002)], V(0, .64, .02), GEN, (.5, .02, .015), 10, ro=.3)
    # nitrous: a blue bottle across the car, with its valve and a braided line
    c = V(0, .985, .86); m.lathe([(-.27, .002), (-.268, .050), (-.235, .082), (.17, .082), (.215, .060), (.235, .026), (.262, .024), (.264, .002)], c, GEN, (.010, .075, .42), [22, 13, 8][l], me=.2, ro=.22); m.box(c + V(.290, .012, 0), (.026, .030, .022), col=STL, k=CHROME, me=1, ro=.25, b=.006)
    if l < 2:
        for x in (-.16, .10): m.lathe([(x - .014, .087), (x + .014, .087)], c, GEN, STL, [22, 13][l], me=.9, ro=.3); T([(x, .90, .86), (x, .86, .90), (x * 1.6, .85, .98)], .010, GEN, BLK)
        m.lathe([(-.105, .0835), (.045, .0835)], c, GEN, (.75, .75, .74), [22, 13][l], ro=.4); m.tube([(.30, 1.01, .86), (.33, 1.06, .95), (.20, 1.10, 1.10), (.06, 1.06, 1.20)], .007, col=STL, k=CHROME, me=.9, ro=.35, seg=6, round_=.05)
    # engine: a V8 with its gearbox behind it, eight open pipes on top, headers into two raised megaphones
    m.box((0, .56, 1.16), (.15, .13, .27), col=GRY, b=.03, me=.5, ro=.5); m.box((0, .40, 1.16), (.12, .05, .25), col=BLK, b=.02, ro=.6); m.loft([(1.40, .52, .17, .15, 3), (1.52, .50, .14, .12, 3), (1.80, .47, .10, .09, 3), (1.88, .47, .07, .06, 2.5)], col=GRY, me=.5, ro=.5); m.lathe([(-.40, .035), (.40, .035)], V(0, .40, ZR), GEN, GRY, [12, 8, 5][l], me=.6, ro=.4)
    for s in S2:
        R_ = np.array([[math.cos(.75), s * math.sin(.75), 0], [-s * math.sin(.75), math.cos(.75), 0], [0, 0, 1]]); m.box((s * .155, .73, 1.16), (.075, .070, .255), col=GRY, b=.012, me=.5, ro=.5, rot=R_); m.box((s * .215, .795, 1.16), (.060, .028, .245), k=PAINT, b=.018, rot=R_, ro=.4)
        for q in range([4, 4, 0][l]):
            z = .97 + q * .127; m.tube([(s * .21, .66, z), (s * .31, .62, z + .02), (s * .345, .66, z + .10), (s * .33, .78, 1.52 + q * .02)], .019, col=(.50, .46, .40), k=CHROME, me=.95, ro=.32, round_=.05, seg=[10, 6][l]); m.tube([(s * .055, .82, z), (s * .062, .93, z), (s * .064, .975, z), (s * .066, .990, z)], [.026, .025, .029, .038], col=STL, k=CHROME, me=1, ro=.2, seg=[12, 7][l], cap=False); m.fan([(s * .064 + .024 * math.cos(t), .965, z + .024 * math.sin(t)) for t in np.linspace(0, 2 * pi, 9)[:-1]], V(0, 1, 0), col=BLK)
        a, b = V(s * .33, .78, 1.50), V(s * .33, 1.02, 2.02); m.tube([a, a + (b - a) * .35, b], [.040, .046, .062], col=(.50, .46, .40), k=CHROME, me=.95, ro=.30, cap=False); d = unit(b - a); u = np.cross(d, [1, 0, 0]); m.fan([b - d * .02 + .058 * (V(1, 0, 0) * math.cos(t) + u * math.sin(t)) for t in np.linspace(0, 2 * pi, 13)[:-1]], d, col=(.008, .008, .008), ro=.95)
        # what comes out of them with the nitrous on (part 119, drawn only then, stretched from `flame`)
        m.part = 119; g = lambda t, r: [b + d * t + r * (V(1, 0, 0) * math.cos(q) + u * math.sin(q)) for q in np.linspace(0, 2 * pi, [11, 8, 6][l])]
        for prof, col in ((((.10, .050), (.26, .095), (.50, .085), (.80, .042), (1.02, .001)), (.98, .38, .13)), (((0, .052), (.08, .074), (.22, .070), (.40, .038), (.52, .002)), (.22, .42, 1.0))): m.grid(np.array([g(t, r) for t, r in prof]), 15, col, closed=True)
        m.part = 0
        m.rod((s * .33, .86, 1.66), (s * .25, .74, 1.62), .010, col=BLK)
        for x in (.12, .34): c = V(s * x, 1.585, -.075); m.quad([c + V(-.07, -.055, 0), c + V(.07, -.055, 0), c + V(.07, .055, 0), c + V(-.07, .055, 0)], HEAD, STL, n=(0, 0, -1)); m.box(c + V(0, 0, .030), (.078, .063, .028), col=BLK, b=.016, ro=.45)
        tail(m, (s * .20, .80, 1.70), .045, .024); m.tube([(s * .52, 1.02, -.32), (s * .60, 1.05, -.33)], .010, col=BLK); m.box((s * .665, 1.055, -.325), (.070, .045, .018), col=BLK, b=.016, ro=.5); m.quad([(s * .665 - .06, 1.018, -.305), (s * .665 + .06, 1.018, -.305), (s * .665 + .06, 1.092, -.305), (s * .665 - .06, 1.092, -.305)], MIRROR, STL, n=(0, 0, 1), me=1, ro=.05)
    m.box((0, .62, 1.86), (.02, .02, .02), col=BLK); w = [(.50, 1.16, .73), (.52, 1.75, .78), (.53, 2.35, .90), (.53, 2.62, .99)]; m.tube(w, [.007, .005, .004], col=(.8, .8, .78), seg=5, ro=.4)
    for e in S2: m.panel(lambda u, v: V(.53 + .004 * e + .035 * math.sin(u * 5) * u, 2.60 - .20 * v * (1 - .55 * u) - .05 * u, .985 - .055 * v + .30 * u), [7, 4, 3][l], 2, GEN, (.95, .20, .02), out=V(.53 - e, 2.5, 1.1), ro=.7)
    # steering wheel and driver
    c, ax = V(-.235, .845, -.17), unit(V(0, .36, .93)); X = V(1, 0, 0); U = np.cross(ax, X); m.rod(c - ax * .02, c - ax * .24, .018, col=BLK); m.part = BAR; m.tube([c + .145 * (X * math.cos(t) + U * math.sin(t)) for t in np.linspace(0, 2 * pi, [33, 19, 11][l])], .0145, col=BLK, seg=[9, 6, 4][l], cap=False, ro=.75); m.rod(c - ax * .025, c + ax * .006, .035, col=GRY, me=.6, ro=.4)
    for t in (0, pi, 1.5 * pi): e = c + .14 * (X * math.cos(t) + U * math.sin(t)); m.rod(c - ax * .008, e, [.013, .010], col=STL, k=ALLOY, me=.8, ro=.35)
    m.part = 0; rider(m, (-.235, .435, .26), (.055, .355, -.62), (.12, .62, -.26), (.135, .875, -.155), (.045, .045, .05), (.75, .75, .73), lean=-.17, wheelhands=True)
    return m, ZZ, RF, dict(rr=RR, tall=1.66, hood=[1.02, -.60], look=.12, lean=.10, eye=[-.235, 1.20, .25], bar=[*c, *ax, 1.9], flame=[.33, 1.02, 2.02], lamp=dict(h=[[s * .23, 1.585, -.08, .10] for s in S2], t=[[s * .20, .80, 1.70, .05] for s in S2]))
l2s = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * np.maximum(c, 1e-9) ** (1 / 2.4) - .055)
def write(name, f):
    recs, spans, base, lo, hi = [], [], 0, None, None
    for l in range(3):
        m, ZZ, RF, ex = f(l); rows = []
        for p, n, uv, k, col, me, ro, part in m.T:
            q = np.zeros((len(p) * 3, 14)); q[:, 0:3] = p.reshape(-1, 3); q[:, 3:6] = unit(n.reshape(-1, 3)); q[:, 6:8] = uv.reshape(-1, 2); q[:, 8] = k; q[:, 9:12] = l2s(np.array(col, float)); q[:, 12] = me; q[:, 13] = ro; rows.append(np.c_[q, (part.reshape(-1) if isinstance(part, np.ndarray) else np.full(len(q), part))])
        Q = np.concatenate(rows)
        if l == 0: S = np.abs(Q[:, :3]).max() / 32767; b = Q[(Q[:, 14] < 100) | (Q[:, 14] > 129)]; lo, hi = b[:, :3].min(0), b[:, :3].max(0)
        r = np.zeros(len(Q), [('p', '<i2', 3), ('pt', 'u1'), ('k', 'u1'), ('n', 'i1', 3), ('m', 'u1'), ('c', 'u1', 3), ('r', 'u1'), ('uv', '<u2', 2)]); r['p'] = np.round(Q[:, :3] / S); r['pt'] = Q[:, 14]; r['k'] = Q[:, 8]; r['n'] = np.round(Q[:, 3:6] * 127); r['m'] = Q[:, 12] * 255; r['c'] = np.round(Q[:, 9:12].clip(0, 1) * 255); r['r'] = Q[:, 13] * 255; keep = np.isin(Q[:, 8], [HEAD, TAIL, PLATE]); r['uv'] = np.where(keep[:, None], Q[:, 6:8].clip(0, 1) * 65535, 0)
        u, inv = np.unique(np.frombuffer(r.tobytes(), 'V20'), return_inverse=True); recs.append(u.tobytes()); spans.append((base + inv.ravel()).astype('<u4')); base += len(u)
    I = np.concatenate(spans); lods, at = [], 0
    for q in spans: lods.append([[at, len(q)], [0, 0], [0, 0]]); at += len(q)
    f3 = lambda a: [round(float(v), 3) for v in a]; rr = ex.pop('rr', RF); hi = np.minimum(hi, [9, ex.pop('tall', 9), 9]); h = dict(n=name, s=S, nv=base, ni=len(I), lods=lods, wheels=[[x, RF if z < 0 else rr, z, RF if z < 0 else rr, w] for x, z, w in ZZ], lo=[f3(lo)[0], 0., f3(lo)[2]], hi=f3(hi), tex=False, ground=f3([hi[0], lo[2], hi[2]]), **ex); j = json.dumps(h, default=float).encode(); j += b' ' * (-(len(j) + 4) % 4)
    open(f'{APP}/cars/{name}.bin', 'wb').write(gzip.compress(len(j).to_bytes(4, 'little') + j + b''.join(recs) + I.tobytes(), 9, mtime=0)); print(f"{name}: {np.round(hi - lo, 2).tolist()} m, tris {[len(q) // 3 for q in spans]}, verts {base}, {os.path.getsize(f'{APP}/cars/{name}.bin') // 1024} kB, low point {lo[1]:.3f}")
if __name__ == '__main__':
    for n in sys.argv[1:] or ('quad', 'sportquad', 'sxs', 'buggy'): write(n, globals()[n])
