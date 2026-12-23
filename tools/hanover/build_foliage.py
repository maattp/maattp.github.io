"""Leaf-cluster atlas and bark for the trees, from CC0 Poly Haven scans plus drawn maple and cedar leaves.
Out: apps/hanover/tex/leafc.webp (colour + coverage, 4 x 4 cells of 512), leafn.webp (normal xy in card space, thickness), bark{c,n}.webp (8 stacked 512 layers).
Scans are read from shots-plants/src (fetched by fetch_plants.py)."""
import cv2, numpy as np, os, sys
from PIL import Image
from scipy.ndimage import label, gaussian_filter, distance_transform_edt as edt
HERE = os.path.dirname(os.path.abspath(__file__)); SRC = f'{HERE}/shots-plants/src'; OUT = f'{HERE}/../../apps/hanover/tex'
C = 512; SS = 2; rng = np.random.default_rng(11)
img = lambda n: np.asarray(Image.open(f'{SRC}/{n}.jpg').convert('RGB')).astype('f4') / 255
def pieces(name, d='Diffuse', a='Alpha', lo=2500):
    """Separate leaves of a scan: (rgb, alpha) crops, sorted by area."""
    c, al = img(f'{name}__{d}'), img(f'{name}__{a}')[..., 0]; L, n = label(al > .5); o = []
    for i in range(1, n + 1):
        z, x = np.nonzero(L == i)
        if len(z) < lo: continue
        s = np.s_[max(0, z.min() - 2):z.max() + 3, max(0, x.min() - 2):x.max() + 3]; o.append((c[s], np.where(L[s] == i, al[s], 0), len(z), (x.min(), z.min())))
    return sorted(o, key=lambda q: -q[2])
def upright(c, a):
    """Rotate a leaf so its long axis is vertical, as the scan had it (stem low), on a square 256 canvas, length 240."""
    z, x = np.nonzero(a > .5); p = np.c_[x, z].astype('f4'); m = p.mean(0); u = np.linalg.svd(p - m, full_matrices=False)[2][0]; u = u if u[1] > 0 else -u; ang = np.degrees(np.arctan2(u[1], u[0])) - 90
    h = max(a.shape) * 2; M = cv2.getRotationMatrix2D((float(m[0]), float(m[1])), ang, 1); M[:, 2] += h / 2 - m
    c, a = cv2.warpAffine(c, M, (h, h)), cv2.warpAffine(a, M, (h, h)); z, x = np.nonzero(a > .5); s = 240 / np.ptp(z); M = np.array([[s, 0, 128 - s * (x.min() + x.max()) / 2], [0, s, 8 - s * z.min()]], 'f4'); return cv2.warpAffine(c, M, (256, 256), flags=cv2.INTER_LINEAR), cv2.warpAffine(a, M, (256, 256))
def leafmap(c, a, col, vein=.35, keep=.75):
    """Recolour to a species mean and derive a normal map: fold along the midrib plus relief from the scan."""
    m = a > .5; l = c @ np.array([.3, .6, .1]); l = np.where(m, l, l[m].mean()); lo = gaussian_filter(l, 14); det = np.clip(l / np.maximum(lo, .02), .6, 1.7); tone = np.clip(l / l[m].mean(), .6, 1.5) ** .5
    rgb = np.array(col)[None, None] * (1 + (det - 1) * keep)[..., None] * tone[..., None]; h = gaussian_filter(l, 1.2) * 9; gy, gx = np.gradient(h); x = (np.arange(256) - 128) / 128; n = np.dstack([-gx * vein + np.sign(x)[None] * .28 + x[None] * .25, gy * vein + (np.arange(256)[:, None] - 128) / 128 * -.25]); return rgb.astype('f4'), a.astype('f4'), n.astype('f4')
def maple(col, cut=.45, teeth=1.0, seed=0):
    """Palmate leaf drawn from its lobes: five points, sinuses, veins."""
    r = np.random.default_rng(seed); big = 1024; o = np.array([big / 2, big * .70]); R = big * .62; P = []
    L = sorted([(0, 1.0, .30), (.93, .86, .27), (-.93, .86, .27), (1.95, .50, .17), (-1.95, .50, .17)]); d = lambda an, q: o + R * q * np.array([np.sin(an), -np.cos(an)])
    for i, (t, l, w) in enumerate(L):
        P += [d(t - w * .95, l * .60), d(t - w * 1.12, l * .70 * teeth), d(t - w * .52, l * .76), d(t - w * .34, l * .90 * teeth), d(t - .02, l), d(t + w * .34, l * .90 * teeth), d(t + w * .52, l * .76), d(t + w * 1.12, l * .70 * teeth), d(t + w * .95, l * .60)]
        if i < len(L) - 1: t2, l2 = L[i + 1][:2]; P += [d((t + t2) / 2, min(l, l2) * (1 - cut) * .78)]
    P += [o + np.array([R * .10, R * .10]), o + np.array([0, R * .02]), o + np.array([-R * .10, R * .10])]; m = np.zeros((big, big), 'u1'); cv2.fillPoly(m, [np.int32(P)], 255, cv2.LINE_AA); m = cv2.GaussianBlur(m, (0, 0), 5); m = np.clip((m.astype('f4') - 118) / 20, 0, 1)
    v = np.zeros((big, big), 'f4'); I = lambda q: [int(q[0]), int(q[1])]
    for t, l, w in L:
        e = o + R * l * .95 * np.array([np.sin(t), -np.cos(t)]); cv2.line(v, I(o), I(e), 1., 7, cv2.LINE_AA)
        for q in np.linspace(.2, .82, 7):
            b = o + (e - o) * q
            for s in (-1, 1): cv2.line(v, I(b), I(b + R * l * .30 * (1.05 - q) * np.array([np.sin(t + s * .75), -np.cos(t + s * .75)])), .55, 3, cv2.LINE_AA)
    cv2.line(m, I(o), [int(o[0] + 14), int(big * .985)], 1., 9, cv2.LINE_AA); nz = sum(gaussian_filter(r.normal(size=(big, big)), s) * s for s in (3, 9, 30)); v2 = gaussian_filter(v, 1.5); rgb = np.array(col)[None, None] * (1 + nz * .09 + v2 * .42 - gaussian_filter(v, 12) * .22)[..., None]
    gy, gx = np.gradient(gaussian_filter(v, 5) * 40); n = np.dstack([gx + (np.arange(big)[None] - big / 2) / big * .7, -gy - (np.arange(big)[:, None] - big / 2) / big * .5]); f = lambda q: cv2.resize(q.astype('f4'), (256, 256), interpolation=cv2.INTER_AREA); return f(rgb), f(m), f(n)
class Cell:
    def __init__(s): n = C * SS; s.c = np.zeros((n, n, 3), 'f4'); s.a = np.zeros((n, n), 'f4'); s.n = np.zeros((n, n, 2), 'f4'); s.t = np.zeros((n, n), 'f4')
    def leaf(s, L, x, y, ang, size, tilt=(0, 0), v=1.0, hue=(1, 1, 1), th=1.0):
        """Paste a leaf whose stem sits at (x, y), pointing along ang (0 = up), foreshortened by its tilt."""
        c, a, n = L; k = size * C * SS / 240; cy, cx = np.cos(tilt[0]), np.cos(tilt[1]); ca, sa = np.cos(ang), np.sin(ang); A = np.array([[ca * cx, -sa * cy], [sa * cx, ca * cy]]) * k; off = np.array([x, y]) * C * SS - A @ np.array([128, 250]); N = C * SS
        pts = (A @ np.array([[0, 256, 0, 256], [0, 0, 256, 256]])).T + off; x0, y0 = np.maximum(np.floor(pts.min(0)).astype(int), 2); x1, y1 = np.minimum(np.ceil(pts.max(0)).astype(int), N - 2)
        tip = (A @ np.array([128, 14]) + off) / N; q = (A @ np.array([[30, 226], [90, 90]])).T + off
        if x1 <= x0 or y1 <= y0 or tip.min() < .012 or tip.max() > .99 or q.min() < .012 * N or q.max() > .99 * N: return
        M = np.c_[A, off - (x0, y0)].astype('f4'); w = lambda q: cv2.warpAffine(q.astype('f4'), M, (int(x1 - x0), int(y1 - y0)), flags=cv2.INTER_LINEAR); S = np.s_[y0:y1, x0:x1]; al = w(a)[..., None]; w1 = np.maximum(al, .02); nn = w(n * a[..., None]) / w1; nn = np.dstack([nn[..., 0] * ca + nn[..., 1] * sa, -nn[..., 0] * sa + nn[..., 1] * ca]) * .8 + np.array([np.sin(tilt[1]) * ca, np.sin(tilt[0]) * ca - np.sin(tilt[1]) * sa])
        s.t[S] = s.t[S] * (1 - al[..., 0] * .35) + al[..., 0] * th * .55; s.c[S] = s.c[S] * (1 - al) + w(c * a[..., None]) / w1 * np.array(hue) * v * al; s.n[S] = s.n[S] * (1 - al) + nn * al; s.a[S] = np.maximum(s.a[S], al[..., 0])
    def twig(s, p, w, col=(.25, .19, .12)):
        q = np.int32(np.array(p) * C * SS * 16); m = np.zeros_like(s.a); cv2.polylines(m, [q], False, 1., max(1, int(w * SS)), cv2.LINE_AA, 4); m = m[..., None]; s.c = s.c * (1 - m) + np.array(col) * m; s.n = s.n * (1 - m); s.a = np.maximum(s.a, m[..., 0])
    def done(s):
        f = lambda q: cv2.resize(q, (C, C), interpolation=cv2.INTER_AREA); a = f(s.a); b = 6; a[:b] = a[-3:] = 0; a[:, :b] = a[:, -b:] = 0; w = np.maximum(f(s.a), .02)[..., None]; c = f(s.c) / w; n = f(s.n) / w; solid = a > .4; i = edt(~solid, return_distances=False, return_indices=True); return c[i[0], i[1]], a, n[i[0], i[1]], f(s.t)[i[0], i[1]]
def spray(leaves, n, size, sides=5, spread=.9, droop=0., tilt=.75):
    """A twig from the bottom centre with alternate side twigs, leaves in three depth layers."""
    k = Cell(); r = rng; main = [np.array([.5, .985])]; a = r.normal(0, .08)
    for i in range(8): a += r.normal(0, .10); main.append(main[-1] + .105 * np.array([np.sin(a), -np.cos(a)]))
    main = np.array(main); T = [main]
    for i in range(sides):
        j = 1 + i * 6 / sides; b = main[int(j)] + (main[int(j) + 1] - main[int(j)]) * (j % 1); s = (-1) ** i; an = s * r.uniform(.7, 1.25) * spread; l = r.uniform(.36, .52) * (1.15 - j * .09); p = [b]
        for q in range(5): an += r.normal(0, .08) - s * .05; p.append(p[-1] + l / 5 * np.array([np.sin(an), -np.cos(an)]))
        T.append(np.array(p))
    spots = []
    for ti, t in enumerate(T):
        L = np.r_[0, np.cumsum(np.hypot(*np.diff(t, axis=0).T))]; m = max(3, int(n * L[-1] / (.84 + .40 * sides))); at = lambda s: np.array([np.interp(s, L, t[:, 0]), np.interp(s, L, t[:, 1])])
        for q in np.linspace(.25 if ti == 0 else .18, 1, m): s = q * L[-1]; d = at(min(s + .02, L[-1])) - at(max(s - .02, 0)); spots.append((*at(s), np.arctan2(d[0], -d[1]), q, r.random()))
    r.shuffle(spots); spots = sorted(spots, key=lambda q: int(q[4] * 3)); drawn = False
    for x, y, an, q, dep in spots:
        lay = int(dep * 3)
        if lay == 2 and not drawn:
            drawn = True
            for i, t in enumerate(T): k.twig(t, 3.2 if i == 0 else 2)
        s = r.choice([-1, 1]) if q < .97 else r.uniform(-.3, .3); g = an + s * r.uniform(.45, 1.35); g = g + droop * np.sin(np.pi - g) * .5; k.leaf(leaves[r.integers(len(leaves))], x, y, g, size * r.uniform(.72, 1.12), r.normal(0, tilt * .55, 2).clip(-1.1, 1.1), [.62, .82, 1.0][lay] * r.uniform(.9, 1.1), 1 + r.normal(0, .045, 3) * np.array([1.3, .6, 1]))
    return k.done()
def cat(cells, name):
    c = np.zeros((4 * C, 4 * C, 4), 'f4'); n = np.zeros((4 * C, 4 * C, 3), 'f4')
    for i, (rgb, a, nn, t) in enumerate(cells): s = np.s_[i // 4 * C:(i // 4 + 1) * C, i % 4 * C:(i % 4 + 1) * C]; c[s] = np.dstack([rgb, a]); n[s] = np.dstack([nn.clip(-.95, .95) * .5 + .5, t])
    q = lambda v: (np.clip(v, 0, 1) * 255 + .5).astype('u1'); Image.fromarray(q(c)).save(f'{OUT}/{name}c.webp', quality=88, method=6, exact=True); Image.fromarray(q(n)).save(f'{OUT}/{name}n.webp', quality=88, method=6); print(name, os.path.getsize(f'{OUT}/{name}c.webp') // 1024, os.path.getsize(f'{OUT}/{name}n.webp') // 1024, 'KB', [round(float((k[1] > .5).mean()), 2) for k in cells])
def ribbon(name, d, a, i, col, **k): c, al, *_ = pieces(name, d, a)[i]; return leafmap(*upright(c, al), col, **k)
def cedar():
    """Eastern white cedar: flat fans of scaly fronds, each a feather of its own with air between, tips hanging a little. Nothing may reach the edge of the cell: a cut edge shows as a square leaf on every tree."""
    k = Cell(); r = rng; N = C * SS; fr = np.zeros((N, N), 'f4'); col = np.zeros((N, N, 3), 'f4'); V2 = lambda a: np.array([np.sin(a), -np.cos(a)]); GR = np.array([(.27, .19, .12), (.235, .30, .125), (.265, .36, .145), (.31, .41, .165)])
    def line(P, w, g): P = [np.int32(np.array(P) * N * 16)]; cv2.polylines(col, P, False, tuple(map(float, g)), max(1, int(w * SS)), cv2.LINE_AA, 4); cv2.polylines(fr, P, False, 1., max(1, int(w * SS)), cv2.LINE_AA, 4)
    def path(p, a, l, bend, n): P = [np.array(p)]; A = [a]; [(A.append(A[-1] + bend / n + r.normal(0, .03)), P.append(P[-1] + l / n * V2(A[-1]))) for _ in range(n)]; return P, A
    def frond(p, a, l, bend, v):                                      # one feather: side shoots longest a third of the way up, each with scale-like twiglets
        n = max(8, int(l / .017)); P, A = path(p, a, l, bend, n)
        for i in range(1, n):
            f = i / n; L = l * .27 * min(1, .35 + f * 2.4) * (1 - f) ** .75 + .012; s = (-1) ** i; m = max(3, int(L / .014)); Q, B = path(P[i], A[i] + s * r.uniform(.62, .86), L, -s * .35, m); g = GR[2] * v * r.uniform(.86, 1.12)
            for q in range(1, m): t = q / m; e = (-1) ** q; line([Q[q], Q[q] + V2(B[q] + e * .62) * (.025 * (1 - t) + .011)], 4.6, GR[3] * v * r.uniform(.84, 1.14))
            line(Q, 4.2, g)
        line(P, 3.0, GR[1] * v)
    # a long branchlet that bends over, its feathers well apart and pointing forward: an outline that is wide low down and even all round reads as one big maple leaf
    stem, SA = path((.44, .985), -.03, .78, .30, 16); F = []
    for i in range(1, 17): s = (-1) ** i; j = i * .92; q = int(j); F.append((stem[q] + (stem[q + 1] - stem[q]) * (j - q), SA[q] + s * r.uniform(.55, 1.02), (.23 + .20 * np.sin(np.pi * min(1, .15 + i / 17))) * r.uniform(.74, 1.12), -s * r.uniform(.05, .45)))
    F.append((stem[16], SA[16], .13, .1)); o = r.permutation(len(F))
    for z, i in enumerate(o): frond(*F[i], .86 + .40 * z / len(F))
    line(stem[11:], 4, GR[1]); line(stem[:12], 5, GR[0]); k.c = col * (1 + gaussian_filter(r.normal(size=fr.shape), 3) * .5)[..., None]; k.a = fr; gy, gx = np.gradient(gaussian_filter(fr, 3) * 5); k.n = np.dstack([-gx, gy]) * 1.4 * fr[..., None]; k.t = fr * .5
    z, x = np.nonzero(fr > .5); assert min(x.min(), z.min(), N - 1 - x.max()) > .012 * N, 'the cedar is cut off'; return k.done()
def needles(P, n, size, col, spread=.75, tone=1.0):
    """Conifer spray: scanned twigs set along a limb and its side shoots."""
    k = Cell(); r = rng; Q = [leafmap(*upright(c, a), col, vein=.6, keep=1.1) for c, a, *_ in P]; T = [(.5, .985 - .118 * i, r.normal(0, .06), .30) for i in range(7)]
    for i in range(n): j = r.uniform(.02, .74); s = (-1) ** i; T.append((.5 + s * .008, .985 - j, s * r.uniform(.55, 1.15) * spread, (.46 - .30 * j) * r.uniform(.85, 1.15)))
    r.shuffle(T); T = list(map(tuple, T)) + [(.5, .34, r.normal(0, .1), .32)]; k.twig([(.5, .985), (.5, .25)], 5, (.23, .17, .12))
    for i, (x, y, a, l) in enumerate(T): k.leaf(Q[r.integers(len(Q))], x, y, a, l * size, r.normal(0, .22, 2), tone * (.68 + .42 * i / len(T)) * r.uniform(.9, 1.1), 1 + r.normal(0, .03, 3), th=.45)
    return k.done()
def tamarack():
    k = Cell(); r = rng; N = C * SS; fr = np.zeros((N, N), 'f4'); col = np.zeros((N, N, 3), 'f4'); I = lambda p: np.int32(p * N * 16).tolist()
    def L(p, q, w, g): cv2.line(col, I(p), I(q), tuple(map(float, g)), w, cv2.LINE_AA, 4); cv2.line(fr, I(p), I(q), 1., w, cv2.LINE_AA, 4)
    for i in range(13):
        a = 0 if i == 0 else (-1) ** i * r.uniform(.4, 1.0); b = np.array([.5, .985 if i == 0 else r.uniform(.42, .95)]); l = .92 if i == 0 else r.uniform(.28, .46); d = np.array([np.sin(a), -np.cos(a)]); L(b, b + d * l, 3 if i else 6, (.30, .22, .15))
        for q in np.arange(.02, l, .021):
            p = b + d * q; g = np.array((.36, .50, .20)) * r.uniform(.75, 1.2)
            for j in range(13): t = r.uniform(0, 6.283); L(p, p + r.uniform(.016, .030) * np.array([np.cos(t), np.sin(t)]), 2, g * r.uniform(.85, 1.1))
    k.c = col; k.a = np.clip(fr, 0, 1); k.n = np.dstack([gaussian_filter(r.normal(size=fr.shape), 6) * 6] * 2) * fr[..., None]; k.t = fr * .4; return k.done()
def dead():
    k = Cell(); r = rng
    def tw(p, a, l, d):
        q = [np.array(p)]; n = 7
        for i in range(n): a += r.normal(0, .14); q.append(q[-1] + l / n * np.array([np.sin(a), -np.cos(a)]))
        k.twig(q, [6, 3.4, 2, 1.2][d], np.array((.34, .30, .26)) * r.uniform(.8, 1.15))
        if d < 3:
            for i in range(1, n + 1): tw(q[i], a + (-1) ** i * r.uniform(.4, .95), l * r.uniform(.30, .52), d + 1)
    tw((.5, .985), 0, .72, 0); k.t = k.a * 0; return k.done()
def barks():
    B = ['bark_brown_02', 'bark_willow_02', 'chinese_hackberry_bark', None, 'chinese_cedar_bark', 'pine_bark', None, 'knotted_pine_bark']; S = 512; W = []; N = []; r = rng; G = np.array([.3, .6, .1])
    for i, b in enumerate(B):
        if b:
            z = lambda q: cv2.resize(q, (S, S), interpolation=cv2.INTER_AREA); c, n = z(img(f'{b}__Diffuse')), z(img(f'{b}__nor_gl')); ro = z(img(f'{b}__Rough'))[..., 0] if os.path.exists(f'{SRC}/{b}__Rough.jpg') else np.full((S, S), .85)
            if i == 0: c = (c @ G)[..., None] * np.array([1.05, .98, .90]) * .75 + c * .25      # moss is for forests, not every maple
            if i == 2: c = ((c @ G)[..., None] * .8 + c * .2) * np.array([1.05, 1.06, 1.04]) * 1.5
        else:                                                         # birch and aspen: pale, papery, dark lenticels and branch scars
            w = lambda s: gaussian_filter(r.normal(size=(S, S)), s, mode='wrap') * np.sqrt(4 * np.pi * np.prod(s)); a = np.array([.80, .77, .71] if i == 3 else [.56, .58, .47]); g = 1 + w((14, 40)) * .05 + w((2, 12)) * .035; m = np.zeros((S, S), 'f4')
            for _ in range(150 if i == 3 else 60):
                x, y = map(int, r.integers(0, S, 2)); l = int(r.gamma(2, 13 if i == 3 else 7)); v, t, j = float(r.uniform(.4, 1)), int(r.integers(1, 4)), int(r.integers(-1, 2))
                for ox in (-S, 0, S): cv2.line(m, (x - l + ox, y + j), (x + l + ox, y), v, t, cv2.LINE_AA)
            for _ in range(5 if i == 3 else 9): x, y = map(int, r.integers(40, S - 40, 2)); cv2.ellipse(m, (x, y), (int(r.integers(12, 34)), int(r.integers(5, 13))), 0, 0, 360, 1., -1, cv2.LINE_AA)
            m = gaussian_filter(m, .8); c = a * g[..., None] * (1 - m[..., None] * .80); gy, gx = np.gradient(gaussian_filter(-m + w((3, 20)) * .15, 1.2)); n = np.dstack([.5 - gx * 1.6, .5 + gy * 1.6, np.ones((S, S))]); ro = .72 + m * .2
        W.append(np.clip(c, 0, 1)); N.append(np.dstack([n[..., 0], n[..., 1], ro]))
    q = lambda v: Image.fromarray((np.clip(np.concatenate(v), 0, 1) * 255 + .5).astype('u1')); q(W).save(f'{OUT}/barkc.webp', quality=84, method=6); q(N).save(f'{OUT}/barkn.webp', quality=84, method=6); print('bark', os.path.getsize(f'{OUT}/barkc.webp') // 1024, os.path.getsize(f'{OUT}/barkn.webp') // 1024)
if __name__ == '__main__' and sys.argv[1:] == ['cedar']:                # only that cell, into the finished atlas (the scans are not needed for it)
    rng = np.random.default_rng(4); rgb, a, nn, t = cedar(); s = np.s_[2 * C:3 * C, 2 * C:3 * C]
    for f, v, k in (('leafc', np.dstack([rgb, a]), dict(exact=True)), ('leafn', np.dstack([nn.clip(-.95, .95) * .5 + .5, t]), {})): q = np.asarray(Image.open(f'{OUT}/{f}.webp')).copy(); q[s] = (np.clip(v, 0, 1) * 255 + .5).astype('u1'); Image.fromarray(q).save(f'{OUT}/{f}.webp', quality=90, method=6, **k)
    print('cedar cover', round(float((a > .5).mean()), 2))
elif __name__ == '__main__':
    G = dict(maple=(.225, .345, .105), silver=(.27, .37, .16), ash=(.21, .33, .115), bass=(.245, .37, .12), beech=(.23, .355, .11), aspen=(.29, .40, .175), willow=(.32, .42, .19), apple=(.24, .34, .14), sumac=(.20, .335, .095))
    mp = [maple(G['maple'], .42, 1., s) for s in range(3)]; ma = [maple(G['silver'], .60, 1.05, s + 9) for s in range(3)]; s1 = [ribbon('shrub_01', 'Diffuse', 'Alpha', i, G['beech']) for i in (1, 2, 3)]; s3 = [ribbon('shrub_03', 'Diffuse', 'Alpha', i, G['bass']) for i in (0, 1)]; asp = [(c * np.array(G['aspen']) / np.array(G['bass']), a, n) for c, a, n in s3]
    wl = [ribbon('shrub_02', 'Diffuse', 'Alpha', i, G['willow']) for i in range(1, 4)]; ap = [ribbon('island_tree_01', 'leaves_diff', 'leaves_alpha', i, G['apple']) for i in range(5)]; M = np.array([[.62, 0, 48.6], [0, 1, 0]], 'f4'); tight = [(cv2.warpAffine(c, M, (256, 256), borderMode=cv2.BORDER_REPLICATE), cv2.warpAffine(a, M, (256, 256)), n) for c, a, n in ap]
    def pin(col, pairs, w):                                           # a compound leaf (ash, sumac) as one paste-able piece
        k = Cell(); k.twig([(.5, .98), (.5, .1)], 5, (.30, .30, .13))
        for v in np.linspace(.76, .22, pairs):
            for s in (-1, 1): k.leaf(tight[rng.integers(5)], .5, v, s * rng.uniform(1.0, 1.25), w * (1 - .35 * abs(v - .5)), rng.normal(0, .2, 2), rng.uniform(.88, 1.1))
        k.leaf(tight[0], .5, .25, 0, w); f = lambda q: cv2.resize(q, (256, 256), interpolation=cv2.INTER_AREA); a = f(k.a); d = np.maximum(a, .05)[..., None]; return f(k.c) / d * np.array(col) / np.array(G['apple']), a, f(k.n) / d
    As = [pin(G['ash'], 3, .36), pin(G['ash'], 4, .33)]; Su = [pin(G['sumac'], 9, .30)]
    fir = [p for p in pieces('fir_tree_01', 'twig_diff', 'twig_alpha') if p[3][0] > 180 and p[3][1] < 800 and p[2] > 6000][:3]; pine = [p for p in pieces('pine_tree_01', 'twig_diff', 'twig_alpha') if p[2] > 5000]
    cells = [spray(mp, 66, .21, 7), spray(mp, 58, .225, 7), spray(ma, 74, .19, 7), spray(As, 30, .37, 6, tilt=.5), spray(s3, 40, .22, 6), spray(s1, 105, .155, 8), spray(asp, 100, .13, 8), spray(wl, 140, .21, 8, .55), spray(ap, 115, .14, 8), spray(Su, 13, .55, 3, .8, tilt=.35), cedar(), needles(fir, 15, 1.0, (.17, .245, .135)), needles(pine[1:3], 15, 1.0, (.225, .31, .15), .8), tamarack(), needles(fir, 17, .95, (.215, .30, .235)), dead()]
    cat(cells, 'leaf'); barks()
