"""Animals of the countryside: writes apps/hanover/data/beasts.bin (shapes and joints for src/beasts.js).   python build_beasts.py [preview DIR [name ...]]
Everything is modelled here from tables of measurements, in metres, standing, nose towards +z. A shape is one smooth solid (distance fields, ../people/sdf.py) cut to two levels of detail, with eyes, ears, manes and antlers laid in.
A corner is 20 bytes: x y z shade (int16, 1/8000 m), normal and gloss (int8), chain and three weights (u8), masks skin / points / pale / kind (u8).
Chains: 0 trunk, 1 neck and head (weights: neck, head, jaw), 2 to 5 legs front left, front right, hind left, hind right (hip, knee, fetlock), 6 tail, 7 and 8 ears, 9 and 10 wings (shoulder, wrist), 11 antlers, 12 mane (neck, head, how freely it swings)."""
import sys, os, json, struct, gzip, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE + '/../people'); from sdf import *
OUT = HERE + '/../../../apps/hanover/data/beasts.bin'; SC = 8000
A = lambda *a: np.array(a, F)
def tube(p, R, x0=0., n=2., wedge=0.):
    """a solid along a bent line in the plane of travel. Rows: y, z, half width, half depth, and x (for legs, which lean). wedge: broader in front than below, like a forehead over a jaw"""
    R = np.asarray(R, F); X = R[:, 4] if R.shape[1] > 4 else np.full(len(R), x0, F); best = None
    x, y, z = p[..., 0], p[..., 1], p[..., 2]; L = np.full(x.shape, 1e9, F); T = np.zeros(x.shape + (4,), F); S = np.zeros(x.shape, F); E = np.zeros(x.shape, F)
    for i in range(len(R) - 1):
        a, b = R[i], R[i + 1]; dy, dz = b[0] - a[0], b[1] - a[1]; l2 = dy * dy + dz * dz + 1e-12; t0 = ((y - a[0]) * dy + (z - a[1]) * dz) / l2; t = np.clip(t0, 0, 1); oy, oz = y - a[0] - dy * t, z - a[1] - dz * t; xx = X[i] + (X[i + 1] - X[i]) * t; q = oy * oy + oz * oz; l = np.sqrt(l2)
        side = (oz * dy - oy * dz) / l; e = np.where(((i == 0) & (t0 < 0)) | ((i == len(R) - 2) & (t0 > 1)), (oy * dy + oz * dz) / l, 0); s = np.where(e != 0, side, np.sign(side) * np.sqrt(np.maximum(q, 0)))
        h = a[2:4] + (b[2:4] - a[2:4]) * t[..., None]; m = q < L; L = np.where(m, q, L); T[..., 0] = np.where(m, h[..., 0], T[..., 0]); T[..., 1] = np.where(m, h[..., 1], T[..., 1]); T[..., 2] = np.where(m, xx, T[..., 2]); S = np.where(m, s, S); E = np.where(m, e, E)
    u = x - T[..., 2]; w, d = T[..., 0], T[..., 1]; w = w * (1 - wedge * np.clip(S / d, -1, 1)) if wedge else w; k = ((np.abs(u) / w) ** n + (np.abs(S) / d) ** n + (np.abs(E) / np.minimum(w, d)) ** n) ** (1 / n); r = np.sqrt(u * u + S * S + E * E); return np.where(k < .05, -np.minimum(w, d), r * (1 - 1 / np.maximum(k, .05)))
def trunk(p, R, n=2.25, wide=.47):
    """the body: rows z, top, bottom, half width, front to back"""
    R = np.asarray(R, F); z = p[..., 2]; Q = spline(z, R[:, 0], R[:, 1:]); top, bot, w = Q[..., 0], Q[..., 1], np.maximum(Q[..., 2], .01); c = bot + (top - bot) * wide; dy = p[..., 1] - c; h = np.where(dy > 0, top - c, c - bot); h = np.maximum(h, .01); lo, hi = R[:, 0].min(), R[:, 0].max(); e = np.maximum(np.maximum(lo - z, z - hi), 0); q = np.minimum(w, h) * .55
    k = ((np.abs(p[..., 0]) / w) ** n + (np.abs(dy) / h) ** n + (e / q) ** 2) ** (1 / n); r = np.sqrt(p[..., 0] ** 2 + dy * dy + e * e); return np.where(k < .1, -np.minimum(w, h) * .9, r * (1 - 1 / np.maximum(k, .1))) * .9
mir = lambda p: np.concatenate([np.abs(p[..., :1]), p[..., 1:]], -1)
def along(p, a, b): a, b = np.asarray(a, F), np.asarray(b, F); d = b - a; return ((p[..., 1] - a[0]) * d[0] + (p[..., 2] - a[1]) * d[1]) / (d @ d)
def bez(P, n):                                  # a smooth line through a few rows
    P = np.asarray(P, F); t = np.concatenate([[0], np.cumsum(np.hypot(np.diff(P[:, 0]), np.diff(P[:, 1])))]); return spline(np.linspace(0, t[-1], n).astype(F), t, P)
NZ = Noise(41)
def hoof(p, x, z, w, l, h, cloven, pt=0.):      # toe forward; flat underneath
    q = mir(p) - A(x, 0, z); y = np.clip(q[..., 1] / h, 0, 1); g = w * (1 - .22 * y); d = np.maximum(np.abs(q[..., 1] - h * .5) - h * .5, 0); f = ell(np.stack([q[..., 0], q[..., 1] * 0, q[..., 2] + y * l * .35], -1), (0, 0, 0), (1, 1, 1)) ; k = np.sqrt((q[..., 0] / g) ** 2 + ((q[..., 2] + y * l * .30) / (l * (1 - .18 * y))) ** 2); s = np.hypot(q[..., 0], q[..., 2] + y * l * .30) * (1 - 1 / np.maximum(k, .05)); s = smax(s, np.abs(q[..., 1] - h * .5) - h * .5, .012)
    if cloven: s = smax(s, .006 - np.abs(q[..., 0]) - np.maximum(-q[..., 2] - l * .1, 0) * .6, .008)
    return s
class Beast:
    """tables -> solid, joints, weights, masks. Joints of a leg: hip or shoulder, knee or hock, fetlock, ground (y, z)"""
    def __init__(s, name, **k): s.name = name; s.wing = False; s.__dict__.update(k)
    def legs(s, p, hind):
        q = mir(p); R = s.hind if hind else s.fore
        if R is None: return np.full(p.shape[:-1], 9., F)
        d = tube(q, R, n=2.)
        for c, r in (s.hindx if hind else s.forex): d = smin(d, ell(q, c, r), s.kl)
        return d
    def hooves(s, p): r = 1e9; return min_(*[hoof(p, *h) for h in s.hoof]) if s.hoof else np.full(p.shape[:-1], 9., F)
    def body(s, p):
        d = trunk(p, s.trunk, s.tn, s.wide); q = mir(p)
        for c, r in s.lumps: d = smin(d, ell(q, c, r), s.kb)
        return d
    def neckf(s, p): return tube(p, s.nk)
    def headf(s, p):
        d = tube(p, s.hd, n=getattr(s, 'hn', 2.3), wedge=getattr(s, 'wedge', 0)); q = mir(p)
        for c, r in s.headx: d = smin(d, ell(q, c, r), s.kh)
        for c, r, k in s.dents: d = smax(d, -ell(q, c, r), k)
        if hasattr(s, 'slit') and not s.wing: a, u = s.lip(p); d = np.maximum(d, -np.maximum(np.maximum(np.abs(a) - .0032 * s.size, -d - .010 * s.size), np.maximum(-u, u - 1) * .1))
        return d
    def lip(s, p): a, b = A(*s.slit[:2]), A(*s.slit[2:]); t = along(p, a, b); y, z = p[..., 1] - a[0], p[..., 2] - a[1]; d = b - a; return (y * d[1] - z * d[0]) / np.hypot(*d) + .010 * np.sin(np.clip(t, 0, 1) * 3.14) * s.size, t      # distance from the line of the mouth, and how far back along it
    def tailf(s, p): return tube(p, s.tl)
    def solid(s, p):
        b = smin(s.body(p), s.neckf(p), s.kn); b = smin(b, s.legs(p, 0), s.kl); b = smin(b, s.legs(p, 1), s.kl); h = s.headf(p); b = smin(b, h, s.kh); b = np.minimum(b, s.hooves(p)); b = smin(b, s.tailf(p), s.kt)
        for f in s.more: b = f(p, b)
        return b
    def weigh(s, p):
        n = len(p); C = np.zeros(n, int); W = np.zeros((n, 3), F); b = s.body(p); near = lambda d, o, k: np.clip(.5 + (o - d) / (2 * k), 0, 1); lf, lh, nk, hd, tl, hf = s.legs(p, 0), s.legs(p, 1), s.neckf(p), s.headf(p), s.tailf(p), s.hooves(p)
        for hind, l in ((0, lf), (1, lh)):
            if (s.hind if hind else s.fore) is None: continue
            J = s.JH if hind else s.JF; same = np.abs(p[:, 2] - J[0][1]) < s.gap; hv = (hf < l) & same; on = np.maximum(near(l, np.minimum(b, nk), s.wl), hv) * (1 - sm(J[0][0] - s.ramp, J[0][0] + .02, p[:, 1])) * same; m = on > .004; C[m] = (4 if hind else 2) + (p[m, 0] < 0); W[m, 0] = on[m]; y = p[:, 1]; W[m, 1] = (1 - sm(J[1][0] - s.kr, J[1][0] + s.kr, y))[m] * (on[m] > .5); W[m, 2] = (1 - sm(J[2][0] - s.kr * .6, J[2][0] + s.kr * .6, y))[m] * (on[m] > .5)
        t = along(p, s.JN[0], s.JN[1]); w = sm(-.12, s.nr, t) * np.maximum(near(np.minimum(nk, hd), b, s.wn), sm(s.nr * .7, s.nr, t)) * (p[:, 2] > s.JN[0][1] - .3 * s.size) * (np.minimum(lf, hf) > np.minimum(nk, hd) - s.wl); m = w > .004; m &= (C == 0) | (W[:, 0] < w); C[m] = 1; W[m, 0] = w[m]; th = along(p, s.JN[1], s.JN[2]); u = sm(-.16, .16, th) * near(hd, np.maximum(nk, hd - 1), .03 * s.size + .01); u = np.where(t > .55, np.maximum(u, sm(-.05, .2, th)), 0); W[m, 1] = u[m]; W[m, 2] = (s.jaw(p) * (u > .8))[m]
        m = (tl < np.minimum(b, lh) + .004) & (p[:, 2] < s.JT[1] + .02 * s.size); d = s.taillen(p); C[m] = 6; W[m] = 0; W[m, 0] = d[m]
        return C, W
    def taillen(s, p): R = np.asarray(s.tl, F); L = np.concatenate([[0], np.cumsum(np.hypot(np.diff(R[:, 0]), np.diff(R[:, 1])))]); i = np.argmin((p[:, 1:2] - R[None, :, 0]) ** 2 + (p[:, 2:3] - R[None, :, 1]) ** 2, 1); return (L[i] / L[-1]).astype(F)
    def jaw(s, p): a, b = s.jawl; t = along(p, a, b); y = p[:, 1] - (a[0] + (b[0] - a[0]) * t); n = A(b[1] - a[1], -(b[0] - a[0])); n = n / np.hypot(*n); d = (p[:, 1] - a[0]) * n[0] + (p[:, 2] - a[1]) * n[1]; return sm(.012 * s.size, -.012 * s.size, d) * sm(-.05, .35, t)
def min_(*a):
    r = a[0]
    for q in a[1:]: r = np.minimum(r, q)
    return r
def ear(p, c, L, w, th, out, up, fwd, cup=.6):  # a leaf with a hollow towards the front: c its root, (out, up, back) the way it points
    d = A(out, up, fwd); d = d / np.linalg.norm(d); f = A(0, .0, 1.); f = f - d * (f @ d); f /= np.linalg.norm(f); g = np.cross(d, f); q = p - np.asarray(c, F); a, b, e = q @ d, q @ g, q @ f; t = np.clip(a / L, 0, 1); r = w * np.sin(np.pi * np.clip(t * .86 + .10, 0, 1)) ** .8; e = e - cup * b * b / w; return np.maximum(np.sqrt((b / np.maximum(r, .002)) ** 2 + (e / th) ** 2 + (np.maximum(np.maximum(a - L, -a), 0) / th) ** 2) - 1, -1) * th * .7
KIND = {'coat': 0, 'horn': 1, 'eye': 2, 'tag': 3, 'hair': 4, 'ear': 5, 'plume': 6, 'bill': 7, 'lid': 8}
class Ear:      # the leaf and its masks: skin = the hollow inside, points = the hairy rim
    def __init__(s, *k): s.k = k
    def __call__(s, p): return ear(p, *s.k)
    def mask(s, Q, NN, side):
        c, L, w, th, out, up, fwd, cup = (*s.k, .6)[:8]; d = A(out, up, fwd); d = d / np.linalg.norm(d); f = A(0, 0, 1.); f = f - d * (f @ d); f /= np.linalg.norm(f); g = np.cross(d, f); m = A(side, 1, 1); q = Q * m - np.asarray(c, F); a, b = q @ d, q @ g; t = np.clip(a / L, 0, 1); r = np.maximum(w * np.sin(np.pi * np.clip(t * .86 + .10, 0, 1)) ** .8, .002); e = np.clip(np.abs(b) / r, 0, 1); fr = sm(-.1, .5, (NN * m) @ f); return np.stack([fr * sm(.95, .45, e) * sm(1, .8, t) * sm(-.02, .12, t), np.maximum(sm(.5, 1, e), sm(.72, 1, t)) * sm(.06, .2, t), np.zeros(len(Q), F)], 1).astype(F)
class Eye:      # ball, two lids and, for the big ones, lashes. r: outwards, up, along; tilt of the slit, how far open
    def __init__(s, c, r, tilt, wide, lid=.005, low=0., yaw=0.): s.c, s.r, s.a, s.o, s.l, s.low, s.t = c, r, np.radians(tilt), wide, lid, low, np.radians(yaw)      # yaw: turned towards the front
    def uv(s, p): y, z0, x0 = p[:, 1] - s.c[1], p[:, 2] - s.c[2], np.abs(p[:, 0]) - s.c[0]; z = z0 * np.cos(s.t) - x0 * np.sin(s.t); return x0 * np.cos(s.t) + z0 * np.sin(s.t), y * np.cos(s.a) - z * np.sin(s.a), z * np.cos(s.a) + y * np.sin(s.a)
    def ball(s, p): return ell(np.stack(s.uv(p), 1), (0, 0, 0), s.r)
    def gap(s, u): return s.o * (1 - (u / (s.r[2] * 1.02)) ** 2)
    def lid(s, p): x, v, u = s.uv(p); return smax(ell(np.stack([x, v, u], 1), (0, 0, 0), tuple(q + s.l * k for q, k in zip(s.r, (1, 1.5, 1.5)))), s.gap(u) - np.abs(v + s.low), s.l * .6)
    def lash(s, p): x, v, u = s.uv(p); e = x - s.r[0] * np.sqrt(np.clip(1 - (u / s.r[2]) ** 2 * .9, .05, 1)); return np.maximum(np.maximum(np.abs(v - np.maximum(s.gap(u), 0) - .003 + e * .55) - .0016, np.maximum(-e - .004, e - .017)), np.abs(u) - s.r[2] * .95)
    def sit(s, b, k=.76):      # moved in or out until a third of the ball looks out of the skull
        x = np.arange(0, .3, .0005, F); q = np.stack([x, x * 0 + s.c[1], x * 0 + s.c[2]], 1); s.c = (float(x[b.solid(q) < 0].max()) - s.r[0] * k, *s.c[1:]); return s
    def parts(s, h, near=(90, 90, 40)):
        lo = np.array(s.c) - np.full(3, max(s.r)) * 1.35 - .012; hi = 2 * np.array(s.c) - lo; hi[0] += .012; bx = (tuple(lo), tuple(hi)); L = [('eye', s.ball, bx, h, (near[0], 8), 'eye'), ('lid', s.lid, bx, h, (near[1], 0), 'lid')]
        return L + ([('lash', s.lash, bx, h * .55, (near[2], 0), 'lid')] if near[2] else [])
def lens(b):
    """the head is cut finer than the rest: space around it is magnified before meshing and shrunk back afterwards. Returns there, back, by how much, growth of the box"""
    if not getattr(b, 'focus', None): return (lambda p: p), (lambda p: p), (lambda p: 1.), 0.
    y, z, R, m = b.focus; c = A(0, y, z); r = np.linspace(0, 6, 6001); g = np.concatenate([[0], np.cumsum(1 + (m - 1) * (1 - sm(R, R * 1.7, r[1:].astype(F)))) * (r[1] - r[0])])
    def go(p, X, Y): v = p - c; d = np.linalg.norm(v, axis=-1); return (c + v * (np.interp(d, X, Y) / np.maximum(d, 1e-9))[..., None]).astype(F)
    def big(p): d = np.linalg.norm(p - c, axis=-1); return (np.maximum(d, 1e-9) / np.maximum(np.interp(d, g, r), 1e-9)).astype(F)
    return (lambda p: go(p, r, g)), (lambda p: go(p, g, r)), big, float(g[-1] - r[-1])
def skin_of(f, y0, y1, z0, z1, w, h=.012):      # half width of a solid at (y, z), and its upper edge at z: for what hangs on it
    Y, Zz, X = np.arange(y0, y1, h), np.arange(z0, z1, h), np.arange(0, w, h * .5); g = np.stack(np.meshgrid(X, Y, Zz, indexing='ij'), -1).astype(F); d = f(g.reshape(-1, 3)).reshape(g.shape[:3]); H = (d < 0).sum(0) * h * .5; top = np.where((d[0] < 0).any(0), Y[len(Y) - 1 - np.argmax((d[0] < 0)[::-1], 0)], y0)
    from scipy.ndimage import map_coordinates as mc, gaussian_filter as gf; H = gf(H, 1.2); top = gf(top, 2.); return (lambda y, z: mc(H, [(y - y0) / h, (z - z0) / h], order=1, mode='nearest')), (lambda z: np.interp(z, Zz, top))
def shade(f, P, N, k=1.):
    o = np.zeros(len(P), F)
    for d in (.02, .05, .10, .18): o += np.clip(d * k - f(P + N * d * k), 0, d * k) / (d * k) * (.30 if d < .15 else .18)
    return np.clip(1 - o * .85, .15, 1)
def tidy(P, T):
    T = T[np.linalg.norm(fnorm(P, T), axis=1) > 1e-11]; u = np.unique(T); m = np.zeros(len(P), int); m[u] = np.arange(len(u)); return P[u], m[T]
def spread(b, P, T):
    """weights of the joints, worked out on the fine mesh and then spread along the skin, so that a bend is shared by a hand's breadth of it and folds nowhere. Returns a lookup for any corners"""
    from scipy.sparse import coo_matrix, diags; from scipy.spatial import cKDTree
    C, W = b.weigh(P); n = len(P); e = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]); G = coo_matrix((np.ones(len(e) * 2, F), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (n, n)).tocsr(); G.data[:] = 1; G = diags(1 / np.maximum(G.sum(1).A1 if hasattr(G.sum(1), 'A1') else np.asarray(G.sum(1)).ravel(), 1)) @ G; wide = lambda v, s: soften(G, v.astype(F), int((s / b.h) ** 2 * 1.5) + 1)
    t = along(P, b.JN[0], b.JN[1]); d = np.hypot(b.JN[1][0] - b.JN[0][0], b.JN[1][1] - b.JN[0][1]); nk = b.nk[0]; side = ((P[:, 2] - b.JN[0][1]) * (b.JN[1][0] - b.JN[0][0]) - (P[:, 1] - b.JN[0][0]) * (b.JN[1][1] - b.JN[0][1])) / d      # how far below the line of the neck
    N0 = np.where(C == 1, W[:, 0], 0) * (1 - sm(*getattr(b, 'under', (nk[3] * .7, nk[3] * 1.35)), side) * (1 - sm(.45, .8, t))); N1 = np.where(C == 1, W[:, 1], 0); N0 = wide(N0, .085 * b.size + .01); N1 = np.minimum(wide(N1, (.035 * b.size + .004) * (1.35 if getattr(b, 'focus', None) else 1)), 1); hd = b.headf(P); N1 = N1 * sm(.10 * b.size, .012 * b.size, hd)      # the throat belongs to the neck, or it hangs out when the head goes down
    L = [wide(np.where(C == c, W[:, 0], 0), .040 * b.size) for c in (2, 3, 4, 5)]; A0 = np.stack([N0, *L], 1); q = A0.argmax(1); o = np.sort(A0, 1); w = np.clip(o[:, -1] - o[:, -2] * (o[:, -1] < .9), 0, 1); K = np.array([1, 2, 3, 4, 5])[q]; tail = C == 6; keep = K == C; w = np.where(w > .985, 1, w)
    W2 = np.zeros((n, 3), F); W2[:, 0] = w; nn = K == 1; W2[nn, 1] = N1[nn]; W2[nn, 2] = np.where(keep & nn, W[:, 2], 0)[nn]; leg = (K > 1) & keep; W2[leg, 1:] = W[leg, 1:]; C2 = np.where(w > .004, K, 0); W2[C2 == 0] = 0; C2[tail] = 6; W2[tail] = W[tail]; tree = cKDTree(P)
    def at(Q, c=None):
        i = tree.query(Q)[1]
        if c is None: return C2[i].copy(), W2[i].copy()
        return np.stack([N0[i], N1[i]], 1)
    return at
def soften(G, v, k):
    for _ in range(k): v = G @ v
    return v
def build(b):
    """two levels: lists of (positions, normals, shade, chain, weights, masks, kind, triangles)"""
    LV = [[], []]; f = b.solid; to, back, big, gr = lens(b); G0, T0 = mesh(lambda q: f(back(q)) * big(q), A(*b.box[0]) - gr, A(*b.box[1]) + gr, b.h); P0 = back(G0); soft = spread(b, P0, T0)
    for lv in (0, 1):
        P, T = simplify(G0, T0, b.tris[lv]); P, T = tidy(back(P), T); N = grad(f, P, b.h * .4); C, W = soft(P); M = b.mask(P, C, W); hv = (b.hooves(P) < b.h * .35) if b.hoof else np.zeros(len(P), bool); LV[lv].append((P, N, shade(f, P, N, b.size) * (b.dark(P) if hasattr(b, 'dark') else 1), C, W, M, np.where(hv, KIND['horn'], 0), T))
        for q in b.inlay:
            nm, g, bx, h, tr, kind = q[:6]
            if not tr[lv]: continue
            P, T = tidy(*simplify(*mesh(g, *bx, h), tr[lv])); N = grad(g, P, h * .4)
            for s in ((1, -1) if nm in ('ear', 'eye', 'antler', 'wing', 'lid', 'lash', 'tag') else (1,)):
                Q, NN, TT = P * A(s, 1, 1), N * A(s, 1, 1), T if s > 0 else T[:, ::-1]; n = len(Q); W = np.zeros((n, 3), F); W[:, :2] = 1; C = np.full(n, 1)
                if nm == 'ear': C[:] = 7 if s > 0 else 8; W[:, 2] = 1
                if nm == 'tag': C[:] = 7 if s > 0 else 8; W[:, 2] = 1
                if nm == 'mane': w = soft(Q, 1); W[:, 0] = w[:, 0]; W[:, 1] = w[:, 1]; C[:] = 12
                if len(q) > 6 and q[6]: C, W = q[6](Q, s)
                M = np.zeros((n, 3), F)
                if nm == 'ear': M = g.mask(Q, NN, s)
                if len(q) > 7: M = q[7](Q, NN, s)
                if nm == 'mane': W[:, 2] = M[:, 2]
                LV[lv].append((Q, NN, np.full(n, .8 if nm == 'ear' else 1, F) if nm != 'mane' else np.clip(.55 + .45 * M[:, 0], .3, 1), C, W, M, np.full(n, KIND[kind]), TT))
    return LV
def join(L):
    o = [np.concatenate([q[i] for q in L]) for i in range(7)]; k = 0; T = []
    for q in L: T.append(q[7] + k); k += len(q[0])
    return o, np.concatenate(T)
def pack(o):
    P, N, S, C, W, M, K = o; n = len(P); v = np.zeros((n, 20), np.uint8); v[:, :6] = np.round(P * SC).clip(-32767, 32767).astype('<i2').view(np.uint8).reshape(n, 6); v[:, 6:8] = np.round(S * 32767).astype('<i2').view(np.uint8).reshape(n, 2); v[:, 8:11] = np.round(N * 127).astype(np.int8).view(np.uint8).reshape(n, 3); by = lambda x: np.round(np.clip(x, 0, 1) * 255).astype(np.uint8); v[:, 12] = C; v[:, 13:16] = by(W); v[:, 16:19] = by(M); v[:, 19] = K; return v
def look(o, T, R, c, sc, w, h, col=None):
    P, N, S, C, W, M, K = o
    if col is None: col = np.where(M[:, 2:3] > .5, A(.75, .72, .68), A(.16, .10, .06)); col = col + (A(.55, .33, .28) - col) * M[:, :1]; col = np.where(K[:, None] == 1, A(.06, .05, .045), col); col = np.where(K[:, None] == 2, A(.01, .01, .01), col); col = np.where(K[:, None] == 3, A(.8, .5, .02), col); col = col * S[:, None]
    return raster(P, N, col.astype(F), T, R, c, sc, w, h)
if __name__ == '__main__':
    import kinds
    names = sys.argv[3:] or list(kinds.ALL); prev = sys.argv[2] if len(sys.argv) > 2 and sys.argv[1] == 'preview' else None
    if prev:
        from PIL import Image; os.makedirs(prev, exist_ok=True)
        for n in names:
            b = kinds.ALL[n](); LV = build(b); lo, hi = map(np.asarray, b.box); c = (lo + hi) / 2; ex = hi - lo; s = min(760 / ex[2], 560 / ex[1]) * .95; I = []
            o, T = join(LV[0]); print(n, 'near', len(T), 'corners', len(o[0]), 'far', sum(len(q[7]) for q in LV[1]))
            I.append(np.concatenate([look(o, T, rot('y', -90), c, s, 760, 560), look(o, T, rot('x', 12) @ rot('y', -35), c, s, 640, 560)], 1)); CC = np.stack([(o[3] * .37) % 1, o[4][:, 0], o[4][:, 1] * .7 + o[4][:, 2] * .3], 1).astype(F); hz = b.JN[1]; hc = (0, (b.JN[1][0] + b.JN[2][0]) / 2, (b.JN[1][1] + b.JN[2][1]) / 2)
            hs = 230 / np.hypot(b.JN[1][0] - b.JN[2][0], b.JN[1][1] - b.JN[2][1]); I.append(np.concatenate([look(o, T, rot('y', -90), c, s * .62, 470, 460, CC), look(o, T, rot('x', 5) @ rot('y', -50), hc, hs, 470, 460), look(o, T, rot('x', 5), c, s * .8, 460, 460)], 1)); Image.fromarray((np.concatenate(I) * 255).astype(np.uint8)).save(f'{prev}/{n}.png')
        sys.exit()
    # ---- the file: length, JSON, corners byte by byte (all first bytes, all second ones: packs better), then the lists of corners
    H = {'scale': SC, 'kinds': {}}; V, I = [], []; nv = ni = 0
    for n in kinds.ALL:
        b = kinds.ALL[n](); LV = build(b); d = H['kinds'][n] = {'lod': [], 'neck': b.JN, 'tail': b.JT, 'fore': b.JF if b.fore is not None else None, 'hind': b.JH, 'x': [abs(b.fore[-1][4]) if b.fore is not None else 0, abs(b.hind[-1][4])], 'wing': getattr(b, 'WG', None), 'size': b.size, 'tris': []}
        d['low'] = float(min(q[2] for q in b.trunk)); d['long'] = [float(b.trunk[-1][0]), float(b.trunk[0][0])]; d['wide'] = float(max(q[3] for q in b.trunk))
        for L in LV:
            o, T = join(L); v = pack(o); assert len(v) < 65536; d['lod'].append([nv, len(v), ni, T.size]); V.append(v); I.append(T.astype('<u2').ravel()); nv += len(v); ni += T.size
        print(n, [q[1:] for q in d['lod']])
    j = json.dumps(H, separators=(',', ':'), default=float).encode(); j += b' ' * (-len(j) % 4); raw = struct.pack('<I', len(j)) + j + np.concatenate(V).T.tobytes() + np.concatenate(I).tobytes(); open(OUT, 'wb').write(gzip.compress(raw, 9, mtime=0)); print(nv, ni, os.path.getsize(OUT), 'bytes,', nv * 20 + ni * 2, 'unpacked')
