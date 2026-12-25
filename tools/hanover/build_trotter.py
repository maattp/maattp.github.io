"""The harness horse with its gear, sulky and driver: writes apps/hanover/data/trotter.bin for src/trotters.js.   python build_trotter.py [preview FILE]
Modelled here from tables of measurements (metres, standing, nose towards +z) with the distance fields of people/sdf.py; a standardbred of about 1.57 m at the withers.
A corner is 20 bytes: x y z shade (int16, 1/8000 m), normal (int8, 4th unused), chain and three weights (u8), kind and three masks (u8).
Chains: 0 horse, 1 neck and head (neck, head), 2 to 5 legs front left, front right, hind left, hind right (hip, knee, fetlock), 6 tail (how far down), 7 wheel, 8 sulky and the driver's legs, 9 driver's body and head (left out in the seat view), 10 the driver's lower arms, 11 and 12 the hobble lines left and right (from the hind leg to the front leg).
Kinds: 0 coat, 1 hair, 2 hoof, 3 eye, 4 leather, 5 jacket, 6 white cloth, 7 steel, 8 saddle pad, 9 wheel disc, 10 skin, 11 helmet, 12 rubber, 13 leg wraps, 14 number on the head, 15 hobbles"""
import sys, os, json, struct, gzip, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE + '/people'); from sdf import *
from scipy.spatial import cKDTree; from scipy.sparse import coo_matrix, diags
OUT = HERE + '/../../apps/hanover/data/trotter.bin'; SC = 8000; A = lambda *a: np.array(a, F); mir = lambda p: np.concatenate([np.abs(p[..., :1]), p[..., 1:]], -1)
# ---- solids along a bent line in the plane of travel. Rows: y, z, half width, half depth, x
def tube(p, R, n=2., wedge=0.):
    R = np.asarray(R, F); X = R[:, 4] if R.shape[1] > 4 else np.zeros(len(R), F); x, y, z = p[..., 0], p[..., 1], p[..., 2]; best = np.full(x.shape, 1e9, F); W = np.ones(x.shape, F); D = np.ones(x.shape, F); X0 = np.zeros(x.shape, F); S = np.zeros(x.shape, F); E = np.zeros(x.shape, F)
    for i in range(len(R) - 1):
        a, b = R[i], R[i + 1]; dy, dz = b[0] - a[0], b[1] - a[1]; l = np.hypot(dy, dz) + 1e-9; u = ((y - a[0]) * dy + (z - a[1]) * dz) / (l * l); t = np.clip(u, 0, 1); oy, oz = y - a[0] - dy * t, z - a[1] - dz * t; q = oy * oy + oz * oz; side = (oz * dy - oy * dz) / l; over = ((i == 0) & (u < 0)) | ((i == len(R) - 2) & (u > 1)); m = q < best
        best = np.where(m, q, best); W = np.where(m, a[2] + (b[2] - a[2]) * t, W); D = np.where(m, a[3] + (b[3] - a[3]) * t, D); X0 = np.where(m, X[i] + (X[i + 1] - X[i]) * t, X0); E = np.where(m, np.where(over, (oy * dy + oz * dz) / l, 0), E); S = np.where(m, np.where(over, side, np.sign(side) * np.sqrt(q)), S)
    u = x - X0; W = W * (1 - wedge * np.clip(S / D, -1, 1)); k = ((np.abs(u) / W) ** n + (np.abs(S) / D) ** n + (np.abs(E) / np.minimum(W, D)) ** n) ** (1 / n); r = np.sqrt(u * u + S * S + E * E); return np.where(k < .05, -np.minimum(W, D), r * (1 - 1 / np.maximum(k, .05)))
def bez(P, n): P = np.asarray(P, F); t = np.concatenate([[0], np.cumsum(np.hypot(np.diff(P[:, 0]), np.diff(P[:, 1])))]); return spline(np.linspace(0, t[-1], n).astype(F), t, P)
# the trunk: z, top, bottom, half width. A racing standardbred: long, deep in the chest, tucked up behind, croup as high as the withers
TR = np.array([[.88, 1.34, 1.04, .075], [.78, 1.45, .90, .145], [.62, 1.535, .775, .182], [.42, 1.575, .705, .205], [.22, 1.545, .690, .228], [-.02, 1.508, .715, .238], [-.28, 1.505, .795, .232], [-.50, 1.545, .895, .243], [-.70, 1.522, .985, .235], [-.86, 1.440, 1.075, .172], [-.955, 1.335, 1.165, .075]], F)
def trunk(p, n=2.15):
    z = p[..., 2]; Q = spline(z, TR[:, 0], TR[:, 1:]); top, bot, w = Q[..., 0], Q[..., 1], np.maximum(Q[..., 2], .01); c = bot + (top - bot) * .5; dy = p[..., 1] - c; h = np.maximum(np.where(dy > 0, top - c, c - bot), .01); e = np.maximum(np.maximum(TR[:, 0].min() - z, z - TR[:, 0].max()), 0); q = np.minimum(w, h) * .55
    k = ((np.abs(p[..., 0]) / w) ** n + (np.abs(dy) / h) ** n + (e / q) ** 2) ** (1 / n); r = np.sqrt(p[..., 0] ** 2 + dy * dy + e * e); return np.where(k < .1, -np.minimum(w, h) * .9, r * (1 - 1 / np.maximum(k, .1))) * .9
FORE = [[1.34, .50, .05, .12, .125], [1.18, .52, .078, .148, .150], [1.0, .50, .078, .128, .155], [.86, .47, .068, .096, .148], [.70, .475, .049, .063, .140], [.57, .485, .041, .045, .135], [.51, .49, .046, .050, .135], [.45, .485, .037, .041, .135], [.33, .478, .027, .034, .135], [.22, .478, .029, .036, .135], [.175, .485, .036, .042, .135], [.12, .515, .029, .032, .135], [.07, .545, .035, .041, .135]]
HIND = [[1.36, -.64, .08, .20, .125], [1.18, -.72, .108, .222, .142], [1.0, -.77, .098, .188, .152], [.86, -.80, .070, .124, .148], [.73, -.85, .045, .073, .143], [.63, -.905, .040, .059, .140], [.56, -.905, .042, .050, .140], [.48, -.885, .032, .042, .140], [.34, -.865, .028, .038, .140], [.22, -.85, .031, .039, .140], [.18, -.838, .038, .045, .140], [.12, -.805, .030, .034, .140], [.07, -.778, .036, .041, .140]]
LUMP = [((.108, 1.14, .62), (.098, .20, .17)), ((.118, 1.36, -.60), (.135, .125, .23)), ((.085, 1.03, .775), (.080, .13, .10)), ((.13, 1.22, -.36), (.10, .10, .12))]
NECK = bez([[1.27, .55, .110, .315], [1.42, .78, .088, .245], [1.58, .96, .072, .185], [1.73, 1.09, .063, .140], [1.83, 1.17, .057, .108], [1.862, 1.215, .050, .080]], 10)
HEAD = [[1.905, 1.205, .042, .043], [1.885, 1.255, .071, .078], [1.815, 1.340, .083, .118], [1.72, 1.43, .074, .114], [1.625, 1.51, .058, .088], [1.53, 1.585, .050, .070], [1.462, 1.638, .056, .064], [1.42, 1.668, .052, .051]]
HX = [((.044, 1.715, 1.318), (.036, .090, .090)), ((.067, 1.822, 1.383), (.028, .031, .043)), ((.060, 1.690, 1.450), (.013, .073, .022)), ((.034, 1.476, 1.672), (.025, .031, .022)), ((0, 1.396, 1.650), (.034, .025, .033)), ((0, 1.66, 1.525), (.018, .125, .048))]; DENT = [((.034, 1.468, 1.697), (.012, .023, .013), .010), ((.084, 1.762, 1.436), (.016, .020, .022), .02)]
TAIL = [[1.445, -.83, .034, .032], [1.44, -.92, .036, .035], [1.35, -.985, .046, .048], [1.17, -1.02, .062, .062], [.92, -1.035, .072, .072], [.68, -1.03, .062, .062], [.52, -1.02, .035, .037], [.44, -1.015, .010, .012]]
HOOF = [(.135, .575, .048, .064, .073), (.140, -.742, .045, .062, .073)]
def body(p):
    d = trunk(p); q = mir(p)
    for c, r in LUMP: d = smin(d, ell(q, c, r), .10)
    return d
def legs(p, hind):
    q = mir(p); d = tube(q, HIND if hind else FORE); L = [((.140, .630, -.955), (.020, .058, .025)), ((.142, 1.08, -.85), (.066, .18, .11))] if hind else [((.135, .51, .50), (.040, .043, .034))]
    for c, r in L: d = smin(d, ell(q, c, r), .055)
    return d
def head(p):
    d = tube(p, HEAD, n=2.3, wedge=.13); q = mir(p)
    for c, r in HX: d = smin(d, ell(q, c, r), .035)
    for c, r, k in DENT: d = smax(d, -ell(q, c, r), k)
    a, b = A(1.408, 1.732), A(1.480, 1.600); s = b - a; t = np.clip(((p[..., 1] - a[0]) * s[0] + (p[..., 2] - a[1]) * s[1]) / (s @ s), -1, 2); o = ((p[..., 1] - a[0]) * s[1] - (p[..., 2] - a[1]) * s[0]) / np.hypot(*s); return np.maximum(d, -np.maximum(np.maximum(np.abs(o) - .0034, -d - .010), np.maximum(-t, t - 1) * .1))
def hooves(p):
    o = 9.
    for x, z, w, l, h in HOOF: q = mir(p) - A(x, 0, z); y = np.clip(q[..., 1] / h, 0, 1); k = np.sqrt((q[..., 0] / (w * (1 - .22 * y))) ** 2 + ((q[..., 2] + y * l * .30) / (l * (1 - .18 * y))) ** 2); s = np.hypot(q[..., 0], q[..., 2] + y * l * .30) * (1 - 1 / np.maximum(k, .05)); o = np.minimum(o, smax(s, np.abs(q[..., 1] - h * .5) - h * .5, .012))
    return o
neck = lambda p: tube(p, NECK); tail = lambda p: tube(p, TAIL)
def hide(p):      # everything but the hair: what straps lie on
    b = smin(body(p), neck(p), .12); b = smin(b, legs(p, 0), .06); b = smin(b, legs(p, 1), .06); return np.minimum(smin(b, head(p), .035), hooves(p))
solid = hide
JF, JH, JN = [(1.22, .47), (.51, .485), (.175, .485)], [(1.24, -.62), (.605, -.905), (.18, -.838)], [(1.27, .58), (1.82, 1.18), (1.42, 1.67)]
def soften(G, v, k):
    for _ in range(k): v = G @ v
    return v
class Skin:
    """which joint moves a corner, and how much: worked out on the fine mesh, spread along the skin"""
    def __init__(s, P, T):
        n = len(P); e = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]); G = coo_matrix((np.ones(len(e) * 2, F), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (n, n)).tocsr(); G.data[:] = 1; G = diags(1 / np.maximum(np.asarray(G.sum(1)).ravel(), 1)) @ G
        x, y, z = P.T; b, nk, hd, lf, lh, hv = body(P), neck(P), head(P), legs(P, 0), legs(P, 1), hooves(P); near = lambda d, o, k: np.clip(.5 + (o - d) / (2 * k), 0, 1); C = np.zeros((n, 5), F); s.K = np.zeros((n, 5, 2), F)
        for h, l, J in ((0, lf, JF), (1, lh, JH)):
            on = np.maximum(near(l, np.minimum(b, nk), .05), (hv < l)) * (1 - sm(J[0][0] - .40, J[0][0] + .02, y)) * (np.abs(z - J[0][1]) < .42)
            for i, sd in ((0, 1), (1, -1)): c = 1 + h * 2 + i; C[:, c] = on * (x * sd > 0); s.K[:, c, 0] = 1 - sm(J[1][0] - .055, J[1][0] + .055, y); s.K[:, c, 1] = 1 - sm(J[2][0] - .033, J[2][0] + .033, y)
        t = ((y - JN[0][0]) * (JN[1][0] - JN[0][0]) + (z - JN[0][1]) * (JN[1][1] - JN[0][1])) / ((JN[1][0] - JN[0][0]) ** 2 + (JN[1][1] - JN[0][1]) ** 2); C[:, 0] = sm(-.12, .42, t) * np.maximum(near(np.minimum(nk, hd), b, .07), sm(.30, .42, t)) * (z > .3) * (np.minimum(lf, hv) > np.minimum(nk, hd) - .05); u = ((y - JN[1][0]) * (JN[2][0] - JN[1][0]) + (z - JN[1][1]) * (JN[2][1] - JN[1][1])) / ((JN[2][0] - JN[1][0]) ** 2 + (JN[2][1] - JN[1][1]) ** 2)
        s.K[:, 0, 0] = np.where(hd < nk + .02, sm(-.16, .20, u), 0) * (t > .6); C = soften(G, C, 14); s.K[:, 0, 0] = soften(G, s.K[:, 0, 0], 8); s.C = C; s.t = cKDTree(P)
    def __call__(s, Q, only=None):
        d, i = s.t.query(Q, k=3); w = 1 / (d + 1e-4); w /= w.sum(1, keepdims=True); C = (s.C[i] * w[..., None]).sum(1); K = (s.K[i] * w[..., None, None]).sum(1); q = C.argmax(1) if only is None else np.full(len(Q), only); r = np.arange(len(Q)); o = np.sort(C, 1); w1 = np.clip(o[:, -1] - o[:, -2] * (o[:, -1] < .9), 0, 1) if only is None else C[:, only]; ch = np.where(w1 > .004, q + 1, 0); W = np.stack([np.where(w1 > .985, 1, w1), K[r, q, 0], K[r, q, 1]], 1) * (ch > 0)[:, None]; return ch, W.astype(F)
PULL = []; L = []      # the pieces: positions, normals, shade, chain, weights, kind, masks, triangles
def put(P, N, T, kind, chain, W=None, shade=1., M=None): n = len(P); L.append((np.asarray(P, F), np.asarray(N, F), np.broadcast_to(np.asarray(shade, F), (n,)), np.broadcast_to(chain, (n,)), np.zeros((n, 3), F) if W is None else np.asarray(W, F), np.broadcast_to(kind, (n,)), np.zeros((n, 3), F) if M is None else np.asarray(M, F), np.asarray(T, int)))
def shaded(f, P, N):
    o = np.zeros(len(P), F)
    for d in (.02, .05, .10, .18): o += np.clip(d - f(P + N * d), 0, d) / d * (.30 if d < .15 else .18)
    return np.clip(1 - o * .85, .15, 1)
def tidy(P, T): T = T[np.linalg.norm(fnorm(P, T), axis=1) > 1e-11]; u = np.unique(T); m = np.zeros(len(P), int); m[u] = np.arange(len(u)); return P[u], m[T]
def pipe(path, r, seg=6, flat=None, caps=True):      # along a line in space. r: radius or (half width, half thickness); flat: which way the thin side points at each place
    p = np.asarray(path, F); n = len(p); t = np.gradient(p, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-9; ref = np.tile(A(0, 1, 0), (n, 1)) if flat is None else np.asarray(flat, F); ref = np.where((np.abs((ref * t).sum(1)) > .97)[:, None], A(1, 0, 0), ref); v = ref - t * (ref * t).sum(1, keepdims=True); v /= np.linalg.norm(v, axis=1, keepdims=True); u = np.cross(t, v); r = np.asarray(r, F); ru, rv = (r[..., 0], r[..., 1]) if r.ndim and r.shape[-1] == 2 else (r, r); ru, rv = np.broadcast_to(ru, (n,)), np.broadcast_to(rv, (n,)); a = np.arange(seg) / seg * 2 * np.pi + (np.pi / 4 if seg == 4 else 0); P, N = [], []
    for i in range(n): c, s = np.cos(a)[:, None], np.sin(a)[:, None]; k = 1.414 if seg == 4 else 1; P.append(p[i] + u[i] * c * ru[i] * k + v[i] * s * rv[i] * k); q = u[i] * c * rv[i] + v[i] * s * ru[i]; N.append(q / (np.linalg.norm(q, axis=1, keepdims=True) + 1e-9))
    I = [[i * seg + k, i * seg + (k + 1) % seg, (i + 1) * seg + (k + 1) % seg, (i + 1) * seg + k] for i in range(n - 1) for k in range(seg)]; T = [[q[0], q[1], q[2]] for q in I] + [[q[0], q[2], q[3]] for q in I]
    if caps: T += [[0, k + 1, k] for k in range(1, seg - 1)] + [[(n - 1) * seg, (n - 1) * seg + k, (n - 1) * seg + k + 1] for k in range(1, seg - 1)]
    return np.concatenate(P), np.concatenate(N), np.array(T)
def cast(f, c, d, far=.6):      # the outermost surface seen from outside along -d
    c, d = np.asarray(c, F), np.asarray(d, F); d = d / np.linalg.norm(d, axis=-1, keepdims=True); t = np.full(len(d), far, F)
    for _ in range(60): t = t - f(c + d * t[:, None]) * .8
    return c + d * t[:, None]
def normal(P): return grad(hide, P, .01)
def strap(P, w, kind, skin, th=.0035, ax=None, only=None, close=False, seg=4):      # a flat band lying on the horse
    P = np.asarray(P, F); N = normal(P); P = P + N * (th + .0045)
    if close: P = np.concatenate([P, P[:1]]); N = np.concatenate([N, N[:1]])
    Q, NN, T = pipe(P, (w, th), seg, N, not close); C, W = skin(Q, only); put(Q, NN, T, kind, C, W, .95)
def lie(P):      # what would run through the horse lies on it
    P = np.array(P, F)
    for k in range(60):
        d = hide(P); P += normal(P) * np.clip(.014 - d, 0, .05)[:, None] * .7
        if k < 52: P[1:-1] = P[1:-1] * .5 + (P[:-2] + P[2:]) * .25
    return P
circ = lambda c, u, v, n, a0=0, a1=360: (np.asarray(c, F), (np.cos(np.radians(np.linspace(a0, a1, n, endpoint=a1 - a0 < 359)))[:, None] * np.asarray(u, F) + np.sin(np.radians(np.linspace(a0, a1, n, endpoint=a1 - a0 < 359)))[:, None] * np.asarray(v, F)))
def ear(p, c, Ln, w, th, out, up, fwd, cup=.6): d = A(out, up, fwd); d /= np.linalg.norm(d); f = A(0, 0, 1.); f = f - d * (f @ d); f /= np.linalg.norm(f); g = np.cross(d, f); q = p - np.asarray(c, F); a, b, e = q @ d, q @ g, q @ f; t = np.clip(a / Ln, 0, 1); r = w * np.sin(np.pi * np.clip(t * .86 + .10, 0, 1)) ** .8; e = e - cup * b * b / w; return np.maximum(np.sqrt((b / np.maximum(r, .002)) ** 2 + (e / th) ** 2 + (np.maximum(np.maximum(a - Ln, -a), 0) / th) ** 2) - 1, -1) * th * .7
def make():
    # ---- the horse. The head gets a finer mesh than the rest
    P, T = mesh(solid, (-.36, -.01, -1.12), (.36, 2.0, 1.78), .0125); sk = Skin(P, T); Q, U = tidy(*simplify(P, T, 4600)); N = grad(solid, Q, .005); C, W = sk(Q); hv = hooves(Q) < .004; nose = sm(.075, .035, np.linalg.norm((Q - A(0, 1.455, 1.68)) * A(.9, 1, 1), axis=1)); nos = sm(1.25, .75, np.linalg.norm((mir(Q) - A(.034, 1.468, 1.701)) / A(.015, .025, .017), axis=1)); leg = (C >= 2) & (C < 6)
    put(Q, N, U, np.where(hv, 2, 0), C, W, shaded(solid, Q, N) * (1 - .92 * nos), np.stack([leg * sm(.74, .46, Q[:, 1]), nose, leg * sm(.36, .24, Q[:, 1])], 1))
    for s in (1, -1):
        e = A(.0735, 1.812, 1.400); q, t = tidy(*simplify(*mesh(lambda p: ell(p, e, (.019, .0195, .0245)), e - .035, e + .035, .006), 60)); n = grad(lambda p: ell(p, e, (.019, .0195, .0245)), q); t = t if s > 0 else t[:, ::-1]; put(q * A(s, 1, 1), n * A(s, 1, 1), t, 3, 1, np.ones((len(q), 3)))
        g = lambda p: ear(p, (.038, 1.888, 1.205), .155, .037, .007, .22, 1, .02, .9); q, t = tidy(*simplify(*mesh(g, (-.03, 1.85, 1.10), (.16, 2.08, 1.30), .006), 150)); n = grad(g, q, .003); t = t if s > 0 else t[:, ::-1]; inn = sm(-.1, .5, n[:, 2]); put(q * A(s, 1, 1), n * A(s, 1, 1), t, 0, 1, np.ones((len(q), 3)), 1 - .75 * inn)
    # ---- mane: locks that fall to the right side; forelock tied under the bridle
    rng = np.random.default_rng(3); zz = np.linspace(.50, 1.13, 27)
    crest = lambda z: cast(hide, np.stack([z * 0, 1.0 + z * .5, z], 1).astype(F), np.tile(A(0, 1, -.35), (len(z), 1)), 1.1)
    R0 = crest(zz.astype(F)) + A(0, .006, 0)
    for i in range(len(zz)):
        l = (.13 + .10 * np.sin(i / len(zz) * 3)) * rng.uniform(.8, 1.25); c0 = R0[i]; path = [c0 + A(.012, -.004, 0)]
        for k in range(1, 5): t = k / 4; y = c0[1] - l * t; z = c0[2] - .10 * l * t * 2 - rng.uniform(0, .01); path.append(cast(hide, A(0, y, z)[None], A(-1, 0, 0)[None], .5)[0] + A(-.007 - .004 * rng.random(), 0, 0))
        w = np.array([.021, .023, .020, .013, .003]) * rng.uniform(.9, 1.2); q, n, t = pipe(path, np.stack([w, [.006, .006, .005, .004, .002]], 1), 4, [A(-.6, .8, 0)] + [A(-1, .1, 0)] * 4); c, ww = sk(q, 0); put(q, n, t, 1, c, ww, .55 + .45 * rng.random())
    # ---- tail: a core and strands, each with its own length
    q, t = tidy(*simplify(*mesh(tail, (-.12, .38, -1.14), (.12, 1.52, -.78), .012), 420)); n = grad(tail, q, .006); w = np.clip((1.45 - q[:, 1]) / 1.0, 0, 1) * sm(-.86, -.95, q[:, 2]); put(q, n, t, 1, 6, np.stack([w, w * 0, w * 0], 1), .75)
    for i in range(15):
        a = i / 15 * 6.283 + rng.uniform(-.2, .2); r = rng.uniform(.75, 1.05); dx, dz = np.cos(a) * r, np.sin(a) * r; end = rng.uniform(.30, .62); ys = np.array([1.38, 1.18, .95, .75, end + .08, end]); path = [(dx * .046 * [.6, 1.2, 1.55, 1.5, 1.2, .8][k], ys[k], np.interp(-ys[k], [-1.45, -1.35, -1.17, -.92, -.44, 0], [-.90, -.985, -1.02, -1.035, -1.02, -1.0]) + dz * .046 * [.6, 1.2, 1.5, 1.45, 1.1, .7][k]) for k in range(6)]; q, n, t = pipe(path, np.stack([[.010, .016, .017, .014, .009, .002], [.006, .008, .008, .007, .005, .002]], 1), 4, [A(dx, 0, dz)] * 6); w = np.clip((1.45 - q[:, 1]) / 1.0, 0, 1); put(q, n, t, 1, 6, np.stack([w, w * 0, w * 0], 1), .45 + .55 * rng.random())
    # ---- saddle pad with the number, harness saddle, girth, breast collar, back strap and crupper
    a = np.radians(np.linspace(-108, 108, 23)); zs = np.linspace(.015, .43, 6); G = np.stack([cast(hide, np.tile(A(0, 1.16, z), (len(a), 1)), np.stack([np.sin(a), np.cos(a), a * 0], 1).astype(F)) for z in zs]); NG = normal(G.reshape(-1, 3)).reshape(G.shape); n1, n2 = G.shape[:2]; Q = (G + NG * .012).reshape(-1, 3); T = np.array([[i * n2 + k, (i + 1) * n2 + k, (i + 1) * n2 + k + 1, i * n2 + k + 1] for i in range(n1 - 1) for k in range(n2 - 1)]); T = np.concatenate([T[:, [0, 1, 2]], T[:, [0, 2, 3]]])
    if (fnorm(Q, T) * NG.reshape(-1, 3)[T[:, 0]]).sum() < 0: T = T[:, ::-1]
    edge = [i * n2 for i in range(n1)] + [(n1 - 1) * n2 + k for k in range(1, n2)] + [i * n2 + n2 - 1 for i in range(n1 - 2, -1, -1)] + list(range(n2 - 2, 0, -1)); E2 = np.concatenate([Q[edge], (G - NG * .01).reshape(-1, 3)[edge]]); m = len(edge); c = A(0, 1.16, .22); NE = Q[edge] - c; NE = NE / np.linalg.norm(NE, axis=1, keepdims=True); TE = np.array([[k, (k + 1) % m, m + (k + 1) % m, m + k] for k in range(m)]); TE = np.concatenate([TE[:, [0, 1, 2]], TE[:, [0, 2, 3]]]); put(Q, NG.reshape(-1, 3), T, 8, 0, None, .97); put(E2, np.concatenate([NE, NE]), TE, 8, 0, None, .5)
    top = lambda p: np.minimum(hide(p), hide(p) - .012 * ((p[..., 2] > .01) & (p[..., 2] < .435) & (p[..., 1] > .95)))
    def band(P, w, th=.004, kind=4, close=True): N = normal(P); P = P + N * (th + .004); P = np.concatenate([P, P[:1]]) if close else P; N = np.concatenate([N, N[:1]]) if close else N; q, n, t = pipe(P, (w, th), 4, N, not close); return q, n, t
    o, d = circ((0, 1.16, .235), (0, 1, 0), (1, 0, 0), 28); put(*band(cast(top, o, d), .030, .005), 4, 0, None, .95)
    for s in (1, -1):
        for x, y in ((.05, .028), (.135, .02)): c = cast(top, A(0, 1.16, .235)[None], A(s * x, .40, 0)[None])[0]; an = np.linspace(0, 6.283, 9)[:, None]; put(*pipe(c + A(0, y, 0) + np.cos(an) * A(.019, 0, 0) + np.sin(an) * A(0, .021, 0), .004, 5, None, False), 7, 0)
    o, d = circ((0, 1.18, .60), (0, .80, -.42), (1, 0, 0), 28); q = cast(hide, o, d); q = np.array([q[k] for k in range(len(q))]); strap(q, .022, 4, sk, .004, close=True, only=0)
    z = np.linspace(.02, -.84, 14); q = cast(hide, np.stack([z * 0, z * 0 + 1.2, z], 1).astype(F), np.tile(A(0, 1, 0), (len(z), 1))); strap(q, .013, 4, sk, .004)
    # ---- bridle: headpiece, noseband, cheeks, check rein to the saddle, bit rings, blinkers' cups left off
    ha, hb = A(0, 1.86, 1.22), A(0, 1.47, 1.62); hd = (hb - ha) / np.linalg.norm(hb - ha); up = A(0, hd[2], -hd[1])
    for f, w in ((.06, .011), (.20, .010), (.66, .012)): c = ha + (hb - ha) * f; o, d = circ(c, up, (1, 0, 0), 18); strap(cast(head, o, d, .35), w, 4, sk, .0035, close=True, only=0)
    for s in (1, -1): f = np.linspace(.06, .82, 8)[:, None]; strap(cast(head, ha + (hb - ha) * f, np.tile(A(s, 0, 0), (8, 1)), .35), .009, 4, sk, .0035, only=0)
    top_ = cast(hide, A(0, 1.84, 1.22)[None], A(0, 1, .12)[None])[0]; bit = {s: cast(head, (ha + (hb - ha) * .84)[None], A(s, -.12, 0)[None], .3)[0] + A(s * .006, 0, 0) for s in (1, -1)}; f = np.linspace(.02, .80, 8)[:, None]; strap(cast(head, ha + (hb - ha) * f, np.tile(up, (8, 1)), .35), .007, 4, sk, .0035, only=0)
    p = np.stack([A(0, 1.60, .24) + (top_ + A(0, .022, 0) - A(0, 1.60, .24)) * t for t in np.linspace(0, 1, 6)]); q, n, t = pipe(p, .0055, 5); w = np.clip((q[:, 2] - .24) / (top_[2] - .24), 0, 1); put(q, n, t, 4, 1, np.stack([w, w * w * .5, w * 0], 1))
    for s in (1, -1):
        an = np.linspace(0, 6.283, 9)[:, None]; q, n, t = pipe(bit[s] + np.cos(an) * A(0, .024, 0) + np.sin(an) * A(0, 0, .024), .004, 5, None, False); put(q, n, t, 7, 1, np.ones((len(q), 3)))
        # reins: from the hand through the ring on the saddle to the bit
        ring = cast(top, A(0, 1.16, .235)[None], A(s * .135, .40, 0)[None])[0] + A(0, .02, 0); H = A(s * .085, 1.075, -1.66); p1 = [H + (ring - H) * t + A(s * .10, -.03, 0) * 4 * t * (1 - t) for t in np.linspace(0, 1, 13)]; p1 = lie(p1); q, n, t = pipe(p1, (.0085, .0030), 4, [A(s, .6, 0)] * 13); w = np.clip(1 - (q[:, 2] + 1.66) / 1.9, 0, 1); put(q, n, t, 4, 10, np.stack([w, w * 0, w * 0], 1)); p2 = [ring + (bit[s] - ring) * t + A(s * .035, -.02, 0) * 4 * t * (1 - t) for t in np.linspace(0, 1, 9)]; q, n, t = pipe(p2, (.0085, .0030), 4, [A(s, .4, 0)] * 9); w = np.clip((q[:, 2] - ring[2]) / (bit[s][2] - ring[2]), 0, 1); put(q, n, t, 4, 1, np.stack([np.where(w > .97, 1, w), w ** 3, w * 0], 1))
    # the number on the bridle, upright between the ears
    c = A(0, 1.995, 1.195); q = np.array([c + A(x * .062, y * .068, z) for z in (.004, -.004) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]); n = np.array([(0, 0, 1)] * 4 + [(0, 0, -1)] * 4, F); put(q, n, [[0, 1, 2], [0, 2, 3], [4, 6, 5], [4, 7, 6]], 14, 1, np.ones((8, 3)))
    # ---- hobbles: a loop round each upper leg, the two of one side joined: what keeps a pacer pacing
    for s in (1, -1):
        LP = []
        for hind, y in ((0, .80), (1, .86)):
            R = np.array((HIND if hind else FORE)[::-1], F); zc, wd, dp, xc = [np.interp(y, R[:, 0], R[:, k]) for k in (1, 2, 3, 4)]; o, d = circ((s * xc, y, zc), (0, .10 if hind else -.05, 1), (1, 0, 0), 14); q = cast(lambda p: legs(p, hind), o, d, .3); c = 2 + hind * 2 + (s < 0); strap(q, .020, 15, sk, .006, close=True, only=c - 1); LP.append(A(s * (xc + .02), y, zc + (dp if hind else -dp)))
        for dy in (.012, -.012): p = [LP[0] + (LP[1] - LP[0]) * t + A(0, dy, 0) for t in np.linspace(0, 1, 7)]; q, n, t = pipe(p, (.008, .004), 4, [A(1, 0, 0)] * 7); w = np.clip((q[:, 2] - LP[1][2]) / (LP[0][2] - LP[1][2]), 0, 1); put(q, n, t, 15, 11 + (s < 0), np.stack([w, w * 0, w * 0], 1)); PULL.append(LP)
    # ---- sulky: shafts from the saddle back to the arch, two wheels, a small seat, stirrups
    for s in (1, -1):
        sh = bez2([(s * .315, 1.10, .34), (s * .335, 1.075, .10), (s * .36, 1.02, -.45), (s * .385, .93, -.95), (s * .43, .80, -1.35), (s * .47, .70, -1.70)], 14); put(*pipe(sh, .0145, 8), 7, 8); put(*pipe([(s * .30, 1.105, .30), (s * .27, 1.12, .26), (s * .245, 1.14, .235)], (.014, .005), 4), 4, 8)
        put(*pipe(bez2([(s * .47, .70, -1.70), (s * .545, .60, -1.90), (s * .565, .45, -1.985), (s * .565, .300, -1.985)], 8), .015, 7), 7, 8); put(*pipe([(s * .56, .335, -1.985), (s * .69, .335, -1.985)], .013, 7), 7, 8); put(*pipe([(s * .47, .70, -1.70), (s * .24, .705, -1.90), (s * .12, .705, -2.06)], .012, 7), 7, 8); put(*pipe([(s * .565, .46, -1.98), (s * .30, .62, -2.05), (s * .10, .69, -2.10)], .011, 6), 7, 8)
        put(*pipe([(s * .385, .935, -.95), (s * .405, .80, -1.02), (s * .41, .70, -1.08)], .008, 5), 7, 8); put(*pipe([(s * .30, .695, -1.10), (s * .41, .690, -1.085), (s * .44, .72, -1.07)], (.028, .006), 6, [A(0, 1, .35)] * 3), 7, 8); put(*pipe([(s * .41, .70, -1.08), (s * .44, .70, -1.40), (s * .47, .70, -1.70)], .007, 5), 7, 8)
        x = s * .635; m = 24; an = np.arange(m + 1) / m * 2 * np.pi; ring = lambda x, r: np.stack([an * 0 + x, .335 + np.sin(an) * r, -1.985 + np.cos(an) * r], 1)
        q, n, t = pipe(ring(x, .320), .0155, 5, None, False); put(q, n, t, 12, 7); q, n, t = pipe(ring(x, .300), (.010, .012), 4, None, False); put(q, n, t, 7, 7)
        for d in (1, -1): r = [ring(x + d * .013, .292), ring(x + d * .024, .16), ring(x + d * .034, .035)]; q = np.concatenate(r); k = m + 1; t = np.array([[i * k + j, i * k + j + 1, (i + 1) * k + j + 1, (i + 1) * k + j] for i in range(2) for j in range(m)]); t = np.concatenate([t[:, [0, 1, 2]], t[:, [0, 2, 3]]]); n = np.tile(A(d, 0, 0), (len(q), 1)) + (q - A(x, .335, -1.985)) * .25; n /= np.linalg.norm(n, axis=1, keepdims=True); t = t if (fnorm(q, t)[:, 0] * d).sum() > 0 else t[:, ::-1]; put(q, n, t, 9, 7); put(*pipe([(x + d * .02, .335, -1.985), (x + d * .048, .335, -1.985)], .030, 9), 7, 7)
    put(*pipe([(-.47, .70, -1.70), (0, .70, -1.735), (.47, .70, -1.70)], .0145, 8), 7, 8)
    f = lambda p: smin(box(p, (0, .725, -2.03), (.155, .022, .150), .02), box(p, (0, .775, -2.175), (.135, .055, .018), .016), .05); q, t = tidy(*simplify(*mesh(f, (-.2, .68, -2.25), (.2, .86, -1.85), .012), 160)); put(q, grad(f, q, .006), t, 4, 8, None, shaded(f, q, grad(f, q, .006)))
    driver()
def bez2(P, n): P = np.asarray(P, F); t = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); return spline(np.linspace(0, t[-1], n).astype(F), t, P)
def driver():
    m = mir; W = lambda x, y, z: A(x, y, z)
    torso = lambda p: smin(smin(ell(p, (0, .87, -2.03), (.158, .115, .125)), ell(p, (0, 1.08, -2.085), (.150, .20, .108)), .10), smin(ell(p, (0, 1.265, -2.125), (.178, .155, .105)), cap(m(p), W(.05, 1.375, -2.125), W(.170, 1.345, -2.120), .062, .070), .07), .09); arm = lambda p: smin(cap(m(p), W(.190, 1.335, -2.115), W(.268, 1.115, -1.985), .062, .047), cap(m(p), W(.268, 1.115, -1.985), W(.115, 1.060, -1.725), .046, .031), .03); up_ = lambda p: cap(m(p), W(.190, 1.335, -2.115), W(.268, 1.115, -1.985), .062, .047); lo = lambda p: cap(m(p), W(.268, 1.115, -1.985), W(.115, 1.060, -1.725), .046, .031)
    fold = lambda p: .0035 * np.sin(p[..., 1] * 62 + p[..., 0] * 17 + np.sin(p[..., 2] * 40)) ; jac = lambda p: smin(torso(p), smin(up_(p), lo(p), .025), .05) + fold(p)
    def part(f, lo_, hi, h, n, kind, chain, wf=None, side=False):
        q, t = tidy(*simplify(*mesh(f, lo_, hi, h), n)); nn = grad(f, q, h * .5); w = None if wf is None else wf(q)
        put(q, nn, t, kind(q) if callable(kind) else kind, chain(q) if callable(chain) else chain, w, shaded(ALL, q, nn))
    thigh = lambda p: smin(cap(m(p), W(.088, .855, -1.99), W(.245, .955, -1.605), .086, .062), cap(m(p), W(.245, .955, -1.605), W(.335, .770, -1.235), .060, .040), .035) + fold(p) * .8; boot = lambda p: smin(cap(m(p), W(.325, .80, -1.29), W(.345, .735, -1.165), .047, .043), ell(m(p), (.355, .775, -1.095), (.043, .095, .040), rot('x', 14)), .035)
    hand = lambda p: smin(ell(m(p), (.090, 1.066, -1.675), (.030, .043, .048)), cap(m(p), W(.068, 1.085, -1.665), W(.062, 1.055, -1.650), .013, .012), .015); neck_ = lambda p: cap(p, A(0, 1.37, -2.115), A(0, 1.50, -2.085), .056, .054); face = lambda p: smin(ell(p, (0, 1.565, -2.062), (.074, .108, .090)), ell(p, (0, 1.548, -1.968), (.014, .022, .016)), .02); shell = lambda p: smax(ell(p, (0, 1.605, -2.082), (.112, .120, .138)), (1.560 + .10 * (p[..., 2] + 2.08)) - p[..., 1], .012); peak = lambda p: smax(ell(p, (0, 1.605, -1.952), (.085, .014, .055)), -(p[..., 2] + 1.99), .01); helm = lambda p: smin(shell(p), peak(p), .012); gog = lambda p: box(p, (0, 1.578, -1.977), (.060, .026, .014), .013)
    ALL = lambda p: np.minimum(np.minimum(np.minimum(jac(p), thigh(p)), np.minimum(boot(p), hand(p))), np.minimum(face(p), helm(p)))
    chain = lambda q: np.where((np.minimum(lo(q), lo(q)) < torso(q)) & (q[:, 2] > -1.99) & (np.abs(q[:, 0]) > .06), 10, 9)
    part(lambda p: np.maximum(jac(p), -1e9), (-.36, .74, -2.28), (.36, 1.46, -1.66), .014, 1100, 5, chain, lambda q: np.stack([sm(-1.99, -1.72, q[:, 2]) * (chain(q) == 10), q[:, 0] * 0, q[:, 0] * 0], 1))
    part(thigh, (-.42, .68, -2.12), (.42, 1.08, -1.16), .014, 560, 6, 8); part(boot, (-.42, .66, -1.36), (.42, .90, -1.02), .012, 240, 12, 8); part(hand, (-.14, 1.0, -1.74), (.14, 1.13, -1.60), .008, 260, 4, 10, lambda q: np.stack([q[:, 0] * 0 + 1] * 3, 1)); part(neck_, (-.08, 1.34, -2.2), (.08, 1.56, -2.0), .012, 90, 10, 9); part(face, (-.1, 1.44, -2.18), (.1, 1.70, -1.94), .009, 300, 10, 9); part(helm, (-.14, 1.50, -2.24), (.14, 1.75, -1.87), .010, 360, 11, 9); part(gog, (-.08, 1.54, -2.0), (.08, 1.62, -1.95), .008, 70, 3, 9)
make()
def join():
    o = [np.concatenate([q[i] for q in L]) for i in range(7)]; k = 0; T = []
    for q in L: T.append(q[7] + k); k += len(q[0])
    return o, np.concatenate(T)
o, T = join(); P, N, S, C, W, K, M = o; print([(int(np.asarray(q[5]).flat[0]), len(q[7])) for q in L] if '-v' in sys.argv else '', 'corners', len(P), 'triangles', len(T), 'horse', len(L[0][7]))
if len(sys.argv) > 2:
    from PIL import Image; pal = np.array([(.16, .075, .035), (.02, .017, .015), (.03, .025, .02), (.01, .01, .01), (.02, .02, .02), (.5, .03, .03), (.7, .7, .68), (.45, .46, .47), (.6, .05, .05), (.7, .7, .7), (.6, .36, .26), (.05, .1, .4), (.02, .02, .02), (.7, .7, .7), (.8, .8, .8), (.65, .65, .6)], F); c = pal[K] * np.where(K == 0, 1 - .7 * M[:, 0], 1)[:, None] * S[:, None]
    v = lambda R, c0, s, w, h: raster(P, N, c.astype(F), T, R, c0, s, w, h); I = [v(rot('y', -90), (0, 1.0, -.25), 330, 1400, 760), np.concatenate([v(rot('x', 18) @ rot('y', 180 - 25), (0, 1.1, -.9), 400, 700, 700), v(rot('x', 8) @ rot('y', -40), (0, 1.55, 1.2), 700, 700, 700)], 1)]; Image.fromarray((np.concatenate(I) * 255).astype(np.uint8)).save(sys.argv[2]); sys.exit()
v = np.zeros((len(P), 20), np.uint8); v[:, :6] = np.round(P * SC).clip(-32767, 32767).astype('<i2').view(np.uint8).reshape(-1, 6); v[:, 6:8] = np.round(S * 32767).astype('<i2').view(np.uint8).reshape(-1, 2); v[:, 8:11] = np.round(N * 127).astype(np.int8).view(np.uint8).reshape(-1, 3); by = lambda x: np.round(np.clip(x, 0, 1) * 255).astype(np.uint8); v[:, 12] = C; v[:, 13:16] = by(W); v[:, 16] = K; v[:, 17:20] = by(M)
raw = struct.pack('<II', len(P), len(T) * 3) + v.T.tobytes() + T.astype('<u2').ravel().tobytes(); open(OUT, 'wb').write(gzip.compress(raw, 9, mtime=0)); print(os.path.getsize(OUT), 'bytes')
