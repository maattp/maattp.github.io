"""A 16-foot canoe with two seats, its paddle, and the water that stands in it after a spill, modelled here from scratch: python3 build_canoe.py -> apps/hanover/cars/canoe.bin, paddle.bin, bilge.bin (needs numpy only).
Hull: length 4.88 m, beam .90, depth .35 amidships and .56 at the ends; a skin outside (in the body's colour) and one inside, ash gunwales, decks, a carved yoke, two cane seats, a rope on the bow and a bailer cut from a jug. No maker's name.
Frame: bow -z, x right, y up, metres, origin under the keel amidships. Paddle: origin half way along, grip +y, blade -y with its faces along z. canoe.js repeats SEATS, HALF and the measures of the hull."""
import sys
from build_atv import *
HALF, BEAM, SKIN = 2.44, .45, .007
ASH, CHERRY, LIN, CANE, ROPE, DARKW = (.46, .285, .125), (.235, .085, .030), (.27, .275, .265), (.60, .43, .215), (.50, .46, .36), (.17, .092, .040)
SEATS = dict(bow=(-1.08, .262), stern=(1.60, .285))                              # z of the middle, height of the top
mixf = lambda a, b, t: a + (b - a) * t
def ss(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
sheer = lambda t: .350 + .035 * t ** 2 + .175 * t ** 4.2                         # the edge, and the keel with its rocker, over the distance t from the middle (0 to 1)
keel = lambda t: .030 * t ** 3 + .045 * ss(.86, 1.0, t)
wide = lambda t: BEAM * np.maximum(1 - t ** 2.05, 0) ** 1.02 * (1 - .10 * ss(.55, 1, t))
def stem(v): return HALF * (1 - .075 * (1 - np.clip(v / .42, 0, 1)) ** 2.2 - .018 * ss(.6, 1, v) ** 1.5)      # how far the end reaches out at the height v (0 keel, 1 edge): round below, leaning back a little above
def hull(t, v, inset=0.):
    """a point on the right-hand half: t along (-1 bow, 1 stern), v from the keel up"""
    s, a = np.sign(t), np.abs(t); q = v * pi / 2; k = ss(.25, 1.0, a); x = mixf(np.sin(q) ** .80, v ** .92, k); y = mixf((1 - np.cos(q)) ** 1.42, v ** 1.12, k); x = x * (1 - .035 * ss(.7, 1, v) * (1 - k))
    return np.stack([np.maximum(x * wide(a) - inset * np.sin(np.clip(x, 0, 1) * pi / 2), 0), keel(a) + (sheer(a) - keel(a)) * y + inset * (1 - v) * .9, s * a * stem(v) - s * inset * 1.4 * a], -1)
def rows(n): return np.sin(np.linspace(-pi / 2, pi / 2, n)) * .55 + np.linspace(-1, 1, n) * .45
def side(m, sx, inner):
    n, c = [(41, 13), (21, 8), (11, 5)][m.l]; t = rows(n); v = np.linspace(0, 1, c) ** .9; T, V_ = np.meshgrid(t, v, indexing='ij'); P = hull(T, V_, SKIN if inner else 0); P[..., 0] *= sx
    if inner: m.grid(P, GEN, LIN, out=np.stack([np.full(n, sx * 3.), np.full(n, .0), P[:, 0, 2]], 1), ro=.72)
    else: m.grid(P, PAINT, (.4, .02, .02), out=np.stack([np.zeros(n), np.full(n, .4), P[:, 0, 2]], 1), ro=.36)
def edge(m, sx):                                                                 # gunwales: an outwale and an inwale of ash with the skin between them
    n = [41, 21, 11][m.l]; t = rows(n); P = hull(t, np.ones(n)); P[:, 0] = np.maximum(P[:, 0], .004); P[:, 0] *= sx; d = unit(np.gradient(P, axis=0)); o = unit(np.cross(d, [0, 1, 0])); o *= np.sign((o * [sx, 0, 0]).sum(1))[:, None] + (o[:, 0] == 0)[:, None]
    if m.l < 2: m.grid(np.stack([P + o * .001 + V(0, .003, 0), P - o * .008 + V(0, .003, 0)], 1), GEN, tuple(v * .6 for v in LIN), out=P - V(0, 1, 0), ro=.6)
    for a, b, lo in ((.0, .020, -.024), (-.007, -.024, -.021)):
        if m.l == 2 and a < 0: continue
        r = .004 if m.l == 0 else 0; h = .006; w = [(a, lo), (b, lo + r), (b, h - r), (b - np.sign(b) * r, h), (a, h)] if m.l == 0 else [(a, lo), (b, lo), (b, h), (a, h)]
        G = np.stack([P + o * x + V(0, y, 0) for x, y in w], 1); taper = np.clip((1 - np.abs(t)) / .06, .25, 1)[:, None, None]; G = P[:, None] + (G - P[:, None]) * np.concatenate([taper, np.ones_like(taper), taper], 2)
        for i in range(len(w) - 1): m.grid(G[:, i:i + 2], GEN, ASH, out=P + o * (a + b) / 2 + V(0, -.008, 0), ro=.42)
        if a == 0 and m.l < 2: m.grid(np.stack([G[:, 0], P + V(0, lo, 0)], 1), GEN, ASH, out=P + V(0, .1, 0), ro=.5)
def deck(m, s):                                                                  # the small wooden decks at the ends, with a hollow edge towards the paddler
    n = [9, 5, 3][m.l]; t = np.linspace(.862, .992, n) * s; P = hull(t, np.ones(n)); X = np.maximum(P[:, 0] - .004, .002); c = [7, 5, 3][m.l]; u = np.linspace(-1, 1, c); G = np.stack([np.stack([x * u, np.full(c, p[1] + .010) + .010 * (1 - u * u) * x / .1, p[2] - s * .035 * (u * u) * max(0, 1 - i / 2)], 1) for i, (p, x) in enumerate(zip(P, X))])
    m.grid(G, GEN, CHERRY, out=np.stack([np.zeros(n), P[:, 1] - 1, P[:, 2]], 1), ro=.38)
    if m.l < 2: e = G[0]; m.grid(np.stack([e, e - V(0, .020, 0)]), GEN, CHERRY, out=np.array([[0, 0, s * 3.]] * 2), ro=.5); m.grid(G - V(0, .020, 0), GEN, DARKW, out=np.stack([np.zeros(n), P[:, 1] + 1, P[:, 2]], 1), ro=.7)
def half_in(z, y):                                                               # how wide the inside is at a place, by trying
    a = abs(z) / HALF; v = np.linspace(0, 1, 60); p = hull(np.full(60, a), v, SKIN); return float(np.interp(y, p[:, 1], p[:, 0]))
def yoke(m):                                                                     # carved to lie on the shoulders: two hollows beside the neck, wide in the middle, narrow at the ends
    n = [27, 13, 5][m.l]; x = np.linspace(-1, 1, n); W = half_in(0, .33) - .004; X = x * W; a = np.abs(X); w = .026 + .040 * ss(.33, .20, a) - .030 * ss(.085, .0, a) * 1; y = .336 - .020 * np.exp(-((a - .145) / .07) ** 2); th = .013 + .004 * ss(.33, .1, a)
    front = np.where(a < .10, .014, 0); G = np.stack([np.stack([X, y - th, -w + front], 1), np.stack([X, y - th * .2, -w - .004 + front], 1), np.stack([X, y + th * .7, -w * .75 + front], 1), np.stack([X, y + th, 0 * X], 1), np.stack([X, y + th * .7, w * .75], 1), np.stack([X, y - th * .2, w + .004], 1), np.stack([X, y - th, w], 1), np.stack([X, y - th, -w + front], 1)], 1)
    m.grid(G, GEN, ASH, closed=True, ro=.42)
def seat(m, z, y):
    d, r = .115, .013; W1 = half_in(z + np.sign(z) * d, y - .02) - .006; g = [10, 5, 4][m.l]
    for s in (-1, 1): w = min(half_in(z + s * d + e, y - .027) for e in (-.021, .021)) - .003; m.box((0, y - .013, z + s * d), (w, .013, .021), GEN, ASH, b=.006, ro=.42)       # two bars from side to side
    wi = min(W1 - .05, .21)
    for s in (-1, 1): m.box((s * wi, y - .013, z), (.019, .0125, d), GEN, ASH, b=.005, ro=.42)
    a, b = wi - .019, d - .021; yy = y - .004
    if m.l == 2: m.quad2([(-a, yy, z - b), (a, yy, z - b), (a, yy, z + b), (-a, yy, z + b)], CANE); return
    # the cane: pairs of strands both ways and two sets across, as it is woven; from farther away one sheet
    if m.l == 1: m.quad2([(-a, yy, z - b), (a, yy, z - b), (a, yy, z + b), (-a, yy, z + b)], tuple(v * .72 for v in CANE)); return
    def strand(p, q, h, wd=.0024): p, q = V(p[0], yy + h, z + p[1]), V(q[0], yy + h, z + q[1]); e = unit(np.cross(q - p, [0, 1, 0])) * wd; m.quad2([p - e, q - e, q + e, p + e], CANE)
    st = .0195
    for x in np.arange(-a + st / 2, a, st): strand((x - .0028, -b), (x - .0028, b), 0); strand((x + .0028, -b), (x + .0028, b), .0004)
    for q in np.arange(-b + st / 2, b, st): strand((-a, q - .0028), (a, q - .0028), .0008); strand((-a, q + .0028), (a, q + .0028), .0012)
    for sg in (-1, 1):
        for c in np.arange(-a - b, a + b, st):
            L = [(x, sg * (x - c)) for x in (-a, a) if abs(x - c) <= b] + [(c + sg * q, q) for q in (-b, b) if abs(c + sg * q) < a]
            if len(L) > 1: strand(L[0], L[1], .0017, .0026)
def flat(m, q, col, k=GEN, ro=.6): q = np.asarray(q, float); n = unit(np.cross(q[1] - q[0], q[2] - q[0])); n = n if n[1] >= 0 else -n; m.tri(np.stack([q[[0, 1, 2]], q[[0, 2, 3]]]), np.tile(n, (2, 3, 1)), np.zeros((2, 3, 2)), k, col, ro=ro)
Mesh.quad2 = flat
def rope(m, z, s, y):                                                            # a painter: made fast at the stem, coiled on the floor behind the deck
    if m.l == 2: return
    N = [110, 40][m.l]; a = np.linspace(0, 2 * pi * 3.3, N); r = .072 - .007 * a / 6.28; c = [half_in(z, y + .02) * .0, y, z]; P = np.stack([c[0] + r * np.cos(a) * .8, y + .008 + .0055 * a / 6.28 * (1 + .15 * np.sin(a * 2.3)), z + r * np.sin(a) * 1.25], 1); m.tube(P, .0052, GEN, ROPE, seg=[6, 3][m.l], ro=.9)
    e = V(0, sheer(.97) - .045, s * HALF * .95); m.tube([P[-1], P[-1] + V(.0, .05, s * .06), (P[-1] + e) / 2 + V(0, .01, 0), e], .0048, GEN, ROPE, seg=[6, 3][m.l], round_=.05, ro=.9)
def bailer(m, x, z, y):                                                          # half a bleach jug with its handle
    if m.l == 2: return
    n = [18, 9][m.l]; a = np.linspace(0, 2 * pi, n + 1); W = (.72, .73, .70); G = np.array([[(x + r * math.cos(t), y + h + (.05 * max(0, math.cos(t)) if h > .1 else 0), z + r * .8 * math.sin(t)) for t in a] for r, h in ((.001, .004), (.055, .004), (.062, .012), (.062, .115), (.059, .115), (.059, .014), (.001, .010))]); m.grid(G[:4], GEN, W, closed=True, ro=.4); m.grid(G[4:], GEN, tuple(v * .8 for v in W), closed=True, out=np.array([(x, y + .5, z)] * 3), ro=.5); m.tube([(x + .058, y + .03, z), (x + .095, y + .04, z), (x + .095, y + .10, z), (x + .058, y + .11, z)], .009, GEN, W, seg=[7, 4][m.l], round_=.02, ro=.4)
def canoe(l):
    m = Mesh(l)
    for sx in (-1, 1): side(m, sx, False); side(m, sx, True); edge(m, sx)
    for s in (-1, 1): deck(m, s)
    yoke(m)
    for z, y in SEATS.values(): seat(m, z, y)
    rope(m, -1.62, -1, .050); bailer(m, .115, .86, .012)
    if l == 0:                                                                   # bolts through the gunwales where yoke and seats hang
        for z in (0, SEATS['bow'][0] - .115, SEATS['bow'][0] + .115, SEATS['stern'][0] - .115, SEATS['stern'][0] + .115):
            p = hull(np.array([z / HALF]), np.ones(1))[0]
            for s in (-1, 1): c = V(s * (p[0] - .013), p[1] + .006, z); m.tube([c, c + V(0, .0025, 0)], .0055, GEN, (.45, .45, .43), seg=8, me=.7, ro=.35)
        for k, (z, y) in SEATS.items():                                          # the seats hang from the inwale on wooden drops
            for q in (-.115, .115):
                p = hull(np.array([(z + q) / HALF]), np.ones(1))[0]
                lo = min(half_in(z + q, y - .004), half_in(z + q + np.sign(z) * .016, y - .004)) - .014
                for s in (-1, 1): m.tube([(s * lo, y - .004, z + q), (s * (p[0] - .021), p[1] - .010, z + q)], .0105, GEN, ASH, seg=8, ro=.42)
    return m, [], .3, dict(eye=[0, SEATS['stern'][1] + .80, SEATS['stern'][0] - .06], look=.16, paddle=1, ws=None, mir=None, lamp=None, afloat=1)
def paddle(l):                                                                   # 1.46 m: a pear grip, a round shaft, an oval blade .51 long and .195 wide of two woods
    m = Mesh(l); g = [12, 7, 4][l]; T = .73; B0 = -.22
    m.tube([(0, y, 0) for y in (T - .075, .3, 0, B0)], .0145, GEN, ASH, seg=g, cap=False, ro=.42)
    n = [11, 6, 4][l]; u = np.linspace(0, 1, n); a = np.linspace(0, 2 * pi, g + 1); hw = .0145 + .023 * np.sin(np.clip(u * 1.15, 0, 1) * pi / 2) ** 2 * np.sqrt(np.clip(1.0 - (np.clip(u - .55, 0, 1) / .455) ** 2.6, 0, 1)) - .014 * ss(.8, 1, u); th = np.where(u > .97, .002, .0145 + .002 * np.sin(u * pi)); G = np.stack([np.stack([w * np.cos(a), np.full_like(a, T - .075 + .075 * q), t * np.sin(a)], 1) for w, t, q in zip(hw, th, u)]); m.grid(G, GEN, CHERRY, closed=True, ro=.4)
    n, c = [(19, 9), (10, 5), (6, 3)][l]; u = np.linspace(0, 1, n); L = .51; w = .0145 + .083 * np.sin(np.clip(u / .62, 0, 1) * pi / 2) ** 1.7 * np.sqrt(np.clip(1 - (np.clip(u - .62, 0, 1) / .382) ** 2.4, 0, 1)); q = np.linspace(-1, 1, c)
    for s in (-1, 1):
        rib = lambda x, u_: .0025 + .012 * np.exp(-(x / .013) ** 2) * (1 - ss(.0, .72, u_)) + .0022 * (1 - (x / .1) ** 2)
        G = np.stack([np.stack([w_ * q, np.full(c, B0 - L * u_), s * rib(w_ * q, u_) * np.clip((1 - u_) / .05 + .3, .3, 1)], 1) for w_, u_ in zip(w, u)])
        i, j = c // 2 - max(1, c // 4), c // 2 + max(1, c // 4); f = np.stack([np.zeros(n), B0 - L * u, np.full(n, -s * 1.)], 1)
        for a_, b_, col in ((0, i, CHERRY), (i, j, ASH), (j, c - 1, CHERRY)):
            if b_ > a_: m.grid(G[:, a_:b_ + 1], GEN, col, out=f, ro=.38)
    return m, [], .3, dict(ws=None, eye=None, mir=None, lamp=None, afloat=1)
def bilge(l):                                                                    # a sheet as wide as the inside at .12 m, to be scaled and laid level
    m = Mesh(l); n, c = [(25, 7), (13, 4), (7, 3)][l]; z = np.linspace(-1.95, 1.95, n); u = np.linspace(-1, 1, c); G = np.array([[(half_in(q, .125) * x, 0, q) for x in u] for q in z]); m.grid(G, GEN, (.030, .034, .020), out=np.array([[0, -3, q] for q in z]), ro=.06); return m, [], .3, dict(ws=None, eye=None, mir=None, lamp=None, afloat=1)
if __name__ == '__main__':
    for n in sys.argv[1:] or ('canoe', 'paddle', 'bilge'): write(n, globals()[n])
    print('inside at the seats', {k: round(half_in(z, y), 3) for k, (z, y) in SEATS.items()}, 'floor', [round(float(keel(abs(z) / HALF)) + SKIN, 3) for z, _ in SEATS.values()])
