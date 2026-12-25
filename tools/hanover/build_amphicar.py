"""Amphicar 770 (1961-1968) with the top down, modelled here from scratch: python build_amphicar.py -> apps/hanover/cars/amphicar.bin
Sizes were read off square-on photographs of the side, the front and the rear, each scaled by the wheelbase (2.134 m), the track and the published length (4.343 m) and width (1.575 m).
Tools (domains, panels with rolled edges, levels of detail, the file) come from build_fj.py; every surface is a formula, `Fn(u, v) -> point`, as in build_c10.py.
Frame: nose -z, x right, y up, metres, origin on the ground midway between the axles. The right half is built and mirrored.
Parts 102 and 103 are the left and the right propeller; header `props` holds their hubs (they turn about the z axis)."""
from build_fj import *
from build_fj import P1, Fn, Mesh, write
from scipy.interpolate import CubicSpline
ZW, RT = 1.067, .3125; G = .0032; WHT, IVORY = (.80, .80, .76), (.66, .62, .50); CH = dict(me=1, ro=.16); CC = (.60, .60, .62); BLKR = (.012, .012, .013); HULL = (.014, .014, .015)
def cs(*k): t, v = np.array(k, float).T; f = CubicSpline(t, v, bc_type='natural'); return lambda x: f(np.clip(x, t[0], t[-1]))
def surf(f, out, rows=None): d = Fn(f, out); d.rows = rows; return d
ys = lambda a, b, n=8: np.linspace(a, b, n); S = sst; NO = LineString([(9, 9), (9, 9.1)])
# ---------------------------------------------------------------- the side: up to Y0 a wall, above it a quarter of a superellipse to the crest (t = T1), then inwards and down to the hood, the cockpit or the engine lid (t = T2)
Y0, T1, T2 = .80, 1.035, 1.135
WX = cs((-2.0, .712), (-1.9, .7205), (-1.45, .7495), (-.95, .7715), (-.35, .7845), (.25, .7865), (.85, .7735), (1.45, .7455), (2.1, .7025), (2.35, .682))      # half width in plan
PR = cs((.28, -.044), (.36, -.030), (.48, -.0145), (.60, -.0045), (.72, 0), (.80, 0))
XT = cs((-1.95, .590), (-1.5, .632), (-1.05, .674), (-.60, .716), (-.2, .728), (.3, .728), (.8, .716), (1.3, .692), (1.8, .669), (2.25, .652))              # the crest
YT = cs((-1.95, .956), (-1.861, .970), (-1.654, .993), (-1.447, 1.0105), (-1.034, 1.0275), (-.66, 1.0335), (-.2, 1.035), (.309, 1.035), (.72, 1.035))
FIN = P1((.72, 0), (.80, .002), (.87, .012), (.95, .025), (1.095, .0395), (1.426, .0545), (1.798, .0665), (2.228, .087), (2.3, .090)); YC = lambda z: YT(z) + FIN(z)
PW = P1((-1.95, 1.0), (-1.2, .95), (-.7, .84), (-.3, .76), (.5, .76), (.9, .86), (1.4, 1.05), (2.2, 1.12))
H0 = cs((-2.08, .861), (-1.95, .893), (-1.7, .940), (-1.4, .981), (-1.0, 1.0155), (-.72, 1.030), (-.60, 1.034)); XH = cs((-1.94, .462), (-1.5, .505), (-1.1, .545), (-.75, .580), (-.6, .59))
def hoodY(x, z): f = S(-2.02, -1.55, z); return H0(z) - (.004 + .016 * f) * (np.abs(x) / .55) ** 2 - .030 * np.abs(x) * (1 - S(-2.05, -1.45, z))
DY = cs((.70, 1.037), (.95, 1.032), (1.2, 1.020), (1.6, .9935), (1.9, .966), (2.12, .943)); deckY = lambda x, z: DY(z) - .014 * (np.abs(x) / .6) ** 2; XD = P1((.72, .650), (.95, .606), (1.2, .600), (2.2, .598))
def side(z, t):
    x0 = WX(z) + PR(np.minimum(t, Y0)); xt, yt = XT(z), YC(z); a = np.clip((t - Y0) / (T1 - Y0), 0, 1) * pi / 2; p = PW(z); c, s = np.cos(a).clip(0) ** p, np.sin(a).clip(1e-9) ** p
    x, y = np.where(t > Y0, xt + (x0 - xt) * c, x0), np.where(t > Y0, Y0 + (yt - Y0) * s, t); b = np.clip((t - T1) / (T2 - T1), 0, 1); q = b * pi / 2
    f = z > -.66; g = S(.72, .95, z); xi = np.where(f, xt - .055 + (XD(z) - xt + .055) * g, XH(z)); yi = np.where(f, yt - .004 + (deckY(xi, z) - yt + .004) * g, hoodY(XH(z), z)); u = np.where(f, np.sin(q) * (1 - g) + b * g, np.sin(q)); v = np.where(f, (1 - np.cos(q)) * (1 - g) + b * g, 1 - np.cos(q))
    return np.where(t > T1, xt + (xi - xt) * u, x), np.where(t > T1, yt + (yi - yt) * v, y), z
ROWS = [.28, .36, .44, .52, .60, .68, .76, .83, .875, .91, .94, .963, .982, .998, 1.012, 1.024, 1.036, 1.049, 1.062, 1.077, 1.094, 1.114, 1.135]
SIDE = surf(side, lambda p: np.stack([p[:, 0] - .56, (p[:, 1] - .80).clip(0) * 1.2 + 1e-6, p[:, 0] * 0], 1), ROWS); FINN = surf(side, (-1, .55, 0))
def tof(z, y):                                          # t of a height on the outer side
    a, b = .2, T1
    for _ in range(40): m = (a + b) / 2; a, b = (m, b) if side(np.array([z]), np.array([m]))[1][0] < y else (a, m)
    return a
# ---------------------------------------------------------------- openings and seams (z, y)
AF = rnd(Polygon([(-.400, .250), (-.412, .338), (-.620, .485), (-.827, .617), (-.951, .673), (-1.110, .699), (-1.235, .686), (-1.340, .620), (-1.414, .506), (-1.437, .400), (-1.440, .250)]), .035)
AR = rnd(Polygon([(.660, .250), (.672, .400), (.690, .490), (.733, .566), (.826, .603), (1.000, .610), (1.198, .604), (1.364, .577), (1.500, .520), (1.600, .478), (1.700, .474), (1.945, .474), (1.945, .25)]), .030).union(rect(1.60, .25, 2.4, .4745))
FE = lambda y: np.interp(y, [.60, .655, .80, .958], [-1.893, -1.897, -1.915, -1.933])                                  # the front edge of the fenders, a brow over the lamps
RE_ = lambda y: np.interp(y, [.474, .50, .56, .63, .985, 1.005, 1.123], [1.945, 1.990, 2.045, 2.088, 2.182, 2.186, 2.228])                       # the rear edge, up the lamp and out along the fin
def edgeR(n=30): return [(float(RE_(float(side(np.array([2.1]), np.array([t]))[1][0]))), t) for t in ys(.4745, T1, n)]
DOORP = rnd(rect(-.637, .500, .303, 2.0), .070).intersection(rect(-1, 0, 1, T2))
SILL = .344
CHIN = lambda z: .655 - .300 * (z + 1.897)                                                                              # where the side ends and the bottom of the bow begins, seen from the side
def strip(A, B): return [(a, b) for a, b in zip(A, B)]
YCR = cs((0, .572), (.198, .613), (.403, .640), (.60, .655), (.75, .662))                                                  # the crease of the bow, seen from the front
# ---------------------------------------------------------------- the nose
def lipZ(x): return -2.062 + .280 * np.abs(x)
def base(x, y): x = np.abs(x); c = lipZ(x); k = .012; d = -1.892; h = np.maximum(k - np.abs(c - d), 0) / k; c = np.minimum(c, d) - h * h * k / 4 * 0; return c + .27 * (.867 - y) * (1 - x / .62).clip(0, 1)
def brow():                                             # the edge of the fender, from the crease at the side over the lamp to the lip of the hood
    t = np.r_[ys(float(YCR(.7205)), .80, 6), ys(.80, T1, 18)[1:], ys(T1, T2, 14)[1:]]; z = np.full(len(t), -1.91)
    for _ in range(4): p = SIDE(np.stack([z, t], 1)); z = np.where(t > T1, -1.933, FE(p[:, 1]))
    return t, SIDE(np.stack([z, t], 1))
BT, BP = brow(); BL = LineString(BP[:, :2])
LX, LY, LZ = .590, .806, -1.886                        # the headlamp sits in a round pocket
def face(x, y):
    d = shapely.distance(shapely.points(np.stack([x, y], 1)), BL); w = S(.0, .034, d); e = np.minimum(FE(y), -1.0); k = (1 - S(.106, .150, np.hypot(x - LX, y - LY))); r = base(x, y); r = r + (LZ - .06 * (LY - y) - r) * k; return x, y, e + (r - e) * w
FACE = surf(face, (0, 0, -1)); HOOD = surf(lambda x, z: (x, hoodY(x, z), z), (0, 1, 0)); DECK = surf(lambda x, z: (x, deckY(x, z), z), (0, 1, 0))
hz = lambda x: -.905 + .055 * (np.abs(x) / .58) ** 2                                                                    # rear edge of the hood
# ---------------------------------------------------------------- windscreen
wz = lambda x, y: -.752 + .775 * (y - 1.045) + .062 * ((np.abs(x) / .60) ** 2 - 1); WS = surf(lambda x, y: (x, y, wz(x, y)), (0, .6, -1)); wx = lambda y: .632 - .200 * (y - 1.040)
QX = lambda y: .676 - .290 * (y - 1.040); QL = surf(lambda z, y: (QX(y), y, z), (1, .3, 0))
TZ = P1((.55, 2.082), (.64, 2.072), (.775, 2.030), (.95, 2.018)); TRN = surf(lambda x, y: (x, y, TZ(y) + .030 * (1 - (x / .56) ** 2)), (0, 0, 1))
LFZ = lambda y: RE_(y) - .004
LF = surf(lambda x, y: (x, y, LFZ(y)), (0, 0, 1))
def lathe_z(m, c, prof, k, col, seg, tilt=0., d=-1, uv=True, **o):      # (radius, depth) turned round an axis along z through c; d: the way it faces
    a = np.linspace(0, 2 * pi, seg + 1); R = np.array([[(c[0] + r * math.cos(t), c[1] + r * math.sin(t) * math.cos(tilt) - q * math.sin(tilt), c[2] + d * (q * math.cos(tilt)) + r * math.sin(t) * math.sin(tilt)) for t in a] for r, q in prof]); i0 = len(m.T); m.grid(R, k, col, out=np.tile([c[0], c[1], c[2] - d * 3.], (len(prof), 1)), closed=True, **o); rm = max(r for r, _ in prof)
    for i in range(i0, len(m.T)): t = m.T[i]; p = t[0] if not m.flip else t[0] * [-1, 1, 1]; m.T[i] = (t[0], t[1], np.stack([(p[..., 0] - c[0]) / rm / 2 + .5, (p[..., 1] - c[1]) / rm / 2 + .5], -1), *t[3:])
def well(m, A, xi, up=0.):                              # a wheel house: from the edge of the opening inwards, and its inner wall
    l = m.l; A = LineString(A); a = np.array([A.interpolate(q).coords[0] for q in ys(0, A.length, [24, 12, 6][l])]); n = len(a); x = SIDE(a)[:, 0]; r = lambda x, d=0.: np.stack([np.broadcast_to(x, n), a[:, 1] + d, a[:, 0]], 1); c = V(.6, .40, a[:, 0].mean()); m.grid(np.array([r(x - .002), r(x * .5 + xi * .5, up), r(xi, up)]), GEN, HULL, out=np.tile([.6, 9., c[2]], (3, 1)), ro=.95)
    w = r(xi, up); w = w[w[:, 2] < 1.52]; lo = w * [1, 0, 1] + [0, .295, 0]; m.grid(np.array([w, lo]), GEN, HULL, out=np.tile([-3., .5, c[2]], (2, 1)), ro=.95)
def edge(P, lo):                                        # the line of an opening above `lo`, from the front to the back
    c = np.array(P.exterior.coords)[:-1]; i = int(np.argmin(c[:, 1] + np.abs(c[:, 0] - c[:, 0].min()) * 9)); c = np.roll(c, -i, 0); d = c if c[3, 1] > c[0, 1] or c[2, 1] > c[0, 1] else np.concatenate([c[:1], c[:0:-1]]); return d[d[:, 1] > lo]
EF = np.array(sorted([p for p in np.array(shapely.segmentize(AF, .02).exterior.coords)[:-1] if p[1] > .345 and (p[0] > -1.2 or p[1] > .500)], key=lambda p: p[0])); EF = np.concatenate([EF, [(-.414, SILL)]])
ER = np.array(sorted([p for p in np.array(shapely.segmentize(AR, .02).exterior.coords)[:-1] if p[1] > .346 and p[0] < 1.944], key=lambda p: p[0] + .02 * p[1])); ER = np.concatenate([[(.6665, SILL)], ER])
def bead(m, A, w=.030, h=.010):                         # the turned lip that runs round the rear wheel opening and along the sill
    l = m.l; a = np.array(shapely.segmentize(LineString(A), .06).coords)[::[1, 2][l]]; t = unit(np.gradient(a, axis=0)); e = np.stack([-t[:, 1], t[:, 0]], 1); e *= np.where(e[:, 1:] * 1 + 0 < 0, -1, 1) if 1 else 1
    g = [SIDE.lift(a + e * d * w, o)[0] for d, o in [(-.02, -.018), (-.02, h * .5), (.14, h * .95), (.62, h * .95), (.88, h * .35), (1.02, -.0012)][::[1, 5][l]]]; m.grid(np.array(g), PAINT, BLK, out=np.tile([.3, .6, a[:, 0].mean()], (len(g), 1)))
SCRIPT = dict(a=[[(.62, .95), (.30, 1.0), (.05, .55), (.18, .05), (.45, .15), (.66, .95)], [(.66, .95), (.60, .25), (.72, 0), (.98, .12)]], m=[[(0, .95), (.10, 0)], [(.08, .55), (.30, 1.), (.42, .8), (.40, 0)], [(.40, .55), (.64, 1.), (.78, .8), (.76, .15), (.86, 0), (1.05, .12)]], p=[[(.14, 1.), (.02, -.9)], [(.12, .7), (.45, 1.), (.68, .7), (.50, .08), (.10, .15)], [(.50, .08), (.95, .12)]], h=[[(.20, 1.9), (.06, 0)], [(.10, .5), (.40, 1.), (.56, .8), (.54, .15), (.64, 0), (.86, .12)]], i=[[(.16, 1.), (.10, .15), (.20, 0), (.42, .12)], [(.20, 1.4), (.21, 1.5)]], c=[[(.66, .85), (.40, 1.), (.08, .6), (.16, .08), (.45, 0), (.80, .14)]], r=[[(.08, 1.), (.08, 0)], [(.09, .5), (.30, 1.), (.62, .95)]])
def script(h):                                          # the maker's name as one flowing line of chrome
    u, g = 0, []
    for ch in 'amphicar': q = SCRIPT[ch]; g += [LineString([(u + x * 1.55 + .30 * y, y) for x, y in c]).buffer(.075, quad_segs=1) for c in q]; u += max(x for c in q for x, _ in c) * 1.55 - .02
    g = unary_union(g); return affinity.scale(affinity.translate(g, -u / 2, 0), h, h, origin=(0, 0))
def far(m):                                             # from far away the side is one coarse sheet that follows the wheel openings
    k = [(-2., .656), (-1.75, .612), (-1.414, .510), (-1.34, .620), (-1.11, .699), (-.83, .617), (-.414, SILL), (.3, SILL), (.664, SILL), (.69, .49), (.83, .602), (1.2, .602), (1.5, .52), (1.62, .475), (1.95, .475), (2.09, .475), (2.3, .475)]; z0, lo = np.array(k).T
    def row(f, t): z = z0.copy(); [z.__setitem__(slice(None), np.clip(z0, FE(f(np.stack([z, t], 1))[:, 1]), RE_(f(np.stack([z, t], 1))[:, 1]))) for _ in range(4)]; return f(np.stack([z, t], 1))
    m.grid(np.array([row(SIDE, lo + (T1 - lo) * q) for q in (0, .35, .66, .85, 1)]), PAINT, BLK, out=np.tile([.2, .6, 0], (5, 1))); a = np.array([-1.93, -1.6, -1.2, -.68]); g = [SIDE(np.stack([a, 0 * a + t], 1)) for t in (T1, 1.08, T2)]; m.grid(np.array(g), PAINT, BLK, out=np.tile([.55, .5, -1.3], (3, 1))); a = np.array([-.62, .3, .8, 1.1, 1.6, 2.17]); b = a.copy(); b[-1] = 2.226; m.grid(np.array([SIDE(np.stack([b, 0 * a + T1], 1)), SIDE(np.stack([a, 0 * a + T2], 1))]), PAINT, BLK, out=np.tile([.9, .5, .8], (2, 1)))
def body(m):                                            # one side
    l = m.l; P2 = m.panel2; er = dict(r=.0032, depth=.016); H, EH = [.058, .070, .07][l], [.034, .036, .036][l]
    # the whole side is one pressing: fender, sill, quarter with its fin
    t0 = float(BT[0]); o = [(float(z), float(t)) for z, t in zip(np.where(BT > T1, -1.933, [FE(y) for y in BP[:, 1]]), BT)]; top = [(-.600, T2), (-.600, T1), (.306, T1)]; sk = Polygon([(-1.30, CHIN(-1.30) - .0015), (o[0][0], o[0][1] - .0015), *o, *top, *edgeR()[::-1], (1.945, .4745), (.66, .4745), (.66, SILL), (-.414, SILL), (-1.30, SILL)]).buffer(0).difference(unary_union([AF, AR])).difference(DOORP.buffer(G, quad_segs=6)).difference(rect(-.70, .6, -.637 - G, 2) if 0 else NO.buffer(.001))
    if l == 2: far(m)
    op = unary_union([LineString([(-1.30, CHIN(-1.30) - .0015), (o[0][0], o[0][1] - .0015)]), LineString([(.3, T1), (3, T1)]), LineString([(-1.95, T2), (-.6, T2)])]); l < 2 and P2(SIDE, sk, open_=op, h=H, eh=EH, **er)
    zz = [(float(RE_(float(side(np.array([2.2]), np.array([t]))[1][0]))), t) for t in ys(T1, T2, 8)]; l < 2 and P2(FINN, Polygon([(.306, T1), *zz, (.306, T2)]), open_=LineString([(.306, T1), (3, T1)]), h=[.040, .08, .06][l], eh=EH, r=0, depth=0); tt = ys(T2, T1, [12, 6, 3][l]); iz = np.interp(tt, [q[1] for q in zz], [q[0] for q in zz]); A_ = FINN(np.stack([iz, tt], 1)); yb_ = np.maximum(A_[:, 1], .93); B2 = SIDE([(float(RE_(y)), tof(float(RE_(y)), float(y)) if y < A_[-1, 1] - .002 else T1) for y in yb_]); m.grid(np.array([A_, B2]), PAINT, BLK, out=np.tile([.63, 1.0, 1.5], (2, 1)))
    l < 2 and P2(SIDE, DOORP.difference(unary_union([LineString([(-3, T2), (3, T2)]).buffer(.001)])), h=H, eh=EH, open_=LineString([(-3, T2 - .001), (3, T2 - .001)]), **er)
    if l < 2: bead(m, np.concatenate([ER[::-1], [(.55, SILL), (0, SILL), (-.395, SILL)]]))
    # the bow under the crease: from the crease straight back to the front of the wheel opening and the flat bottom
    n, k = [27, 12, 6][l], [11, 5, 2][l]; q = ys(0, 1, n); xk = .7205 * np.sin(q * pi / 2) ** .84; K_ = np.stack([xk, YCR(xk), np.minimum(face(xk + 1e-4, YCR(xk))[2], 0)], 1); K_[-1] = BP[0]; a = q * pi / 2; y1 = CHIN(-1.413); xs_ = np.sin(a) ** 1.12 * .7445; yb = .300 + (y1 - .300) * (1 - np.cos(a) ** 1.12); zb = np.interp(yb, [.33, .400, .506, .620], [-1.4375, -1.437, -1.414, -1.340]); T_ = np.stack([xs_, yb, zb], 1); T_[-1] = SIDE([(float(zb[-1]), y1)])[0]
    rows = [K_ + (T_ - K_) * s + np.stack([0 * a, -.020 * math.sin(pi * s) * np.cos(a), 0 * a], 1) for s in ys(0, 1, k)]
    e = np.array(rows); xs2 = np.array([SIDE([(float(r[-1, 2]), float(r[-1, 1]))])[0, 0] for r in rows]); e[:, :, 0] *= (1 + (xs2 / e[:, -1, 0] - 1)[:, None] * np.linspace(0, 1, n) ** 2); m.grid(e, PAINT, BLK, out=np.tile([.1, 1.4, -1.35], (k, 1)))
    b = e[-1]; m.grid(np.array([b, b * [.985, 1, 1] + (0, .004, .004), np.stack([b[:, 0] * .982, np.full(n, .66), b[:, 2] + .006], 1)]), GEN, HULL, out=np.tile([.3, .5, -3.], (3, 1)), ro=.95)      # the bulkhead behind it
    # face of the bow
    f = Polygon([*[(x, float(YCR(x))) for x in xk], *BP[1:, :2].tolist(), (.30, .867), (0, .867)]).buffer(0); f = f.difference(Point(LX, LY).buffer(.096, quad_segs=9)) if l < 2 else f; P2(FACE, f, r=0, depth=0, h=[.026, .055, .07][l], eh=[.022, .05, .05][l])
    # hood (right half; the crease down the middle fades towards the glass), cowl
    hs = lambda a, b, n, d: [(float(XH(z)) - d, z) for z in ys(a, b, n)]; lp = [(x, float(lipZ(x)) - .004) for x in ys(.459, 0, 9)]; P2(HOOD, Polygon([*lp, *[(x, float(hz(x))) for x in ys(0, .566, 9)], *hs(float(hz(.566)) - .01, -1.925, 14, G * 1.6)]).buffer(0), open_=LineString([(0, -3), (0, 0)]), h=[.040, .10, .12][l], eh=[.034, .06, .06][l], r=.003, depth=.014)
    P2(HOOD, Polygon([*[(x, float(hz(x)) + 2 * G) for x in ys(0, .578, 9)], (.66, -.80), (.66, -.70), (0, -.70)]).buffer(0), open_=LineString([(0, -3), (0, 0)]), h=[.05, .1, .1][l], eh=.05, r=.002, depth=.012)
    m.tube([(x, float(hoodY(x, lipZ(x))) + .000, float(lipZ(x)) - .006) for x in [0, .10, .22, .34, .452]], .0052, CHROME, CC, seg=[7, 4, 3][l], **CH)
    if l < 2: m.tube(BP[::[1, 3][l]] + np.array([.0, .0005, -.001]), .0030, CHROME, CC, seg=5, **CH) if 0 else None
    # headlamp: deep chrome bezel, sealed beam; small round signal beside the prow
    sg = [32, 16, 8][l]; c = V(LX, LY, LZ - .045 * (l == 2)); lathe_z(m, c, [(.1045, -.022), (.1040, .010), (.1010, .017), (.0965, .019), (.0925, .015), (.0905, .008)][::[1, 1, 5][l]], CHROME, CC, sg, tilt=.06, **CH)
    if l < 2: lathe_z(m, c, [(.092, .010), (.080, -.002), (.05, -.010), (.001, -.012)], ALLOY, (.62, .63, .66), sg, tilt=.06, me=.35, ro=.2); lathe_z(m, c, [(.074, -.0005), (.040, -.001), (.001, -.001)], HEAD, (.80, .81, .82), sg, tilt=.06, ro=.5); lathe_z(m, c, [(.092, .010), (.078, .019), (.055, .026), (.028, .030), (.001, .031)][::[1, 2][l]], LENS, (.8, .8, .8), sg, tilt=.06, ro=.04)
    else: lathe_z(m, c, [(.092, .012), (.001, .022)], HEAD, (.72, .74, .78), sg, me=.3, ro=.14)
    s = V(.433, .708, float(face(np.array([.433]), np.array([.708]))[2][0]) - [.002, .002, .02][l]); yw = .0; lathe_z(m, s, [(.046, -.014), (.045, .010), (.042, .013), (.038, .012), (.036, .004)][::[1, 2, 4][l]], CHROME, CC, [24, 12, 6][l], tilt=-.10, **CH); lathe_z(m, s, [(.037, .005), (.026, .007), (.001, .008)], BLINK, AMBER, [16, 12, 6][l], tilt=-.10, ro=.2)
    if l < 2: lathe_z(m, s, [(.037, .010), (.028, .017), (.014, .021), (.001, .022)][::[1, 3][l]], LENS, (.8, .8, .8), [20, 12][l], tilt=-.10, ro=.05)
    # trim along the side: cream between two chrome beads
    for za, zb_ in ((-1.862, -.637 - G - .003), (-.637 + G + .003, .303 - G - .003), (.303 + G + .003, 2.078)):
        nz = max(int((zb_ - za) / [.13, .22, 1.][l]), 2); z = ys(za, zb_, nz); z = np.sort(np.r_[z, za + .006, za + .018, zb_ - .006, zb_ - .018]) if l == 0 else z; f_ = lambda d, o, z=z, za=za, zb_=zb_: SIDE.lift(np.stack([z, .732 + d * (np.ones(len(z)) if l else np.minimum(1, np.sqrt(np.clip((z - za) / .018, .02, 1))) * np.minimum(1, np.sqrt(np.clip((zb_ - z) / .018, .02, 1)))) - .0], 1), o)[0]; rf = np.tile([.2, .732, .1], (9, 1))
        if l == 2: g = np.array([f_(-.026, .024), f_(.026, .024)]); m.grid(g, ALLOY, (.62, .60, .53), out=rf[:2], me=.3, ro=.3); continue
        for s_ in (-1, 1): g = np.array([f_(s_ * d, o) for d, o in [(.0262, -.001), (.0258, .006), (.0230, .0105), (.0185, .0108), (.0145, .0075)][::[1, 2][l]]]); m.grid(g, CHROME, CC, out=rf[:len(g)], **CH)
        g = np.array([f_(d, o) for d, o in [(-.015, .0078), (0, .0092), (.015, .0078)]]); m.grid(g, ALLOY, IVORY, out=rf[:3], me=0, ro=.35)
    if l < 2:                                           # handle, script, chrome along the crest of the fin and down its edge
        h = SIDE.lift([(.085, tof(.09, .862)), (.250, tof(.25, .862))], .000)[0]; m.tube([h[1] - (.004, 0, 0), h[1] + (.020, .001, -.018), (h[0] + h[1]) / 2 + (.027, .001, 0), h[0] + (.020, .001, .014), h[0] - (.004, 0, 0)], [.011, .0115, .0125, .0115, .0100], CHROME, CC, round_=.02, seg=[9, 6][l], **CH); P2(SIDE, affinity.scale(Point(.170, tof(.17, .862)).buffer(.017, quad_segs=[8, 3][l]), 6.4, 1.1), CHROME, (.5, .5, .52), off=.003, r=.002, depth=.004, h=.05, eh=.05, me=.8, ro=.3)
    cr = np.concatenate([[(.79, T1)], [(z, T1) for z in ys(.86, 2.20, [16, 6, 3][l])], edgeR(30)[-1:]]); p = SIDE(cr); p[:, 1] += .0012; m.tube(p, .0042, CHROME, (.42, .42, .44), seg=[6, 4, 3][l], me=1, ro=.22)
    if l < 2: p = SIDE([q_ for q_ in edgeR(40) if q_[1] > .60][::[1, 3][l]]); m.tube(p + (0, 0, .001), .0040, CHROME, CC, seg=[6, 4][l], **CH)
    # lamp housing: the leaning face with an arched top, its roof and its inner wall
    yo = ys(.600, .945, 14); xo = np.array([float(SIDE([(float(RE_(y)), tof(float(RE_(y)), y))])[0, 0]) for y in yo]); xm = (.560 + xo[-1]) / 2; hw = (xo[-1] - .560) / 2; ar = [(xm + hw * math.cos(a), .945 + .052 * math.sin(a)) for a in ys(0, pi, [15, 9, 5][l])][1:-1]; lf = Polygon([(.560, .600), *zip(xo, yo), *ar, (.560, .945)]); P2(LF, lf, h=[.05, .07, .1][l], eh=[.03, .05, .06][l], r=0, depth=0)
    r = np.array([(.560, .60), (.560, .75), (.560, .88), (.560, .945), *ar[::-1], (xo[-1], .945)]); f3_ = np.stack([r[:, 0], r[:, 1], LFZ(r[:, 1])], 1); m.grid(np.array([f3_, f3_ - (0, 0, .004) if 0 else f3_ + (0, -.002, -.10), f3_ + (.012, -.010, -.24)]), PAINT, BLK, out=np.tile([.64, .80, 2.0], (3, 1)))
    if l < 2: m.tube(f3_[1:] + (0, 0, .001), .0036, CHROME, CC, seg=[6, 4][l], **CH)
    R1 = rnd(rect(.5895, .704, .6635, .842), .016, 3); c = (.627, .905)
    cir = Point(*c).buffer(.0345, quad_segs=[7, 3, 1][l]); fr = dict(h=.06, eh=[.024, .04, .06][l])
    if l < 2: P2(LF, R1.buffer(.0055), CHROME, CC, off=.007, r=.002, depth=.010, **fr, **CH); P2(LF, cir.buffer(.004), CHROME, CC, off=.007, r=.002, depth=.010, **fr, **CH); rf2 = rnd(rect(.594, .660, .659, .690), .006, 2); P2(LF, rf2.buffer(.003), CHROME, CC, off=.004, r=.001, depth=.006, **fr, **CH); P2(LF, rf2, GEN, (.42, .012, .010), off=.006, r=.001, depth=.004, **fr, ro=.12)
    P2(LF, R1, TAIL, RED, flat=.5625, off=[.016, .016, .022][l], r=.0054, depth=.010, **fr, ro=.16); P2(LF, R1.intersection(rect(0, .748, 2, .798)), BLINK, RED, flat=1 / 12, off=[.0178, .0178, .028][l], r=0, depth=0, **fr, ro=.16); P2(LF, cir, REV, (.66, .66, .64), off=[.014, .014, .022][l], r=.005, depth=.008, **fr, ro=.18)
    # windscreen post, quarter light with its chrome catch
    q0 = Polygon([(-.606, 1.030), (-.345, 1.030), (-.296, 1.366), (-.412, 1.366)]); q1 = rnd(Polygon([(-.560, 1.056), (-.364, 1.056), (-.320, 1.348), (-.411, 1.348)]), .010); P2(QL, q0.difference(q1), GEN, BLKR, off=.006, r=.003, depth=.018, h=.08, eh=.05, ro=.45); P2(QL, q1.buffer(.003), GLASS, (.5, .5, .5), off=-.002, r=0, depth=0, h=.12, ro=.03)
    if l < 2: m.ribbon(QL, [LineString([(-.352, 1.034), (-.301, 1.364), (-.408, 1.364), (-.560, 1.075)])], .009, .004, .0068, CHROME, CC, **CH); P2(QL, q0.difference(q1), GEN, BLKR, off=-.0125, r=0, depth=0, h=.08, eh=.05, ro=.45, lod=0); a = QL.lift([(-.45, 1.070)], -.016)[0][0]; m.tube([a, a - (.018, 0, 0), a + (-.022, .004, .045)], .0045, CHROME, CC, seg=6, **CH)
    # door mirror: a round chrome head on a bent stalk
    c = V(.768, 1.150, -.560); f0 = SIDE.lift([(-.575, 1.02)], 0)[0][0]; m.tube([f0, f0 + (.018, .050, 0), c + (-.004, -.035, -.012)], [.008, .0065, .006], CHROME, CC, round_=.03, seg=[8, 5, 3][l], **CH); lathe_z(m, c, [(.001, .040), (.026, .036), (.046, .024), (.057, .008), (.0595, .000), (.0575, -.004), (.054, -.003)][::[1, 2, 6][l]], CHROME, CC, [20, 14, 7][l], **CH); lathe_z(m, c, [(.0545, .0025), (.001, .0025)], MIRROR, (.8, .82, .84), [20, 14, 7][l], d=1, me=1, ro=.03)
    # inside of the door and of the side
    if l < 2:
        XI = lambda z: XT(z) - .055; DI = surf(lambda z, y: (XI(z) - .035 * (1.030 - y).clip(0, .2) / .2 - .004, y, z), (-1, 0, 0)); u, w = [.05, .12][l], [.05, .10][l]
        P2(DI, rect(-.632, .945, .74, 1.030), GEN, WHT, r=0, depth=0, h=u, eh=w, ro=.45); P2(DI, Polygon([(-.632, .515), (-.41, .365), (.64, .365), (.66, .52), (.74, .635), (.74, .945), (-.632, .945)]), PAINT, BLK, off=-.001, r=0, depth=0, h=.12, eh=.1)
        if l == 0:
            m.ribbon(DI, [LineString([(-.60, .945), (.30, .945)])], .008, .003, 0, CHROME, CC, **CH); m.ribbon(DI, [LineString([(-.60, y), (.29, y)]) for y in (.968, .988, 1.008)], .004, .001, 0, GEN, (.50, .49, .45), ro=.6); m.ribbon(DI, [LineString([(-.632, .53), (-.632, 1.03)]), LineString([(.300, .47), (.300, 1.03)]), LineString([(-.560, .47), (.300, .47)])], .010, .004, 0, GEN, WHT, ro=.5)
            for z, y, d in ((-.33, .86, (.0, -.06, .035)), (-.18, .84, (0, .010, .085))): a = DI.lift([(z, y)], 0)[0][0]; m.rod(a, a - (.022, 0, 0), .013, k=CHROME, col=CC, **CH); m.tube([a - (.018, 0, 0), a - (.024, 0, 0) + V(*d)], [.007, .005], CHROME, CC, seg=6, **CH)
            a = DI.lift([(-.33, .86)], 0)[0][0] + V(-.024, -.06, .035); m.rod(a, a - (.030, 0, 0), .0095, k=GEN, col=WHT, ro=.4); P2(DI, rnd(rect(-.02, .60, .22, .76), .02), PAINT, BLK, off=.012, r=.006, depth=.012, h=.08)
    # wheel houses
    well(m, EF, .455); well(m, ER, .500, .055)
    # overrider: a loop of chrome tube
    m.tube([(.470, .722, 2.015), (.470, .722, 2.150), (.470, .690, 2.205), (.470, .560, 2.221), (.470, .430, 2.180), (.470, .408, 2.105), (.470, .480, 1.995), (.470, .535, 1.930)], .0140, CHROME, CC, round_=.07, seg=[8, 6, 3][l], **CH)
    # propeller of this side
    prop(m, 102 if m.flip else 103)
PH = V(.300, .372, 1.755)
def prop(m, part):                                      # three broad white blades, twisted, on a round hub; the shaft comes out of the hull
    l = m.l; o = dict(col=(.62, .61, .55), ro=.42, part=part); i0 = len(m.T); lathe_z(m, PH, [(.001, .050), (.012, .046), (.021, .030), (.024, .0), (.024, -.030), (.020, -.036)][::[1, 2, 3][l]], GEN, o['col'], [16, 8, 5][l], d=1, ro=.42, part=part)
    nr, nc = [(8, 5), (5, 3), (3, 2)][l]
    for k in range(3):
        a0 = pi / 2 + .25 + k * 2 * pi / 3; R_ = []
        for r in ys(.018, .137, nr):
            u = (r - .018) / .119; w = .020 + .052 * math.sin(pi * min(u * .92 + .10, 1) ** 1.25) ** .75; w = max(w * (1 if u < .8 else math.sqrt(max(1 - ((u - .8) / .2) ** 2, .02))), .004); th = math.radians(58 - 34 * u); c_ = ys(-1, 1, nc); s = c_ * w; an = a0 + s * math.cos(th) / r * (1 if r > .04 else r / .04); R_.append([(PH[0] + r * math.cos(t), PH[1] + r * math.sin(t), PH[2] + q * math.sin(th) - .010 * u + .006 * (1 - (q / w) ** 2)) for t, q in zip(an, s)])
        G_ = np.array(R_); m.grid(G_, GEN, out=np.tile(PH + (0, 0, -2.), (nr, 1)), **o); m.grid(G_ - (0, 0, .004), GEN, out=np.tile(PH + (0, 0, 2.), (nr, 1)), **o)
def bar(m, path, prof, k, col, out, **o):               # a profile (outwards, up) carried along a path in plan
    P = np.array(path, float); t = unit(np.gradient(P, axis=0) * [1, 0, 1]); n = np.stack([-t[:, 2], 0 * t[:, 0], t[:, 0]], 1); n *= np.sign((n * (P - out)).sum(1).sum()) or 1; m.grid(np.array([P + n * a + [0, b, 0] for a, b in prof]), k, col, out=np.tile(P.mean(0) - n[len(n) // 2] * .02, (len(prof), 1)), **o)
def smooth(p, n):                                       # a curve through points
    p = np.array(p, float); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; return CubicSpline(d, p)(np.linspace(0, d[-1], n))
def centre(m):
    l = m.l; P2 = m.panel2; mir = lambda p: [*p, *[(-x, y) for x, y in p[::-1]]]
    # front bumper: a slim blade, pointed in the middle, bent back round the corners
    h = smooth([(.0, .548, -2.074), (.18, .549, -2.030), (.42, .551, -1.965), (.575, .551, -1.902), (.655, .549, -1.830), (.685, .546, -1.735)], [20, 9, 5][l]); B_ = np.concatenate([h[:0:-1] * [-1, 1, 1], h]); pf = [(-.004, .021), (.012, .0215), (.024, .017), (.0305, .006), (.0305, -.007), (.025, -.016), (.012, -.021), (-.004, -.020)]; n = len(h); u = unit(np.gradient(h, axis=0) * [1, 0, 1]); nn = np.stack([u[:, 2], 0 * u[:, 0], -u[:, 0]], 1); nn[0] = (0, 0, -1); N_ = np.concatenate([nn[:0:-1] * [-1, 1, 1], nn]); w_ = np.minimum(1, np.sqrt(np.clip(np.r_[np.arange(n)[::-1], np.arange(n)[1:]][::-1] * 0 + np.abs(np.abs(np.arange(2 * n - 1) - (n - 1)) - (n - 1)) / 1.5, .08, 1)))[:, None]
    q = pf[::[1, 1, 3][l]]; g = np.array([B_ + N_ * a + np.array([0, 1, 0]) * b * w_ for a, b in q]); m.grid(g, CHROME, CC, out=np.stack([np.zeros(len(q)), np.full(len(q), .549), np.full(len(q), -1.6)], 1), **CH)
    if l < 2: m.grid(np.array([g[0], g[-1]]), GEN, BLKR, out=np.tile([0, .55, -4.], (2, 1)), ro=.8)
    for s in (-1, 1): m.tube([(s * .350, .548, -1.985), (s * .345, .520, -1.93), (s * .33, .520, -1.78)], .013, GEN, BLKR, seg=[8, 5, 3][l], ro=.6)
    w = -2.062; m.quad([(.152, .374, w), (-.152, .374, w), (-.152, .526, w), (.152, .526, w)], PLATE, (.8, .8, .8), n=(0, 0, -1)); l < 2 and m.box((0, .455, w + .006), (.154, .083, .004), GEN, BLKR, ro=.7)
    if l == 0: [m.box((s * .09, .530, w + .022), (.010, .022, .018), GEN, BLKR, ro=.7) for s in (-1, 1)]
    if l == 0: [m.rod((s * x, .5685, lipZ(x) + .010), (s * x, .574, lipZ(x) + .010), .0085, k=CHROME, col=CC, seg=8, **CH) for s in (-1, 1) for x in (.030, .350)]; m.tube([(0, .505, -1.862), (0, .490, -1.900), (0, .465, -1.895), (0, .440, -1.755)], .008, PAINT, BLK, seg=7, round_=.02)
    # hood: horn, bow light, badge, two lock buttons, wipers
    if l < 2:
        y = lambda x, z: float(hoodY(np.array([x]), np.array([z]))[0]); c = V(0, y(0, -1.02) + .062, -1.02); sg = [20, 12][l]; m.rod((0, y(0, -1.0) - .01, -1.0), (0, c[1] - .02, -1.0), [.022, .014], k=CHROME, col=CC, **CH)
        lathe_z(m, c, [(.001, -.085), (.018, -.080), (.034, -.062), (.044, -.030), (.0455, .000)][::[1, 2][l]], PAINT, BLK, sg); lathe_z(m, c, [(.0455, .000), (.0475, .004), (.0465, .010), (.041, .014), (.036, .010)][::[1, 2][l]], CHROME, CC, sg, **CH); lathe_z(m, c, [(.037, .010), (.001, .016)], GEN, (.03, .03, .032), sg, ro=.5)
        if l == 0: [lathe_z(m, c, [(r - .0024, .0115), (r, .0165), (r + .0024, .0115)], CHROME, CC, sg, **CH) for r in (.030, .022)]; lathe_z(m, c, [(.012, .014), (.010, .020), (.001, .021)], CHROME, CC, 14, **CH)
        z0, z1 = -1.345, -1.185; L_ = []
        for u in ys(0, 1, [9, 4][l]): w, hh = .021 * math.sin(pi * min(u * .5 + .30, 1)) * (1 - u) ** .45 + .0015, .036 * (1 - u) ** .8 + .002; z = z0 + (z1 - z0) * u; a = ys(0, pi, [11, 5][l]); L_.append(np.stack([w * np.cos(a), y(0, z) - .002 + hh * np.sin(a) ** .8, np.full(len(a), z)], 1))
        m.grid(np.array(L_), CHROME, CC, out=np.tile([0, y(0, -1.27) - .02, -1.27], (len(L_), 1)), **CH); e = L_[0]; [m.tri(np.stack([np.tile(V(0, e[0, 1] + .012, z0 - .010), (len(e) // 2, 1)), e[i:i + len(e) // 2], e[i + 1:i + 1 + len(e) // 2]], 1) - (0, 0, .001), np.tile([0, .2, -1], (len(e) // 2, 3, 1)), np.zeros((len(e) // 2, 3, 2)), GEN, c_, ro=.12) for i, c_ in ((0, (.02, .22, .07)), (len(e) // 2, (.42, .012, .012)))]
        BD = surf(lambda x, z: (x, hoodY(x, z), z), (0, 1, 0)); tr = Polygon([(-.062, -1.985), (.062, -1.985), (.010, -1.905), (-.010, -1.905)]); P2(BD, tr, CHROME, (.5, .5, .52), off=.0065, r=.002, depth=.006, h=.05, eh=.02, me=1, ro=.22, extra=[(0, -1.96)]); P2(BD, affinity.translate(affinity.scale(tr, .52, .60), 0, .007), GEN, (.75, .32, .02), off=.0076, r=0, depth=0, h=.05, eh=.02, ro=.25)
        for s in (-1, 1): p = V(s * .262, y(.262, -1.935), -1.935); m.tube([p - (0, .004, 0), p + (0, .009, 0), p + (0, .014, 0)], [.017, .017, .012], CHROME, CC, seg=[14, 7][l], **CH)
        f = lambda x, y_, o: WS.lift([(x, y_)], o)[0][0]
        for px, ax in ((-.20, -.44), (.28, .02)): b = V(px, y(px, -.838) - .004, -.838); m.rod(b, b + (0, .026, 0), .011, k=CHROME, col=CC, **CH); m.tube([b + (0, .022, 0), f(ax + .02, 1.074, .018)], [.0055, .0035], CHROME, CC, seg=5, **CH); m.tube([f(ax + .17, 1.066, .010), f(ax, 1.074, .012), f(ax - .13, 1.070, .010)], .0045, GEN, BLKR, seg=5, ro=.6)
        s_ = SCR = script(.0195)                         # the name on each fender
        for m.flip in (False, True): z_ = -1.548; q = affinity.scale(s_, 1 if m.flip else -1, 1, origin=(0, 0)); P2(SIDE, affinity.translate(q, z_, tof(z_, .832)), CHROME, CC, off=.0042, r=0, depth=.0045, h=.05, eh=[.012, .03][l], lod=0, **CH)
        m.flip = True; P2(SIDE, rnd(rect(-.835, .905, -.785, .950), .005), CHROME, CC, off=.004, r=.002, depth=.005, h=.05, lod=1, **CH); [P2(SIDE, rect(-.829, t, -.791, t + .0055), GEN, BLKR, off=.0055, r=0, depth=0, h=.05, ro=.8, lod=0) for t in (.912, .922, .932, .941)]; m.flip = False
    # windscreen: the frame in body colour, a rubber with a bright line, sun visors, mirror
    top = lambda y1, d, r: [(x, y1 - .010 * (x / .55) ** 2) for x in ys(.0, r, 6)]; wo = rnd(Polygon(mir([(0, 1.018), (.636, 1.018), (float(wx(1.06)), 1.06), (float(wx(1.402)), 1.402), *[(x, 1.417 - .012 * (x / .55) ** 2) for x in ys(.54, 0, 6)]])).buffer(0), .012); wi = rnd(Polygon(mir([(0, 1.052), (.588, 1.052), (.526, 1.372), *[(x, 1.383 - .011 * (x / .55) ** 2) for x in ys(.50, 0, 6)]])).buffer(0), .022)
    fr = dict(h=.10, eh=[.07, .10, .1][l]); P2(WS, wo.difference(wi), off=.004, r=.006, depth=.040, **fr); P2(WS, wi.buffer(.004), GLASS, (.5, .5, .5), off=-.006, r=0, depth=0, h=.12, ro=.03)
    if l < 2: P2(WS, wi.buffer(.004).difference(wi.buffer(-.012)), GEN, BLKR, off=.005, r=.002, depth=.008, **fr, ro=.45); P2(WS, wi.buffer(-.003).difference(wi.buffer(-.0075)), CHROME, CC, off=.0072, r=0, depth=0, lod=0, **fr, **CH); BWS = surf(lambda x, y: (x, y, wz(x, y) + .040), (0, -.6, 1)); P2(BWS, wo.buffer(-.003).difference(wi), r=0, depth=0, **fr)
    if l == 0:
        for s in (-1, 1): P2(surf(lambda x, y: (x, 1.392 - .012 * (x / .55) ** 2 - (.10 - y) * .10, wz(x, 1.395) + .050 + (.10 - y) * 1.0), (0, -1, 0)), rnd(rect(min(s * .07, s * .50), 0, max(s * .07, s * .50), .10), .03, 3), GEN, WHT, off=.008, r=.006, depth=.012, h=.08, ro=.5, back=False); P2(surf(lambda x, y: (x, 1.392 - .012 * (x / .55) ** 2 - (.10 - y) * .10, wz(x, 1.395) + .050 + (.10 - y) * 1.0), (0, 1, 0)), rnd(rect(min(s * .07, s * .50), 0, max(s * .07, s * .50), .10), .03, 3), GEN, WHT, off=.006, r=.004, depth=.004, h=.08, ro=.5); m.rod((s * .30, 1.372, -.505), (s * .30, 1.420, -.475), .008, k=CHROME, col=CC, **CH)
        m.box((0, 1.325, -.470), (.085, .024, .009), CHROME, CC, b=.007, **CH); m.quad([(-.080, 1.304, -.4605), (.080, 1.304, -.4605), (.080, 1.346, -.4605), (-.080, 1.346, -.4605)], MIRROR, (.8, .82, .84), n=(0, 0, 1), me=1, ro=.03); m.rod((0, 1.335, -.478), (0, 1.400, -.505), .005, k=CHROME, col=CC, **CH)
    # engine lid with its slots and ribs, the strip in front of it, the folded top under its cover
    zr = 2.092; ld = rnd(rect(-.590, 1.150, .590, 2.10), .012).intersection(rect(-1, 1, 1, zr)); P2(DECK, ld, off=.004, r=.004, depth=.012, h=[.055, .12, .2][l], eh=[.04, .08, .12][l], open_=LineString([(-1, zr), (1, zr)]))
    P2(DECK, rect(-.605, .76, .605, 1.150 - 2 * G), r=.002, depth=.01, h=.10, eh=.1); P2(DECK, rect(-.602, 1.10, .602, 2.05), GEN, BLKR, off=-.012, r=0, depth=0, h=.2, eh=.2, ro=.9)
    e = np.array([(x, float(deckY(np.array([x]), np.array([zr]))[0]) + .004, zr) for x in ys(-.590, .590, [14, 9, 3][l])]); m.grid(np.array([e + (0, -d, q) for d, q in [(0, 0), (.0025, .008), (.009, .0135), (.018, .0150), (.036, .0140), (.040, .008), (.040, -.045)][::[1, 2, 2][l]]]), PAINT, BLK, out=np.tile([0, .95, 1.95], ([7, 4, 4][l], 1)))
    if l < 2:
        for s in (-1, 1):
            if l == 1: P2(DECK, rect(min(s * .355, s * .505), 1.44, max(s * .355, s * .505), 1.90), GEN, (.03, .03, .03), off=.006, r=0, depth=0, h=.3, eh=.3, ro=.8); continue
            for i in range(15):                          # open louvres: each a hood over a dark slot
                z = 1.445 + i * .0325; sk = .10 * (z - 1.44); xs = ys(.352 + sk * .0, .508, 5); bump = lambda q, xs=xs: np.sin(pi * ys(0, 1, 5)).clip(0) ** .35 * q; f = lambda dz, h, z=z, xs=xs, s=s: np.stack([s * xs, deckY(xs, z + dz) + .004 + h * bump(1), np.full(5, z + dz)], 1); m.grid(np.array([f(-.013, 0), f(-.004, .0055), f(.006, .0085), f(.008, .0065)]), PAINT, BLK, out=np.tile([s * .43, .9, z - .02], (4, 1))); m.grid(np.array([f(.0065, .0072), f(.0075, .0008), f(.0165, .0006)]), GEN, (.006, .006, .006), out=np.tile([s * .43, .8, z - .05], (3, 1)), ro=.95)
            for i in range(9): z = 1.520 + i * .034; xs = np.array([.028, .036, .06, .286, .31, .318]); w = np.array([0, .7, 1, 1, .7, 0]); m.grid(np.array([np.stack([s * xs, deckY(xs, z + dz) + .0038 + h * w, np.full(6, z + dz)], 1) for dz, h in ((-.013, 0), (-.006, .0055), (0, .0075), (.006, .0055), (.013, 0))]), PAINT, BLK, out=np.tile([s * .17, .9, z], (5, 1)))
        m.rod((.545, float(DY(1.95)), 1.95), (.545, float(DY(1.95)) + .012, 1.95), .010, k=CHROME, col=CC, **CH)
    m.rod((0, float(DY(1.40)), 1.40), (0, float(DY(1.40)) + .014, 1.40), .019, k=CHROME, col=CC, **CH); m.rod((0, 1.00, 1.40), (0, 1.510, 1.40), .0055, k=CHROME, col=CC, **CH)      # mast with the white stern light
    mz = lambda pr, k, c, **o: m.grid(np.array([[(r * math.cos(a), y, 1.40 + r * math.sin(a)) for a in ys(0, 2 * pi, [12, 8, 5][l])] for r, y in pr]), k, c, out=np.tile([0, 1.53, 1.40], (len(pr), 1)), closed=True, **o); mz([(.006, 1.500), (.019, 1.508), (.021, 1.524), (.017, 1.528)], CHROME, CC, **CH); mz([(.0175, 1.526), (.0165, 1.545), (.010, 1.560), (.001, 1.563)], GEN, (.72, .70, .62), ro=.12)
    nx, nz = [(19, 16), (9, 8), (5, 5)][l]; g = []             # the top, folded in three lies over the deck under its cover: a roll across the car, sagging between the folds, drawn down at the edge by press studs
    for v in ys(0, 1, nz):
        z = .745 + v * .385; r = []
        for u in ys(-1, 1, nx): x = .668 * u - (.064 * v ** .6) * u; k = (1 - abs(u) ** 5) ** .5 * math.sin(pi * (v * .94 + .03)) ** .60; r.append((x, float(deckY(np.array([x]), np.array([z]))[0]) + .003 + k * (.082 - .014 * v + .024 * abs(math.sin(pi * (v * 3 + .1))) ** .7 + .003 * math.sin(u * 17 + 5 * v)), z + .020 * (1 - u * u) * (v - .3)))
        g.append(r)
    m.grid(np.array(g), GEN, (.62, .60, .54), out=np.tile([0, .8, .95], (nz, 1)), ro=.62)
    if l == 0: [m.rod((x, float(DY(1.13)) - .004, 1.133 - .012 * (x / .55) ** 2), (x, float(DY(1.13)) + .009, 1.133 - .012 * (x / .55) ** 2), .008, k=CHROME, col=CC, seg=8, **CH) for x in ys(-.52, .52, 6)]
    # transom, plate on its plinth, exhaust, bilge outlet, bumper strip
    P2(TRN, rect(-.566, .560, .566, .932), r=0, depth=0, h=[.05, .12, .2][l], eh=[.05, .1, .2][l]); pz = 2.112; ft = [(-.166, .737), (.166, .737), (.166, .893), (-.166, .893)]; bk = [(-.215, .712), (.215, .712), (.196, .903), (-.196, .903)]; F_, K2 = [np.array([(x, y, pz - .10 * (y - .737) * 0) for x, y in ft]), np.array([(x, y, float(TZ(y)) + .024) for x, y in bk])]
    m.quad(F_, PAINT, BLK, n=(0, 0, 1)); [m.quad([F_[i], F_[(i + 1) % 4], K2[(i + 1) % 4], K2[i]], PAINT, BLK, n=((0, -1, .3), (1, 0, .6), (0, 1, .3), (-1, 0, .6))[i]) for i in range(4)]; w = pz + .004; m.quad([(-.152, .739, w), (.152, .739, w), (.152, .891, w), (-.152, .891, w)], PLATE, (.8, .8, .8), n=(0, 0, 1))
    c = V(-.438, .872, float(TZ(.872)) + .013); lathe_z(m, c, [(.053, -.004), (.052, .004), (.030, .012), (.026, .010)][::[1, 1, 3][l]], CHROME, CC, [26, 12, 6][l], d=1, **CH); m.tube([c, c + (0, -.012, .075), c + (0, -.030, .125)], .0205, CHROME, (.45, .44, .42), seg=[14, 7, 4][l], cap=False, me=1, ro=.25); m.tube([c + (0, -.028, .121), c + (0, -.004, .02)], .0185, GEN, (.01, .01, .01), seg=[12, 6, 4][l], ro=.95)
    if l < 2: c = V(.446, .905, float(TZ(.905)) + .012); lathe_z(m, c, [(.021, -.004), (.020, .005), (.010, .006), (.009, .001), (.001, .001)], GEN, (.62, .61, .57), [16, 8][l], d=1, ro=.5)
    zq = lambda x: float(TZ(.60)) + .030 - .024 * (abs(x) / .60) ** 2.5; Bp = [(x, .600, zq(x)) for x in [-.700, -.692, *ys(-.66, .66, [21, 9, 3][l]), .692, .700]]; Bp[0] = (-.698, .600, 2.052); Bp[-1] = (.698, .600, 2.052); Bp[1] = (-.692, .600, 2.074); Bp[-2] = (.692, .600, 2.074); o = V(0, .6, 0)
    if l == 2: bar(m, Bp, [(0, -.028), (.016, -.02), (.016, .02), (0, .028)], ALLOY, IVORY, o, ro=.35)
    else: bar(m, Bp, [(.0, .0185), (.012, .018), (.0165, .009), (.0172, 0), (.0165, -.009), (.012, -.018), (.0, -.0185)][::[1, 2][l]], ALLOY, (.70, .66, .54), o, ro=.35); [bar(m, Bp, [(0, s * .031), (.010, s * .030), (.0135, s * .025), (.0125, s * .019), (.006, s * .017)][::[1, 2][l]], CHROME, CC, o, **CH) for s in (-1, 1)]
    hull(m)
def hull(m):
    """The black bottom: flat between the front and the rear wheels, then a keel that carries the gearbox between two tunnels for the propellers and rises to the transom; closed everywhere"""
    l = m.l; yb = P1((-1.44, .300), (-1.30, .279), (-1.0, .274), (1.2, .268), (1.5, .262), (1.62, .285), (1.80, .372), (1.98, .478), (2.04, .530)); xs = [0, .09, .13, .155, .18, .21, .25, .32, .40, .46, .500] if l == 0 else [0, .13, .21, .32, .50] if l == 1 else [0, .14, .24, .50]; xs = np.r_[-np.array(xs[:0:-1]), xs]; zs = np.r_[ys(-1.44, 1.25, 6), ys(1.32, 2.045, 12)] if l == 0 else np.r_[-1.44, -1.2, 1.25, 1.4, 1.55, 1.8, 2.04] if l == 1 else np.array([-1.44, -1.2, 1.25, 1.55, 2.04])
    def Y(x, z): k = S(1.27, 1.62, z); return yb(z) + (np.maximum(.530, yb(z)) - yb(z)) * S(.125, .225, np.abs(x)) * k + .035 * S(.42, .50, np.abs(x)) * (1 - k)
    g = np.array([np.stack([np.where(z < .3, np.minimum(np.abs(xs), .457 + .043 * S(-.4, .3, z)) * np.sign(xs), xs), Y(xs, np.full(len(xs), z)), np.full(len(xs), z)], 1) for z in zs]); m.grid(g, GEN, HULL, out=np.tile([0, 3., .3], (len(g), 1)), ro=.8)
    for s in (-1, 1):                                    # under the doors, from the flat bottom out to the sill
        z = ys(-.42, .672, [9, 4, 2][l]); xo = WX(z) - .036; m.grid(np.array([np.stack([s * xo, np.full(len(z), SILL + .004), z], 1), np.stack([s * (xo - .03), np.full(len(z), SILL - .012), z], 1), np.stack([s * np.full(len(z), .49), Y(np.full(len(z), .49), z) - .000, z], 1)]), GEN, HULL, out=np.tile([s * .6, 2., .1], (3, 1)), ro=.85)
        t = ys(0, 1, [8, 4, 2][l]); e = np.array([(float(RE_(y)) - .006, y) for y in ys(.478, .60, len(t))]); p = SIDE(e); m.grid(np.array([np.stack([s * (p[:, 0] - .016), p[:, 1], p[:, 2]], 1), np.stack([s * np.full(len(t), .55), p[:, 1] * .4 + .345, p[:, 2] + .012 * t], 1), np.stack([s * np.full(len(t), .30), np.full(len(t), .530) + .06 * t, np.full(len(t), 2.040) + .03 * t], 1), np.stack([s * np.full(len(t), .0), np.full(len(t), .530) + .06 * t, np.full(len(t), 2.040) + .03 * t], 1)]), GEN, HULL, out=np.tile([s * .3, .9, 1.7], (4, 1)), ro=.9)
        m.quad([(s * .50, .529, 1.50), (s * .700, .529, 1.50), (s * .672, .529, 2.03), (s * .50, .529, 2.04)], GEN, HULL, n=(0, -1, 0), ro=.9)
        m.quad([(s * .01, .31, 1.25), (s * .01, .40, 1.72), (s * .01, .535, 1.98), (s * .01, .62, 1.25)], GEN, HULL, n=(s, 0, 0), ro=.95)      # a plate inside the keel: no daylight over the hull
        if l < 2:
            a = PH * [s, 1, 1]; m.rod(a - (0, 0, .034), a + (-s * .015, .010, -.42), .014, col=(.10, .10, .10), k=GEN, me=.5, ro=.5); m.box(tuple(a + (0, .080, -.085)), (.008, .085, .030), GEN, HULL, ro=.8); m.rod(a - (0, 0, .055), a - (0, 0, .115), .024, col=HULL, k=GEN, ro=.8)
            m.tube([(s * .42, .37, -ZW + .34), (s * .52, .335, -ZW + .12), (s * .56, RT, -ZW)], [.026, .024, .030], GEN, HULL, seg=7, ro=.8); m.rod((s * .46, .36, -ZW + .08), (s * .46, .60, -ZW + .04), .030, col=(.05, .05, .055), k=GEN); m.tube([(s * .42, .38, ZW - .36), (s * .53, .335, ZW - .12), (s * .55, RT, ZW)], [.028, .026, .034], GEN, HULL, seg=7, ro=.8); m.rod((s * .20, .345, ZW), (s * .56, RT, ZW), .024, col=(.06, .06, .065), k=GEN, me=.3); m.rod((s * .47, .37, ZW + .07), (s * .47, .62, ZW + .03), .030, col=(.05, .05, .055), k=GEN)
    if l == 0: m.rod((.0, .262, 1.46), (.0, .256, 1.46), .020, k=CHROME, col=(.35, .28, .12), me=.8, ro=.4); [m.box((s * .27, .272, -.1), (.012, .006, 1.05), GEN, HULL, b=.004, ro=.85) for s in (-1, 1)]
# ---------------------------------------------------------------- wheels: rims in the body colour, chrome caps, narrow white line on the tyre
def wheel(m, c, i):
    l = m.l; s = np.sign(c[0]); hw, rr = .083, .183; seg = [32, 16, 9][l]; o = V(0, 0, 0); Rc = RT - (.0045 if l == 0 else .001); h = Rc - rr; i0 = len(m.T); pr = [(-hw * .72, rr - .004), (-hw * .90, rr + .010), (-hw * 1.02, rr + h * .30), (-hw * 1.03, rr + h * .55), (-hw * .96, rr + h * .80), (-hw * .82, Rc - .009), (-hw * .66, Rc), (hw * .66, Rc), (hw * .82, Rc - .009), (hw * .96, rr + h * .80), (hw * 1.03, rr + h * .55), (hw * 1.02, rr + h * .30), (hw * .90, rr + .010), (hw * .72, rr - .004)]
    if l == 0: pr = pr if s < 0 else [(-x, r_) for x, r_ in pr[::-1]][::-1][::-1]; a_, b_ = (pr[:6], pr[8::2] + pr[-1:]) if s < 0 else (pr[:6:2] + pr[5:6], pr[8:]); m.lathe(a_, o, TYRE, BLK, seg, ro=.86); m.lathe([pr[j] for j in (5, 6, 7, 8)], o, GEN, (.013, .013, .014), seg, ro=.92); m.lathe(b_, o, TYRE, BLK, seg, ro=.86)
    else: m.lathe([pr[j] for j in ((0, 2, 5, 8, 11, 13) if l == 1 else (0, 5, 8, 13))], o, TYRE, BLK, seg, ro=.88)
    if l == 0:
        N = 24
        for q in range(N):
            for x, wx_, lz, dz in ((-.0375, .0145, .0250, 0), (0, .0165, .0250, .5), (.0375, .0145, .0250, .0)): a = (q + dz) / N * 2 * pi; er, et = V(0, math.cos(a), math.sin(a)), V(0, -math.sin(a), math.cos(a)); lo = Rc - .002 - (.006 if abs(x) > .06 else 0); H = RT - lo - (.004 if abs(x) > .06 else 0); p = [er * r_ + V(x + u * wx_, 0, 0) + et * v * lz for r_ in (lo, lo + H) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; n_ = lambda q: np.tile(er, (len(q), 3, 1)); ix = [(4, 5, 6), (4, 6, 7), *[t for j in ((0, 2) if abs(x) < .06 else (0, 1, 2) if x > 0 else (0, 2, 3)) for t in ((j, (j + 1) % 4, 4 + (j + 1) % 4), (j, 4 + (j + 1) % 4, 4 + j))]]; p = np.array(p)[np.array(ix)]; m.tri(p, n_(p), np.zeros((len(p), 3, 2)), GEN, BLK, ro=.9)
    xs = lambda r: float(np.interp(r, [q[1] for q in pr[:6]], [-q[0] for q in pr[:6]])); w0, w1 = .2245, .2375; m.lathe([(s * (xs(r) + d), r) for r, d in ((w0, -.0005), (w0 + .001, .0016 + .002 * (l > 0)), (w1 - .001, .0016 + .002 * (l > 0)), (w1, -.0005))][slice(None) if l == 0 else slice(1, 3)], o, GEN, (.70, .69, .64), [32, 16, 9][l], ro=.6)
    f = s * .030; m.lathe([(s * hw * .82, rr + .008), (s * (hw * .82 + .005), rr + .004), (s * (hw * .82 + .003), rr - .003), (s * hw * .62, rr - .010), (f + s * .004, rr - .030), (f, .148), (f + s * .013, .128)][::[1, 2, 4][l]] + ([] if l == 0 else [(f + s * .013, .110)]), o, PAINT, BLK, seg)
    if l == 0:                                          # the slots of the rim
        for k in range(12): a = k * pi / 6; er, et = V(0, math.cos(a), math.sin(a)), V(0, -math.sin(a), math.cos(a)); r0, r1 = .1475, .1545; m.quad([er * r0 - et * .015 + V(f + s * .003, 0, 0), er * r0 + et * .015 + V(f + s * .003, 0, 0), er * r1 + et * .015 + V(f + s * .005, 0, 0), er * r1 - et * .015 + V(f + s * .005, 0, 0)], GEN, (.006, .006, .006), n=(s, 0, 0), ro=.95)
    m.lathe([(f + s * .012, .124), (f + s * .019, .1235), (f + s * .022, .118), (f + s * .034, .106), (f + s * .045, .085), (f + s * .050, .060), (f + s * .053, .046), (f + s * .057, .001)][::[1, 3, 7][l]] + [(f + s * .057, .001)] * (l > 0), o, CHROME, CC, [24, 14, 7][l], **CH)
    if l < 2: m.lathe([(-s * hw * .72, rr - .004), (-s * .02, rr - .030), (-s * .02, .02)], o, GEN, (.025, .025, .026), [24, 12][l], ro=.9)
    else: m.lathe([(-s * .02, rr), (-s * .02, .02)], o, GEN, BLK, 6, ro=.9)
    for j in range(i0, len(m.T)): t = m.T[j]; m.T[j] = (t[0] + c, t[1], t[2], *t[3:7], i + 1)
# ---------------------------------------------------------------- inside: a bench with two tipping backs, a rear bench, black dash
VX, VY = -.300, .965
def cushion(m, x0, x1, z0, z1, y, tilt, ribs):          # a seat cushion with rolled edges and pipes that run front to back
    l = m.l; nx, nz = [(max(round(ribs * (x1 - x0)) * 4, 6) + 1, 10), (9, 5), (3, 3)][l]; g = []
    for v in ys(0, 1, nz):
        r = []
        for u in ys(0, 1, nx): e = min(u, 1 - u) * (x1 - x0) / .055; f = min(v, 1 - v) * (z1 - z0) / .060; k = (1 - max(1 - e, 0) ** 2.4) ** .5 * (1 - max(1 - f, 0) ** 2.4) ** .5; pipe = abs(math.sin(pi * round(ribs * (x1 - x0)) * u)) ** .5; r.append((x0 + (x1 - x0) * u, y - .13 + .13 * k + (.009 * pipe * k if l == 0 else .006) + tilt * (.5 - v), z0 + (z1 - z0) * v))
        g.append(r)
    m.grid(np.array(g), PAINT, BLK, out=np.tile([(x0 + x1) / 2, y - .3, (z0 + z1) / 2], (nz, 1)))
def back(m, x0, x1, y0, y1, z, lean, th, ribs):          # a backrest: ribbed front in the body colour, a white band along the top that runs over and down the rear
    l = m.l; nx, ny = [(max(round(ribs * (x1 - x0)) * 4, 6) + 1, 7), (9, 5), (3, 3)][l]
    e = lambda u: (1 - max(1 - min(u, 1 - u) * (x1 - x0) / .06, 0) ** 2.4) ** .5; F = lambda u, v: V(x0 + (x1 - x0) * u, y0 + (y1 - y0 - .055 * (1 - e(u))) * v, z + lean * v - th * (.25 + .75 * e(u)) * (.62 + .38 * math.sin(pi * min(v + .15, 1))) - ((.007 if y1 < .98 else .013) * abs(math.sin(pi * round(ribs * (x1 - x0)) * u)) ** .5 * e(u) * (v < .70) if l == 0 else 0)); us = ys(0, 1, nx); c = V((x0 + x1) / 2, (y0 + y1) / 2, z + lean * .5 + .01)
    m.grid(np.array([[F(u, v) for u in us] for v in ys(0, .72, ny)]), PAINT, BLK, out=np.tile(c + (0, 0, .15), (ny, 1))); tp = lambda u, a: (lambda p, q: V(p[0], p[1] + (.030 * math.sin(a)) * (.3 + .7 * e(u)), p[2] + (q - p[2]) * (1 - math.cos(a)) / 2))(F(u, 1), z + lean + th * .30)
    R_ = [[F(u, v) + (0, 0, -.002) for u in us] for v in ys(.72, 1, [6, 3, 2][l])] + [[tp(u, a) for u in us] for a in ys(0, pi, [7, 4, 3][l])[1:]] + [[V(F(u, v)[0], F(u, v)[1], z + lean * v + th * .30) for u in us] for v in ys(.9, 0, [4, 2, 2][l])]; m.grid(np.array(R_), GEN, WHT, out=np.tile(c, (len(R_), 1)), ro=.45)
    if l == 0: m.tube([F(u, .72) - (0, 0, .001) for u in us], .0045, GEN, (.55, .54, .50), seg=5, ro=.5); m.tube([tp(u, 1.9) + (0, .001, 0) for u in us], .0045, PAINT, BLK, seg=5)
def inside(m):
    l = m.l; D_ = (.018, .018, .019); FL = .318
    K = lambda q, n, k=GEN, c=D_: m.quad(q, k, c, n=n, ro=.9); K([(-.44, FL, -.95), (.44, FL, -.95), (.44, FL, -.41), (-.44, FL, -.41)], (0, 1, 0)); K([(-.68, FL, -.41), (.68, FL, -.41), (.68, FL, .64), (-.68, FL, .64)], (0, 1, 0)); K([(-.49, FL, .64), (.49, FL, .64), (.49, .63, .775), (-.49, .63, .775)], (0, 0, -1)); K([(-.68, .63, .775), (.68, .63, .775), (.66, 1.034, .775), (-.66, 1.034, .775)], (0, 0, -1), PAINT, BLK); K([(-.44, FL, -.92), (.44, FL, -.92), (.44, .72, -.92), (-.44, .72, -.92)], (0, 0, 1)); K([(-.64, .72, -.92), (.64, .72, -.92), (.60, 1.0, -.90), (-.60, 1.0, -.90)], (0, 0, 1))
    cushion(m, -.600, .600, -.215, .185, .610, .030, 7); [back(m, a, b, .565, .975, .205, .085, .10, 7) for a, b in ((-.605, -.006), (.006, .605))]; m.box((0, .415, -.02), (.52, .070, .16), GEN, D_, ro=.9)
    cushion(m, -.600, .600, .400, .655, .575, .02, 7); back(m, -.642, .642, .620, .990, .705, .035, .075, 7); m.box((0, .400, .545), (.54, .060, .105), GEN, D_, ro=.9)
    # dash: a padded roll along the top, a flat black face
    n = [25, 9, 4][l]; xs = ys(-.655, .655, n); zf = lambda x: -.520 - .055 * (1 - (np.abs(x) / .655) ** 2); pf = [(-.24, 1.036), (-.12, 1.036), (-.030, 1.034), (.006, 1.026), (.022, 1.008), (.018, .990), (.002, .980), (.000, .970), (.004, .900), (.010, .835), (.026, .822), (.024, .802), (.000, .792), (-.20, .800)][::[1, 2, 4][l]]
    m.grid(np.array([np.stack([xs, np.full(n, y), zf(xs) + d], 1) for d, y in pf]), GEN, D_, out=np.tile([0, .92, -.72], (len(pf), 1)), ro=.72)
    if l == 2: m.rod((VX, VY, -.36), (VX, VY - .01, -.365), .20, col=WHT, k=GEN, seg=8); return
    DF = surf(lambda x, y: (x, y, zf(x) + .0022), (0, 0, 1)); dz = lambda x: float(zf(np.array([x]))[0]) + .003; sg = [26, 12][l]
    for x, r in ((-.455, .040), (-.300, .049), (-.140, .040)):
        c = V(x, .905, dz(x)); lathe_z(m, c, [(r + .005, 0), (r + .0045, .008), (r + .001, .011), (r - .002, .006)][::[1, 3][l]], CHROME, CC, sg, d=1, **CH); lathe_z(m, c, [(r, .004), (.001, .004)], GEN, (.030, .032, .036), sg, d=1, ro=.25)
        if l == 0:
            for k in range(11): a = -2.2 + k * .44 + pi / 2; e = V(math.cos(a), math.sin(a), 0); q = V(-e[1], e[0], 0) * .0012; m.quad([c + e * r * .78 - q + (0, 0, .0048), c + e * r * .78 + q + (0, 0, .0048), c + e * r * .94 + q + (0, 0, .0048), c + e * r * .94 - q + (0, 0, .0048)], GEN, (.60, .60, .58), n=(0, 0, 1), ro=.5)
            e = V(-.62, -.55, 0); m.rod(c + (0, 0, .0065), c + e * r * .95 + (0, 0, .0065), .0012, k=GEN, col=(.7, .7, .68), seg=4); m.rod(c + (0, 0, .004), c + (0, 0, .009), .006, k=GEN, col=BLKR, seg=8)
    if l == 0:
        for x, y in ((-.580, .930), (-.580, .885), (-.535, .908), (-.560, .845), (-.500, .845), (-.440, .845), (-.030, .858), (.105, .862)): c = V(x, y, dz(x)); m.rod(c, c + (0, 0, .012), .005, k=CHROME, col=CC, seg=8, **CH); m.tube([c + (0, 0, .012), c + (0, 0, .016), c + (0, 0, .024)], [.0095, .012, .0105], GEN, WHT, seg=12, ro=.35)
        c = V(.040, .860, dz(.04)); m.rod(c, c + (0, 0, .010), .012, k=CHROME, col=CC, seg=12, **CH)
        P2 = m.panel2; P2(DF, rnd(rect(.215, .845, .575, .965), .02), GEN, (.022, .022, .023), off=.002, r=.002, depth=.004, h=.1, ro=.65); c = V(.395, .945, dz(.395) + .003); m.rod(c, c + (0, 0, .010), .012, k=CHROME, col=CC, seg=12, **CH); P2(DF, rnd(rect(.005, .905, .150, .965), .012), GEN, (.022, .022, .023), off=.002, r=.002, depth=.004, h=.1, ro=.65)
    # steering wheel: large, white, thin, two spokes a little below the middle, chrome round the badge
    c, t = V(VX, VY, -.360), .62; X, U, ax = V(1, 0, 0), V(0, math.cos(t), -math.sin(t)), V(0, math.sin(t), math.cos(t)); at = lambda a, r, d=0.: c + r * (X * math.cos(a) + U * math.sin(a)) + ax * d
    m.tube([at(a, .200) for a in ys(0, 2 * pi, [37, 17][l])], .0098, GEN, WHT, seg=[7, 5][l], cap=False, ro=.30); m.rod(c - ax * .02, c - ax * .30, .021, k=GEN, col=(.66, .65, .60), ro=.4); m.tube([c - ax * .075, c - ax * .045, c - ax * .018, c + ax * .004], [.030, .036, .044, .038], GEN, WHT, seg=[18, 8][l], ro=.3); m.tube([c + ax * .003, c + ax * .010], [.033, .030], CHROME, CC, seg=[18, 8][l], **CH); m.tube([c + ax * .009, c + ax * .012], [.024, .023], GEN, (.012, .012, .014), seg=[18, 8][l], ro=.2)
    for a in (-.16, pi + .16): m.tube([at(a, .030, -.028), at(a, .11, -.022), at(a, .197, -.002)], [.017, .012, .009], GEN, WHT, seg=[8, 5][l], ro=.3)
    if l: return
    m.rod(c - ax * .10, c - ax * .10 - V(.150, -.020, -.02), .0045, k=CHROME, col=CC, **CH); p = c - ax * .10 - V(.150, -.020, -.02); m.rod(p, p - (.026, 0, 0), .0095, k=GEN, col=WHT, ro=.35)
    for x, z1 in ((-.02, -.30), (.05, -.27)): m.tube([(x, FL, z1 - .10), (x, .47, z1 - .06), (x, .565, z1)], .0065, CHROME, (.35, .35, .36), seg=6, round_=.05, me=.9, ro=.3); m.tube([(x, .560, z1 - .004), (x, .575, z1 + .004), (x, .595, z1 + .012)], [.014, .021, .010], GEN, WHT, seg=12, ro=.3)
    a = EF[EF[:, 0] > -.93][::3]; a = np.concatenate([a, EF[-1:]])
    for s in (-1, 1): n = len(a); h = lambda x, d: np.stack([np.full(n, s * x), a[:, 1] + d, a[:, 0]], 1); g = np.array([h(.690, .012), h(.460, .012), h(.446, .008), h(.440, -.006), h(.438, -.03), h(.438, 0) * [1, 0, 1] + [0, FL, 0]]); m.grid(g, PAINT, BLK, out=np.tile([s * .62, .30, -.60], (6, 1))); [m.box((x, .43, -.60), (.028, .040, .008), GEN, BLK, b=.004, ro=.7) for x in (-.38, -.24)] if s < 0 else None
WHEELS = [(-.600, -ZW), (.600, -ZW), (-.625, ZW), (.625, ZW)]; EYE = [VX, 1.235, .045]
CNT = {}
def car(l):
    m = Mesh(l)
    for m.flip in (False, True): body(m)
    m.flip = False; centre(m); inside(m)
    for i, (x, z) in enumerate(WHEELS): wheel(m, V(x, RT, z), i)
    return m
if __name__ == '__main__':
    sg = (-1, 1); write('amphicar', car, dict(wheels=[[x, RT, z, RT, .166] for x, z in WHEELS], ground=[.775, -2.10, 2.235], ws=[-.808, 1.055, -.545, 1.380, .585], eye=EYE, mir=[[s * .768, 1.150, -.5555, .053, .053] for s in sg], props=[[s * PH[0], PH[1], PH[2]] for s in sg], lamp=dict(h=[[s * .590, .806, -1.92, .09] for s in sg], t=[[s * .627, .773, 2.13, .045] for s in sg], r=[[s * .627, .905, 2.17, .035] for s in sg])))
