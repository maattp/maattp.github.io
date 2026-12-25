"""Chevrolet Camaro SS 396 coupe of 1969, modelled here from scratch: python build_camaro69.py -> apps/hanover/cars/camaro69.bin
Shape: some fifty points marked in ten photographs, cameras and points of a mirror-symmetric car solved together, held by the published wheelbase (108 in) and length (186 in); side outlines read off a level side view.
The body is one smooth hull (sides, hood and deck as height fields, greenhouse, joined with fillets).  `Shell` shoots rays from an axis inside each half: sideways up to the crease, then fanning up over the shoulder and
the roof to the middle, so quarter, sail panel and roof are one sheet, as on the car.  Panels, levels of detail and the file come from build_fj.py.
Frame: nose -z, x right, y up, metres, origin on the ground midway between the axles.  The right half is built and mirrored."""
import sys
from build_fj import *
from build_fj import P1, Fn, Mesh, write
ZW, RT = 1.3715, .335; G = .0032; CREASE = .682
BK, SATIN, RUB = (.012, .012, .013), (.018, .018, .019), (.014, .014, .015); CH = dict(k=CHROME, col=(.62, .62, .64), me=1, ro=.13); STRIPE = (.80, .80, .77)
smin = lambda a, b, r: -smax(-a, -b, r); ys = lambda a, b, n=8: np.linspace(a, b, n); NO = LineString([(9, 9), (9, 9.1)])
def spline(p, n=40): p = np.array(p, float); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; t = np.linspace(0, d[-1], n); return np.stack([Pch(d, p[:, i])(t) for i in range(p.shape[1])], 1)
# ---------------------------------------------------------------- the hull
AF = spline([(-.925, .27), (-.985, .385), (-1.045, .475), (-1.095, .552), (-1.16, .610), (-1.26, .643), (-1.38, .654), (-1.50, .652), (-1.60, .638), (-1.675, .605), (-1.725, .545), (-1.75, .47), (-1.755, .39), (-1.752, .27)], 36)
AR = spline([(.935, .27), (.985, .41), (1.04, .50), (1.12, .572), (1.22, .622), (1.34, .645), (1.47, .646), (1.59, .632), (1.675, .600), (1.73, .545), (1.752, .47), (1.745, .40), (1.715, .27)], 36)
OPEN = [Polygon([*a, (a[-1][0], .1), (a[0][0], .1)]) for a in (AF, AR)]; WELL = unary_union(OPEN)
XC = P1((-2.16, .846), (-2.0, .866), (-1.75, .893), (-1.40, .914), (-1.0, .915), (-.60, .906), (0, .898), (.50, .900), (.90, .916), (1.30, .936), (1.70, .939), (2.05, .926), (2.36, .898))      # half width at the crease
XT = P1((-2.16, .775), (-1.8, .800), (-1.4, .815), (-.75, .803), (-.3, .787), (.45, .785), (.95, .800), (1.4, .812), (1.9, .800), (2.36, .775))      # and where the side ends, at the height of YT
YT = P1((-2.2, .775), (-2.0, .800), (-1.75, .838), (-1.4, .866), (-1.0, .888), (-.60, .912), (-.3, .920), (.40, .918), (.62, .926), (.85, .955), (1.05, .975), (1.4, .982), (1.7, .975), (1.95, .950), (2.15, .920), (2.33, .885))
GU = P1((0, 0), (.2, .055), (.4, .15), (.6, .30), (.8, .54), (.92, .78), (1, 1), (1.3, 1.9)); GD = P1((-.45, -.150), (-.40, -.115), (-.35, -.083), (-.28, -.052), (-.18, -.023), (-.10, -.010), (-.04, -.003), (0, 0))
def sideX(z, y):
    c = XC(z); h = y - CREASE; up = c - (c - XT(z)) * GU(np.clip(h, 0, None) / (YT(z) - CREASE)); lo = c + GD(h); x = np.where(h > 0, up, lo)
    d = shapely.distance(shapely.points(np.stack([z, y], 1)), WELL); return np.where(h < 0, x + (c - .002 - x) * (1 - sst(.006, .085, d)) * sst(.30, .58, y), x)      # the lip of a wheel opening stands out as far as the crease
HC = P1((-2.27, .750), (-2.20, .783), (-2.08, .826), (-1.93, .849), (-1.6, .889), (-1.28, .917), (-.95, .936), (-.72, .944), (-.60, .947)); HS = P1((-2.27, .710), (-2.16, .748), (-2.0, .800), (-1.75, .834), (-1.4, .868), (-1.0, .897), (-.72, .915), (-.5, .922))
def hoodY(x, z):
    a = np.abs(x) / .64; c, s = HC(z), HS(z); y = s + (c - .010 - s) * (1 - np.clip(a, 0, 1) ** 2.0) - .018 * np.clip(a - 1, 0, 2) - .05 * np.clip(a - 1.08, 0, 2) ** 2
    f = sst(-2.10, -1.85, z); sp = np.clip(1 - np.abs(x) / .075, 0, 1); y = y + .010 * sp ** 1.4 + (0.013 * f * sst(.335, .285, np.abs(x)) * sst(-1.95, -1.15, z)); return y
DK = P1((1.5, .985), (1.72, .966), (1.85, .952), (2.05, .932), (2.25, .907), (2.40, .885))
def deckY(x, z): a = np.abs(x) / .76; return np.where(a < 1, YT(z) + (DK(z) - YT(z)) * (1 - a ** 2) ** 1.0, YT(z) - .02 * (a - 1))
def topY(x, z): w = sst(-.55, -.45, z); k = sst(1.0, 1.1, z); mid = YT(z) - .010 * (np.abs(x) / .8); return np.where(z < -.5, hoodY(x, z) * (1 - w) + mid * w, mid * (1 - k) + deckY(x, z) * k)
ZL = lambda x: -2.262 + .150 * (np.sqrt(np.abs(x) ** 2 + .012 ** 2) - .012) - .0 * np.abs(x)                # the V of the nose in plan
FL = P1((.26, .245), (.30, .195), (.38, .105), (.45, .050), (.54, .012), (.60, .002), (.70, 0), (.80, .0)); RL = P1((.33, 2.10), (.393, 2.17), (.469, 2.265), (.578, 2.350), (.68, 2.364), (.74, 2.360), (.882, 2.335), (.95, 2.32))
def front(p): x = np.abs(p[:, 0]); return ZL(x) + FL(p[:, 1]) + .10 * np.clip((x - .70) / .16, 0, 1.6) ** 3 * .35 - p[:, 2]
def rear(p): x = np.abs(p[:, 0]); return p[:, 2] - RL(p[:, 1]) + .022 * (x / .85) ** 3
def rs(z): return .030 + .040 * sst(-.45, -.95, z) + .035 * sst(.75, 1.3, z)                                     # roundness of the shoulder
def body(p):
    x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]; b = smax(x - sideX(z, y), y - topY(x, z), rs(z)); b = smax(b, front(p), .035); return smax(b, rear(p), .045)
XG = P1((-.75, .745), (-.45, .757), (.2, .766), (.60, .766), (.98, .748), (1.3, .712), (1.7, .650), (2.0, .60))    # greenhouse: half width at the belt
RC = P1((-.40, 1.272), (-.25, 1.288), (-.10, 1.297), (.20, 1.304), (.50, 1.302), (.75, 1.290), (.90, 1.274), (1.03, 1.247), (1.164, 1.208), (1.35, 1.135), (1.57, 1.042), (1.72, .976), (1.95, .875))
wsz = lambda x, y: -.625 + 1.0 * (y - .93) + .135 * (np.abs(x) / .76) ** 2.3
gside = lambda z, y: XG(z) - .44 * (y - .94) - .22 * np.clip(y - 1.08, 0, 1) ** 2
roofY = lambda x, z: RC(z) - (.050 - .022 * sst(.9, 1.3, z)) * (np.abs(x) / .62) ** 2.2
def green(p):
    x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]; g = smax((x - gside(z, y)) / 1.09, (y - roofY(x, z)) / (1 + .09 * sst(.95, 1.2, z)), .035 + .040 * sst(.55, 1.2, z)); g = smax(g, (wsz(x, y) - z) / 1.41, .022); return np.maximum(g, .84 - y)
def hull(p): return smin(body(p), green(p), .022 + .035 * sst(.8, 1.3, p[:, 2]))
class Shell(Dom):
    x0, yk, zf, zb, R, S = .42, .66, -1.72, 1.92, .50, .56
    def dirs(s, u):                                    # origin (x, z) and horizontal direction at u
        n = len(u); o = np.zeros((n, 2)); d = np.zeros((n, 2)); q = s.R * pi / 2; o[:, 0] = s.x0; o[:, 1] = np.clip(u, s.zf, s.zb); a = np.where(u < s.zf, np.clip((s.zf - u) / s.R, 0, pi / 2), np.clip((u - s.zb) / s.R, 0, pi / 2)); d[:, 0] = np.cos(a); d[:, 1] = np.sin(a) * np.where(u < s.zf, -1, 1)
        o[:, 0] -= np.clip(s.zf - q - u, 0, None) + np.clip(u - s.zb - q, 0, None); return o, d
    def ray(s, u, v):
        o, d = s.dirs(u); a = np.clip((v - s.yk) / s.S, 0, None); O = np.stack([o[:, 0], np.minimum(v, s.yk), o[:, 1]], 1); return O, np.stack([d[:, 0] * np.cos(a), np.sin(a), d[:, 1] * np.cos(a)], 1)
    def inv(s, p):
        p = np.asarray(p, float).reshape(-1, 3); x, y, z = p.T; u = z.copy(); h = x - s.x0; q = s.R * pi / 2
        for k, zz, g in ((z < s.zf, s.zf, -1), (z > s.zb, s.zb, 1)):
            t = np.abs(z - zz); i = k & (x >= s.x0); u[i] = zz + g * s.R * np.arctan2(t[i], x[i] - s.x0); h[i] = np.hypot(t[i], x[i] - s.x0); i = k & (x < s.x0); u[i] = zz + g * (q + s.x0 - x[i]); h[i] = t[i]
        return np.stack([u, np.where(y <= s.yk, y, s.yk + s.S * np.arctan2(y - s.yk, h))], 1)
    def end(s, x, e): q = s.R * pi / 2; return s.zf - q - s.x0 + x if e < 0 else s.zb + q + s.x0 - x      # u of a place on the nose or the tail
SIDE, FULL, GRN = Shell(body), Shell(hull), Shell(green); TOP = Top(body, .55); FR, RE = End(body, -1, -1.6), End(body, 1, 1.9); WSD = End(green, -1, .1); BACK = Top(green, .80)
class Fold(Dom):                                       # at a constant x, from level (nose or tail) up and over: u = x, v = angle
    def __init__(s, hull, e, y, z): super().__init__(hull); s.e, s.y, s.z = e, y, z
    def ray(s, u, v): a = v / .4; return np.stack([u, np.full(len(u), s.y), np.full(len(u), s.z)], 1), np.stack([a * 0, np.sin(a), s.e * np.cos(a)], 1)
    def inv(s, p): p = np.asarray(p, float).reshape(-1, 3); return np.stack([p[:, 0], .4 * np.arctan2(p[:, 1] - s.y, s.e * (p[:, 2] - s.z))], 1)
NOSE, LID = Fold(body, -1, .60, -1.95), Fold(hull, 1, .66, 2.02); HT, GT = Top(hull, .55), Top(green, .86)
def sy(D, p):                                          # (z, y) seen from the side -> a place in the domain D
    p = np.asarray(p, float).reshape(-1, 2); a, b = np.full(len(p), .15), np.full(len(p), 1.80)
    for _ in range(40): m = (a + b) / 2; k = D(np.stack([p[:, 0], m], 1))[:, 1] < p[:, 1]; a, b = np.where(k, m, a), np.where(k, b, m)
    return np.stack([p[:, 0], a], 1)
def dense(p, h=.03): return np.array(shapely.segmentize(LineString(p), h).coords)
xz = lambda D, p, T=TOP: D.inv(T(dense(p)))                # (x, z) seen from above
xy = lambda D, p, E: D.inv(E(dense(p)))                    # (x, y) seen from an end
def lod(p, l): return p
# ---------------------------------------------------------------- lines on the body
DF = P1((.27, -.543), (.335, -.548), (.42, -.566), (.55, -.592), (.68, -.603), (.76, -.590), (.85, -.540), (.90, -.480), (.93, -.455)); DR = P1((.27, .640), (.40, .649), (.55, .650), (.70, .643), (.80, .630), (.90, .605), (.93, .598)); FOOT = .292
XS = P1((-2.3, .630), (-2.0, .640), (-1.5, .650), (-.72, .657), (-.50, .672)); BX = lambda z: XG(z) + .016          # hood seam, belt line
RIM = spline([(0, .744), (.30, .743), (.60, .733), (.73, .722), (.790, .703), (.820, .665), (.826, .60), (.818, .560), (.785, .541), (.70, .534), (.40, .528), (0, .518)], 54)
DRIP = spline([(.998, .992), (.90, 1.058), (.78, 1.136), (.66, 1.194), (.54, 1.222), (.40, 1.234), (.0, 1.238), (-.12, 1.234), (-.185, 1.208), (-.30, 1.098), (-.40, .998), (-.462, .930)], 42)
WSO = spline([(0, .936), (.40, .933), (.68, .926), (.728, .934), (.728, .96), (.712, 1.0), (.668, 1.1), (.622, 1.195), (.600, 1.228), (.572, 1.243), (.45, 1.252), (0, 1.263)], 38)
BKO = spline([(0, 1.140), (.40, 1.147), (.49, 1.158), (.525, 1.180), (.541, 1.225), (.580, 1.50), (.586, 1.578), (.570, 1.602), (.45, 1.613), (0, 1.628)], 38)
LSEAM = spline([(0, 1.735), (.40, 1.736), (.50, 1.747), (.555, 1.778), (.592, 1.835), (.66, 2.06), (.710, 2.24), (.722, 2.29)], 30); TE = spline([(.725, .866), (.79, .853), (.822, .838), (.838, .805), (.856, .72), (.858, .655), (.855, .60)], 16)     # lid seam from above, edge of the black tail panel from behind
HB = lambda x: -2.068 + .10 * np.abs(x) + 0 * x; HR_ = lambda x: -.752 + .05 * (np.abs(x) / .65) ** 2
def outlines():
    o = {}
    # fender
    top = xz(SIDE, [(float(XS(z)) + G, z) for z in ys(-.52, -2.14, 40)]); rim = xy(SIDE, RIM[(RIM[:, 0] > .640) & (RIM[:, 1] > .558)], FR); u0 = rim[-1][0]
    o['fender'] = Polygon([*top, *rim, (u0, .458 + G), *[(u, .458 + G) for u in ys(u0, -1.70, 24)[1:-1]], (-1.70, .458 + G), (-1.40, .50), (-1.0, .27), (-.95, FOOT), *sy(SIDE, [(float(DF(t)) - G, t) for t in ys(FOOT, .880, 26)]), *xz(SIDE, [(float(BX(-.47)), -.475), (.715, -.515)])]).buffer(0).difference(WELL)
    uc = SIDE.end(0, -1); o['valance'] = Polygon([*[(u, .458 - G) for u in ys(-1.70, u0, 20)], *xy(SIDE, RIM[(RIM[:, 1] <= .560)], FR), (uc, .272), *[(u, y) for u, y in zip(ys(uc, -1.70, 24)[1:], P1((0, .272), (.5, .285), (1, .300))(ys(0, 1, 24)[1:]))]]).buffer(0).difference(WELL)
    o['doorT'] = xz(SIDE, [(float(BX(z)), z) for z in ys(-.462, .598, 24)])
    o['door'] = Polygon([*sy(SIDE, [(float(DF(t)) + G, t) for t in ys(FOOT, .880, 26)]), *o['doorT'], *sy(SIDE, [(float(DR(t)) - G, t) for t in ys(.875, FOOT, 26)])]).buffer(0)
    # quarter, sail, pillar and half of the roof: one sheet
    belt = xz(FULL, [(float(BX(z)), z) for z in ys(.602, .965, 14)], TOP); drip = sy(FULL, DRIP); ws = FULL.inv(WSD(WSO)); i0 = int(np.argmax(WSO[:, 0])) + 1; i1 = i0 + int(np.argmax(WSO[i0:, 1] > 1.0)); foot = drip[-3] + (ws[i1] - drip[-3]) * ys(0, 1, 4)[:, None]; o['foot'] = foot; bk = FULL.inv(GT(BKO)); c1 = FULL.inv(HT(np.stack([ys(0, 0, 40), ys(WSD([(0, 1.263)])[0, 2], 1.140, 40)], 1))); c2 = FULL.inv(HT(np.stack([ys(0, 0, 6), ys(1.628, 1.735 - G, 6)], 1)))
    lid = FULL.inv(HT(LSEAM + [G, -G * .7])); edge = FULL.inv(RE(TE + [G, 0])); u1 = edge[-1][0]; low = P1((1.70, .345), (1.95, .355), (2.12, .372), (u1 + .001, .385))
    o['quarter'] = Polygon([*sy(FULL, [(float(DR(t)) + G, t) for t in ys(FOOT, .875, 26)]), *belt, *drip[:-3], *foot, *ws[i1 + 1:], *c1[1:], *bk[1:], *c2[1:], *lid[1:], *edge, *[(u, float(low(u))) for u in ys(u1, 1.70, 16)], (1.35, .55), (.95, FOOT)]).buffer(0).difference(WELL)
    o['copen'] = unary_union([LineString(c1), LineString(c2), LineString(foot)]); o['drip'] = drip; o['ws'] = ws; o['tailedge'] = u1
    return o
O = outlines()
CREST = {d: np.concatenate([sy(D, np.stack([u, np.full(len(u), t)], 1)) for t in (.655, .674, .6815, .685, .695, .716) for u in [np.arange(-2.55, 2.55, h)]]) for d, D, h in (('s0', SIDE, .042), ('s1', SIDE, .085))}
ER = dict(r=.0035, depth=.016)
def rowgrid(m, rows, k=GEN, col=BK, c=(0, .6, 0), **o): rows = np.array(rows, float); m.grid(rows, k, col, out=np.tile(c, (len(rows), 1)), **o)
def well(m, A, z0):                                    # the dark inside of a wheel house, its turned-in lip in the body colour
    l = m.l; a = A[(A[:, 1] > .285)][::[1, 2, 5][l]]; x = SIDE(sy(SIDE, a))[:, 0]; n = len(a); r = lambda d, t=0.: np.stack([np.broadcast_to(d, (n,)), a[:, 1] + t, a[:, 0] + (a[:, 0] - z0) * t], 1); c = (.8, .3, z0)
    if l < 2: rowgrid(m, [r(x - .001), r(x - .004, -.001), r(x - .022, .0005)], PAINT, BLK, c=(.8, 9, z0))
    q = [r(x - .010, .002), r(x - .06, .02), r(.56, .03)]; rowgrid(m, q, GEN, (.010, .010, .011), c=(.8, 9, z0), ro=.95); w = q[-1]; p = V(.56, .45, z0); m.tri(np.stack([np.repeat(p[None], n - 1, 0), w[:-1], w[1:]], 1), np.tile([1., 0, 0], (n - 1, 3, 1)), np.zeros((n - 1, 3, 2)), GEN, (.010, .010, .011), ro=.95); m.quad([p, w[0], (.56, .28, z0), w[-1]], GEN, (.010, .010, .011), n=(1, 0, 0), ro=.95)
def side_(m):
    l = m.l; P2 = m.panel2; ex = [CREST['s0'], CREST['s1'], None][l]; K = dict(h=[.052, .10, .06][l], eh=[.030, .045, .028][l], extra=ex, **ER)
    st = Polygon(sy(SIDE, STR.exterior.coords)).buffer(0); eg = LineString(shapely.segmentize(st, .02).exterior.coords)
    for k in ('fender', 'door'):                       # the hockey stripe is let into fender and door: both share its edge, nothing lies on top of anything
        if l < 2: a = O[k].difference(st.buffer(1e-7)) if 0 else O[k].difference(st); w = O[k].intersection(st.buffer(1e-9)); P2(SIDE, a, open_=st.exterior, **K); P2(SIDE, w, GEN, STRIPE, r=.0035, depth=.016, h=K['h'], eh=K['eh'], ro=.22, extra=ex, open_=st.exterior)
        else: P2(SIDE, O[k], **K); P2(SIDE, O[k].intersection(st), GEN, STRIPE, off=.022, r=0, h=.05, eh=.03, ro=.22)
    P2(FULL, O['quarter'], open_=O['copen'], **{**K, 'h': [.083, .038, .06][l], 'eh': [.040, .036, .028][l], 'extra': np.concatenate([ex, rf]) if l == 0 else ex}); P2(SIDE, O['valance'], open_=LineString([(SIDE.end(0, -1), 0), (SIDE.end(0, -1), 2)]), **K)
    well(m, AF, -ZW); well(m, AR, ZW)
def tubes(m, D, line, r, off=0., k=CH, **o):          # a moulding laid along a line of the body
    if m.l == 2: return
    p = np.asarray(line, float); p = p if m.l == 0 else p[::3] if len(p) > 9 else p; q = D.lift(p, off)[0]; m.tube(q, r, k['k'], k['col'], seg=[7, 4][m.l], me=k['me'], ro=k['ro'], **o)
# ---------------------------------------------------------------- lettering: pen strokes, (x, y) with the capital 1 high
def ess(w=1.30, t=.27):                                # the broad S of the SS badge
    c = [(w - .10, .80), (w - .22, .865), (w * .5, .865), (.24, .865), (.13, .78), (.13, .66), (.24, .575), (w * .5, .50), (w - .24, .425), (w - .13, .34), (w - .13, .22), (w - .24, .135), (w * .5, .135), (.22, .135), (.10, .20)]; p = spline(c, 26); return LineString(p).buffer(t / 2, cap_style=2, join_style=1).simplify(.018)
def ssb(x, y, h, sx=1, gap=.10):
    g = [ess(), affinity.translate(ess(), 1.30 + gap, 0)]; return [affinity.translate(affinity.scale(affinity.translate(q, -1.30 - gap / 2, 0), h * sx, h, origin=(0, 0)), x, y) for q in g]
SCRIPT = [[(.62, .98), (.72, 1.12), (.62, 1.18), (.40, 1.02), (.18, .70), (.10, .35), (.20, .08), (.42, .06), (.66, .26)],
          [(1.02, .42), (.86, .46), (.76, .28), (.78, .10), (.90, .07), (1.02, .26), (1.05, .42), (1.05, .14), (1.14, .07), (1.24, .22)], [(1.24, .22), (1.32, .44), (1.32, .08)], [(1.32, .22), (1.46, .44), (1.54, .38), (1.52, .08)], [(1.53, .22), (1.67, .44), (1.75, .38), (1.74, .14), (1.82, .07), (1.92, .22)],
          [(2.20, .42), (2.04, .46), (1.94, .28), (1.96, .10), (2.08, .07), (2.20, .26), (2.23, .42), (2.23, .14), (2.32, .07), (2.42, .22)], [(2.42, .22), (2.48, .46), (2.52, .38), (2.64, .42), (2.62, .14), (2.70, .07), (2.80, .20)], [(3.02, .44), (2.84, .36), (2.82, .12), (2.96, .06), (3.10, .22), (3.06, .42), (2.94, .44)]]
def script(x, y, h, sx=1): return [affinity.translate(affinity.scale(affinity.translate(unary_union([LineString(spline(p, 4 * len(p))).buffer(.042) for p in SCRIPT]).simplify(.045), -1.6, 0), h * sx, h, origin=(0, 0)), x, y)]
def digits(x, y, h, sx=1):                             # 396, wide figures
    w, t = 1.55, .27; B = lambda p: LineString(p).buffer(t / 2, cap_style=2, join_style=1); a, b = .13, .87; six = B(spline([(1.42, b), (.4, b), (.13, .68), (.13, .32), (.4, a), (1.12, a), (1.40, .27), (1.40, .42), (1.12, .56), (.2, .56)], 20)); th = unary_union([B(spline([(.10, b), (1.1, b), (1.38, .74), (1.2, .52), (.5, .51)], 12)), B(spline([(.5, .51), (1.2, .50), (1.40, .30), (1.12, a), (.10, a)], 12))]).simplify(.02)
    nine = affinity.rotate(six, 180, origin=(.765, .5)); g = [th, affinity.translate(nine, w + .13, 0), affinity.translate(six, 2 * w + .26, 0)]; L = 3 * w + .26; return [affinity.translate(affinity.scale(affinity.translate(q, -L / 2, 0), h * sx, h, origin=(0, 0)), x, y) for q in g]
def put(m, D, gs, off, col=(.62, .62, .64), k=CHROME, me=1, ro=.16, d=.004, **o):
    for g in gs: m.panel2(D, g, k, col, off=off, r=0, depth=d if m.l == 0 else 0, h=.05, eh=.05, me=me, ro=ro, lod=0, **o)
# ---------------------------------------------------------------- the sides
STR = Polygon([*spline([(.395, .8205), (.20, .829), (-.20, .842), (-.65, .8515), (-1.10, .852), (-1.45, .846), (-1.75, .832), (-1.95, .812), (-2.055, .776), (-2.092, .72), (-2.100, .62), (-2.096, .470)], 60), *spline([(-1.985, .470), (-2.003, .60), (-2.004, .68), (-1.985, .735), (-1.93, .770), (-1.80, .7915), (-1.60, .809), (-1.30, .8195), (-1.0, .8235), (-.65, .8235), (-.20, .822), (.20, .819)], 60)])
def foot(m):                                           # the windscreen pillar runs down in one bend into the cowl and the rear corner of the fender: its skin starts on the last row of the sheet above, with its normals, and ends level with the fender
    l = m.l; p0, n0 = FULL.lift(O['foot']); s = ys(0, 1, 4)[:, None]; w = np.array([[0, .35, .63, .85, 1], [0, .6, 1], [0, 1]][l]); p1, n1 = TOP.lift(np.array([.772, -.471]) * (1 - s) + np.array([.708, -.516]) * s, -.0015)
    t0 = unit(p0 - FULL.lift(O['foot'] + (O['drip'][-4] - O['drip'][-3]) * .5)[0]) * .075; t1 = np.array([.595, 0, -.804]) * .034; f = lambda w: (2 * w ** 3 - 3 * w ** 2 + 1) * p0 + (w ** 3 - 2 * w ** 2 + w) * t0 + (3 * w ** 2 - 2 * w ** 3) * p1 + (w ** 3 - w ** 2) * t1 + s * s * (w - w * w) ** 2 * V(.20, 0, 0)
    P = np.array([f(a) for a in w]); d = np.array([f(min(a + .01, 1)) - f(max(a - .01, 0)) for a in w]); N = unit(np.cross(d, np.gradient(P, axis=1))); N *= np.where((N * n0).sum(2, keepdims=True) < 0, -1, 1); N[0], N[-1] = n0, n1; q = lambda A: np.concatenate([np.stack([A[:-1, :-1], A[:-1, 1:], A[1:, 1:]], 2).reshape(-1, 3, 3), np.stack([A[:-1, :-1], A[1:, 1:], A[1:, :-1]], 2).reshape(-1, 3, 3)])
    a, b = q(P), q(N); k = (np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]) * b.sum(1)).sum(1) < 0; a[k], b[k] = a[k][:, ::-1], b[k][:, ::-1]; m.tri(a, b, np.zeros((len(a), 3, 2)), PAINT, BLK)
def side(m):
    l = m.l; P2 = m.panel2; ex = [CREST['s0'], CREST['s1'], None][l]; e = WSD(WSO); e = e[(e[:, 1] > 1.235) & (e[:, 0] < .585)]; rf = np.concatenate([FULL.inv(HT(np.stack([np.interp(ys(.004, .56, 15), e[::-1, 0], e[::-1, 0]) * (1 - d * .3), np.interp(ys(.004, .56, 15), e[::-1, 0], e[::-1, 2]) + d], 1))) for d in (.012, .028, .050, .080, .120)]) if l == 0 else None; K = dict(h=[.083, .060, .06][l], eh=[.040, .050, .028][l], extra=ex, **ER); s_ = -1 if m.flip else 1
    st = Polygon(sy(SIDE, STR.exterior.coords)).buffer(0); eg = LineString(shapely.segmentize(st, .02).exterior.coords)
    for k in ('fender', 'door'):                       # the hockey stripe is let into fender and door: both share its edge, nothing lies on top of anything
        if l < 2: a = O[k].difference(st.buffer(1e-7)) if 0 else O[k].difference(st); w = O[k].intersection(st.buffer(1e-9)); P2(SIDE, a, open_=st.exterior, **K); P2(SIDE, w, GEN, STRIPE, r=.0035, depth=.016, h=K['h'], eh=K['eh'], ro=.22, extra=ex, open_=st.exterior)
        else: P2(SIDE, O[k], **K); P2(SIDE, O[k].intersection(st), GEN, STRIPE, off=.022, r=0, h=.05, eh=.03, ro=.22)
    P2(FULL, O['quarter'], open_=O['copen'], **{**K, 'h': [.083, .038, .06][l], 'eh': [.040, .036, .028][l], 'extra': np.concatenate([ex, rf]) if l == 0 else ex}); P2(SIDE, O['valance'], open_=LineString([(SIDE.end(0, -1), 0), (SIDE.end(0, -1), 2)]), **K); foot(m); well(m, AF, -ZW); well(m, AR, ZW)
    ue = SIDE.end(0, 1); u1 = O['tailedge']; P2(SIDE, Polygon([(u1 + G * 2, .385), (u1 + G * 2, .600), (ue, .600), (ue, .372)]), open_=LineString([(ue, 0), (ue, 2)]), h=.07, eh=.05, **ER)
    if l < 2:                                          # dark strips behind the gaps
        for c in ([(float(DF(t)), t) for t in ys(FOOT, .875, 16)], [(float(DR(t)), t) for t in ys(FOOT, .875, 16)]): P2(SIDE, LineString(sy(SIDE, c)).buffer(.028, cap_style=2), GEN, BK, off=-.018, r=0, h=.2, eh=.1, ro=.9)
        P2(SIDE, LineString(xz(SIDE, [(float(XS(z)), z) for z in ys(-.55, -2.10, 20)])).buffer(.028, cap_style=2), GEN, BK, off=-.018, r=0, h=.2, eh=.1, ro=.9)
    # glass of door and quarter, the bright bar between them, rubber round the opening
    dg = [(-.448, .905), (-.392, .985), (-.290, 1.090), (-.172, 1.200), (-.108, 1.2265), (0, 1.2305), (.40, 1.2265), (.584, 1.209), (.552, .905)]; qg = [(.566, .905), (.600, 1.206), (.66, 1.187), (.78, 1.129), (.90, 1.051), (.984, .990), (.95, .960), (.75, .915)]; g1, g2 = [Polygon(sy(GRN, dense(q, .06))) for q in (dg, qg)]
    fr = Polygon([*sy(GRN, DRIP), *sy(GRN, [(-.455, .90), (.2, .90), (.75, .90), (.985, .955)])[1:][::-1]]).buffer(0)
    [P2(GRN, g.buffer(.003), GLASS, (.5, .5, .5), off=[-.014, -.014, .012][l], r=0, h=.12, ro=.03) for g in (g1, g2)]; P2(GRN, fr.difference(unary_union([g1.buffer(-.004), g2.buffer(-.004)])), GEN, RUB, off=-.010, r=0, h=.09, ro=.5)
    if l < 2:
        P2(GRN, Polygon(sy(GRN, [(.550, .905), (.584, 1.212), (.602, 1.209), (.569, .905)])), off=-.006, r=.003, depth=.008, h=.1, **CH)
        tubes(m, SIDE, O['doorT'], .0055, .001); tubes(m, FULL, xz(FULL, [(float(BX(z)), z) for z in ys(.602, .965, 14)]), .0055, .001); tubes(m, FULL, O['drip'][1:-1], .0055, -.002)
        # sill moulding, its bright edge
        P2(SIDE, Polygon([(-.915, .294), (-.922, .322), (.928, .330), (.922, .302)]), off=.004, r=.006, depth=.008, h=.12, eh=.05, **CH)
    m.quad([SIDE([(-.93, .285)])[0], SIDE([(.94, .285)])[0], (.55, .255, .94), (.55, .255, -.93)], GEN, BLK, n=(.2, -1, 0), ro=.9)
    if l < 2:
        # three louvres ahead of the rear wheel, each a dark slot with a bright lip
        for i in range(3 if l == 0 else 1):
            a = [spline([(.897 + .046 * i, .640), (.893 + .044 * i, .575), (.872 + .042 * i, .500), (.838 + .040 * i, .424)], 9)] ; q = a[0]; w = .036 if l == 0 else .13
            P2(SIDE, Polygon([*q, *(q + [w, 0])[::-1]]), GEN, BK, off=[.0012, .010][l], r=0, h=.05, eh=.03, ro=.7)
            if l == 0: P2(SIDE, Polygon([*(q + [w - .003, 0]), *(q + [w + .006, 0])[::-1]]), off=.0055, r=.0015, depth=.005, h=.05, eh=.03, **CH)
        if l == 0:
            for y, z0, z1 in ((.642, .884, 1.036), (.421, .824, .964)): P2(SIDE, rect(z0, y - .004, z1, y + .004), off=.006, r=.0015, depth=.006, h=.05, eh=.05, **CH)
        # side markers
        for z, col in ((-1.945, (.55, .17, .02)), (2.185, (.32, .010, .010))): P2(SIDE, rect(z - .040, .610 + .036 * (z > 0), z + .040, .634 + .036 * (z > 0)), off=.004, r=.003, depth=.006, h=.05, eh=.05, **CH); P2(SIDE, rect(z - .033, .6155 + .036 * (z > 0), z + .033, .6285 + .036 * (z > 0)), GEN, col, off=[.0055, .007][l], r=0, h=.05, ro=.2)
        # handle with its dished button, lock
        h = SIDE(sy(SIDE, [(.425, .814), (.590, .812)])); n = SIDE.lift(sy(SIDE, [(.5, .813)]))[1][0]; m.tube([h[0] - n * .004, h[0] + n * .020 + V(0, 0, .012), h[1] + n * .026 - V(0, 0, .030), h[1] + n * .012], [.007, .0085, .0095, .012], round_=.02, seg=[9, 5][l], **CH); m.rod(h[1] - n * .002, h[1] + n * .024, .0165, seg=[14, 7][l], **CH)
        if l == 0: q = SIDE(sy(SIDE, [(.541, .748)]))[0]; m.rod(q - n * .002, q + n * .004, .0125, seg=14, **CH); m.rod(q, q + n * .005, .007, k=GEN, col=(.2, .2, .2), seg=8)
    put(m, SIDE, script(-.775 if s_ > 0 else -.775, .590, .052, s_ * -1), .004, d=.003); put(m, SIDE, ssb(-.775, .552, .030, -s_), .0045, d=.004); put(m, SIDE, digits(-2.053, .611, .0215, -s_), .0060, d=.004)
    # mirror
    c = V(.915, .985, -.255); hw, hh = .064, .043
    if l < 2:
        b = SIDE(sy(SIDE, [(-.40, .895)]))[0]; m.tube([b - (.01, .01, 0), b + (.035, .035, .045), c + (-.012, -.030, .000)], [.013, .010, .010], round_=.03, seg=[9, 5][l], **CH); m.rod(b - (.01, .004, 0), b + (.006, .005, 0), .021, seg=[12, 6][l], **CH)
    m.loft([(c[2] - .050, c[1], hw * .45, hh * .45, 3, c[0]), (c[2] - .043, c[1], hw * .75, hh * .75, 3.5, c[0]), (c[2] - .024, c[1], hw * .94, hh * .94, 4.5, c[0]), (c[2] + .010, c[1], hw, hh, 5, c[0]), (c[2] + .016, c[1], hw * .97, hh * .97, 5, c[0])], CHROME, (.62, .62, .64), n=[21, 13, 7][l], me=1, ro=.13)
    m.quad([c + V(a * hw * .92, b_ * hh * .90, .0172) for a, b_ in ((-1, -1), (1, -1), (1, 1), (-1, 1))], MIRROR, (.8, .82, .84), n=(0, 0, 1), me=1, ro=.03)
# ---------------------------------------------------------------- what crosses the middle
mir = lambda p: np.concatenate([np.asarray(p, float), np.asarray(p, float)[::-1] * [-1, 1]]); GZ = lambda x: ZL(x) + .070
GRL = Fn(lambda x, y: (x, y, GZ(x)), (0, 0, -1)); GF = spline([(0, .7235), (.45, .7235), (.60, .7215), (.683, .709), (.710, .680), (.716, .64), (.704, .592), (.665, .551), (.60, .538), (.45, .536), (0, .520)], 60); LX, LY = .590, .637
def ring(m, c, prof, k, col, n=None, **o):             # turned round the lengthwise axis at c: (r, z)
    n = n or [26, 14, 8][m.l]; a = np.linspace(0, 2 * pi, n + 1); m.grid(np.array([[(c[0] + r * math.cos(t), c[1] + r * math.sin(t), c[2] + z) for t in a] for r, z in prof]), k, col, out=np.tile([c[0], c[1], c[2] + 9], (len(prof), 1)), closed=True, **o)
def bumper(m, path, prof, e):                          # a bright blade swept along a path (x, z) of one half; prof: (outwards, y, drop towards the middle)
    l = m.l; p = spline(path, [19, 9, 5][l]); p = np.concatenate([p[::-1] * [-1, 1], p[1:]]); t = unit(np.gradient(p, axis=0)); n = np.stack([t[:, 1], -t[:, 0]], 1) * -e; n[len(p) // 2] = [0, e]; pr = prof[::[1, 1, 2][l]]
    mid = 1 - (np.abs(p[:, 0]) / .5).clip(0, 1); rows = np.array([np.stack([p[:, 0] + n[:, 0] * d, y - dr * mid, p[:, 1] + n[:, 1] * d], 1) for d, y, dr in pr]); c = rows.mean((0, 1)) * [0, 1, 1]; m.grid(rows, CHROME, (.62, .62, .64), out=np.tile([0, c[1], 0], (len(rows), 1)), me=1, ro=.12)
    if l < 2:
        for i in (0, -1): q = rows[:, i]; m.fan(q, (np.sign(q[0, 0]), 0, 0), **CH)
    return rows
def centre(m):
    l = m.l; P2 = m.panel2; H = [.090, .12, .11][l]; E_ = [.036, .06, .05][l]; K = dict(h=H, eh=E_, **ER)
    x_ = ys(0, .637, 14); sp = lambda zs: np.array([(s * d, z) for z in zs for s in (-1, 1) for d in (.006, .030, .062)] + [(0, z) for z in zs])
    # hood with the port openings, header panel, cowl
    ho = mir([*[(x, float(HR_(x)) - G) for x in x_], *[(float(XS(z)) - G, z) for z in ys(-.72, -1.985, 34)], *[(x, float(HB(x)) + G) for x in x_[::-1]]]); P2(TOP, Polygon(ho).buffer(0), extra=np.concatenate([sp(np.arange(-2.02, -.78, [.05, .2, 1][l])), np.array([(s * x, z) for s in (-1, 1) for x in (.284, .300, .318, .336) for z in np.arange(-1.65, -.78, .055)]) if l == 0 else np.zeros((0, 2))]) if l < 2 else None, **K)
    r0 = RIM[RIM[:, 0] < .627]; nb = NOSE.inv(TOP([(x, float(HB(x)) - G) for x in x_[:-1]] + [(float(XS(HB(.63))) - G, float(HB(.63)) - G)])); sd = NOSE.inv(SIDE(xz(SIDE, [(float(XS(z)) - G, z) for z in ys(-2.03, -2.15, 7)]))); rm = NOSE.inv(FR(r0[r0[:, 1] > .65])); hh = np.concatenate([nb, sd, rm[::-1]]); P2(NOSE, Polygon(mir(hh)).buffer(0), extra=np.array([(s * d, v) for v in ys(.16, .50, [12, 4, 1][l]) for s in (-1, 1) for d in (.0, .008, .035)]) if l < 2 else None, **K)
    wb = [(float(x), float(WSD([(x, .934)])[0, 2]) + .012) for x in ys(0, .71, 9)]; cw = mir([*wb, (.722, -.500), (.700, -.518), (.668, -.535), *[(float(XS(z)) - G, z) for z in ys(-.56, -.70, 5)], *[(x, float(HR_(x)) + G) for x in x_[::-1]]]); P2(TOP, Polygon(cw).buffer(0), h=.07, eh=.05, **ER); [P2(TOP, Polygon([(s * x, z) for x, z in ((.64, -.60), (.735, -.60), (.775, -.50), (.775, -.41), (.70, -.41), (.64, -.50))]), off=-.011, h=.06, eh=.05, **{**ER, 'r': 0}) for s in (-1, 1)]
    if l < 2:
        P2(TOP, LineString([(x, float(HR_(x))) for x in ys(-.64, .64, 21)]).buffer(.03, cap_style=2), GEN, BK, off=-.018, r=0, h=.2, eh=.1, ro=.9)
        P2(NOSE, LineString(NOSE.inv(TOP([(x, float(HB(x))) for x in ys(-.63, .63, 21)]))).buffer(.03, cap_style=2), GEN, BK, off=-.018, r=0, h=.2, eh=.1, ro=.9)
        for s in (-1, 1):                              # louvres of the cowl
            f = lambda x, t: (s * x, float(HR_(x)) + .022 + t * .062)
            for xa, xb in ((.150, .272), (.348, .470)): v = rnd(Polygon([f(xa, 0), f(xb, 0), f(xb, 1), f(xa, 1)]).buffer(0), .008); P2(TOP, v, GEN, BK, off=.0018, r=0, h=.08, eh=.05, ro=.9)
            if l == 0: m.ribbon(TOP, [LineString([f(x, .06), f(x, .94)]) for x in (.169, .188, .207, .226, .245, .362, .381, .400, .419, .438, .457)], .0085, .0022, .0012, PAINT, BLK)
    # the ports: a bright frame, four stepped nests with mesh
    for s in (-1, 1):
        cx = s * .183; z0, z1 = -1.302, -.868; fo, fi = rnd(rect(cx - .063, z0, cx + .063, z1), .014), rnd(rect(cx - .052, z0 + .011, cx + .052, z1 - .011), .008)
        if l == 2: P2(TOP, fo, CHROME, (.30, .30, .31), off=.010, r=0, me=.9, ro=.3); continue
        P2(TOP, fo.difference(fi), off=.007, r=.004, depth=.010, h=.05, eh=.04, **CH); P2(TOP, fi, GEN, BK, off=.0025, r=0, h=.1, ro=.6)
        for i in range(4):
            a = z0 + .020 + i * .1005; b = a + .088; g = rnd(rect(cx - .045, a, cx + .045, b), .010).simplify(.0012); q = rect(cx - .034, a + .011, cx + .034, b - .011); P2(TOP, g.difference(q), off=.013, r=.004, depth=.010, h=.05, eh=.04, **CH); P2(TOP, q.buffer(.001), ALLOY, (.13, .13, .135), off=.0085, r=0, h=.1, me=.5, ro=.5)
            if l == 0: m.ribbon(TOP, [LineString([(-9, k + w * 9), (9, k - w * 9)]).intersection(q) for w in (-1, 1) for k in np.arange(-3, 3, .0125) if LineString([(-9, k + w * 9 + w * cx), (9, k - w * 9 + w * cx)]).intersects(q)][:0] + [LineString([(cx - .034, z), (cx + .034, z)]) for z in np.arange(a + .020, b - .012, .0150)] + [LineString([(cx + t, a + .011), (cx + t, b - .011)]) for t in np.arange(-.0225, .025, .0150)], .0016, .0012, .0088, CHROME, (.5, .5, .52), me=.8, ro=.35)
    # the open mouth: a tunnel in the body colour, the black grille with the lamps, bars like an egg crate
    n = [64, 32, 16][l]; R_ = Polygon(mir(RIM)); F_ = Polygon(mir(GF)); lp = shapely.get_coordinates([R_.exterior.interpolate(t, normalized=True) for t in np.linspace(0, 1, n + 1)]); q = shapely.get_coordinates([F_.exterior.interpolate(F_.exterior.project(Point(*p))) for p in lp]); a = FR.lift(lp, -.002)[0]; b = np.stack([q[:, 0], q[:, 1], GZ(q[:, 0])], 1); am = a.copy(); am[:, 2] += .012; am[:, :2] += (q - lp) * .10
    m.grid(np.array([a, am, b]) if l < 2 else np.array([a, b]), PAINT, BLK, out=np.tile([0, 9, -2.1], (3 if l < 2 else 2, 1)) * 0 + np.array([0, .63, -9.]), closed=True)
    BKG = lambda o: Fn(lambda x, y: (x, y, GZ(x) + o), (0, 0, -1)); la = [Point(s * LX, LY).buffer(.092, quad_segs=[10, 5, 2][l]) for s in (-1, 1)]
    P2(BKG(.030), F_.buffer(.004), GEN, (.007, .007, .008), r=0, h=.11, eh=.05, ro=.8)
    if l == 0:
        bars = F_.buffer(-.004).difference(unary_union([Point(s * LX, LY).buffer(.103) for s in (-1, 1)])); w = lambda x, y: y
        hz = [LineString([(-.71, y + 0), (0, y - .012 * (1 - (y - .53) / .19)), (.71, y)]).intersection(bars) for y in np.arange(.5485, .72, .0272)]; vt = [LineString([(x, .5), (x, .75)]).intersection(bars) for x in np.arange(-.6765, .68, .0451)]
        for g, wd, t, of, c in ((vt, .0035, .012, .004, (.030, .030, .031)), (hz, .0050, .016, .006, (.105, .105, .108))): m.ribbon(BKG(.014), [q_ for h_ in g for q_ in getattr(h_, 'geoms', [h_]) if q_.length > .004], wd, t, of - .004, GEN, c, ro=.35)
    elif l == 1: [m.ribbon(BKG(.02), [LineString([(-.48, y), (0, y - .006), (.48, y)])], .006, .012, 0, GEN, (.045, .045, .047), ro=.4) for y in np.arange(.56, .71, .045)]
    if l < 2:
        md = [(x, float(np.interp(x, GF[:30, 0], GF[:30, 1])) - .003) for x in ys(0, .47, 9)]; mb = [(x, .5245 + .0165 * min(x / .45, 1)) for x in ys(0, .47, 9)]
        for g in (md, mb): m.ribbon(BKG(0), [LineString(mir(g[1:][::-1])[:-0 or None]) if 0 else LineString([(-x, y) for x, y in g[:0:-1]] + g)], .007, .006, .001, CHROME, (.62, .62, .64), me=1, ro=.14)
    for s in (-1, 1):
        c = V(s * LX, LY, GZ(LX) - .030)
        if l == 2: P2(BKG(-.02), Point(s * LX, LY).buffer(.092, quad_segs=2), HEAD, (.72, .74, .78), r=0, me=.3, ro=.14, h=.05); continue
        ring(m, c, [(.109, .050), (.108, .012), (.1055, .004), (.101, .0015), (.0985, .006), (.0965, .016)], GEN, SATIN, ro=.35); ring(m, c, [(.1000, .004), (.0975, -.001), (.0935, -.0015), (.0900, .004), (.0885, .012)], **CH)
        ring(m, c, [(r, .004 - .018 * (1 - (r / .0885) ** 2)) for r in (.0885, .066, .036, .001)], LENS, (.8, .8, .8), ro=.10); ring(m, c, [(.0885, .006), (.074, .020), (.045, .032), (.001, .036)], HEAD, (.90, .91, .93), me=.10, ro=.30)
        if l == 0: ring(m, c, [(.020, .012), (.018, .006), (.001, .005)], CHROME, (.5, .5, .52), n=14, me=.9, ro=.25)
    if l == 0: put(m, Fn(lambda x, y: (x, y, 0 * x + float(GZ(0)) - .020), (0, 0, -1)), ssb(0, .603, .044, -1), 0, d=.012, col=(.75, .75, .76), k=ALLOY, me=.6, ro=.25); m.box((0, .624, float(GZ(0)) + .004), (.066, .026, .010), GEN, BK, ro=.6)
    put(m, NOSE, [Polygon(NOSE.inv(NOSE([(x, y)]))) for x, y in ()], .004)
    if l == 0:                                         # the name on the header, driver's side of the nose
        D = NOSE; v0 = float(NOSE.inv(TOP([(-.51, -2.105)]))[0, 1]); put(m, D, [affinity.scale(g, 1, .85, origin=(-.51, v0)) for g in script(-.51, v0 - .02, .040, -1)], .004, d=.004)
    # front bumper, parking lamps, slots, plate, chin spoiler
    bumper(m, [(0, -2.318), (.25, -2.282), (.55, -2.236), (.74, -2.207), (.815, -2.188), (.858, -2.155), (.874, -2.112), (.876, -2.075)], [(-.040, .538, .010), (-.014, .5425, .010), (-.004, .538, .010), (0, .526, .010), (0, .505, .012), (-.003, .485, .012), (-.012, .468, .012), (-.024, .460, .012), (-.042, .459, .012)], -1)
    for s in (-1, 1):
        zp = float(FR([(.322, .418)])[0, 2]) - .004; c = V(s * .322, .380, zp); l < 2 and ring(m, c, [(.050, .110), (.049, .003), (.047, -.001), (.043, .000), (.041, .006)], n=[24, 10][l], **CH); ring(m, c, [(.042 if l < 2 else .046, .004), (.030, -.002), (.001, -.005)], BLINK, (.60, .60, .58), n=[24, 10, 6][l], flat=1 / 12, ro=.12)
        l < 2 and P2(FR, rnd(rect(min(s * .47, s * .62), .400, max(s * .47, s * .62), .426), .006), GEN, BK, off=.0015, r=0, h=.1, ro=.9)
    w = -2.300; m.quad([(.152, .305, w), (-.152, .305, w), (-.152, .457, w), (.152, .457, w)], PLATE, (.8, .8, .8), n=(0, 0, -1)); l < 2 and m.box((0, .381, w + .008), (.156, .079, .006), GEN, BLK, b=.003); l < 2 and m.box((0, .40, w + .07), (.05, .03, .06), GEN, BLK)
    uc = SIDE.end(0, -1); us = ys(uc, SIDE.inv(FR([(.76, .32)]))[0, 0], [22, 8, 3][l]); yb = P1((0, .280), (1, .292))(ys(0, 1, len(us))); p, nn = SIDE.lift(np.stack([us, yb], 1)); d = unit(nn * [1, 0, 1]); full = lambda q: np.concatenate([q[:0:-1] * [-1, 1, 1], q]); r_ = [full(p + d * o + (0, h, 0)) for o, h in ((-.004, .012), (.003, .000), (.030, -.036), (.058, -.068), (.0615, -.073), (.057, -.074), (.0, -.016), (-.03, .004))]; m.grid(np.array(r_ if l < 2 else r_[::3]), GEN, SATIN, out=np.tile([0, .30, -1.5], (len(r_ if l < 2 else r_[::3]), 1)), ro=.45)
    # deck lid, tail panel, lamps
    lo = LID.inv(HT(LSEAM - [G, 0] + [0, G])); le = LID.inv(RE([(x, .867) for x in ys(.721, 0, 12)])); P2(LID, Polygon(mir(np.concatenate([lo, le]))).buffer(0), **K); l < 2 and P2(HT, LineString([*mir(LSEAM[::3])[::-1]]).buffer(.028, cap_style=2), GEN, BK, off=-.018, r=0, h=.2, eh=.1, ro=.9)
    tp = [(0, .8605), (.725, .8605), *(TE[2:] - [G, 0]), (.852, .585), (0, .585)]; lamp = lambda s, i=0.: Polygon([(s * x, y) for x, y in ((.300 + i, .8115 - i), (.812 - i, .8095 - i), (.823 - i, .800 - i), (.8465 - i * 1.1, .730 + i), (.840 - i, .7215 + i), (.306 + i, .7175 + i))]); lamps = [lamp(s) for s in (-1, 1)]
    P2(RE, Polygon(mir(tp)).buffer(0).difference(unary_union(lamps)) if l < 2 else Polygon(mir(tp)).buffer(0), GEN, SATIN, off=-.004, r=.002, depth=.01, h=.12, eh=.05, ro=.42)
    for s in (-1, 1):
        g = lamp(s, .006); bars = [Polygon([(s * (a + o), b) for a, o, b in ((x0, -.0032, .70), (x1, -.0032, .83), (x1, .0032, .83), (x0, .0032, .70))]) for x0, x1 in ((.478, .476), (.664, .650))]
        if l < 2: P2(RE, lamp(s, -.004).difference(g.buffer(-.0005)), off=.002, r=.002, depth=.018, h=.06, eh=.05, **CH); [P2(RE, b.intersection(g.buffer(.002)), off=.0005, r=.0015, depth=.012, h=.06, eh=.05, **CH) for b in bars]; P2(RE, lamp(s, -.002), GEN, BK, off=-.022, r=0, h=.2, ro=.8)
        c3 = [g.intersection(Polygon([(s * a, 0), (s * a, 2), (s * b, 2), (s * b, 0)])) for a, b in ((0, .4775), (.4775, .657), (.657, 2))]; rv = rnd(rect(min(s * .537, s * .597), .764, max(s * .537, s * .597), .789), .003); of = [-.004, -.003, .010][l]
        P2(RE, c3[0], TAIL, RED, flat=.5625, off=of, r=0, h=.06, ro=.18); P2(RE, c3[1].difference(rv) if l < 2 else c3[1], TAIL, RED, flat=.5625, off=of, r=0, h=.06, ro=.18); P2(RE, c3[2], BLINK, RED, flat=1 / 12, off=of, r=0, h=.06, ro=.18); P2(RE, rv, REV, (.60, .60, .60), off=of + .0015 + .003 * (l == 2), r=0, h=.06, ro=.18)
        if l == 0: m.ribbon(RE, [LineString([(s * .30, y), (s * .85, y)]).intersection(g.buffer(-.002)) for y in np.arange(.7275, .806, .0130)], .0016, .0012, of, TAIL, (.18, .006, .006), ro=.3)
    if l == 0: put(m, RE, ssb(0, .757, .040, 1), .006, d=.012, col=(.75, .75, .76), k=ALLOY, me=.6, ro=.25); q = RE.lift([(0, .833)])[0][0]; m.rod(q - (0, 0, .01), q + (0, 0, .004), .0135, seg=16, **CH); m.rod(q, q + (0, 0, .005), .007, k=GEN, col=(.15, .15, .15), seg=8)
    if l == 0: v0 = float(LID.inv(HT([(.575, 2.15)]))[0, 1]); put(m, LID, script(.575, v0 - .02, .040, 1), .004, d=.004)
    # the kicked-up tail: a blade on the lid that dies away on the quarters
    n = [47, 17, 7][l]; xs = .800 * np.sin(np.linspace(-pi / 2, pi / 2, n)) if l else np.concatenate([-np.r_[ys(.808, .70, 10)], ys(-.67, .67, 27), ys(.70, .808, 10)]); G_ = []
    for x in xs:
        a = abs(x); k = 1 - .97 * np.clip((a - .690) / .118, 0, 1) ** 2.2; b = float(HT([(min(a, .80), 2.255)])[0, 1]); y1 = float(HT([(min(a, .79), 2.315)])[0, 1]) - .010; zz = -.020 * np.clip((a - .6) / .2, 0, 1) ** 2 - .008 * (a / .8) ** 2; tp_ = .980 - .004 * (a / .8) ** 2; t = lambda f, y0: y0 + (tp_ - y0) * f * k
        G_.append([(x, b - .006, 2.235 + zz), (x, t(.10, b), 2.262 + zz), (x, t(.28, b), 2.292 + zz), (x, t(.58, b), 2.322 + zz), (x, t(.88, b), 2.346 + zz), (x, t(.975, b), 2.353 + zz), (x, t(1, b), 2.3595 + zz), (x, t(.975, b), 2.366 + zz), (x, t(.60, y1), 2.363 + zz), (x, t(.25, y1), 2.354 + zz), (x, y1 - .004, 2.349 + zz)])
    G_ = np.array(G_).transpose(1, 0, 2); m.grid(G_ if l < 2 else G_[[0, 3, 6, 10]], PAINT, BLK, out=np.tile([0, .90, 2.33], (11 if l < 2 else 4, 1)))
    # rear bumper with two guards, plate between them, pipes
    bumper(m, [(0, 2.428), (.35, 2.424), (.68, 2.408), (.80, 2.392), (.868, 2.362), (.910, 2.315), (.926, 2.262), (.928, 2.222)], [(-.045, .680, 0), (-.016, .6825, 0), (-.004, .677, 0), (0, .664, 0), (0, .640, 0), (-.003, .615, 0), (-.013, .597, 0), (-.026, .589, 0), (-.045, .588, 0)], 1)
    for s in (-1, 1):
        if l < 2: rows = [[(s * .262 + w * k * math.cos(t), y, z + .034 * k * math.sin(t)) for t in ys(0, pi, [9, 5][l])] for y, z, k, w in ((.655, 2.418, .8, .014), (.625, 2.424, 1, .017), (.57, 2.416, 1, .019), (.50, 2.386, 1, .021), (.45, 2.350, .95, .020), (.430, 2.330, .55, .014), (.424, 2.322, .1, .006))]; m.grid(np.array(rows), out=np.tile([s * .262, .55, 2.30], (7, 1)), **CH)
        x = s * .592; m.tube([(x, .338, 1.95), (x, .335, 2.10), (x, .332, 2.318)], .029, seg=[18, 8, 5][l], cap=False, **CH)
        if l < 2: m.tube([(x, .332, 2.316), (x, .336, 2.05)], .025, col=(.012, .011, .011), seg=[18, 8][l], cap=False, ro=.9)
    w = 2.392; m.quad([(-.152, .428, w), (.152, .428, w), (.152, .580, w), (-.152, .580, w)], PLATE, (.8, .8, .8), n=(0, 0, 1)); l < 2 and m.box((0, .502, w - .008), (.157, .082, .006), GEN, BLK, b=.003); l < 2 and m.box((0, .50, w - .06), (.12, .05, .05), GEN, BLK)
    # windscreen and rear window in bright frames, wipers
    for D, q, T_ in ((WSD, WSO, WSD), (BACK, BKO, GT)):
        g = Polygon(mir(q)).buffer(0); P2(D, g.buffer(-.010), GLASS, (.5, .5, .5), off=-.004, r=0, h=.22, eh=.12, ro=.03); P2(D, g.buffer(-.001).difference(g.buffer(-.013)), off=.0015, r=.003, depth=.012, h=.2, eh=.075, lod=1, **CH)
        if l == 2: P2(D, g.difference(g.buffer(-.02)), CHROME, (.4, .4, .41), off=.002, r=0, me=.9, ro=.3)
    if l < 2:
        for px, ax, dx in ((-.44, -.08, .20), (.12, .40, .20)):
            f = lambda x, y, o: WSD.lift([(x, y)], o)[0][0]; z = float(WSD([(px, .934)])[0, 2]) - .030; b = V(px, float(TOP([(px, z)])[0, 1]), z); m.rod(b, b + (0, .020, 0), .013, seg=[12, 6][l], **CH); m.tube([b + (0, .016, 0), f(px + (ax - px) * .5, .965, .030), f(ax, .975, .016)], [.0075, .006, .004], seg=[6, 4][l], **CH); m.tube([f(ax - dx, .985, .009), f(ax, .976, .012), f(ax + dx, .958, .009)], .0050, col=BLK, seg=[6, 4][l], ro=.6)
# ---------------------------------------------------------------- wheels: the five-spoke of the SS on red-line tyres
def wheel(m, c, i):
    l = m.l; s = np.sign(c[0]); hw, rr = .098, .186; seg = [32, 16, 9][l]; o = V(0, 0, 0); Rc = RT; h = Rc - rr; i0 = len(m.T); BKW = (.016, .016, .017); SV = dict(k=ALLOY, col=(.50, .50, .51), me=.75, ro=.26)
    pr = [(-hw * .78, rr), (-hw * .93, rr + .006), (-hw * 1.0, rr + h * .30), (-hw * 1.03, rr + h * .55), (-hw * .99, rr + h * .80), (-hw * .90, Rc - .008), (-hw * .80, Rc - .001), (0, Rc), (hw * .80, Rc - .001), (hw * .90, Rc - .008), (hw * .99, rr + h * .80), (hw * 1.03, rr + h * .55), (hw * 1.0, rr + h * .30), (hw * .93, rr + .006), (hw * .78, rr)]
    if l == 0:
        m.lathe(pr[:6], o, TYRE, BKW, seg, ro=.80); m.lathe(pr[5:10], o, GEN, (.015, .015, .016), seg, ro=.92); m.lathe(pr[9:], o, TYRE, BKW, seg, ro=.80)
        for x in (-.030, .030): m.lathe([(x - .0022, Rc + .0004), (x + .0022, Rc + .0004)], o, GEN, (.003, .003, .003), seg, ro=.95)
    else: m.lathe([pr[j] for j in ((0, 2, 4, 6, 8, 10, 12, 14) if l == 1 else (0, 3, 6, 8, 11, 14))], o, TYRE, BKW, seg, ro=.85)
    if l < 2:                                          # the red line
        f = lambda r: s * (np.interp(r, [rr + h * .30, rr + h * .55], [hw, hw * 1.03]) + .0028); ra, rb = rr + h * .33, rr + h * .395; m.lathe([(f(ra), ra), (f(rb), rb)], o, GEN, (.50, .018, .020), seg, ro=.55)
    xo = s * hw * .80; f = s * .016                    # deep bright trim ring, black well, spokes that rise to the hub
    m.lathe([(xo - s * .004, rr + .008), (xo + s * .006, rr + .004), (xo + s * .008, rr - .003), (xo + s * .002, rr - .010), (xo - s * .018, rr - .018), (f + s * .012, rr - .027), (f + s * .002, rr - .030)][::[1, 2, 6][l]], o, CHROME, (.62, .62, .64), seg, me=1, ro=.13)
    m.lathe([(f + s * .004, rr - .028), (f - s * .016, rr - .050), (f - s * .020, .080), (f - s * .004, .050), (f - s * .004, .001)][::[1, 1, 2][l]], o, GEN, (.016, .016, .017), seg, ro=.45); m.lathe([(-xo * .5, .02), (-xo * .5, rr - .004), (-xo, rr)], o, GEN, BLK, [18, 8, 5][l], ro=.95)
    for q in range(5):
        a = q / 5 * 2 * pi; e, t = V(0, math.cos(a), math.sin(a)), V(0, -math.sin(a), math.cos(a)); X = V(s, 0, 0); F0 = V(f, 0, 0); rows = []
        for r, w, u in ([(.030, .0150, .030), (.060, .0115, .027), (.095, .0088, .021), (.125, .0092, .015), (.145, .0130, .010), (.1565, .0215, .005)] if l == 0 else [(.030, .0160, .030), (.100, .0095, .019), (.156, .020, .005)]): rows.append([F0 + e * r + t * w * k + X * (u + d) for k, d in ((-1.35, -.026), (-1, -.0045), (-.62, 0), (0, .002), (.62, 0), (1, -.0045), (1.35, -.026))][::[1, 2, 3][l]])
        m.grid(np.array(rows), out=np.tile([-s * .3, 0, 0], (len(rows), 1)), **SV)
        if l == 0: b = a + pi / 5; p = V(f - s * .012, .0603 * math.cos(b), .0603 * math.sin(b)); m.rod(p, p + V(s * .024, 0, 0), .0098, seg=6, **CH)
    m.lathe([(f + s * .016, .046), (f + s * .030, .041), (f + s * .034, .036), (f + s * .062, .033), (f + s * .067, .030), (f + s * .067, .025)][::[1, 2, 5][l]], o, ALLOY, (.55, .55, .56), [18, 12, 6][l], me=.9, ro=.22); m.lathe([(f + s * .066, .0255), (f + s * .0665, .001)], o, GEN, BK, [18, 12, 6][l], ro=.3)
    if l == 0:
        D = Fn(lambda u, v: (f + s * .0675 + 0 * u, v, -s * u), (s, 0, 0)); [m.panel2(D, g, ALLOY, (.7, .7, .71), r=0, h=.05, eh=.05, me=.6, ro=.3) for g in ssb(0, -.0075, .0150, 1)]
        for j in range(8): a = j / 8 * 2 * pi; e = V(0, math.cos(a), math.sin(a)); m.rod(V(f + s * .037, 0, 0) + e * .0345, V(f + s * .060, 0, 0) + e * .0332, .0014, k=GEN, col=(.12, .12, .12), seg=3, cap=False)
    for j in range(i0, len(m.T)): t = m.T[j]; m.T[j] = (t[0] + c, t[1], t[2], *t[3:7], i + 1)
# ---------------------------------------------------------------- inside: black vinyl, a wood-grain strip along the dash
VIN, CARP, WOOD, DASH = (.020, .020, .021), (.012, .012, .013), (.115, .040, .016), (.016, .016, .017); IN_ = GEN | IN
def bucket(m, x, z, w=.245):
    l = m.l; o = dict(ro=.52); a = np.linspace(0, 2 * pi, [19, 12, 9][l]); se = lambda t, p: np.sign(t) * np.abs(t) ** (2 / p); m.box((x, .335, z), (w * .8, .045, .22), IN_, BK, ro=.8)
    f = lambda y, W, D, dz: [(x + W * se(math.cos(t), 3.4), y + .018 * math.cos(t) ** 2 - .012 * math.sin(t) * (math.sin(t) < 0), z + dz + D * se(math.sin(t), 2.8)) for t in a]; m.grid(np.array([f(.355, w * .93, .235, 0), f(.42, w, .255, 0), f(.468, w * .98, .250, -.002), f(.492, w * .88, .225, 0), f(.495, w * .5, .12, 0), f(.492, .01, .01, 0)]), IN_, VIN, closed=True, out=np.tile([x, .40, z], (6, 1)), **o)
    B = lambda u, k, d: [(x + W_(u) * k * se(math.cos(t), 3.2), .455 + .47 * u + 0 * t, z + .215 + .165 * u + d * se(math.sin(t), 2.4) * D_(u)) for t in a]; W_ = P1((0, w * .90), (.35, w * .98), (.7, w * .92), (.93, w * .68), (1, w * .52)); D_ = P1((0, .070), (.4, .068), (.8, .052), (1, .030)); m.grid(np.array([B(u, 1, 1) for u in ([0, .12, .3, .5, .7, .84, .94, 1] if l == 0 else [0, .4, .8, 1])]), IN_, VIN, closed=True, **o); m.fan(np.array(B(1, 1, 1))[:-1], (0, 1, .2), k=IN_, col=VIN, **o)
    h = [(z + .372, .985, .105, .050, 4, x), (z + .392, .990, .125, .066, 4, x), (z + .425, .992, .122, .066, 4, x), (z + .447, .990, .095, .050, 4, x)]; m.loft(h, IN_, VIN, **o); m.box((x, .925, z + .405), (.030, .030, .010), IN_, BK)
    if l == 0:                                         # pleats
        for u in np.arange(-.75, .76, .25): m.tube([V(x + u * w * .74, .488, z - .185), V(x + u * w * .78, .497, z), V(x + u * w * .74, .492, z + .150)], [.010, .014, .010], IN_, VIN, seg=4, ro=.5); m.tube([V(x + u * w * .74, .455 + .47 * q, z + .215 + .165 * q - D_(q) * .93) for q in (.10, .45, .80)], [.010, .014, .009], IN_, VIN, seg=4, ro=.5)
def inside(m):
    l = m.l
    if l == 2: m.box((0, .74, .55), (.66, .17, .90), GEN, BLK); [m.box((s * .36, .86, .60), (.20, .14, .05), GEN, BLK) for s in (-1, 1)]; return
    m.box((0, .262, .36), (.76, .012, .92), IN_, CARP, ro=.95); m.quad([(-.74, .26, -.50), (.74, .26, -.50), (.70, .85, -.53), (-.70, .85, -.53)], IN_, BK, n=(0, 0, 1), ro=.95); m.loft([(-.55, .30, .16, .13, 2.6), (.10, .29, .125, .10, 2.6), (1.0, .29, .115, .09, 2.6)], IN_, CARP, ro=.95)
    for s in (-1, 1): bucket(m, s * .365, .235)
    # rear bench, its back, the shelf under the glass
    m.box((0, .385, 1.03), (.55, .085, .23), IN_, VIN, b=.04, ro=.55); q = [[(x, y, z - .012 * math.cos(x * 7) ** 2) for x in ys(-.60, .60, [13, 5][l])] for y, z in ((.42, 1.17), (.47, 1.145), (.65, 1.20), (.84, 1.265), (.885, 1.30), (.89, 1.36))]; m.grid(np.array(q), IN_, VIN, out=np.tile([0, .6, 1.6], (6, 1)), ro=.55); m.quad([(-.70, .888, 1.33), (.70, .888, 1.33), (.60, .925, 1.66), (-.60, .925, 1.66)], IN_, DASH, n=(0, 1, 0), ro=.9)
    if l == 0: [m.tube([V(x, .478, .84), V(x, .482, 1.12)], .013, IN_, VIN, seg=4, ro=.5) for x in np.concatenate([np.arange(-.50, -.05, .11), np.arange(.06, .51, .11)])]; [m.tube([V(x, .52, 1.148), V(x, .83, 1.250)], .013, IN_, VIN, seg=4, ro=.5) for x in np.concatenate([np.arange(-.50, -.05, .11), np.arange(.06, .51, .11)])]
    # dash: a padded roll, a hooded nest of instruments, wood below
    m.loft([(-.565, .872, .62, .012, 6), (-.47, .895, .70, .022, 6), (-.37, .912, .735, .040, 6), (-.315, .895, .735, .040, 6), (-.300, .880, .73, .026, 6)], IN_, DASH, ro=.6); m.box((0, .765, -.39), (.735, .105, .070), IN_, DASH, b=.012, ro=.6); m.box((.40, .765, -.316), (.31, .028, .004), IN_, WOOD, ro=.35); m.box((-.40, .672, -.316), (.30, .018, .004), IN_, WOOD, ro=.35)
    # console with the lever
    m.box((0, .405, -.02), (.095, .060, .34), IN_, DASH, b=.02, ro=.55); m.box((0, .467, -.08), (.075, .003, .22), IN_, WOOD, ro=.35); m.rod((0, .46, -.10), (0, .64, -.07), .007, k=CHROME | IN, col=(.5, .5, .52), me=.9, ro=.2); m.rod((0, .635, -.071), (0, .678, -.064), .021, k=IN_, col=BK, ro=.25)
    c, t = V(-.365, .875, -.105), .40; X, U, ax = V(1, 0, 0), V(0, math.cos(t), -math.sin(t)), V(0, math.sin(t), math.cos(t)); R = .193
    m.rod(c - ax * .02, c - ax * .24, .028, k=IN_, col=BK); m.tube([c + R * (X * math.cos(a) + U * math.sin(a)) for a in np.linspace(0, 2 * pi, [33, 15][l])], .0125, IN_, BK, seg=[8, 5][l], cap=False, ro=.30)
    for s in (-1, 1): m.tube([c - ax * .012, c + X * s * .10 + U * -.006 - ax * .006, c + X * s * .188 - U * .035], [.030, .022, .014], IN_, WOOD if l == 0 else BK, seg=6, ro=.3)
    if l: return
    for x, w in ((-.545, .085), (-.365, .055), (-.200, .070)):
        q = rnd(rect(x - w, .712, x + w, .845), .014).simplify(.0015); D = Fn(lambda u, v: (u, v, -.3185 - .02 * (v - .78)), (0, 0, 1)); m.panel2(D, q.difference(q.buffer(-.006)), CHROME | IN, (.6, .6, .62), off=.005, r=.0015, depth=.006, h=.05, eh=.04, me=1, ro=.15); m.panel2(D, q.buffer(-.005), IN_, (.006, .006, .007), off=.001, r=0, h=.1, ro=.3)
        r = min(w, .058) - .008; m.panel2(D, Point(x, .775).buffer(r).difference(Point(x, .775).buffer(r - .005)), IN_, (.45, .45, .46), off=.003, r=0, h=.05, ro=.4); m.box((x, .775 + r * .3, -.313), (.0018, r * .42, .001), IN_, (.75, .10, .03), ro=.4)
    for x in (-.665, .665): m.box((x, .775, -.316), (.032, .062, .004), CHROME | IN, (.5, .5, .52), me=1, ro=.2); [m.box((x, .725 + j * .0165, -.310), (.026, .0045, .004), IN_, BK, ro=.6) for j in range(5)]
    m.box((.02, .735, -.314), (.085, .024, .004), IN_, BK, ro=.25); [m.rod((x, .735, -.312), (x, .735, -.298), .010, k=CHROME | IN, col=(.5, .5, .52), me=.9, ro=.2) for x in (-.085, .125)]; m.box((.02, .738, -.309), (.050, .009, .001), IN_, (.30, .32, .30), ro=.3)
    for x in (-.10, .10, .23, .36): 0
    m.tube([(.30, .815, -.318), (.31, .818, -.296), (.50, .818, -.296), (.51, .815, -.318)], .008, CHROME | IN, (.5, .5, .52), round_=.01, me=.9, ro=.2)
    [m.box((x, .37, -.46), (.032, .024, .006), IN_, BK, rot=np.array([[1, 0, 0], [0, .8, .6], [0, -.6, .8]]), ro=.7) for x in (-.50, -.38)]; m.box((-.255, .36, -.46), (.022, .055, .006), IN_, BK, rot=np.array([[1, 0, 0], [0, .8, .6], [0, -.6, .8]]), ro=.7)
    m.box((0, 1.195, -.245), (.105, .026, .010), CHROME, (.55, .55, .57), b=.008, me=1, ro=.18); m.rod((0, 1.215, -.25), (0, 1.262, -.235), .005, **CH); [m.box((s * .33, 1.226, -.150), (.18, .006, .058), IN_, VIN, b=.004, rot=np.array([[1, 0, 0], [0, .97, .24], [0, -.24, .97]]), ro=.8) for s in (-1, 1)]
def lining(m):                                         # door cards, pillars, headliner: one side
    l = m.l
    if l == 2: return
    P2 = m.panel2; k = dict(r=0, depth=0, ro=.55); zy = lambda D, p: Polygon(sy(D, dense(p, .08)))
    P2(SIDE, zy(SIDE, [(-.60, .28), (-.60, .80), (-.455, .895), (.95, .895), (1.35, .80), (1.35, .70), (.93, .30)]).buffer(0).difference(WELL.buffer(.02)), IN_, VIN, off=-.060, h=.16, **k)
    e = O['drip']; g = Polygon([*e, *sy(FULL, [(-.52, .93)]), *O['ws'][np.argmax(WSO[:, 0]) + 1:], (float(O['ws'][-1][0]), O['ws'][-1][1]), *FULL.inv(HT(np.stack([ys(0, 0, 9), ys(-.25, 1.14, 9)], 1))), *FULL.inv(GT(BKO)), *sy(FULL, [(1.62, .985), (1.10, .975)])]).buffer(0); P2(FULL, g, IN_, (.030, .030, .031), off=-.026, h=.16, r=0, depth=0, ro=.9)
    if l: return
    li = lambda p, r, c=CH: m.tube(SIDE.lift(sy(SIDE, dense(p, .05)), -.057)[0], r, CHROME | IN, c['col'], seg=5, me=1, ro=.2); li([(-.50, .745), (.30, .745), (.44, .840)], .004); li([(-.52, .40), (.60, .40)], .004); a = SIDE.lift(sy(SIDE, [(-.18, .80), (.04, .80)]), -.060)[0]; m.tube([a[0], a[0] - (.035, 0, -.02), a[1] - (.035, 0, .02), a[1]], .010, IN_, BK, seg=6, round_=.02, ro=.45); b = SIDE.lift(sy(SIDE, [(-.30, .66)]), -.06)[0][0]; m.rod(b, b - (.03, 0, 0), .014, k=CHROME | IN, col=(.5, .5, .52), me=.9, ro=.2, seg=9); m.rod(b - (.026, 0, 0), b - (.034, .07, -.03), .006, k=CHROME | IN, col=(.5, .5, .52), me=.9, ro=.2, seg=6)
def under(m):
    l = m.l; b = lambda c, h, **o: m.box(c, h, GEN, BLK, ro=.9, **o); b((0, .262, .0), (.56, .018, .95)); b((0, .43, 1.48), (.56, .03, .66)); b((0, .42, -1.45), (.56, .03, .55)); m.rod((-.70, RT, ZW), (.70, RT, ZW), .038, col=BLK, seg=[10, 6, 4][l]); b((0, .335, -1.80), (.54, .02, .14)); b((0, .60, -2.02), (.60, .10, .012))
    b((0, .72, 2.22), (.72, .10, .010))
    if l: return
    m.lathe([(-.12, .03), (-.08, .10), (.05, .125), (.12, .06), (.15, .03)], V(0, RT, ZW), GEN, BLK, 16, ro=.7); m.rod((0, .33, ZW - .1), (0, .30, -.35), .030, col=BLK); b((0, .275, -.62), (.15, .07, .36), b=.03); b((0, .255, -1.32), (.13, .06, .26), b=.03); m.rod((-.66, .27, -ZW), (.66, .27, -ZW), .024, col=BLK); b((0, .30, -ZW), (.40, .045, .07), b=.02); b((0, .345, 1.86), (.42, .07, .20), b=.03); PIPE = dict(col=(.16, .15, .14), me=.5, ro=.5)
    for s in (-1, 1): m.tube([(s * .30, .30, -1.2), (s * .24, .235, -.7), (s * .22, .225, .5), (s * .30, .26, .95), (s * .44, .43, 1.36), (s * .50, .40, 1.62), (s * .58, .345, 1.82), (s * .592, .338, 1.97)], .026, seg=6, **PIPE); m.loft([(.35, .235, .085, .050, 2.6, s * .22), (.80, .240, .085, .050, 2.6, s * .24)], **PIPE); b((s * .50, .36, ZW), (.030, .010, .62)); m.rod((s * .58, .31, -ZW + .03), (s * .52, .62, -ZW + .04), .026, col=(.10, .10, .11)); b((s * .44, .30, -1.45), (.035, .045, .48))
WHEELS = [(-.752, -ZW), (.752, -ZW), (-.752, ZW), (.752, ZW)]; EYE = [-.365, 1.085, .215]
def camaro69(l):
    m = Mesh(l)
    for m.flip in (False, True): side(m); lining(m)
    m.flip = False; centre(m); inside(m); under(m)
    for i, (x, z) in enumerate(WHEELS): wheel(m, V(x, RT, z), i)
    return m
if __name__ == '__main__':
    sg = (-1, 1); write('camaro69', camaro69, dict(wheels=[[x, RT, z, RT, .20] for x, z in WHEELS], ground=[.92, -2.32, 2.43], ws=[-.600, .960, -.300, 1.255, .600], eye=EYE, mir=[[s * .915, .985, -.2370, .058, .038] for s in sg], lamp=dict(h=[[s * LX, LY, -2.12, .09] for s in sg], t=[[s * .56, .765, 2.37, .06] for s in sg], r=[[s * .567, .776, 2.37, .03] for s in sg])))
