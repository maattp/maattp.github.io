"""Small solid-modelling kit for build_people.py: distance fields, surface extraction, simplification, a preview renderer."""
import numpy as np, fast_simplification
F = np.float32
V = lambda *a: np.array(a, F)
def sm(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def smin(a, b, k): h = np.maximum(k - np.abs(a - b), 0) / k; return np.minimum(a, b) - h * h * k * .25
def smax(a, b, k): return -smin(-a, -b, k)
def union(k, *d):
    r = d[0]
    for q in d[1:]: r = smin(r, q, k)
    return r
def rot(ax, deg):
    a = np.radians(deg); c, s = np.cos(a), np.sin(a)
    return np.array({'x': [[1, 0, 0], [0, c, -s], [0, s, c]], 'y': [[c, 0, s], [0, 1, 0], [-s, 0, c]], 'z': [[c, -s, 0], [s, c, 0], [0, 0, 1]]}[ax], F)
def ell(p, c, r, R=None):                       # ellipsoid
    q = p - np.asarray(c, F)
    if R is not None: q = q @ R               # R: columns are the local axes
    r = np.asarray(r, F); a = np.linalg.norm(q / r, axis=-1); b = np.linalg.norm(q / (r * r), axis=-1); return a * (a - 1) / np.maximum(b, 1e-6)
def cap(p, a, b, ra, rb=None):                  # round cone
    a, b = np.asarray(a, F), np.asarray(b, F); rb = ra if rb is None else rb; d = b - a; q = p - a; t = np.clip(q @ d / (d @ d), 0, 1); return np.linalg.norm(q - t[..., None] * d, axis=-1) - (ra + (rb - ra) * t)
def box(p, c, h, r, R=None):
    q = p - np.asarray(c, F)
    if R is not None: q = q @ R
    q = np.abs(q) - (np.asarray(h, F) - r); return np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(-1), 0) - r
def spline(x, X, Y):                            # monotone-ish cubic through a table; Y may have several columns
    X = np.asarray(X, F); Y = np.asarray(Y, F); o = np.argsort(X); X, Y = X[o], Y[o]; m = np.gradient(Y, X, axis=0); x = np.clip(x, X[0], X[-1]); i = np.clip(np.searchsorted(X, x) - 1, 0, len(X) - 2); h = X[i + 1] - X[i]; t = (x - X[i]) / h
    if Y.ndim > 1: h, t = h[..., None], t[..., None]
    return (2 * t ** 3 - 3 * t * t + 1) * Y[i] + (t ** 3 - 2 * t * t + t) * h * m[i] + (-2 * t ** 3 + 3 * t * t) * Y[i + 1] + (t ** 3 - t * t) * h * m[i + 1]
def loft(p, T, n=2.0, round_=.02):
    """solid along y. T rows: y, cx, cz, half width, front depth, back depth. n: 2 = ellipse, more = squarer. Ends are rounded off."""
    T = np.asarray(T, F); y = p[..., 1]; S = spline(y, T[:, 0], T[:, 1:]); x = p[..., 0] - S[..., 0]; z = p[..., 2] - S[..., 1]; rz = np.where(z > 0, S[..., 3], S[..., 4]); rx = S[..., 2]
    k = (np.abs(x / rx) ** n + np.abs(z / rz) ** n) ** (1 / n); d = np.hypot(x, z) * (1 - 1 / np.maximum(k, .05)); d = np.where(k < .05, -np.minimum(rx, rz), d); lo, hi = T[:, 0].min(), T[:, 0].max(); return smax(d, np.maximum(lo - y, y - hi), round_) if round_ else np.maximum(d, np.maximum(lo - y, y - hi))
def frame(a, b, fwd=(0, 0, 1)):                 # local frame with -y running from a to b, z towards fwd: rows usable as (p - a) @ R
    y = np.asarray(a, F) - np.asarray(b, F); y = y / np.linalg.norm(y); z = np.asarray(fwd, F); z = z - y * (z @ y); z /= np.linalg.norm(z); x = np.cross(y, z); return np.stack([x, y, z], 1).astype(F)
class Noise:
    def __init__(s, seed): s.g = np.random.default_rng(seed).random((32, 32, 32)).astype(F) * 2 - 1
    def __call__(s, p):
        i = np.floor(p).astype(int); f = p - i; f = f * f * (3 - 2 * f); g = s.g; o = 0
        for a in (0, 1):
            for b in (0, 1):
                for c in (0, 1): o = o + g[(i[..., 0] + a) & 31, (i[..., 1] + b) & 31, (i[..., 2] + c) & 31] * (f[..., 0] if a else 1 - f[..., 0]) * (f[..., 1] if b else 1 - f[..., 1]) * (f[..., 2] if c else 1 - f[..., 2])
        return o
def grad(f, p, e=.0012):
    o = np.zeros_like(p)
    for s in ((1, -1, -1), (-1, -1, 1), (-1, 1, -1), (1, 1, 1)): s = V(*s); o += s * f(p + s * e)[..., None]
    return o / np.maximum(np.linalg.norm(o, axis=-1, keepdims=True), 1e-9)
def mesh(f, lo, hi, h):
    """surface nets of f = 0 in the box lo..hi at spacing h; the fine grid is only worked out near the surface"""
    lo, hi = np.asarray(lo, F), np.asarray(hi, F); C = 4; n = (np.ceil((hi - lo) / (h * C)).astype(int) + 1) * C; g = lambda s, m: np.stack(np.meshgrid(*[lo[i] + np.arange(m[i], dtype=F) * s for i in range(3)], indexing='ij'), -1)
    P = g(h * C, n // C + 1); co = f(P.reshape(-1, 3)).reshape(P.shape[:3]); near = np.abs(co) < h * C * 2.6; m = n + 1; D = np.repeat(np.repeat(np.repeat(np.where(near, 0, co), C, 0), C, 1), C, 2)[:m[0], :m[1], :m[2]].astype(F); N = near.copy()
    for ax in range(3): N[tuple(slice(None, -1) if i == ax else slice(None) for i in range(3))] |= near[tuple(slice(1, None) if i == ax else slice(None) for i in range(3))]
    N = np.repeat(np.repeat(np.repeat(N, C, 0), C, 1), C, 2)[:m[0], :m[1], :m[2]]; I = np.argwhere(N); vals = np.empty(len(I), F)
    for a in range(0, len(I), 400000): vals[a:a + 400000] = f(lo + I[a:a + 400000].astype(F) * h)
    D[N] = vals; S = D < 0
    a = S[:-1, :-1, :-1].astype(np.int8); c = sum(S[i:S.shape[0] - 1 + i, j:S.shape[1] - 1 + j, k:S.shape[2] - 1 + k].astype(np.int8) for i in (0, 1) for j in (0, 1) for k in (0, 1)); act = (c > 0) & (c < 8); idx = -np.ones(act.shape, int); K = np.argwhere(act); idx[act] = np.arange(len(K)); acc = np.zeros((len(K), 3), F); w = np.zeros(len(K), F)
    for ax in range(3):
        for u in (0, 1):
            for v in (0, 1):
                o = np.zeros(3, int); o[(ax + 1) % 3] = u; o[(ax + 2) % 3] = v; A = K + o; B = A.copy(); B[:, ax] += 1; da, db = D[tuple(A.T)], D[tuple(B.T)]; x = (da < 0) != (db < 0); t = np.where(x, da / np.where(x, da - db, 1), 0); q = o.astype(F)[None].repeat(len(K), 0); q[:, ax] = t; acc[x] += q[x]; w[x] += 1
    P = lo + (K + acc / w[:, None]) * h; Fc = []
    for ax in range(3):
        b, c2 = (ax + 1) % 3, (ax + 2) % 3; sl = lambda d: tuple(slice(d, S.shape[i] - 1 + d) if i == ax else slice(1, -1) for i in range(3)); s0, s1 = S[sl(0)], S[sl(1)]; x = np.argwhere(s0 != s1); x[:, b] += 1; x[:, c2] += 1; inside = S[tuple(x.T)]
        def cell(u, v): q = x.copy(); q[:, b] -= u; q[:, c2] -= v; return idx[tuple(q.T)]
        q = np.stack([cell(1, 1), cell(0, 1), cell(0, 0), cell(1, 0)], 1); q = np.where(inside[:, None], q, q[:, ::-1]); Fc += [q[:, [0, 1, 2]], q[:, [0, 2, 3]]]
    T = np.concatenate(Fc); T = T[(T >= 0).all(1)]
    for _ in range(2): n_ = grad(f, P, h * .5); P = P - n_ * np.clip(f(P), -h, h)[:, None]
    return P.astype(F), T
def simplify(P, T, n):
    if len(T) <= n: return P, T
    p, t = fast_simplification.simplify(P.astype(F), T.astype(np.int32), target_count=int(n), agg=4); return np.asarray(p, F), np.asarray(t, int)
def fnorm(P, T): n = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); return n
def raster(P, N, C, T, R, c, scale, W, H, sun=(.45, .6, .66)):
    """orthographic preview: P positions, N normals, C colours per vertex"""
    q = (P - np.asarray(c, F)) @ R.T; n = N @ R.T; X = W / 2 + q[:, 0] * scale; Y = H / 2 - q[:, 1] * scale; Z = q[:, 2]; img = np.full((H, W, 3), .55, F); PB = np.zeros((H, W, 3), F); NB = np.zeros((H, W, 3), F); call = callable(C); zb = np.full((H, W), -1e9, F); L = np.array(sun) / np.linalg.norm(sun)
    A = (X[T[:, 1]] - X[T[:, 0]]) * (Y[T[:, 2]] - Y[T[:, 0]]) - (X[T[:, 2]] - X[T[:, 0]]) * (Y[T[:, 1]] - Y[T[:, 0]])
    for i in np.nonzero(A < -1e-6)[0]:
        t = T[i]; x, y = X[t], Y[t]; x0, x1, y0, y1 = max(0, int(x.min())), min(W - 1, int(x.max()) + 1), max(0, int(y.min())), min(H - 1, int(y.max()) + 1)
        if x0 > x1 or y0 > y1: continue
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + .5, np.arange(y0, y1 + 1) + .5); w0 = ((x[1] - gx) * (y[2] - gy) - (x[2] - gx) * (y[1] - gy)) / A[i]; w1 = ((x[2] - gx) * (y[0] - gy) - (x[0] - gx) * (y[2] - gy)) / A[i]; w2 = 1 - w0 - w1; m = (w0 >= -1e-4) & (w1 >= -1e-4) & (w2 >= -1e-4)
        if not m.any(): continue
        z = w0 * Z[t[0]] + w1 * Z[t[1]] + w2 * Z[t[2]]; b = zb[y0:y1 + 1, x0:x1 + 1]; m &= z > b
        if not m.any(): continue
        b[m] = z[m]; W3 = np.stack([w0, w1, w2], -1)[m]; nn = W3 @ n[t]; nn /= np.linalg.norm(nn, axis=1, keepdims=True) + 1e-9; 
        if call: PB[y0:y1 + 1, x0:x1 + 1][m] = W3 @ P[t]; NB[y0:y1 + 1, x0:x1 + 1][m] = nn; continue
        col = W3 @ C[t]; img[y0:y1 + 1, x0:x1 + 1][m] = col * (np.clip(nn @ L, 0, 1) * 1.0 + .28 + .14 * nn[:, 1])[:, None]
    if call: m = zb > -1e8; nn = NB[m]; img[m] = C(PB[m], nn @ R) * (np.clip(nn @ L, 0, 1) * 1.0 + .28 + .14 * nn[:, 1])[:, None]
    return np.clip(img, 0, 1) ** (1 / 2.2)
