"""Dodge Viper SRT10 coupe of 2008, modelled here from scratch: python build_viper.py -> apps/hanover/cars/viper.bin
Shape: thirty points marked in seven photographs, cameras and points of a mirror-symmetric car solved together, held by the published wheelbase (98.8 in), length (175.6 in) and tyre sizes; then the numbers in K (and nothing else) were
fitted so that the outline of the hull touches the outline of the car in every photograph.  Panels, levels of detail and the file come from build_fj.py, the ways to shoot rays round a coupe from build_camaro69.py.
Frame: nose -z, x right, y up, metres, origin on the ground midway between the axles.  The right half is built and mirrored."""
import sys
from build_camaro69 import *
from build_camaro69 import P1, Fn, Mesh, write, Shell, Fold
ZW, RF, RR = 1.255, .325, .345; G = .0026
K = dict(
    XM=[(-2.0, .854), (-1.6, .863), (-1.25, .889), (-.8, .874), (-.3, .864), (.3, .877), (.75, .916), (1.1, .953), (1.4, .960), (1.75, .942), (2.05, .896), (2.35, .851)],      # half width at its widest
    YM=[(-1.6, .547), (-1.0, .574), (-.3, .661), (.4, .676), (1.0, .600), (1.6, .600), (2.2, .576)],                # and how high that is
    TU=[(-1.8, .050), (-1.0, .045), (-.3, .040), (.6, .033), (1.3, .039), (2.2, .057)],                             # how far the foot of the side is tucked in
    HC=[(-2.05, .501), (-1.95, .585), (-1.75, .676), (-1.5, .762), (-1.2, .840), (-.9, .872), (-.45, .892)],        # hood, middle
    HL=[(-2.05, .502), (-1.95, .586), (-1.75, .684), (-1.5, .758), (-1.2, .790), (-.9, .806), (-.45, .815)],        # hood beside the bulge, x .45
    FC=[(-2.05, .463), (-1.9, .573), (-1.75, .668), (-1.6, .728), (-1.43, .775), (-1.25, .802), (-1.0, .810), (-.5, .818), (0, .827), (.5, .844), (.85, .885), (1.1, .930), (1.35, .958), (1.6, .966), (1.9, .961), (2.2, .960)],       # crest of fender and quarter
    DK=[(1.3, .990), (1.6, .977), (1.9, .963), (2.05, .964), (2.15, .977), (2.25, .995)],                           # lid, middle
    NZ=[(0, -2.113), (.25, -2.079), (.49, -2.012), (.69, -1.877), (.82, -1.700), (.90, -1.521)],                    # nose in plan
    NY=[(.12, .268), (.16, .122), (.20, .041), (.235, -.010), (.30, -.030), (.46, -.019), (.52, .007), (.70, .167)],        # and seen from the side, relative to it
    TZ=[(.26, 2.120), (.38, 2.225), (.48, 2.288), (.56, 2.321), (.62, 2.316), (.66, 2.275), (.70, 2.228), (.80, 2.238), (.90, 2.246), (1.0, 2.250)],         # tail from the side
    TX=[(0, 0), (.3, .022), (.6, .085), (.8, .190), (.93, .347)],                                                   # and in plan
    RC=[(-.42, .886), (-.15, 1.036), (.02, 1.127), (.19, 1.177), (.45, 1.201), (.65, 1.212), (.90, 1.213), (1.05, 1.186), (1.3, 1.110), (1.55, 1.024), (1.75, .935), (2.0, .820), (2.12, .740), (2.25, .600)],       # roof and rear glass, middle
    XG=[(-.4, .716), (0, .707), (.5, .704), (.85, .698), (1.1, .678), (1.35, .635), (1.6, .564), (1.85, .462)],     # greenhouse at the belt
    WS=[-.344, 1.607, .470, .559, -.020, .037], R=[.112, .084], SH=[1.005, .217, .011, .035])      # windscreen: foot, slope, wrap; lean of the sides, their curve; drop of the roof
def setup(k):
    f = lambda n: P1(*k[n]); g = globals(); [g.__setitem__(n, f(n)) for n in ('XM', 'YM', 'TU', 'HC', 'HL', 'FC', 'DK', 'NZ', 'NY', 'TZ', 'TX', 'RC', 'XG')]; g['WS'] = k['WS']; g['RS'] = k['R']; g['SH'] = k['SH']
setup(K); XC_ = .68; FLOOR = P1((-2.2, .205), (-2.05, .165), (-1.9, .138), (-1.6, .128), (-.8, .138), (.85, .155), (1.65, .218), (1.85, .240), (2.05, .262), (2.25, .34))
def sideX(z, y): c = XM(z); d = y - YM(z); return np.where(d < 0, c - TU(z) * np.abs(d / .42) ** 1.8, c - (SH[2] + (SH[3] - SH[2]) * sst(-.5, .6, z)) * np.clip(d / .20, 0, 3) ** 2.2)
BW = P1((-2.1, .13), (-1.75, .16), (-1.3, .20), (-.45, .27))
def topY(x, z):
    a = np.abs(x); w = BW(z); hc, hl, fc = HC(z), HL(z), FC(z); hood = hc - .012 * (a / w).clip(0, 1) ** 2; t = sst(w, w + .12 + .16 * sst(-1.60, -1.88, z), a); hood = hood * (1 - t) + (hl + (hc - hl) * 0) * t; hood = np.where(a > .40, hl + (fc - hl) * sst(.40, XC_ - .02, a), hood)
    lid = DK(z) + (fc - DK(z)) * (a / XC_).clip(0, 1) ** 2.4; k = sst(-.2, .6, z); y = np.where(a < XC_, hood * (1 - k) + lid * k, fc); return y - (SH[0] + (SH[1] - SH[0]) * k) * np.clip(a - XC_, 0, 1) ** 2
def front(p): return NZ(np.abs(p[:, 0])) + NY(p[:, 1]) - p[:, 2]
def rear(p): return p[:, 2] - TZ(p[:, 1]) + TX(np.abs(p[:, 0]))
def body(p):
    x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]; r = RS[0] + (RS[1] - RS[0]) * sst(-.5, .5, z); b = smax((x - sideX(z, y)) / 1.03, (y - topY(x, z)) / (1 + .12 * sst(-1.3, -1.9, z)), r); b = smax(b, front(p) / 1.25, .07); return np.maximum(smax(b, rear(p) / 1.12, .03), FLOOR(z) - y)
def wsz(x, y): return WS[0] + WS[1] * (y - .885) + WS[2] * (np.abs(x) / .70) ** 2.1
def gside(z, y): d = y - .84; return XG(z) - WS[3] * d - WS[4] * np.clip(d, 0, 1) ** 2 * 4
def roofY(x, z): a = np.abs(x); return RC(z) - WS[5] * (a / .5) ** 2.6 + .010 * sst(0, .20, a) * sst(1.2, .8, z) * sst(0, .3, z)
def green(p): x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]; g = smax((x - gside(z, y)) / 1.14, (y - roofY(x, z)) / (1 + .05 * sst(.9, 1.2, z)), .085); g = smax(g, (wsz(x, y) - z) / 2.04, .03); return np.maximum(g, .75 - y)
def hull(p): return smin(body(p), green(p), .03 + .05 * sst(.5, 1.1, p[:, 2]))
# ---------------------------------------------------------------- what is pressed into the hull: the hollow side below the cut, louvres and scoop of the hood, the niche of the plate
CUT = P1((-.997, .613), (-.891, .622), (-.706, .638), (-.468, .656), (-.061, .694), (.135, .709), (.421, .730), (.696, .752)); CUTL = P1((-.70, .600), (-.447, .628), (-.309, .646), (-.061, .672), (.135, .694), (.315, .718), (.527, .740), (.696, .752))
def inset(z, y): return .080 * sst(.70, -.22, z) ** 1.15 * (1 - .62 * sst(.50, .315, y))
def low(p): q = np.array(p, float); q[:, 0] = np.abs(q[:, 0]) + inset(q[:, 2], q[:, 1]); return body(q)
LV = [(-1.660, -1.592, .250, .490), (-1.432, -1.368, .262, .545), (-1.204, -1.150, .275, .590)]; LW = .040           # louvres: front edge at the inner and the outer end, from x to x
def slot(i, x): a, b, x0, x1 = LV[i]; return a + (b - a) * (np.abs(x) - x0) / (x1 - x0)
def dip(x, z):
    a = np.abs(x); d = 0 * z
    for i, (_, _, x0, x1) in enumerate(LV): t = z - slot(i, x); d = np.maximum(d, .0165 * sst(-.150, -.004, t) * sst(.004, -.0005, t) * sst(x0 - .012, x0 + .002, a) * sst(x1 + .012, x1 - .002, a))
    t = z + 1.790 + .010 * (a / .1) ** 2; return np.maximum(d, .016 * sst(-.16, -.004, t) * sst(.004, -.0005, t) * sst(.128, .100, a)) - .012 * sst(-1.72, -1.69, z) * sst(-1.30, -1.60, z) * sst(.135, .085, a)
def hood(p): q = np.array(p, float); q[:, 1] = q[:, 1] + dip(q[:, 0], q[:, 2]); return body(q)
def tail(p): q = np.array(p, float); x = np.abs(q[:, 0]); q[:, 2] = q[:, 2] + .020 * sst(.290, .235, x) * sst(.640, .665, q[:, 1]) * sst(.850, .825, q[:, 1]); return hull(q)
class VS(Shell): x0, yk, zf, zb, R, S = .40, .54, -1.66, 1.86, .50, .50
SIDE, FULL, LOWS, GRN = VS(body), VS(hull), VS(low), VS(green); GRN.x0 = .30; TOP, HD, HT, GT = Top(body, .50), Top(hood, .45), Top(hull, .50), Top(green, .80); FR, RE, REP, WSD = End(body, -1, -1.5), End(hull, 1, 1.75), End(tail, 1, 1.75), End(green, -1, .30)
# ---------------------------------------------------------------- lines on the body
AF = spline([(-1.622, .10), (-1.632, .271), (-1.609, .419), (-1.545, .558), (-1.463, .635), (-1.365, .676), (-1.241, .688), (-1.125, .667), (-1.035, .622), (-.954, .550), (-.892, .444), (-.855, .317), (-.838, .10)], 40)
AR = spline([(.849, .10), (.854, .389), (.882, .516), (.945, .632), (1.033, .701), (1.138, .734), (1.255, .743), (1.371, .730), (1.477, .688), (1.566, .615), (1.626, .509), (1.649, .393), (1.645, .10)], 40)
WELL = unary_union([Polygon([*a, (a[-1][0], .05), (a[0][0], .05)]) for a in (AF, AR)])
sp3 = lambda D, p, n=24: D.inv(spline(p, n)); BLADE = spline([(-.706, .638), (-.637, .567), (-.541, .472), (-.445, .388), (-.360, .325), (-.265, .299), (-.059, .299), (.042, .309), (.317, .329), (.60, .345)], 44); INN = [(-.600, .606), (-.500, .520), (-.415, .430), (-.352, .352)]
DF = P1((.300, -.312), (.375, -.325), (.502, -.333), (.624, -.306), (.681, -.180), (.770, -.133), (.800, -.108), (.831, -.060)); DR = P1((.338, .735), (.363, .741), (.549, .820), (.730, .883), (.816, .912), (.866, .917)); BX = lambda z: XG(z) + .020
HS_ = spline([(.448, -1.915), (.462, -1.840), (.490, -1.745), (.530, -1.650), (.600, -1.420), (.650, -1.200), (.668, -1.050), (.676, -.77), (.690, -.45), (.696, -.32), (.694, -.215), (.678, -.130), (.648, -.082)], 44); HR_ = P1((0, -.378), (.1, -.369), (.2, -.352), (.3, -.323), (.4, -.283), (.5, -.217), (.56, -.166), (.61, -.115), (.648, -.082)); HF = P1((0, -1.945), (.25, -1.941), (.448, -1.918))
LAMP = [(.424, .535, -1.985), (.470, .527, -1.985), (.560, .526, -1.945), (.685, .536, -1.862), (.780, .546, -1.735), (.815, .552, -1.672), (.817, .580, -1.648), (.802, .630, -1.628), (.777, .670, -1.612), (.742, .688, -1.625), (.685, .679, -1.697), (.602, .648, -1.787), (.518, .607, -1.872), (.448, .562, -1.955)]
WSO = spline([(0, .900), (.25, .889), (.40, .862), (.50, .848), (.594, .842), (.624, .846), (.633, .866), (.612, .915), (.582, .975), (.552, 1.030), (.528, 1.066), (.498, 1.091), (.430, 1.110), (.25, 1.126), (0, 1.133)], 54)
DRIP = spline([(.012, .842), (.058, .885), (.135, .960), (.245, 1.040), (.365, 1.088), (.540, 1.113), (.700, 1.110), (.795, 1.083), (.850, 1.030), (.866, .965), (.856, .905), (.820, .872)], 46)
BKO = spline([(0, 1.058), (.25, 1.060), (.42, 1.068), (.505, 1.085), (.560, 1.125), (.615, 1.215), (.690, 1.335), (.755, 1.420), (.768, 1.455), (.755, 1.500), (.690, 1.610), (.580, 1.730), (.430, 1.835), (.220, 1.905), (0, 1.930)], 60)
LSEAM = spline([(.768, 1.455), (.800, 1.480), (.822, 1.540), (.832, 1.650), (.833, 1.760), (.824, 1.870), (.803, 1.960), (.772, 2.022), (.735, 2.075), (.702, 2.125)], 30)       # from the corner of the glass along the crest to the tail
LE = spline([(.690, .955), (.684, .900), (.664, .800), (.636, .715), (.606, .664), (.560, .647), (.40, .637), (0, .628)], 34)                                                  # lid from behind
QE = spline([(.772, .933, 2.022), (.812, .908, 1.985), (.849, .871, 1.943), (.888, .810, 1.898), (.910, .740, 1.866), (.926, .637, 1.837), (.930, .540, 1.815), (.926, .449, 1.800)], 26)
RS_ = spline([(.940, .408, 1.640), (.934, .430, 1.730), (.924, .446, 1.800), (.850, .462, 2.020), (.768, .466, 2.110), (.735, .460, 2.150)], 22)
TL = [(.911, .742, 1.868), (.905, .782, 1.880), (.886, .822, 1.905), (.850, .848, 1.965), (.800, .856, 2.030), (.765, .850, 2.070), (.728, .838, 2.100), (.704, .806, 2.120), (.696, .762, 2.126), (.704, .744, 2.120), (.735, .738, 2.095), (.800, .734, 2.030), (.870, .730, 1.945), (.905, .730, 1.882)]
RV = [(.916, .690, 1.858), (.906, .703, 1.880), (.800, .709, 2.030), (.682, .710, 2.128), (.668, .696, 2.140), (.680, .682, 2.132), (.800, .676, 2.030), (.900, .668, 1.900), (.918, .674, 1.858)]
def smooth(D, p, h=.012, r=.012): q = Polygon(D.inv(np.array([*p, p[0]], float)[:-1])); return rnd(shapely.segmentize(q, h), r, 5).simplify(.0008)
LAMP = [tuple(np.array(p) * k + np.array([.655, .592, -1.800]) * (1 - k)) for k in (.92,) for p in LAMP]; LMP = smooth(SIDE, LAMP); TLP, RVP = smooth(FULL, TL, r=.018), smooth(FULL, RV, r=.010); FOG = Polygon(xy(SIDE, [(.695 + .076 * math.cos(t), .368 + .088 * math.sin(t)) for t in np.linspace(0, 2 * pi, 40)], FR)).buffer(0)
MO = spline([(0, .4335), (.25, .432), (.42, .425), (.478, .408), (.520, .366), (.536, .310), (.524, .256), (.492, .233), (.40, .222), (.20, .209), (0, .204)], 44)
lowy = P1((-2.6, .165), (-2.2, .150), (-1.95, .140), (-1.62, .134), (-.84, .144), (.85, .162), (1.64, .226), (1.90, .256), (2.10, .285), (2.6, .300))
def outlines():
    o = {}; uc = SIDE.end(0, -1); ue = SIDE.end(0, 1)
    lt = sp3(SIDE, LAMP[5:] + LAMP[:1], 40); lb = sp3(SIDE, LAMP[:6], 24); seam = SIDE.inv(TOP([(x, float(HF(x))) for x in ys(0, .440, 14)])); holes = [Polygon(xy(SIDE, MO, FR)), FOG]; holes[0] = Polygon([*xy(SIDE, MO, FR), (uc, .3)]).buffer(0); a_ = sy(SIDE, [(-1.550, .5655)])
    o['fascia'] = Polygon([*(seam - [0, G]), *lb, *(a_ - [0, G]), (-1.60, .40), (-1.62, .10), *[(u, float(lowy(u))) for u in ys(-1.625, uc, 34)]]).buffer(0).difference(WELL).difference(LMP.buffer(.0035)).difference(unary_union(holes))
    hs = xz(SIDE, HS_, TOP); top = [*hs, *SIDE.inv(TOP([(.652, -.058), (.662, -.030), (.690, -.024), (.716, -.034)]))]
    o['fender'] = Polygon([*(a_ + [0, G]), *lt[::1], *(top + np.where(np.arange(len(top))[:, None] < 40, [0, -G], [0, 0])), *sy(SIDE, [(float(DF(t)) - G, t) for t in ys(.816, .682, 14)]), *sy(SIDE, [(z, float(CUT(z))) for z in ys(-.180 - G, -.997, 28)])]).buffer(0).difference(WELL).difference(LMP.buffer(.0035))
    o['blade'] = Polygon([*sy(SIDE, [(z, float(CUT(z)) - G * 2) for z in ys(-1.0, -.708, 10)]), *sy(SIDE, BLADE), (.60, .345), (.86, .357), (.86, .162), (-.84, .144), (-1.0, .30)]).buffer(0).difference(WELL)
    o['doorT'] = xz(FULL, [*[(float(BX(z)), z) for z in ys(-.045, .790, 26)], (.728, .838), (.755, .876), (.795, .908)], TOP)
    o['door'] = Polygon([*sy(SIDE, [(float(DF(t)) + G, t) for t in ys(.682, .816, 14)]), *o['doorT'], *sy(SIDE, [(float(DR(t)) - G, t) for t in ys(.862, .757, 12)]), *sy(SIDE, [(z, float(CUT(z))) for z in ys(.696, -.180 + G, 34)])]).buffer(0)
    o['doorL'] = Polygon([*sy(LOWS, [(float(DF(t)) + G, t) for t in ys(.302, .645, 22)]), *sy(LOWS, [(z, float(CUTL(z))) for z in ys(-.309 + G, .696, 34)]), *sy(LOWS, [(float(DR(t)) - G, t) for t in ys(.752, .352, 22)]), *[(z, y + G) for z, y in zip(ys(.735, -.20, 24), np.interp(ys(.735, -.20, 24), [-.265, -.059, .042, .317, .60, .86], [.299, .299, .309, .329, .345, .357]))]]).buffer(0)
    o['inner'] = Polygon([*sy(LOWS, spline(INN, 14)), *sy(LOWS, [(float(DF(t)) - G, t) for t in ys(.318, .640, 18)]), *sy(LOWS, [(z, float(CUTL(z))) for z in ys(-.309, -.600, 10)])]).buffer(0)
    belt = o['doorT']; drip = sy(FULL, DRIP); ws = FULL.inv(WSD(WSO)); i0 = int(np.argmax(WSO[:, 0])); bk = FULL.inv(HT(BKO)); zt = float(WSD([(0, 1.133)])[0, 2]); c1 = FULL.inv(HT(np.stack([ys(0, 0, 40), ys(zt, 1.058, 40)], 1))); ib = int(np.argmax(BKO[:, 0]))
    o['quarter'] = Polygon([*sy(FULL, [(float(DR(t)) + G, t) for t in ys(.352, .862, 26)]), *(o['doorT'][-5:] + [G * 1.5, G])[::-1], *drip[:-3][::-1], *FULL.inv(TOP([(.712, -.006), (.690, -.018), (.655, -.022)])), *ws[i0 - 3:], *c1[1:], *bk[1:ib], *(FULL.inv(HT(LSEAM[LSEAM[:, 1] <= 2.02])) - [0, G]), *(FULL.inv(QE)), (1.80, .449), *sy(FULL, [(1.72, .428), (1.60, .408)]), (1.30, .45), (.90, .357)]).buffer(0).difference(WELL)
    o['copen'] = unary_union([LineString(c1), LineString(drip), LineString(ws), LineString(bk)]); o['drip'] = drip; o['ws'] = ws
    q = FULL.inv(QE); le = FULL.inv(REP(LE)); ls = FULL.inv(HT(LSEAM[LSEAM[:, 1] >= 2.02])); rs = FULL.inv(RS_)
    o['bump'] = Polygon([*(q[::-1] + [G * 2, 0]), *(ls - [0, 0] + [G * .5, 0]), *(le[1:-1] - [G * 1.5, 0]), (ue, le[-1][1]), (ue, .470), *[(ue - x, .470 - .012 * (x / .74) ** 4) for x in ys(.05, .70, 12)], *(rs[::-1][:-7] + [0, G])]).buffer(0)
    o['skirt'] = Polygon([*(rs - [0, G]), *xy(FULL, [(.752, .400), (.768, .345), (.775, .272)], RE), *[(u, float(lowy(u))) for u in ys(2.20, 1.62, 14)], (1.62, .400)]).buffer(0).difference(WELL)
    o['diff'] = Polygon([(ue, .466), *[(ue - x, .466 - .012 * (x / .74) ** 4) for x in ys(.05, .70, 12)], *xy(FULL, [(.735, .452), (.748, .400), (.764, .345), (.771, .276)], RE), *[(ue - x, .292 - .016 * (x / .77) ** 2) for x in ys(.74, 0, 12)]]).buffer(0)
    o['hood'] = [*[(x, float(HF(x)) + G) for x in ys(0, .444, 12)], *(HS_ + [-G, 0]), *[(x, float(HR_(x))) for x in ys(.636, 0, 20)]]; return o
O = outlines(); FX = [(u, v) for u in np.r_[np.arange(SIDE.end(0, -1) + .001, -1.62, .062)] for v in np.r_[np.arange(.165, .50, .062), .505, .525, .542, .558, .572, .588, .604]]; ER = dict(r=.0032, depth=.016)
BAND = {d: np.concatenate([sy(SIDE, np.stack([u, np.full(len(u), t)], 1)) for t in (.60, .72, .76, .79, .81, .83, .86, .90) for u in [np.arange(-1.9, 2.0, h)]]) for d, h in ((0, .055), (1, .16))}
def well(m, A, z0, r_):                                # the dark inside of a wheel house, its turned-in lip in the body colour
    l = m.l; a = A[(A[:, 1] > .17)][::[1, 2, 5][l]]; x = SIDE(sy(SIDE, a))[:, 0]; n = len(a); r = lambda d, t=0.: np.stack([np.broadcast_to(d, (n,)), a[:, 1] + t, a[:, 0] + (a[:, 0] - z0) * t], 1); D_ = (.010, .010, .011)
    if l < 2: rowgrid(m, [r(x - .001), r(x - .004, -.001), r(x - .022, .0005)], PAINT, BLK, c=(.8, 9, z0))
    q = [r(x - .010, .002), r(x - .06, .02), r(.52, .03)]; rowgrid(m, q, GEN, D_, c=(.8, 9, z0), ro=.95); w = q[-1]; p = V(.52, .42, z0); m.tri(np.stack([np.repeat(p[None], n - 1, 0), w[:-1], w[1:]], 1), np.tile([1., 0, 0], (n - 1, 3, 1)), np.zeros((n - 1, 3, 2)), GEN, D_, ro=.95); m.quad([p, w[0], (.52, .18, z0), w[-1]], GEN, D_, n=(1, 0, 0), ro=.95)
def strip(m, a, b, n, k=PAINT, col=BLK, rows=2, **o):  # a surface between two lines of points, its normal towards n
    a, b = np.asarray(a), np.asarray(b); g = np.array([a + (b - a) * t for t in np.linspace(0, 1, rows)]); m.grid(g, k, col, out=g.mean((0, 1)) - np.asarray(n, float) * 9, **o) if 0 else [m.quad([g[i, j], g[i, j + 1], g[i + 1, j + 1], g[i + 1, j]], k, col, n=n, **o) for i in range(rows - 1) for j in range(len(a) - 1)]
def side(m):
    l = m.l; P2 = m.panel2; ex = BAND.get(l); K = dict(h=[.062, .060, .06][l], eh=[.044, .040, .028][l], extra=ex, **ER); s_ = -1 if m.flip else 1
    P2(SIDE, O['fascia'], open_=LineString([(SIDE.end(0, -1), 0), (SIDE.end(0, -1), 2)]), **{**K, 'h': [9, .060, .06][l], 'extra': FX if l == 0 else None})
    P2(SIDE, O['fender'], **{**K, 'h': [.050, .050, .05][l]}); P2(SIDE, O['blade'], **{**K, 'r': .006, 'depth': .034}); P2(FULL, O['door'], open_=LineString(O['doorT'][:-3]), **K); P2(LOWS, O['doorL'], **{**K, 'extra': None}); P2(FULL, O['quarter'], open_=O['copen'], **{**K, 'h': [.056, .040, .06][l], 'eh': [.042, .036, .028][l]})
    well(m, AF, -ZW, RF); well(m, AR, ZW, RR)
    if l < 2:                                          # the ledge over the hollow, its wall at the front, the black grid of the outlet with its fins
        zz = ys(-.690, .690, [40, 14][l]); a = SIDE.lift(sy(SIDE, [(z, float(CUT(z))) for z in zz]), -.004)[0]; b = LOWS(sy(LOWS, [(z, float(CUTL(z)) - .002) for z in zz])); strip(m, a, b, (.15, -1, 0), GEN, (.012, .010, .010), ro=.85); P2(LOWS, O['inner'], **{**K, 'extra': None})
        dk = Polygon([*sy(LOWS, BLADE[:30] + [-.03, 0]), *sy(LOWS, [(float(DF(t)) + .03, t) for t in ys(.31, .66, 9)])]).buffer(0); P2(LOWS, dk, GEN, (.007, .007, .008), off=-.055, r=0, h=.08, eh=.05, ro=.9)
        e = SIDE.lift(sy(SIDE, BLADE[:34:[1, 3][l]]), -.034)[0]; f = LOWS.lift(sy(LOWS, BLADE[:34:[1, 3][l]]), -.056)[0]; strip(m, e, f, (.2, 0, 1), GEN, (.012, .012, .013), ro=.8)
        if l == 0:
            for y in (.565, .490, .415): z = float(np.interp(-y, -BLADE[:, 1], BLADE[:, 0])); q = LOWS.lift(sy(LOWS, [(z - .01, y + .004), (z + .095, y - .010)]), -.018)[0]; m.box(q.mean(0), (.020, .0035, .052), GEN, (.016, .016, .017), ro=.6)
        for c in ([(float(DF(t)), t) for t in ys(.31, .82, 14)], [(float(DR(t)), t) for t in ys(.35, .86, 14)]): P2(LOWS, LineString(sy(LOWS, c)).buffer(.026, cap_style=2), GEN, BK, off=-.018, r=0, h=.2, eh=.1, ro=.9)
        for D, c in ((SIDE, xz(SIDE, HS_, TOP)), (SIDE, sy(SIDE, [(z, float(CUT(z))) for z in ys(-1.0, -.70, 6)])), (FULL, FULL.inv(QE)), (FULL, FULL.inv(HT(LSEAM))), (FULL, FULL.inv(RS_)), (SIDE, xy(SIDE, [(x, .582) for x in ys(0, .43, 8)], FR)), (SIDE, sy(SIDE, [(-1.60, .5665), (-1.69, .5595)]))): P2(D, LineString(c).buffer(.022, cap_style=2), GEN, BK, off=-.017, r=0, h=.2, eh=.1, ro=.9)
        m.ribbon(LOWS, [LineString(sy(LOWS, [(z, float(np.interp(z, [-.265, -.059, .042, .317, .60, .86], [.299, .299, .309, .329, .345, .357])) + .001) for z in ys(-.26, .735, 24)]))], .006, .001, -.010, GEN, BK, ro=.9)
    m.quad([SIDE([(-.84, .148)])[0], SIDE([(.86, .166)])[0], (.45, .150, .86), (.45, .130, -.84)], GEN, BLK, n=(.0, -1, 0), ro=.9)
    # black end of the sill with the pipe that comes out of it
    ex_ = rnd(Polygon([(.590, .158), (.664, .300), (.690, .322), (.720, .330), (.852, .334), (.851, .162)]), .008); P2(SIDE, ex_, GEN, (.016, .016, .017), off=.0045, r=.004, depth=.008, h=.06, eh=.04, ro=.45, lod=2)
    c, n = SIDE.lift([(.745, .240)], .004); c, n = c[0], unit(n[0] + V(0, -.05, .25)); lathe(m, c, n, [(.064, -.004), (.063, .006), (.058, .012), (.052, .010), (.050, -.004), (.049, -.05)], GEN, (.020, .020, .021), [22, 12, 6][l], ro=.40)
    if l < 2: lathe(m, c, n, [(.0485, -.012), (.0485, .001), (.0445, .002), (.0440, -.07)], CHROME, (.34, .34, .35), [22, 12][l], me=.95, ro=.28); lathe(m, c, n, [(.0445, -.045), (.001, -.045)], GEN, (.005, .005, .005), [16, 8][l], ro=.95)
    # glass of the door in its black rubber
    fr = Polygon(sy(GRN, DRIP)).buffer(0); below = Polygon(sy(GRN, [(-.03, .800), *[(z, .850 + .035 * sst(.4, .87, z)) for z in ys(-.03, .87, 8)], (.87, .800)])).buffer(0); fr = unary_union([fr, below]).buffer(.001); P2(GRN, fr.buffer(-.010), GLASS, (.35, .35, .35), off=[-.010, -.010, .010][l], r=0, h=.12, ro=.03); P2(GRN, fr.buffer(.006).difference(fr.buffer(-.014)), GEN, RUB, off=-.006, r=0, h=.09, ro=.5, lod=1)
    if l == 0: q = GRN.lift(sy(GRN, [(.165, .845), (.185, .985)]), -.004)[0]; m.tube([q[0], q[1]], .008, GEN, RUB, seg=4, ro=.5)
    # headlamp: black bowl, three round lamps, the amber corner, a clear cover
    if l == 2: P2(SIDE, LMP, HEAD, (.36, .37, .39), off=.013, r=0, me=.3, ro=.14, h=.06)
    else:
        P2(SIDE, LMP.buffer(.004), GEN, (.16, .163, .17), off=-.050, r=0, h=.06, eh=.03, ro=.28, me=.7); w = np.array(shapely.segmentize(LMP.buffer(-.0025), .03).exterior.coords)[::[1, 2][l]]; strip(m, SIDE.lift(w, -.0045)[0], SIDE.lift(w, -.052)[0], (0, .3, -1), GEN, (.012, .012, .013), ro=.4)
        P2(SIDE, LMP.buffer(.0025), LENS, (.8, .8, .8), off=-.003, r=0, h=.035, eh=.018, ro=.04)
        for q, r, z in (((.537, .574, -1.920), .031, 0), ((.625, .594, -1.842), .042, 0), ((.716, .607, -1.730), .038, 0)):
            c, n = SIDE.lift(SIDE.inv(np.array([q])), -.030); c, n = c[0], unit(n[0] * .5 + V(0, .1, -1)); lathe(m, c, n, [(r * 1.12, -.012), (r * 1.12, .004), (r, .006), (r * .80, -.014)], CHROME, (.42, .42, .44), [18, 9][l], me=1, ro=.15); lathe(m, c, n, [(r * .82, -.013), (r * .60, -.007), (r * .30, -.004), (.001, -.003)], HEAD, (.88, .89, .92), [18, 9][l], me=.1, ro=.08)
        am = LMP.intersection(Polygon(SIDE.inv(np.array([(.838, .50, -1.690), (.786, .555, -1.725), (.800, .700, -1.640), (.86, .74, -1.50), (.87, .50, -1.50)]))).buffer(0)).buffer(-.004); P2(SIDE, am, BLINK, (.75, .28, .02), flat=1 / 12, off=-.014, r=0, h=.05, ro=.2)
    # fog lamp in its dish
    if l < 2:
        w = np.array(shapely.segmentize(FOG, .02).exterior.coords)[::[1, 2][l]]; P2(SIDE, FOG.buffer(-.012), GEN, (.012, .012, .013), off=-.072, r=0, h=.08, ro=.8); a, n = SIDE.lift(w, 0); b = a - n * .060; b = b + (b.mean(0) - b) * .42; f = a - n * .042; f = f + (f.mean(0) - f) * .13; m.grid(np.array([a, a * .5 + b * .5 - n * .004, b]), PAINT, BLK, out=np.tile(a.mean(0) + V(.4, 0, -.9) * -1.2, (3, 1)) * 0 + a.mean(0) * 1, closed=True) if 0 else [strip2(m, p, q, a.mean(0) + n.mean(0) * .02) for p, q in ((a, f), (f, b))]
    c, n = SIDE.lift(SIDE.inv(FR([(.690, .365)])), [-.052, -.052, .006][l]); c, n = c[0], unit(n[0] * .35 + V(0, 0, -1)); l < 2 and lathe(m, c, n, [(.050, -.03), (.049, .004), (.045, .008), (.042, .002)], CHROME, (.45, .45, .46), [20, 10][l], me=.9, ro=.25); lathe(m, c, n, [(.043, 0), (.030, .005), (.001, .008)], HEAD, (.80, .81, .84), [20, 10, 6][l], ro=.10)
    # tail lamps behind the raised rim of the quarter
    E_ = LineString([(SIDE.end(0, 1), 0), (SIDE.end(0, 1), 2)]); ho = unary_union([TLP.buffer(.003), RVP.buffer(.003)]); of = -.011
    P2(FULL, O['bump'].difference(ho) if l < 2 else O['bump'], open_=E_, **{**K, 'off': [of, of, 0][l] if 0 else 0, 'extra': None, 'h': [.05, .05, .06][l]}); P2(FULL, O['skirt'], **{**K, 'extra': None})
    AM = Polygon(FULL.inv(np.array([(.84, .55, 1.985), (.84, .95, 1.985), (.99, .99, 1.70), (.99, .55, 1.70)]))).buffer(0); P2(FULL, TLP.intersection(AM), BLINK, RED, flat=1 / 12, off=[-.002, -.002, .012][l], r=0, depth=0, h=.045, eh=.03, ro=.10); P2(FULL, TLP.difference(AM), TAIL, (.30, .010, .012), flat=.5625, off=[-.002, -.002, .012][l], r=[.004, 0, 0][l], depth=0, h=.045, eh=.03, ro=.10); inn = Polygon(FULL.inv(np.array([(.86, .60, 1.99), (.86, .95, 1.99), (.83, .95, 2.02), (.83, .60, 2.02)])))
    P2(FULL, RVP, REV, (.62, .62, .63), off=[-.002, -.002, .012][l], r=0, h=.05, eh=.03, ro=.12)
    if l == 0: P2(FULL, TLP.buffer(-.006).intersection(Polygon(FULL.inv(np.array([(.735, .60, 2.09), (.735, .90, 2.09), (.722, .90, 2.10), (.722, .60, 2.10)]))).buffer(0)), TAIL, (.10, .004, .004), flat=.5625, off=.0025, r=0, h=.05, ro=.2)
    if l < 2: P2(FULL, ho.buffer(.004), GEN, BK, off=-.016, r=0, h=.2, eh=.06, ro=.8)
    # side marker, fuel cap (right side only), names
    P2(SIDE, Polygon(sy(SIDE, [(1.645, .478), (1.650, .518), (1.735, .522), (1.732, .482)])), TAIL, (.24, .008, .008), flat=1 / 12, off=.002, r=.002, depth=.004, h=.05, ro=.2, lod=1)
    if s_ > 0 and l < 2:
        c, n = FULL.lift(sy(FULL, [(1.545, .838)]), .001); c, n = c[0], n[0]; lathe(m, c, n, [(.074, -.004), (.074, .003), (.070, .006), (.058, .006), (.056, .002), (.052, .002)], CHROME, (.62, .62, .64), [30, 14][l], me=1, ro=.16); lathe(m, c, n, [(.053, .002), (.050, .0075), (.030, .0095), (.001, .010)], CHROME, (.50, .50, .52), [30, 14][l], me=1, ro=.24)
        if l == 0: [m.rod(c + (math.cos(t) * X_ + math.sin(t) * Y_) * .064 + n * .004, c + (math.cos(t) * X_ + math.sin(t) * Y_) * .064 + n * .0085, .0036, k=GEN, col=(.10, .10, .11), seg=6) for X_ in (V(0, 0, 1),) for Y_ in (np.cross(n, V(0, 0, 1)),) for t in np.arange(8) * pi / 4]
    if l < 2: put(m, SIDE, [affinity.translate(affinity.scale(g, -s_, 1, origin=(0, 0)), -.665, .411) for g in BADGE], .0035, d=.0035, col=(.60, .60, .62))
    # mirror
    c = V(.905, .945, .055); hw, hh = .097, .058; B = lambda z, a, b: [(c[0] + a * hw * np.sign(math.cos(t)) * abs(math.cos(t)) ** .8, c[1] + b * hh * np.sign(math.sin(t)) * abs(math.sin(t)) ** .85 + .010 * math.cos(t) * a, c[2] + z) for t in np.linspace(0, 2 * pi, [27, 15, 8][l])]
    m.grid(np.array([B(-.083, .03, .03), B(-.078, .30, .32), B(-.062, .58, .60), B(-.036, .82, .84), B(0, .97, .98), B(.030, 1, 1), B(.040, .97, .97)][::[1, 1, 3][l]]), PAINT, BLK, out=np.tile(c, ([7, 7, 3][l], 1)), closed=True); m.fan(np.array(B(.036, .97, .97))[:-1], (0, 0, 1), k=GEN, col=BK); m.fan(np.array(B(.0375, .86, .84))[:-1], (0, 0, 1), k=MIRROR, col=(.8, .82, .84), me=1, ro=.03)
    if l < 2: b = SIDE(sy(SIDE, [(-.010, .800)]))[0]; w = [(b, .050, .020), (b + (.030, .040, .012), .034, .015), (c + V(-.050, -.050, -.012), .030, .014), (c + V(-.030, -.020, -.010), .030, .020)]; m.grid(np.array([[p + V(q * math.sin(t) * .5, q * .55 * math.sin(t), r * math.cos(t)) for t in np.linspace(0, 2 * pi, [13, 8][l])] for p, r, q in w]), PAINT, BLK, out=np.array([p for p, *_ in w]), closed=True)
def lathe(m, c, d, prof, k, col, n, **o):              # (radius, along d) turned round the line through c
    d = unit(np.asarray(d, float)); a = unit(np.cross(d, V(0, 1, 0) if abs(d[1]) < .9 else V(1, 0, 0))); b = np.cross(d, a); t = np.linspace(0, 2 * pi, n + 1); P = np.array([[c + r * (math.cos(q) * a + math.sin(q) * b) + d * h for q in t] for r, h in prof])
    pr = np.array(prof, float); T = np.gradient(pr, axis=0); N2 = np.stack([T[:, 1], -T[:, 0]], 1); g = np.array([[unit(nr * (math.cos(q) * a + math.sin(q) * b) + nh * d + 1e-9) for q in t] for nr, nh in N2]); sg = 1 if (N2[len(pr) // 2] @ [0, 1]) >= -1e-6 else -1
    if pr[:, 0].ptp() if hasattr(pr[:, 0], 'ptp') else np.ptp(pr[:, 0]): pass
    g = g * (sg if np.any(np.abs(N2[:, 1]) > 1e-9) else 1)
    A, B_, C_, D_ = P[:-1, :-1], P[:-1, 1:], P[1:, 1:], P[1:, :-1]; a_, b_, c_, d_ = g[:-1, :-1], g[:-1, 1:], g[1:, 1:], g[1:, :-1]; f = lambda *q: np.stack([x.reshape(-1, 3) for x in q], 1); p = np.concatenate([f(A, B_, C_), f(A, C_, D_)]); q = np.concatenate([f(a_, b_, c_), f(a_, c_, d_)]); m.tri(p, q, np.zeros((len(p), 3, 2)), k, col, **o)
# lettering: VIPER leaning forward, over a small SRT10; the head of the snake on a shield
def slant(gs, a=.32): return [affinity.affine_transform(g, [1, a, 0, 1, 0, 0]) for g in gs]
def vword(t, h, w, pen, gap):
    V_ = lambda: Polygon([(0, 1), (pen * 1.25, 1), (w * .56, pen * 1.4), (w - pen * 1.0, 1), (w, 1), (w * .60, 0), (w * .44, 0)]); P_ = lambda: glyph('R', w, pen).intersection(unary_union([rect(0, 0, pen, 1), rect(0, .42, w, 1)])).buffer(.001); u, o = 0, []
    for c in t: g = {'V': V_, 'P': P_, '1': lambda: rect(0, 0, pen, 1), '0': lambda: glyph('O', w, pen), 'D': lambda: glyph('O', w, pen), 'G': lambda: unary_union([glyph('C', w, pen), rect(w * .5, .33, w, .33 + pen)])}.get(c, lambda: glyph(c, w, pen))(); o.append(affinity.scale(affinity.translate(g, u, 0), h, h, origin=(0, 0))); u += (pen if c in 'I1' else w) + gap
    return o, u * h
def badge():
    a, L = vword('VIPER', .036, 1.38, .25, .22); b, L2 = vword('SRT10', .017, 1.25, .26, .24); a = [affinity.translate(g, -L / 2, 0) for g in slant(a)]; b = [affinity.translate(g, -L2 / 2 + .012, -.025) for g in slant(b)]; return [q for g in a + b for q in parts(g.simplify(.0003)) if q.area > 1e-6]
BADGE = badge()
SHIELD = Polygon([(-.5, .52), (-.25, .56), (0, .60), (.25, .56), (.5, .52), (.49, .05), (.40, -.25), (.20, -.46), (0, -.60), (-.20, -.46), (-.40, -.25), (-.49, .05)])
FANGS = [Polygon([(s * x, y) for x, y in q]) for s in (-1, 1) for q in ([(.02, .44), (.20, .42), (.36, .28), (.40, .08), (.30, .12), (.26, .20), (.08, .16), (.02, .20)], [(.04, .08), (.14, .10), (.13, -.16), (.09, -.34), (.05, -.10)], [(.20, .10), (.34, .00), (.30, -.18), (.17, -.38), (.20, -.14)])]
def snake(m, D, x, y, h, off, sx=1, **o):
    f = lambda g, k=1.: affinity.translate(affinity.scale(g, h * k * sx, h * k, origin=(0, 0)), x, y); m.panel2(D, f(SHIELD), CHROME, (.62, .62, .64), off=off, r=.001, depth=.003, h=.05, eh=.05, me=1, ro=.16, lod=1, **o); m.panel2(D, f(SHIELD, .88), GEN, (.012, .012, .013), off=off + .0014, r=0, h=.05, eh=.05, ro=.3, lod=0); [m.panel2(D, f(g), CHROME, (.62, .62, .64), off=off + .0025, r=0, h=.05, eh=.05, me=1, ro=.2, lod=0) for g in FANGS]
# ---------------------------------------------------------------- what crosses the middle
def centre(m):
    l = m.l; P2 = m.panel2; K = dict(h=[.062, .09, .11][l], eh=[.040, .05, .05][l], **ER); both = lambda g: [g, affinity.scale(g, -1, 1, origin=(0, 0))]
    # hood: louvres and scoop are holes, the sheet dips towards their front edge
    holes = []
    for i, (_, _, x0, x1) in enumerate(LV): xs = ys(x0, x1, 6); holes += both(rnd(Polygon([*[(x, float(slot(i, x))) for x in xs], *[(x, float(slot(i, x)) + LW) for x in xs[::-1]]]), .004))
    sc = Polygon([*[(x, -1.790 - .010 * (x / .1) ** 2) for x in ys(-.105, .105, 11)], (.116, -1.775), (.108, -1.712), *[(x, -1.694 - .010 * (x / .1) ** 2) for x in ys(.100, -.100, 11)], (-.108, -1.712), (-.116, -1.775)]); holes.append(sc); ho = Polygon(mir(O['hood'])).buffer(0); ex = []
    if l < 2:                                          # its points follow the edges of the raised middle, so that no triangle lies across a crease
        near = lambda x, z: min(abs(z - .025 - float(slot(i, x))) + 9 * (abs(x) < LV[i][2] - .02 or abs(x) > LV[i][3] + .02) for i in range(3))
        for z in np.arange(-1.915, -.24, [.052, .11][l]):
            w = float(BW(z)); e = .12 + .16 * float(sst(-1.60, -1.88, z)); hs = float(np.interp(z, HS_[:-8, 1], HS_[:-8, 0])); us = [0, w * .33, w * .66, w - .012, *[w + e * t for t in (.12, .3, .5, .7, .9, 1.08)], *ys(w + e + .05, hs, 5)[:-1]] if l == 0 else [0, w * .6, w, w + e * .5, w + e, (w + e + hs) / 2]
            ex += [(s * u, z) for u in us for s in ((-1, 1) if u else (1,)) if z < HR_(u) - .02 and near(u, z) > .055 and not (u < .15 and -1.83 < z < -1.67)]
        if l == 0:
            for i, (_, _, x0, x1) in enumerate(LV):
                for t in (-.045, -.018, .025): ex += [(s * x, float(slot(i, x)) + t) for s in (-1, 1) for x in (np.r_[x0 - .015, x0 + .003, ys(x0 + .05, x1 - .05, 4), x1 - .003, x1 + .015] if t < 0 else (x0 - .016, x1 + .016))]
            ex += [(x, z) for x in (-.142, -.128, -.110, -.098, -.05, 0, .05, .098, .110, .128, .142) for z in (-1.825, -1.805, -1.675, -1.655) if abs(x) < .12 or z < -1.7] + [(s * .135, z) for s in (-1, 1) for z in (-1.78, -1.75, -1.72, -1.69)]
    P2(HD, ho.difference(unary_union(holes)) if l < 2 else ho, extra=np.array(ex) if ex else None, **{**K, 'h': [9, 9, .11][l]})
    for i, h in enumerate(holes):
        if l == 2: P2(HD, h, GEN, BK, off=.012, r=0, h=.05, ro=.8); continue
        P2(HD, h.buffer(.004), GEN, (.012, .012, .013), off=-.012, r=0, h=.05, eh=.05, ro=.75)
        if l == 0 and i < 6: x0, z0, x1, z1 = h.bounds; m.ribbon(HD, [q for z in np.arange(z0, z1, .0125) for q in [LineString([(x0, z), (x1, z)]).intersection(h)] if q.length > .02], .0022, .001, -.0105, GEN, (.045, .045, .047), ro=.6)
    # black cowl under the windscreen, wipers
    x_ = ys(-.655, .655, [45, 21, 7][l]); wy = lambda x: np.interp(np.minimum(np.abs(x), .624), WSO[:26, 0], WSO[:26, 1]) + .004; a = TOP([(x, float(HR_(abs(x)))) for x in x_]) - (0, .004, 0); b = WSD([(x, float(wy(x))) for x in x_]) + (0, 0, .004); c = a * .45 + b * .55 - (0, .010, 0); k = np.abs(x_) > .42; c[k, 1] = np.minimum(c[k, 1], TOP(c[k][:, [0, 2]])[:, 1] - .004); b[k, 1] = np.minimum(b[k, 1], TOP(b[k][:, [0, 2]])[:, 1] + .008); m.grid(np.array([a - (0, .02, 0), a, c, b]), GEN, SATIN, out=np.tile([0, -9, 0], (4, 1)), ro=.6)
    if l == 0: [m.quad([a[i] * (1 - t) + c[i] * t + (0, .001, 0) for i, t in ((q, .25), (q, .95))] + [a[q] * (1 - t) + c[q] * t + V(.006, .001, 0) for t in (.95, .25)], GEN, BK, n=(0, 1, 0), ro=.9) for q in range(3, 42) if abs(x_[q]) > .12]
    g = Polygon(mir(WSO)).buffer(0); P2(WSD, g.buffer(-.006), GLASS, (.5, .5, .5), off=-.003, r=0, h=.18, eh=.08, ro=.03); P2(WSD, g.buffer(-.001).difference(g.buffer(-.016)), GEN, RUB, off=-.001, r=0, h=.2, eh=.06, ro=.4, lod=1)
    g = Polygon(mir(BKO)).buffer(0); P2(HT, g.buffer(-.055), GLASS, (.22, .22, .23), off=.0005, r=0, h=.16, eh=.07, ro=.03); P2(HT, g.buffer(-.0025).difference(g.buffer(-.056)), GEN, (.007, .007, .008), off=.0005, r=.002, depth=.012, h=.12, eh=.05, ro=.06)
    if l < 2:
        for px, ax, dx in ((-.42, -.10, .25), (.10, .34, .23)):
            f = lambda x, y, o: WSD.lift([(x, y)], o)[0][0]; b = TOP([(px, float(HR_(abs(px))) + .045)])[0]; m.rod(b, b + (0, .020, 0), .013, seg=[10, 6][l], col=BLK); m.tube([b + (0, .016, 0), f(px + (ax - px) * .5, .925, .030), f(ax, .945, .016)], [.008, .007, .005], col=BLK, seg=[6, 4][l]); m.tube([f(ax - dx, .925, .008), f(ax, .946, .012), f(ax + dx, .930, .008)], .0055, col=BLK, seg=[6, 4][l], ro=.6)
    # lid with the ducktail, niche and plate
    lb = [*[(x, z) for x, z in LSEAM], *HT.inv(REP(LE[:1]))]; bo = np.array([p for p in BKO if p[0] < .7675 and p[1] > 1.46][::-1]); top = Polygon(mir([*[(x, z) for x, z in BKO[::-1] if z > 1.462], *LSEAM])).buffer(0)
    F_ = Fold(tail, 1, .60, 1.72); lf = lambda p: F_.inv(p); bk = lf(HT([(x, z + G) for x, z in BKO[::-1] if z > 1.462])); ls = lf(HT(LSEAM - [G, 0])); le = lf(REP(LE - [G, 0]))
    ex = lattice([0, .06, .12, .18, .235, .262, .290, .34, .42, .50, .58, .64], bend(F_, 0, .02, .70, [.10, .3][min(l, 1)], [.05, .12][min(l, 1)], lf(REP([(0, y) for y in (.640, .665, .825, .850)]))[:, 1])); P2(F_, Polygon(mir([*bk, *ls, *le[2:]])).buffer(0), extra=ex, **{**K, 'h': [9, 9, .11][l]})
    p, n = REP.lift([(0, .742)]); p, n = p[0], n[0]; u = unit(np.cross(V(1, 0, 0), n)); u = u * np.sign(u[1]); c = p + n * .008; w = lambda x, y, d=0: c + V(x, 0, 0) + u * y + n * d; m.quad([w(-.152, -.076), w(.152, -.076), w(.152, .076), w(-.152, .076)], PLATE, (.8, .8, .8), n=n); l < 2 and m.quad([w(-.158, -.082, -.002), w(.158, -.082, -.002), w(.158, .082, -.002), w(-.158, .082, -.002)], GEN, BLK, n=n, ro=.6)
    if l < 2: q = REP.lift([(.205, .742)], -.001); lathe(m, q[0][0], q[1][0], [(.014, -.002), (.013, .004), (.009, .003), (.001, .003)], GEN, (.03, .03, .032), 10, ro=.4)
    snake(m, FR, 0, .533, .062, .003); snake(m, RE, 0, .893, .062, .004)
    if l == 0: a, L = vword('DODGE', .017, 1.5, .24, .75); [m.panel2(FULL, affinity.translate(affinity.scale(g, -1, 1, origin=(0, 0)), float(FULL.inv(np.array([[.66, .572, 2.20]]))[0, 0]) + L / 2, .566), PAINT, BLK, off=.0025, r=0, depth=.003, h=.05, eh=.03, lod=0) for g in a]
    # the mouth: a cross in the body colour in front of black
    M_ = Polygon(mir(MO)).buffer(0); B_ = Fn(lambda x, y: (x, y, front_z(x) + .075), (0, 0, -1)); n = [56, 30, 14][l]
    if l < 2:
        lp = shapely.get_coordinates([M_.exterior.interpolate(t, normalized=True) for t in np.linspace(0, 1, n + 1)]); a, nn = FR.lift(lp, -.002); q = lp + (np.array([0, .32]) - lp) * [.03, .10]; e = np.stack([q[:, 0], q[:, 1], front_z(q[:, 0]) + .075], 1); s1 = a * .75 + e * .25; [strip2(m, x, y, V(0, .32, -2.3)) for x, y in ((a, s1), (s1, e))]
    P2(B_, M_, GEN, (.006, .006, .007), off=0 if l < 2 else .085, r=0, h=.12, eh=.06, ro=.85)
    if l == 2: m.grid(np.array([[(x, y, float(front_z(x)) - .024) for x in ys(-.50, .50, 5)] for y in (.300, .365)]), PAINT, BLK, out=np.tile([0, 0, 9], (2, 1))); m.quad([(-.055, .22, float(front_z(0)) - .028), (.055, .22, float(front_z(0)) - .028), (.055, .43, float(front_z(0)) - .028), (-.055, .43, float(front_z(0)) - .028)], PAINT, BLK, n=(0, 0, -1))
    X_ = [ys(-.545, .545, 27), ys(-.54, .54, 11), ys(-.52, .52, 5)][l]; bz = lambda x, d: front_z(x) + d
    bar = lambda x: (.3375 + .004 * (1 - (x / .5) ** 2), .0300 - .006 * (abs(x) / .5) ** 2, .010 + .024 * sst(.05, .50, abs(x))); rows = [[(x, bar(x)[0] + bar(x)[1] * a, bz(x, bar(x)[2] + b)) for x in X_] for a, b in ((-.90, .060), (-1.0, .012), (-.80, .002), (0, 0), (.80, .002), (1.0, .012), (.90, .060))][::[1, 1, 2][l]]; m.grid(np.array(rows), PAINT, BLK, out=np.stack([0 * X_[:len(rows)] if 0 else np.zeros(len(rows)), np.full(len(rows), .3375), np.full(len(rows), -1.98)], 1))
    Y_ = ys(.200, .440, [11, 6, 3][l]); rows = [[(s * .080 + d * s, y, float(FR.lift([(0, min(max(y, .206), .434))])[0][0, 2]) + e + .006) for y in Y_] for s, d, e in ((-1, .000, .070), (-1, 0, .014), (-1, -.012, .002), (1, -.012, .002), (1, 0, .014), (1, 0, .070))][::[1, 1, 1][l]]; m.grid(np.array(rows), PAINT, BLK, out=np.tile([0, .32, -1.98], (6, 1)))
    if l == 0: m.ribbon(B_, [LineString([(x0, y), (x1, y)]) for y in np.arange(.227, .43, .0145) if not .300 < y < .372 for x0, x1 in ((-.50, -.08), (.08, .50))], .0022, .001, .004, GEN, (.035, .035, .037), ro=.6)
    # under the tail: a black frame round the outlet, two vanes, the fins below
    df = [O['diff']]; g = Polygon(mir([(0, .446), (.52, .440), (.640, .428), (.668, .405), (.655, .372), (.610, .352), (.50, .340), (0, .338)])).buffer(0); fr = Polygon(mir(np.array(RE.inv(FULL([*np.array(O['diff'].exterior.coords)[:-1]]))[:, :2]))).buffer(0); P2(RE, fr.difference(g) if l < 2 else fr, GEN, (.018, .018, .019), off=0, r=.004, depth=.018, h=.09, eh=.045, ro=.42)
    if l < 2:
        w = np.array(shapely.segmentize(g, .06).exterior.coords)[::[1, 2][l]]; a = RE.lift(w, -.010)[0]; b = a - (0, 0, .13); strip2(m, a, b, V(0, .39, 2.6), GEN, (.012, .012, .013), ro=.6); P2(Fn(lambda x, y: (x, y, rear_z(x) - .13), (0, 0, 1)), g, GEN, (.005, .005, .006), r=0, h=.15, eh=.1, ro=.9)
        for s in (-1, 1): m.box((s * .125, .392, rear_z(.125) - .075), (.012, .056, .065), GEN, (.018, .018, .019), b=.004, ro=.42)
    if l < 2: [m.box((x, .235, 1.93), (.005, .040, .13), GEN, BLK, ro=.7) for x in (-.42, -.21, 0, .21, .42)]
def bend(D, u, v0, v1, da, dl, must=()):               # places along v at u where the surface has turned by `da` or gone on by `dl`
    v = np.linspace(v0, v1, 400); p, n = D.lift(np.stack([v * 0 + u, v], 1)); a = np.arccos(np.clip((n[1:] * n[:-1]).sum(1), -1, 1)); s = np.r_[0, np.cumsum(a / da + np.linalg.norm(np.diff(p, axis=0), axis=1) / dl)]; o = np.interp(np.arange(.5, s[-1], 1), s, v); return np.sort(np.r_[[q for q in o if not len(must) or np.abs(np.array(must) - q).min() > .008], must])
def lattice(us, vs): return np.array([(s * u, v) for u in us for v in vs for s in ((-1, 1) if u else (1,))])
def front_z(x): x = np.abs(np.asarray(x, float)); return NZ(x) - .022
def rear_z(x): return 2.255 - TX(np.abs(x))
def strip2(m, a, b, eye, k=PAINT, col=BLK, **o):       # a surface between two lines, facing the point `eye`
    for i in range(len(a) - 1):
        q = [a[i], a[i + 1], b[i + 1], b[i]]; n = np.cross(q[1] - q[0], q[3] - q[0]); n = n if np.linalg.norm(n) > 1e-9 else np.cross(q[2] - q[1], q[3] - q[2]); n = unit(n + 1e-12); n = n * np.sign(n @ (eye - np.mean(q, 0)) + 1e-9); m.quad(q, k, col, n=n, **o)
# ---------------------------------------------------------------- wheels: ten polished spokes in five pairs, 18 in wide 10 in front, 19 in wide 13 in behind
WHEELS = [(-.7345, -ZW), (.7345, -ZW), (-.7735, ZW), (.7735, ZW)]
def wheel(m, c, i):
    l = m.l; s = np.sign(c[0]); f_ = i < 2; Rc, hw, rr = (RF, .1375, .2286) if f_ else (RR, .1725, .2413); seg = [34, 16, 9][l]; o = V(0, 0, 0); h = Rc - rr; i0 = len(m.T); BKW = (.015, .015, .016); PO = dict(k=ALLOY, col=(.66, .66, .67), me=.92, ro=.17); b_ = hw * .97
    pr = [(-hw * .86, rr), (-hw * .96, rr + .006), (-hw, rr + h * .35), (-hw * 1.01, rr + h * .60), (-hw * .985, Rc - .014), (-hw * .94, Rc - .004), (-hw * .86, Rc), (0, Rc + .001), (hw * .86, Rc), (hw * .94, Rc - .004), (hw * .985, Rc - .014), (hw * 1.01, rr + h * .60), (hw, rr + h * .35), (hw * .96, rr + .006), (hw * .86, rr)]
    if l == 0:
        m.lathe(pr[:7], o, TYRE, BKW, seg, ro=.80); m.lathe(pr[6:9], o, GEN, (.014, .014, .015), seg, ro=.92); m.lathe(pr[8:], o, TYRE, BKW, seg, ro=.80)
        for x in (-.075, -.028, .028, .075): x *= hw / .1375; m.lathe([(x - .0032, Rc + .0014), (x + .0032, Rc + .0014)], o, GEN, (.003, .003, .003), seg, ro=.95)
    else: m.lathe([pr[j] for j in ((0, 2, 4, 6, 8, 10, 12, 14) if l == 1 else (0, 3, 6, 8, 11, 14))], o, TYRE, BKW, seg, ro=.85)
    xo = s * hw * .93; fx = s * hw * (.80 if f_ else .72); D_ = .030 if f_ else .050                        # lip of the rim; the spokes start at the lip and sink D_ to the hub
    m.lathe([(xo - s * .010, rr + .010), (xo, rr + .008), (xo + s * .003, rr + .002), (xo + s * .001, rr - .005), (xo - s * .010, rr - .013), (xo - s * .040, rr - .018)][::[1, 2, 5][l]], o, ALLOY, PO['col'], seg, me=.92, ro=.15); m.lathe([(xo - s * .040, rr - .018), (-xo * .8, rr - .022), (-xo, rr)], o, ALLOY, (.32, .32, .33), [24, 12, 6][l], me=.7, ro=.35)
    X = V(s, 0, 0); hx = xo - s * D_                   # face of the hub
    if l == 2: m.lathe([(xo - s * .02, rr - .02), (hx, .10), (hx, .001)], o, ALLOY, (.30, .30, .31), 10, me=.6, ro=.3)
    else:
        W_ = lambda r: hx + (xo - s * .006 - hx) * sst(.055, rr, r) ** 1.0; P_ = lambda a, r, u=0: V(W_(r) + s * u, r * math.cos(a), r * math.sin(a))
        for q in range(10):                            # each spoke: a ridge with sloping flanks that widens at the rim; two neighbours share a web near the hub
            pa = (q // 2) * 2 * pi / 5; sd = -1 if q % 2 else 1; a1 = pa + sd * pi / 10; rows = []
            for r, w, k in ([(.052, .021, .60), (.080, .0175, .80), (.110, .0150, .93), (.150, .0138, 1), (.185, .0142, 1), (rr - .024, .0162, 1), (rr - .006, .0200, 1)] if l == 0 else [(.052, .022, .6), (.12, .012, .95), (rr - .010, .022, 1)]):
                a = pa + (a1 - pa) * k; t = V(0, -math.sin(a), math.cos(a)); p = P_(a, r); rows.append([p + t * w * e + X * d for e, d in ((-1.08, -.034), (-1.0, -.006), (-.72, 0), (.72, 0), (1.0, -.006), (1.08, -.034))])
            m.grid(np.array(rows), out=np.tile([-s * .3, 0, 0], (len(rows), 1)), **PO)
            if q % 2 == 0 and l == 0:                  # the web between the two
                w0, w1 = [[P_(pa + e * (.60 + .18 * g) * pi / 10, r, d) for e in (-1, 0, 1)] for g, r, d in ((0, .050, -.002), (1, .086, -.012))]; [m.quad([w0[j], w0[j + 1], w1[j + 1], w1[j]], n=(s, 0, 0), **PO) for j in (0, 1)]
        m.lathe([(hx - s * .035, .062), (hx - s * .004, .060), (hx + s * .001, .055), (hx + s * .001, .040), (hx + s * .002, .034)], o, ALLOY, PO['col'], [20, 10][l], me=.92, ro=.17); m.lathe([(hx + s * .002, .034), (hx + s * .012, .032), (hx + s * .014, .028), (hx + s * .0145, .001)], o, ALLOY, (.58, .58, .60), [20, 10][l], me=.9, ro=.22)
        if l == 0:
            for j in range(6): a = j / 6 * 2 * pi; p = V(hx, .0465 * math.cos(a), .0465 * math.sin(a)); m.rod(p - X * .004, p + X * .0022, .0112, k=GEN, col=(.02, .02, .021), seg=10, ro=.5); m.rod(p, p + X * .010, .0074, k=CHROME, col=(.35, .35, .36), seg=6, me=.95, ro=.25)
            snake(m, Fn(lambda u, v: (hx + s * .0150 + 0 * u, v, -s * u), (s, 0, 0)), 0, 0, .040, 0)
    # disc with its bell, a red four-piston caliper (it does not turn: calipers.py)
    xd = s * .012 if f_ else -s * .018
    if l < 2:
        m.lathe([(xd + s * .014, .178), (xd + s * .014, .100)], o, DISC, (.36, .36, .37), [30, 14][l], me=.7, ro=.35); m.lathe([(xd + s * .014, .178), (xd - s * .014, .178)], o, DISC, (.25, .25, .26), [30, 14][l], me=.5, ro=.5); m.lathe([(xd + s * .014, .100), (xd + s * .040, .092), (xd + s * .044, .050)], o, GEN, (.05, .05, .052), [16, 8][l], ro=.6)
        ca = pi if f_ else 0; al = [ca + t for t in ys(-.42, .42, [9, 4][l])]; sec = [(-.032, .100), (-.032, .186), (-.020, .200), (.026, .200), (.040, .188), (.041, .112), (.034, .100)]; g = np.array([[(xd + s * (u + .010), r * math.sin(a), r * math.cos(a)) for a in al] for u, r in sec]); m.grid(g, GEN, (.52, .012, .010), out=np.tile([xd, .15 * math.sin(ca), .15 * math.cos(ca)], (len(sec), 1)), ro=.28)
        for a in (al[0], al[-1]): m.fan(np.array([(xd + s * (u + .010), r * math.sin(a), r * math.cos(a)) for u, r in sec]), (0, math.cos(a) * (1 if a == al[-1] else -1), -math.sin(a) * (1 if a == al[-1] else -1)), k=GEN, col=(.52, .012, .010), ro=.3)
        if l == 0:                                     # the name on the caliper, in white
            gs, L = vword('VIPER', .020, 1.1, .22, .20); R_ = .150; sg = s * (1 if f_ else -1); D = Fn(lambda u, v: (xd + s * .0515 + 0 * u, (R_ + v * (1 if 1 else -1)) * np.sin(ca + sg * u / R_ * 1.), (R_ + v) * np.cos(ca + sg * u / R_)), (s, 0, 0)); [m.panel2(D, affinity.rotate(affinity.translate(g, -L / 2, -.010), 0), GEN, (.75, .75, .74), r=0, h=.05, eh=.05, ro=.4, lod=0) for g in gs]
    m.lathe([(-s * hw * .55, .001), (-s * hw * .55, rr - .03)], o, GEN, (.010, .010, .011), [14, 8, 6][l], ro=.95)
    for j in range(i0, len(m.T)): t = m.T[j]; m.T[j] = (t[0] + c, t[1], t[2], *t[3:7], i + 1)
# ---------------------------------------------------------------- inside: black leather, a satin console
SAT = (.10, .10, .103)
def bucket(m, x, z):                                   # low shell with high bolsters, the headrest part of the back
    l = m.l; n = [11, 7][min(l, 1)]; u = ys(-1, 1, n); S_ = P1((0, 0), (.45, .006), (.66, .020), (.84, .062), (.94, .072), (1, .055)); o = dict(ro=.45)
    rows = [[(x + a * w, y + float(S_(abs(a))) * k, z + d) for a in u] for y, w, k, d in ((.285, .235, .2, -.275), (.330, .240, .55, -.265), (.350, .245, .9, -.235), (.338, .245, 1.1, -.10), (.315, .240, 1.2, .06), (.300, .230, 1.0, .17))]; m.grid(np.array(rows), IN_, VIN, out=np.tile([x, -1, z], (6, 1)), **o)
    B = [(.300, .225, 1.1, .170), (.36, .235, 1.4, .205), (.52, .245, 1.5, .262), (.66, .245, 1.4, .305), (.80, .225, .9, .345), (.87, .150, .4, .366), (.93, .120, .25, .380), (1.000, .110, .2, .392), (1.025, .090, .0, .410)]; f = [[(x + a * w, y, z + d - float(S_(abs(a))) * k) for a in u] for y, w, k, d in B]; b = [[(x + a * w * 1.02, y, z + d + .075 * (1 - a * a) ** .5) for a in u] for y, w, k, d in B]; m.grid(np.array(f), IN_, VIN, out=np.tile([x, .6, z + 9], (len(f), 1)), **o); m.grid(np.array(b), IN_, VIN, out=np.tile([x, .6, z - 1], (len(b), 1)), **o)
    for s in (-1, 1): m.quad([(x + s * .245, .345, z - .24), (x + s * .24, .33, z + .17), (x + s * .24, .18, z + .17), (x + s * .24, .18, z - .24)], IN_, VIN, n=(s, 0, 0), **o)
    m.quad([(x - .24, .18, z - .27), (x + .24, .18, z - .27), (x + .235, .29, z - .277), (x - .235, .29, z - .277)], IN_, VIN, n=(0, 0, -1), **o)
    if l == 0: [m.tube([V(x + s * .115, y + .004, z + d - .006) for y, d in ((.46, .243), (.60, .288), (.76, .333))], .004, IN_, (.05, .05, .05), seg=4) for s in (-1, 1)]
EYE = [-.365, 1.020, .425]; WHC = V(-.365, .790, .085)
def inside(m):
    l = m.l
    if l == 2: m.box((0, .62, .45), (.60, .20, .60), GEN, BLK); [m.box((s * .36, .90, .80), (.13, .11, .04), GEN, BLK) for s in (-1, 1)]; return
    P2 = m.panel2; m.box((0, .165, .10), (.74, .010, .80), IN_, CARP, ro=.95); m.quad([(-.72, .16, -.62), (.72, .16, -.62), (.68, .80, -.42), (-.68, .80, -.42)], IN_, BK, n=(0, 0, 1), ro=.95); m.quad([(-.74, .16, .78), (.74, .16, .78), (.62, .80, .92), (-.62, .80, .92)], IN_, CARP, n=(0, 0, -1), ro=.95); m.quad([(-.80, .795, .90), (.80, .795, .90), (.70, .80, 2.0), (-.70, .80, 2.0)], IN_, CARP, n=(0, 1, 0), ro=.95)
    for s in (-1, 1): bucket(m, s * .365, .395)
    # broad tunnel: it carries the console, whose plate is satin
    m.loft([(-.55, .33, .20, .19, 4), (-.12, .36, .150, .185, 4), (.30, .33, .135, .165, 4), (.78, .32, .130, .150, 4)], IN_, VIN, ro=.5); T_ = Fn(lambda x, z: (x, .548 - .085 * sst(-.02, .62, z) + 0 * x, z), (0, 1, 0)); P2(T_, rnd(Polygon([(-.105, .00), (.120, .00), (.125, .30), (.105, .50), (-.090, .50), (-.112, .30)]), .03), IN_, SAT, r=.006, depth=.02, h=.1, ro=.45); g = V(-.010, .540, .125)
    lathe(m, g, V(0, 1, .13), [(.070, .000), (.069, .012), (.052, .014), (.050, .006)], CHROME | IN, (.55, .55, .57), [18, 9][l], me=.9, ro=.22); lathe(m, g, V(0, 1, .13), [(.050, .008), (.030, .030), (.012, .055)], IN_, BK, [14, 8][l], ro=.7); m.rod(g + (0, .03, 0), g + (0, .125, .015), .0075, k=CHROME | IN, col=(.5, .5, .52), me=.9, ro=.2); m.lathe([(-.028, .006), (-.018, .019), (0, .0245), (.018, .020), (.027, .006), (.028, .001)], g + (0, .145, .017), IN_, BK, [14, 8][l], ax=1, ro=.2) if 0 else lathe(m, g + (0, .145, .017), V(0, 1, .13), [(.008, -.026), (.020, -.016), (.0245, 0), (.020, .016), (.008, .024), (.001, .025)], IN_, BK, [14, 8][l], ro=.2)
    m.tube([V(.150, .505, .47), V(.150, .555, .36), V(.148, .640, .20)], [.022, .017, .016], IN_, BK, seg=[9, 5][l], ro=.45); l == 0 and lathe(m, T_([(.03, .30)])[0], V(0, 1, .13), [(.040, .004), (.038, .002), (.001, .002)], IN_, BK, 18, ro=.5)
    # dash: a long low pad, the round-shouldered middle, the hood over the instruments
    wz = lambda x, y: float(wsz(np.array([x]), y)[0]); pad = [[(x, y - .045 * (abs(x) / .7) ** 2.5, max(z + .30 * (abs(x) / .7) ** 2.2 * k, wz(x, y - .045 * (abs(x) / .7) ** 2.5) + d)) for x in ys(-.66, .66, [21, 11][l])] for y, z, k, d in ((.845, -.36, .9, .030), (.885, -.22, .7, .045), (.890, -.10, .35, .09), (.880, -.055, .2, .12), (.850, -.040, .15, .13), (.72, -.055, .15, .1), (.60, -.20, .15, 0))]; m.grid(np.array(pad), IN_, DASH, out=np.tile([0, .74, -.3], (7, 1)), ro=.62)
    C_ = Fn(lambda x, y: (x, y, -.012 + .10 * (.86 - y) * 1.0 + 0 * x), (0, .1, 1)); face = rnd(Polygon([(-.120, .555), (.170, .555), (.185, .70), (.170, .82), (.10, .892), (-.02, .905), (-.115, .900), (-.128, .75)]), .035); P2(C_, face, IN_, (.040, .040, .042), r=.008, depth=.05, h=.09, eh=.04, ro=.5)
    m.loft([(-.13, .858, .165, .036, 3, -.365), (-.05, .874, .175, .044, 3, -.365), (-.010, .872, .168, .042, 3, -.365)], IN_, DASH, ro=.6)
    if l == 0:
        dials = [(-.365, .845, .046), (-.265, .838, .040), (-.452, .836, .023)]; Q_ = Fn(lambda x, y: (x, y, -.0135 + .0 * x), (0, 0, 1)); P2(Q_, rnd(rect(-.52, .79, -.205, .905), .035), IN_, (.010, .010, .011), r=0, h=.1, ro=.6)
        def dial(D, x, y, r, a): P2(D, Point(x, y).buffer(r, quad_segs=5), IN_, (.62, .62, .60), off=.002, r=0, h=.05, ro=.5); P2(D, Point(x, y).buffer(r + .003, quad_segs=5).difference(Point(x, y).buffer(r - .001, quad_segs=5)), CHROME | IN, (.4, .4, .41), off=.003, r=0, h=.05, ro=.2, me=.9); P2(D, LineString([(x, y), (x + r * .8 * math.cos(a), y + r * .8 * math.sin(a))]).buffer(.0014), IN_, (.70, .03, .02), off=.0035, r=0, h=.05); P2(D, unary_union([LineString([(x + r * f * math.cos(t), y + r * f * math.sin(t)) for f in (.80, .93)]).buffer(.0008) for t in np.linspace(-.7, 3.84, 7)]), IN_, (.02, .02, .02), off=.003, r=0, h=.05)
        [dial(Q_, x, y, r, 3.9) for x, y, r in dials]; [dial(C_, -.088, y, .024, 2.4) for y in (.868, .800, .732, .664)]; P2(C_, Point(-.085, .606).buffer(.011, quad_segs=5), IN_, (.60, .015, .012), off=.002, r=.002, depth=.006, h=.05, ro=.3)
        for x in (.018, .110):
            P2(C_, Point(x, .820).buffer(.040, quad_segs=5), IN_, (.008, .008, .009), off=.001, r=0, h=.05); P2(C_, Point(x, .820).buffer(.042, quad_segs=5).difference(Point(x, .820).buffer(.037, quad_segs=5)), IN_, BK, off=.004, r=.001, depth=.006, h=.05, ro=.4); m.ribbon(C_, [LineString([(x - math.sqrt(.037 ** 2 - t * t), .820 + t), (x + math.sqrt(.037 ** 2 - t * t), .820 + t)]) for t in np.arange(-.022, .028, .022)], .004, .004, .002, IN_, (.03, .03, .032), ro=.5)
        P2(C_, rnd(rect(-.030, .672, .150, .755), .006), IN_, (.014, .014, .015), off=.003, r=.002, depth=.004, h=.08, ro=.4); P2(C_, rect(.002, .682, .118, .746), IN_, (.02, .025, .035), off=.005, r=0, h=.1, ro=.12); [P2(C_, Point(x, .612).buffer(.019, quad_segs=5), IN_, BK, off=.014, r=.002, depth=.014, h=.05, ro=.45) for x in (-.012, .060, .130)]
        for x, w in ((-.62, .042), (.60, .042)): c = V(x, .80, .060); lathe(m, c, V(-.25 * np.sign(x), 0, 1), [(w, -.02), (w, .004), (w * .9, .006), (w * .88, -.004), (.001, -.004)], IN_, BK, 18, ro=.5)
        P2(Fn(lambda x, y: (x, y, .010 + .16 * np.clip((x - .2) / .5, 0, 1) ** 2), (0, 0, 1)), rnd(rect(.215, .655, .62, .715), .012), IN_, DASH, r=.006, depth=.02, h=.1, ro=.5)
        for x in (-.475, -.385): m.box((x, .33, -.36), (.026, .034, .005), CHROME | IN, (.35, .35, .36), rot=np.array([[1, 0, 0], [0, .8, .6], [0, -.6, .8]]), me=.8, ro=.4)
        m.box((-.285, .32, -.36), (.022, .055, .005), CHROME | IN, (.35, .35, .36), rot=np.array([[1, 0, 0], [0, .8, .6], [0, -.6, .8]]), me=.8, ro=.4)
    # wheel: thick rim, three broad spokes, round boss
    c, t = WHC, .40; X, U, ax = V(1, 0, 0), V(0, math.cos(t), -math.sin(t)), V(0, math.sin(t), math.cos(t)); R = .178; m.rod(c - ax * .02, c - ax * .16, .034, k=IN_, col=BK); m.tube([c + R * (X * math.cos(a) + U * math.sin(a)) for a in np.linspace(0, 2 * pi, [29, 13][l])], .0165, IN_, BK, seg=[8, 4][l], cap=False, ro=.42); lathe(m, c, ax, [(.082, -.040), (.080, -.012), (.070, -.002), (.050, .004), (.001, .006)], IN_, (.022, .022, .023), [22, 10][l], ro=.45)
    for a, w in ((.22, .034), (pi - .22, .034), (-pi / 2, .040)): d = X * math.cos(a) + U * math.sin(a); e = np.cross(ax, d); m.quad([c + d * .06 - e * w - ax * .006, c + d * .06 + e * w - ax * .006, c + d * .170 + e * w * .75, c + d * .170 - e * w * .75], IN_, BK, n=ax, ro=.45)
    if l == 0: snake(m, Fn(lambda u, v: tuple((c + ax * .0065)[i] + X[i] * u + U[i] * v for i in range(3)), ax), 0, 0, .034, .0005)
    q = V(0, 1.130, .165); m.box(q, (.105, .030, .010), GEN, BLK, b=.008, ro=.4); m.quad([q + V(a * .098, b * .024, .0108) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], MIRROR, (.8, .82, .84), n=(0, 0, 1), me=1, ro=.03); m.rod(q + (0, .02, -.008), q + (0, .030, -.02), .006, col=BLK)
def lining(m):                                         # door card, pillars, headliner: one side
    l = m.l
    if l == 2: return
    P2 = m.panel2; k = dict(r=0, depth=0, ro=.5); zy = lambda D, p: Polygon(sy(D, dense(p, .08)))
    P2(LOWS, zy(LOWS, [(-.40, .20), (-.40, .72), (-.10, .828), (.30, .845), (.86, .885), (1.0, .85), (.84, .30), (.80, .20)]).buffer(0).difference(WELL.buffer(.02)), IN_, VIN, off=-.050, h=.14, **k)
    dr = O['drip']; ws = O['ws']; i0 = int(np.argmax(WSO[:, 0])); zt = float(WSD([(0, 1.133)])[0, 2]); g = Polygon([*sy(FULL, [(-.03, .820)]), *dr[1:-1], *sy(FULL, [(.84, .840), (1.42, .900)]), *FULL.inv(HT([p for p in BKO if p[1] < 1.42]))[::-1], *FULL.inv(HT(np.stack([ys(0, 0, 9), ys(1.055, zt, 9)], 1))), *ws[i0:][::-1]]).buffer(0); P2(FULL, g, IN_, (.026, .026, .027), off=-.022, h=.10, r=0, depth=0, ro=.9)
    P2(FULL, zy(FULL, [(-.05, .78), (-.05, .830), (.30, .846), (.60, .858), (.85, .885), (.90, .885), (.90, .78)]).buffer(0), IN_, VIN, off=-.018, h=.14, **k); P2(FULL, zy(FULL, [(.90, .78), (.92, .90), (1.40, .950), (1.95, .945), (2.0, .78)]).buffer(0), IN_, CARP, off=-.030, h=.14, **k)
    if l == 0: a = LOWS.lift(sy(LOWS, [(.05, .70), (.42, .56)]), -.055)[0]; m.tube([a[0], a[0] - (.045, .02, 0), a[1] - (.045, -.02, 0), a[1]], .012, IN_, SAT, seg=6, round_=.03, ro=.4)
def under(m):
    l = m.l; b = lambda c, h, **o: m.box(c, h, GEN, BLK, ro=.9, **o); b((0, .150, .0), (.60, .012, .86)); b((0, .36, 1.40), (.50, .03, .60)); b((0, .33, -1.50), (.50, .03, .45)); b((0, .172, -1.70), (.52, .008, .24)); m.rod((-.72, RR, ZW), (.72, RR, ZW), .030, col=BLK, seg=[10, 6, 4][l]); b((0, .275, 1.92), (.66, .012, .16)); m.rod((-.72, RF, -ZW), (.72, RF, -ZW), .022, col=BLK, seg=[8, 5, 4][l])
    if l: return
    for s in (-1, 1): b((s * .50, .23, -ZW), (.18, .014, .10)); b((s * .50, .24, ZW), (.18, .014, .12)); m.rod((s * .50, .24, -ZW + .03), (s * .46, .60, -ZW + .04), .028, col=(.12, .12, .13)); m.tube([(s * .62, .20, -.70), (s * .72, .215, -.1), (s * .74, .225, .55), (s * .80, .238, .735)], .040, col=(.14, .14, .13), me=.5, ro=.5, seg=7)
    b((0, .24, ZW), (.16, .09, .18), b=.03); b((0, .27, 1.75), (.40, .06, .16), b=.03)
def viper(l):
    m = Mesh(l)
    for m.flip in (False, True): side(m); lining(m)
    m.flip = False; centre(m); inside(m); under(m)
    for i, (x, z) in enumerate(WHEELS): wheel(m, V(x, RF if i < 2 else RR, z), i)
    return m
if __name__ == '__main__':
    sg = (-1, 1); write('viper', viper, dict(wheels=[[x, RF if z < 0 else RR, z, RF if z < 0 else RR, .275 if z < 0 else .345] for x, z in WHEELS], ground=[.93, -2.10, 2.32], ws=[-.330, .895, .060, 1.133, .545], eye=EYE, mir=[[s * .905, .945, .0925, .070, .040] for s in sg], lamp=dict(h=[[s * .625, .600, -1.86, .08] for s in sg], t=[[s * .790, .795, 2.06, .06] for s in sg], r=[[s * .74, .692, 2.09, .03] for s in sg])))
