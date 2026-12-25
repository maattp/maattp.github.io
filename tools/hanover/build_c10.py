"""Chevrolet C10 of 1967, long Fleetside box, modelled here from scratch: python build_c10.py -> apps/hanover/cars/c10.bin
Every size was measured from seven photographs: the cameras and the points of a mirror-symmetric truck solved together, held by the published wheelbase (115 in) and length (188.5 in).
Tools (domains, panels with rolled edges, levels of detail, the file) come from build_fj.py. Here every surface is a formula, `Fn(u, v) -> point`; nothing is found by shooting rays.
Frame: nose -z, x right, y up, metres, origin on the ground midway between the axles. The right half is built and mirrored."""
import sys
from build_fj import *
from build_fj import P1, Fn, glyph as glyph_, Mesh, write
ZW, ZR, RT = 1.4950, 1.8080, .362; SH = (ZW - ZR) / 2     # axles; the long box (8 ft, 127 in between the axles).  Everything is drawn round the middle of the short truck and moved by SH at the end
G = .0045; WHT, CRM, SEATB, DASHB = (.80, .80, .77), (.62, .59, .50), (.020, .048, .115), (.022, .060, .150)
CREAM = (.78, .75, .66); KW = dict(me=0, ro=.34)                                # white enamel: bumper, grille, lamp surrounds
# ---------------------------------------------------------------- the body side: half width at a height, the soft crease, the blisters round the wheels
XS = P1((.36, .885), (.41, .897), (.46, .915), (.56, .953), (.625, .978), (.648, .983), (.668, .979), (.71, .969), (.80, .970), (.90, .971), (1.0, .961), (1.07, .940), (1.13, .910), (1.18, .892), (1.23, .882))
XB = P1((.36, .885), (.41, .897), (.46, .915), (.56, .953), (.625, .978), (.648, .983), (.668, .979), (.71, .969), (.80, .976), (.92, .985), (1.02, .983), (1.09, .958), (1.14, .917), (1.18, .882), (1.225, .872))
def hole(z0, back=.505, front=.485, top=.879):         # a wheel opening: nearly a half circle, a little flat on top, open at the foot
    a = np.linspace(-.18, pi + .18, 40); x, y = np.cos(a), np.sin(a); q = np.stack([z0 + np.where(x > 0, back, front) * np.sign(x) * np.abs(x) ** .92, .385 + (top - .385) * np.sign(y) * np.abs(y) ** .94], 1); return np.concatenate([[(q[0][0] + .015, .30)], q, [(q[-1][0] - .015, .30)]])
AF, AR = hole(-ZW, .392, .474), hole(ZR, .405, .392); OPEN = [Polygon([*a, (a[-1][0], .1), (a[0][0], .1)]) for a in (AF, AR)]; WELL = unary_union(OPEN)
def bulge(z, y, x0):                                   # the lip stands out to .986 whatever the side does behind it
    d = shapely.distance(shapely.points(np.stack([z, y], 1)), WELL); w = 1 - sst(.030, .125, d); return x0 + (.984 - x0) * w * sst(.34, .44, y)
ROWS = [.38, .43, .50, .57, .62, .648, .675, .72, .80, .88, .95, 1.01, 1.06, 1.10, 1.14, 1.18, 1.23, 1.30, 1.45, 1.60, 1.70]
def surf(f, out, rows=None): d = Fn(f, out); d.rows = rows; return d
# ---------------------------------------------------------------- the nose
zf = lambda x: -2.325 + .128 * (np.sqrt(np.asarray(x) ** 2 + .005 ** 2) - .005)                 # the face of the truck, a V in plan with a small nose
YS = P1((-2.30, .962), (-2.22, .975), (-2.13, 1.002), (-1.95, 1.026), (-1.45, 1.058), (-.95, 1.090), (-.80, 1.130), (-.70, 1.150)); XH = P1((-2.30, .786), (-2.1, .793), (-1.5, .815), (-.95, .836), (-.86, .872), (-.765, .902))
Y0 = .865; TAPER = lambda z: .042 * np.clip((-1.10 - z) / 1.0, 0, 1.2) ** 1.7
def sec(z, t):                                         # the fender in cross section: straight up the side to Y0, then over the shoulder to the seam of the hood
    b = np.clip(t, None, Y0); x = bulge(z, b, XS(b)) - TAPER(z); xs, ys = XH(z), YS(z); a = np.clip((t - Y0) / .245, 0, 1); c = 1 - a; X = c ** 3 * x + 3 * c * c * a * (x - .004) + 3 * c * a * a * (xs + .55 * (x - xs)) + a ** 3 * xs; return np.where(t > Y0, X, x), np.where(t > Y0, c ** 3 * Y0 + 3 * c * c * a * (Y0 + .60 * (ys - Y0)) + 3 * c * a * a * (ys + .002) + a ** 3 * ys, t)
TT = Y0 + .245; Z1, RF = -2.085, .080                 # ahead of Z1 the fender turns the corner on to the face
def fender(u, t):
    z = np.maximum(u, Z1); x, y = sec(z, t); e = 1e-3; xa, ya = sec(z, t - e); xb, yb = sec(z, np.minimum(t + e, TT - 1e-6)); d = np.stack([yb - ya, xa - xb], 1); d = unit(d); a = np.clip((Z1 - u) / .20, 0, 1) * pi / 2; q = RF * (1 - np.cos(a)); xe, ye = x - d[:, 0] * RF, y - d[:, 1] * RF
    x, y = x - d[:, 0] * q, y - d[:, 1] * q; return x, y, np.where(u < Z1, Z1 - np.sin(a) * (Z1 - zf(xe)), u)
FEN = surf(fender, lambda p=None: None, ROWS); FEN.out = lambda p: np.stack([p[:, 0] - .55, (p[:, 1] - .75) * 1.0, np.where(p[:, 2] < Z1, (p[:, 2] - Z1) * 6, 0)], 1); FE = Z1 - .20
FACE = surf(lambda x, y: (x, y, zf(x) + .02 * np.clip(.70 - y, 0, 1)), (0, 0, -1)); FACE.inv = lambda p: p[:, :2]
XC = P1((-2.34, .646), (-2.153, .649), (-1.62, .717), (-1.096, .789), (-.95, .806))                # the crease along each side, wider apart at the windscreen
EC = P1((0, 1.106), (.1, 1.121), (.3, 1.149), (.6, 1.184), (.9, 1.212), (1, 1.219)); EB = P1((0, 1.092), (.1, 1.100), (.3, 1.116), (.6, 1.137), (.9, 1.154), (1, 1.158))       # height in the middle, at the crease
def hood(a, v):
    """Half of the hood: a = distance from the middle, v = 0 lip, 1 the break above the lettering, 2 the foot of the windscreen.  Measured from five photographs solved together: two gently crowned
    planes, a low spine between them that ends in a small beak just behind the break, a crease along each side, a fall outside it that flattens out towards the fender"""
    f = np.clip(v, 0, 1); q = np.clip(v - 1, 0, 1); zl, zb = zf(a) - .010, -2.235 + .125 * (np.sqrt(a * a + .005 ** 2) - .005); z = np.where(v < 1, zl + f * (zb - zl), zb + q * (hoodZ(a) - zb)); c, x1 = XC(z), XH(z) - 1.5 * G; u = (a / c).clip(0, 1)
    lip = .968 - .008 * u; top = EC(q) - (EC(q) - EB(q)) * u ** 1.5; e = np.where(v < 1, lip + (EC(0) - (EC(0) - EB(0)) * u ** 1.5 - lip) * f + .006 * np.sin(pi * f), top); b, h = spine(v); y = e + h * (1 - a / b).clip(0, 1)
    w = ((a - c) / (x1 - c)).clip(0, 1); t = (w / .60).clip(0, 1); k = .80 * (1 - (1 - t) ** 1.9) + .20 * w; return a, np.where(w > 0, e + (YS(z) - e) * k, y), z
def spine(v): q = np.clip(v - 1, 0, 1); return .040 - .026 * q, np.where(v > 1, (.017 - .011 * q) * np.minimum(q / .042, 1), 0)       # half width, height
def hoodCols(v, l):                                    # where the grid runs: on every crease, and a few millimetres to each side of it
    c = .7
    for _ in range(5): c = float(XC(hood(np.array([c]), np.array([v]))[2][0]))
    b = float(spine(np.array([v]))[0][0]); x = .72
    for _ in range(4): x = float(XH(hood(np.array([x]), np.array([v]))[2][0])) - 1.5 * G
    o = [0, .06, .5, .93, 1, 1.07] if l == 0 else [0, 1]; o = [b * k for k in o] + [b + .0 + (c - b) * k for k in ([.06, .16, .3, .45, .6, .75, .9] if l == 0 else [.5] if l == 1 else [])] + ([c - .008, c - .002, c + .002, c + .008] if l == 0 else [c]); c += .008 * (l == 0); return np.array(o + [c + (x - c) * k for k in ([.08, .16, .25, .33, .42, .52, .64, .76, .88, 1] if l == 0 else [.3, .5, 1] if l == 1 else [.4, 1])])
LET = Fn(lambda x, v: (x, hood(np.abs(x), v)[1], hood(np.abs(x), v)[2]), (0, .5, -1))
hoodZ = lambda x: -1.005 + .055 * (np.abs(x) / .84) ** 2              # the rear edge of the hood
# ---------------------------------------------------------------- doors, cab
SF = P1((.40, -.722), (.55, -.752), (.66, -.768), (.90, -.768), (1.05, -.757), (1.14, -.735)); SR = P1((.40, .232), (.55, .256), (.66, .270), (.90, .266), (1.10, .240), (1.225, .216)); BELT, FOOT = 1.228, .440
XG = lambda y: .884 - .245 * (y - BELT) - .06 * np.clip(y - 1.55, 0, 1) ** 1.3
sideX = lambda z, y: np.where(y < BELT, bulge(z, np.minimum(y, BELT), XS(np.minimum(y, BELT))), XG(y))
ZB = lambda y: np.interp(y, [.36, .60, 1.23, 1.70], [.350, .376, .380, .334]); RC = lambda y: np.interp(y, [.36, 1.20, 1.30, 1.7], [.05, .05, .105, .110])
def cabside(u, y): z1 = ZB(y) - RC(y); a = np.clip((u - .30) / .20, 0, 1) * pi / 2; t = ((u - z1) / 1).clip(None, 0); x = sideX(np.minimum(u, z1), y); k = u > .30; w = np.clip((u - .20) / .10, 0, 1); z = np.where(k, z1 + np.sin(a) * RC(y), np.where(u > .20, .20 + (z1 - .20) * w, u)); return np.where(k, x - RC(y) * (1 - np.cos(a)), x), y, z
CAB = surf(cabside, lambda p: np.stack([p[:, 0] - .5, p[:, 0] * 0, p[:, 2] - .1], 1), ROWS); BACK = surf(lambda x, y: (x, y, ZB(y) + 0 * x), (0, 0, 1))
wz = lambda x, y: -.880 + .925 * (y - 1.264) + .105 * (np.abs(x) / .765) ** 2.4; WS = surf(lambda x, y: (x, y, wz(x, y)), (0, .7, -1)); wsx = lambda y: .768 - .150 * (y - 1.264)
# ---------------------------------------------------------------- the box
B0, ZE = .393, P1((.36, 2.945), (.53, 2.966), (.70, 2.975), (.90, 2.973), (.97, 2.966), (1.04, 2.946), (1.10, 2.917), (1.23, 2.880)); RB = .030
def boxside(u, y): z1 = ZE(y) - RB; a = np.clip((u - 2.94) / .05, 0, 1) * pi / 2; x = bulge(np.minimum(u, 2.82), y, XB(y)); w = np.clip((u - 2.82) / .12, 0, 1); return x - RB * (1 - np.cos(a)), y, np.where(u > 2.94, z1 + np.sin(a) * RB, np.where(u > 2.82, 2.82 + (z1 - 2.82) * w, u))
BOX = surf(boxside, lambda p: np.stack([p[:, 0] - .5, p[:, 0] * 0, (p[:, 2] - 2.92).clip(0) * 9], 1), ROWS); TAIL_ = surf(lambda x, y: (x, y, ZE(y) + 0 * x), (0, 0, 1)); RAIL = 1.222
NO = LineString([(9, 9), (9, 9.1)]); ys = lambda a, b, n=8: np.linspace(a, b, n)
def glyph(c, w=.8, t=.20):
    if c == 'H': return unary_union([rect(0, 0, t, 1), rect(w - t, 0, w, 1), rect(0, .5 - t / 2, w, .5 + t / 2)])
    if c == 'L': return unary_union([rect(0, 0, t, 1), rect(0, 0, w, t)])
    if c == 'V': return Polygon([(0, 1), (t * 1.15, 1), (w / 2, t * 1.5), (w - t * 1.15, 1), (w, 1), (w / 2 + t * .62, 0), (w / 2 - t * .62, 0)])
    if c == '1': return unary_union([rect(w / 2 - t / 2, 0, w / 2 + t / 2, 1), Polygon([(w / 2 - t / 2, 1), (w * .12, .78), (w * .12, .62), (w / 2 - t / 2, .78)])])
    return glyph_('O' if c == '0' else c, w, t)
def text(t, x, y, h, w=.8, gap=.22, sx=1, pen=.20):
    u = -(len(t) * w + gap * (len(t) - 1)) / 2; g = []
    for c in t: g.append(affinity.translate(affinity.scale(affinity.translate(glyph(c, w, pen), u, 0), h * sx, h, origin=(0, 0)), x, y)); u += w + gap
    return g
def tie(x, y, w, h, k=.17): a, b, c = w / 2, h / 2, w * .20; s = h * k * 2; return Polygon([(-a, -b * .48), (-c - s * .1, -b * .48), (-c - s * .1, -b), (c - s * .1, -b), (c - s * .1, -b * .48), (a - s, -b * .48), (a, b * .48), (c + s * .1, b * .48), (c + s * .1, b), (-c + s * .1, b), (-c + s * .1, b * .48), (-a + s, b * .48)]) if 0 else affinity.translate(affinity.skew(unary_union([rect(-a, -b * .52, a, b * .52), rect(-c * .92, -b, c * .92, b)]), 21, origin=(0, 0)), x, y)
RIMF = dict(col=(.012, .012, .013), k=GEN)
def well(m, A, z0):                                    # the dark inside of a wheel house, and the turned-in lip in the body colour
    l = m.l; A = A[A[:, 1] > .405]; a = A[::[1, 2, 5][l]]; a = a if tuple(a[-1]) == tuple(A[-1]) else np.concatenate([a, A[-1:]]); X = .950; r = lambda x, d=0.: np.stack([np.full(len(a), x), a[:, 1] + d, a[:, 0]], 1)
    xi = .60 if z0 < 0 else .665; G_ = np.array([r(X), r(xi, .02 if z0 < 0 else 0)]); m.grid(G_, GEN, (.012, .012, .013), out=np.tile([.8, 9., z0], (2, 1)), ro=.95); w = G_[1]; c = V(xi, .55, z0); m.tri(np.stack([np.repeat(c[None], len(w) - 1, 0), w[:-1], w[1:]], 1), np.tile([1., 0, 0], (len(w) - 1, 3, 1)), np.zeros((len(w) - 1, 3, 2)), GEN, (.012, .012, .013), ro=.95)
def tub(m, x0, W=.222, H=.285, S=.485, Y=.668):        # the wheel house in the box: one pressing, arched along the box, its inner edge well rounded, on a flat flange bolted to the floor
    l = m.l; s = np.sin(ys(-pi / 2, pi / 2, [29, 13, 7][l])); t = ys(0, pi / 2, [13, 7, 4][l]); h = H * np.abs(1 - np.abs(s) ** 2.5) ** .56; w = W * np.abs(1 - np.abs(s) ** 7) ** .30; e = 2 / 3.3
    R_ = [np.stack([x0 - w * np.cos(q).clip(0) ** e, Y + .004 + h * np.sin(q).clip(0) ** e, ZR + S * s], 1) for q in t]; m.grid(np.array(R_), PAINT, BLK, out=np.tile([x0, Y - .1, ZR], (len(t), 1)))
    if l == 2: return
    d = .030; a = np.concatenate([[(x0, ZR - S - d)], [(x0 - W - d + .06 * (1 - math.sin(q)), ZR - S - d + .06 * (1 - math.cos(q))) for q in ys(0, pi / 2, 6)], [(x0 - W - d + .06 * (1 - math.sin(q)), ZR + S + d - .06 * (1 - math.cos(q))) for q in ys(pi / 2, 0, 6)], [(x0, ZR + S + d)]]); g = lambda k, y: np.stack([x0 - (x0 - a[:, 0]) * k, np.full(len(a), y), ZR + (a[:, 1] - ZR) * k], 1)
    m.grid(np.array([g(1., Y - .001), g(.998, Y + .005), g(.80, Y + .005)]), PAINT, BLK, out=np.tile([x0, Y - .4, ZR], (3, 1)))
    if l == 0: [m.rod((x, Y + .004, z), (x, Y + .0095, z), .0075, k=PAINT, col=BLK, seg=7) for x, z in [*[(x0 - W - .016, ZR + q) for q in ys(-.40, .40, 6)], *[(x0 - q, ZR + i * (S + .016)) for q in (.05, .15) for i in (-1, 1)]]]
def body(m):                                           # one side
    l = m.l; P2 = m.panel2; cut = WELL; er = dict(r=.004, depth=.022)
    # fender: the side, the shoulder, round the corner to the face; its rear edge is the door seam
    f = Polygon([(FE, .640), (FE, TT - 1e-4), *[(z, TT - 1e-4) for z in np.arange(FE + .05, -.80, .05)], *[(float(SF(YS(-.75) if t > 1.08 else t)) - G, t) for t in ys(TT - 1e-4, .400, 14)], (-.955, .385), (-1.955, .400), (-2.10, .440), (-2.16, .56)])
    if l == 2:                                         # from far away a coarse sheet that follows the arch
        us = [FE, Z1 - .09, -1.972, -1.874, -1.695, -1.50, -1.33, -1.18, -1.10, -.768]; lo = [.60, .46, .41, .70, .84, .879, .84, .70, .41, .41]; tt = lambda q: np.array([a + (TT - 1e-4 - a) * q for a in lo]); m.grid(np.array([FEN(np.stack([us, tt(q)], 1)) for q in (0, .35, .68, .84, 1)]), PAINT, BLK, out=np.tile([.3, .5, -1.4], (5, 1)))
    else: P2(FEN, f.buffer(0).difference(cut), open_=LineString([(FE, 0), (FE, 2)]), h=[.045, .060][l], eh=[.030, .040][l], **er)
    well(m, AF, -ZW); well(m, AR, ZR)
    # door: skin, window frame, vent pane, glass
    d = [(float(SF(min(t, 1.14))) + G - .0 + .10 * max(t - 1.14, 0), t) for t in ys(FOOT + G, BELT - .003, 14)]; q = Polygon([*d, *[(float(SR(t)) - G, t) for t in ys(BELT - .003, FOOT + G, 12)]]); P2(CAB, q, h=[.060, .08, .045][l], eh=[.035, .05, .03][l], **er)
    fr = rnd(Polygon([(-.690, BELT), (-.640, 1.262), (-.365, 1.662), (-.33, 1.682), (.02, 1.690), (.098, 1.680), (.150, 1.640), (.190, 1.45), (.212, BELT)]), .010); gl = rnd(Polygon([(-.622, BELT + .024), (-.340, 1.640), (.03, 1.648), (.072, 1.635), (.108, 1.600), (.146, 1.45), (.168, BELT + .024)]), .012)
    P2(CAB, fr.difference(gl), off=-.004, **er); P2(CAB, gl.buffer(.004), GLASS, (.5, .5, .5), off=-.018, r=0, depth=0, h=.12, ro=.03)
    if l < 2:
        P2(CAB, gl.difference(gl.buffer(-.011)), GEN, (.012, .012, .013), off=-.008, r=0, ro=.6); vp = LineString([(-.440, BELT + .02), (-.352, 1.642)]); m.ribbon(CAB, [vp], .020, .006, -.012, CHROME, (.55, .55, .57), me=.9, ro=.22); m.ribbon(CAB, [LineString([(-.672, BELT + .010), (.196, BELT + .010)])], .012, .006, .0, CHROME, (.55, .55, .57), me=.9, ro=.22)
        P2(CAB, rnd(Polygon([(-.690, BELT - .02), (-.355, 1.690), (.10, 1.695), (.205, 1.45), (.225, BELT - .02), (.21, .47), (-.70, .47)]), .01).difference(gl.buffer(-.004)), GEN | IN, DASHB, off=-.045, r=0, depth=0, h=.14, ro=.55)
    # the pillar between door and windscreen, one bent sheet
    t = ys(0, 1, [19, 5, 3][l]); ya, yb = BELT - .13 + t * (1.700 - BELT + .13), 1.120 + t * (1.690 - 1.120); za = np.where(ya < BELT, -.735 + .10 * (ya - 1.13), -.690 + (ya - BELT) * .70); A = np.stack([np.where(ya < BELT, XS(ya), XG(ya)) - .001, ya, za - G], 1); xb = wsx(yb) - .004; B = np.stack([xb, yb, wz(xb, yb) - .004], 1); M_ = (A + B) / 2 + np.stack([.030 * np.ones(len(t)), .004 * np.ones(len(t)), -.034 * np.ones(len(t))], 1) * sst(.05, .34, t)[:, None]
    rows = [(1 - s) ** 2 * A + 2 * s * (1 - s) * M_ + s * s * B for s in ys(0, 1, [11, 4, 2][l])]; m.grid(np.array(rows), PAINT, BLK, out=np.tile([.2, 1.3, .2], (len(rows), 1)))
    # cab corner behind the door, below and above the belt
    c = Polygon([*[(float(SR(t)) + G, t) for t in ys(.395, BELT, 12)], (.216, 1.45), (.176, 1.650), (.130, 1.712), (.50, 1.712), (.50, .395)]); P2(CAB, c.buffer(0), open_=LineString([(.50, 0), (.50, 2)]), h=[.045, .07, .07][l], eh=[.030, .062, .062][l], **er)
    P2(CAB, Polygon([(-.72, .395), (-.725, FOOT - G), (.236, FOOT - G), (.230, .395)]), **er)
    # box side with the corner turned on to the tail, rail, inner wall, wheel box
    b = Polygon([(B0, .400), (B0, RAIL), (2.99, RAIL), (2.99, .470), (2.52, .420)]); P2(BOX, b.difference(cut), open_=LineString([(2.99, 0), (2.99, 2)]), h=[.060, .08, .045][l], eh=[.030, .05, .025][l], **er)
    x0, x1, z0, z1 = .795, .872, B0 + .002, 2.882; m.quad([(x0, RAIL + .003, z0), (x1, RAIL + .003, z0), (x1, RAIL + .003, z1), (x0, RAIL + .003, z1)], PAINT, BLK, n=(0, 1, 0)); m.quad([(x0, .655, z0), (x0, RAIL + .003, z0), (x0, RAIL + .003, z1), (x0, .655, z1)], PAINT, BLK, n=(-1, 0, 0)); m.quad([(x0, .45, z0), (.90, .45, z0), (x1, RAIL, z0), (x0, RAIL, z0)], PAINT, BLK, n=(0, 0, -1))
    if l < 2: m.tube([(x1 - .004, RAIL + .001, z0), (x1 - .004, RAIL + .001, z1)], .006, PAINT, BLK, cap=False)
    tub(m, x0)
    if l == 0: [m.box((x0 - .002, .95, z), (.007, .27, .022), PAINT, BLK, b=.004) for z in (.62, 1.00, 2.56, 2.82)]
    # tail lamp: clear above, red below, in a bright frame
    cr = Polygon([(.876, .47), *[(float(BOX([(2.99, t)])[0, 0]) + .0005, t) for t in ys(.47, RAIL, 16)], (.80, RAIL), (.80, 1.05), (.876, 1.05)]).buffer(0); P2(TAIL_, cr.difference(rect(0, 1.05, .876, 2)), open_=NO, h=.07, r=0, depth=.02)
    wl = Polygon([(.882, .936), (.953, .936), (.953, .976), *[(.921 + .032 * math.cos(a), .980 + .032 * math.sin(a)) for a in ys(0, pi / 2, 7)], (.882, 1.012)]).buffer(0); rl = rnd(rect(.880, .684, .954, .922), .006)      # lamps: a white one with a round shoulder, below it the red one; no bright frames
    P2(TAIL_, wl, REV, (.66, .66, .64), off=.010, r=.005, depth=.014, h=.06, ro=.18); [P2(TAIL_, g, CHROME, (.45, .45, .46), off=.004, r=.002, depth=.008, h=.06, me=.8, ro=.3, lod=1) for g in (rl, wl.buffer(.0035))]; P2(TAIL_, rl.buffer(-.0035), TAIL, RED, flat=.5625, off=.010, r=.004, depth=.010, h=.06, ro=.16)
    if l == 0: [m.rod(TAIL_.lift([(x, y)], .008)[0][0], TAIL_.lift([(x, y)], .0125)[0][0], .0036, k=CHROME, col=(.55, .55, .56), me=.9, ro=.3, seg=7) for x, y in ((.917, .911), (.917, .695), (.892, 1.002), (.944, .944))]
    P2(TAIL_, rl.buffer(-.0035).intersection(rect(0, .74, 2, .84)), BLINK, RED, flat=1 / 12, off=.013 if l < 2 else .016, r=.002, depth=.004, h=.06, ro=.16)
    # white lamp surround, sealed beam
    xl, yl = .757, .791; D = LAMP; at_ = lambda x, y, o: D.lift(np.stack([x, y], 1), o)[0]; N = [72, 24, 10][l]; a = np.linspace(0, 2 * pi, N + 1); ca, sa = np.cos(a), np.sin(a)
    if l == 2: P2(D, BZ, ALLOY, WHT, off=.006, r=0, h=.06, eh=.03, **KW); P2(D, Point(xl, yl).buffer(.083, quad_segs=2), HEAD, (.72, .74, .78), off=.016, r=0, depth=0, me=.3, ro=.14, h=.04)
    else:
        ho = lambda d: np.array([(lambda g: max(shapely.distance(Point(xl, yl), Point(k)) for q in getattr(g, 'geoms', [g]) for k in q.coords))(LineString([(xl, yl), (xl + x * .4, yl + y * .4)]).intersection(BZ.buffer(-d).exterior)) for x, y in zip(ca, sa)])
        rows = [at_(xl + ho(d) * ca, yl + ho(d) * sa, o) for d, o in ((0, -.003), (.001, .007), (.004, .0095), (.008, .009), (.011, .004))]; m1 = ho(.011); rows += [at_(xl + (m1 * (1 - k) + .087 * k) * ca, yl + (m1 * (1 - k) + .087 * k) * sa, .004 - .020 * k ** .8) for k in (.25, .6, 1)]; m.grid(np.array(rows[::[1, 2][l]] if l == 0 else [*rows[::2], rows[-1]]), ALLOY, WHT, out=np.tile([.75, .8, 60.], (len(rows) if l == 0 else 5, 1)), closed=True, **KW)
        ring = lambda q, o: at_(xl + q * .88 * ca, yl + q * .88 * sa, o); m.grid(np.array([ring(.100, -.016), ring(.0985, -.006), ring(.0955, -.004), ring(.092, -.008)]), CHROME, (.6, .6, .62), out=np.tile([xl, yl, 60.], (4, 1)), closed=True, me=1, ro=.16)
        m.grid(np.array([ring(q, .012 - .020 * (q / .093) ** 2) for q in (.001, .03, .055, .075, .093)][::[1, 2][l]]), LENS, (.8, .8, .8), out=np.tile([xl, yl, 60.], ([5, 3][l], 1)), closed=True, ro=.04); P2(D, Point(xl, yl).buffer(.063, quad_segs=6), HEAD, (.80, .81, .82), off=-.034, r=0, depth=0, me=0, ro=.5, h=.04); m.grid(np.array([ring(.070, -.036), ring(.085, -.024), ring(.094, -.008)]), ALLOY, (.62, .63, .66), out=np.tile([xl, yl, -9], (3, 1)), closed=True, me=.35, ro=.2)
        if l == 0: [m.rod(at_(np.array([x]), np.array([y]), .0035)[0], at_(np.array([x]), np.array([y]), .0065)[0], .0045, k=CHROME, col=(.3, .3, .3), me=.8, ro=.4, seg=7) for x, y in ((.668, .888), (.834, .880), (.672, .696), (.838, .692))]
    # mirror on its arm, handle, lock, badge
    # the mirror: a wide chrome head with a back of four flat faces, turned a little to the driver, on an arm that leans back from a wedge on the door
    BJ = V(1.005, 1.236, -.405); t_ = math.radians(28); gn, wd = V(-math.sin(t_), 0, math.cos(t_)), V(math.cos(t_), 0, math.sin(t_)); MC = BJ + gn * .040 + wd * .004 + (0, .024, 0); hw, hh = .086, .064; at3 = lambda u, v, w: MC + wd * u + V(0, v, 0) + gn * w
    if l == 2: m.box(tuple(MC), (.080, hh, .014), CHROME, (.55, .55, .57), me=.9, ro=.2)
    else:
        o = [(u * (1 + .035 * (v > 0)), v) for u, v in list(rnd(rect(-hw, -hh, hw, hh), .014, [4, 1][l]).exterior.coords)]; ap = at3(-.004, -.024, -.030); e_ = [at3(u, v, -.004) for u, v in o]
        for a, b in zip(e_, e_[1:]):                   # each face slightly hollow, a sharp edge between two of them: a flat one mirrors a single spot, and turns black when that is the road
            n = np.cross(a - ap, b - ap); n = n / (np.linalg.norm(n) + 1e-12); n = n if n @ gn < 0 else -n; N3 = [n + V(0, .30, 0)] + [n + (q - MC) * (3.2, 5.5, 3.2) for q in (a, b)]; m.tri(np.array([[ap, a, b]]), np.array([[q / np.linalg.norm(q) for q in N3]]), np.zeros((1, 3, 2)), CHROME, (.72, .72, .74), me=1, ro=.20)
        rg = lambda k, w: [at3(u * k, v * k, w) for u, v in o]; m.grid(np.array([rg(1, -.004), rg(1.012, .000), rg(1.012, .005), rg(.985, .007), rg(.955, .005)]), CHROME, (.6, .6, .62), out=np.tile(MC, (5, 1)), closed=True, me=1, ro=.14)
        c_ = [at3(u, v, .0052) for u, v in ((-hw * .965, -hh * .955), (hw * .965, -hh * .955), (hw * .985, hh * .955), (-hw * .985, hh * .955))]; m.quad([tuple(x) for x in c_], MIRROR, (.8, .82, .84), n=tuple(gn), me=1, ro=.03)
    if l < 2:
        wg = Polygon([(-.612, 1.178), (-.600, 1.160), (-.535, 1.155), (-.474, 1.163), (-.466, 1.176), (-.530, 1.186), (-.604, 1.190)]); P2(CAB, wg.buffer(.003), GEN, (.012, .012, .013), off=.003, r=.001, depth=.006, h=.05, eh=.03, ro=.6); P2(CAB, wg, CHROME, (.6, .6, .62), off=.014, r=.005, depth=.012, h=.04, eh=.02, me=1, ro=.15)
        b0, b1 = CAB.lift([(-.590, 1.174), (-.530, 1.180)], .015)[0]; m.tube([b0, b1 + V(.022, .014, 0), BJ + (-.004, -.002, -.040)], [.012, .010, .0085], CHROME, (.6, .6, .62), round_=.04, me=1, ro=.15); m.rod(BJ + (-.004, -.002, -.046), BJ + (0, 0, .006), .0105, k=CHROME, col=(.6, .6, .62), me=1, ro=.15)
        h = CAB([(.075, 1.092), (.205, 1.092)]); m.tube([h[1] - (.006, 0, 0), h[1] + (.034, .002, -.006), h[0] + (.030, .002, .012), h[0] - (.006, 0, 0)], [.012, .013, .011, .009], CHROME, (.6, .6, .62), round_=.02, me=1, ro=.16); k = CAB.lift([(.172, 1.012)], .002)[0][0]; m.rod(k - (.01, 0, 0), k + (.004, 0, 0), .011, k=CHROME, col=(.6, .6, .62), me=1, ro=.2)
        s_ = 1 if m.flip else -1; bd = tie(0, 0, .142, .052); bd = affinity.scale(bd, s_, 1, origin=(0, 0)); at = lambda g, u, v: affinity.translate(g, u, v)
        P2(FEN, at(bd, -.955, .902), CHROME, (.6, .6, .62), off=.004, r=.002, depth=.005, h=.05, eh=.03, me=1, ro=.18); P2(FEN, at(bd.buffer(-.0065, join_style=2), -.955, .902), GEN, (.60, .085, .012), off=.0062, r=0, h=.05, eh=.03, ro=.25); [P2(FEN, at(g, -.948, .826), CHROME, (.6, .6, .62), off=.004, r=.001, depth=.005, h=.04, eh=.04, me=1, ro=.18) for g in text('10', 0, 0, .040, .62, .16, s_, .24)]
BZ = rnd(Polygon([(.648, .904), (.834, .899), (.856, .876), (.853, .692), (.838, .678), (.654, .680)]), .014)
LAMP = surf(lambda x, y: (x, y, zf(x) + .02 * np.clip(.70 - y, 0, 1)), (0, 0, -1))
def centre(m):
    l = m.l; P2 = m.panel2; mir = lambda p: [*p, *[(-x, y) for x, y in p[::-1]]]; ch = dict(me=1, ro=.18)
    # hood, its foot at the windscreen with the air slots
    V0 = ([0, .04, .15, .3, .45, .6, .75, .88, .965, .992, 1.008, 1.022, 1.042, 1.056, 1.09, 1.15, 1.25, 1.37, 1.5, 1.63, 1.76, 1.88, 1.96, 2] if l == 0 else [0, .5, .97, 1.02, 1.4, 2] if l == 1 else [0, 1, 2]); g = []
    for v in V0: a = hoodCols(v, l); g.append(np.stack(hood(a, np.full(len(a), float(v))), 1))
    g = np.array(g); e0 = g[0]; g = np.concatenate([[e0 + (0, -.022, .022), e0 + (0, -.010, .002)] if l == 0 else [e0 + (0, -.015, .01)], g, [g[-1] + (0, -.012, .003)]]) if l < 2 else g; k = g[:, -1:]; g = np.concatenate([g, k + (.003, -.003, 0), k + (.004, -.020, 0)], 1) if l == 0 else g
    full = np.concatenate([g[:, :0:-1] * [-1, 1, 1], g], 1); m.grid(full, PAINT, BLK, out=np.tile([0, .3, -1.6], (len(full), 1)))
    cy = lambda x, z: 1.206 - .076 * (np.abs(x) / .84) ** 2.4 + .034 * sst(-.98, -.78, z - .10 * (np.abs(x) / .8) ** 2) * (1 - .55 * sst(.70, .92, np.abs(x))); cz = cy; co = lambda x, z: cz(x, z) + (YS(z) + .004 - cz(x, z)) * sst(.70, .86, np.abs(x))
    def cy(x, z):                                      # the section of the hood runs on, its crease and all, spreads with the fender and climbs a little to the glass
        x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float)); a = np.abs(x); c = .806; e = np.maximum(XH(z), .838); b = np.where(a > c, c + (a - c) * (.834 - c) / (e - c), a).clip(0, .834); y = hood(b.ravel(), np.full(a.size, 2.))[1].reshape(a.shape); w = sst(c, .834, b); return y + (YS(z) + .004 - YS(-.952)) * w + .030 * sst(-.98, -.76, z - .10 * (a / .8) ** 2) * (1 - w)
    CW = surf(lambda x, z: (x, cy(x, z), z), (0, 1, 0)); we = [(x, float(wz(x, 1.246)) + .03) for x in ys(0, .765, 9)]
    P2(CW, Polygon(mir([*[(x, hoodZ(x) + .008) for x in ys(0, .838, 9)], (.880, -.86), (.893, -.762), (.872, -.735), (.80, -.62), *[(a, b + .08) for a, b in we[::-1]]])).buffer(0), r=.002, depth=.02, h=[.022, .07, .07][l], eh=[.02, .05, .05][l])
    if l == 0: [P2(CW, rect(x - .021, hoodZ(x) + .022 + j * .017, x + .021, hoodZ(x) + .031 + j * .017), GEN, (.008, .008, .009), off=.0012, r=0, h=.2, eh=.2, ro=.9) for x in np.arange(-.60, .601, .05) for j in range(4)]
    # face: panel, two long openings in white frames with bars behind, amber lamps, bow tie
    edge = FEN([(FE, t) for t in ys(.640, TT - 1e-3, 26)]); fo = lambda x0, x1, y0, y1, r=.020: rnd(rect(-x1, y0, x1, y1), r); U, L_ = fo(0, .625, .809, .905), fo(0, .625, .681, .776); lip = [(x, .960) for x in ys(.770, 0, 9)]
    pn = Polygon(mir([(0, .600), (.84, .600), *[(float(p[0]), float(p[1])) for p in edge], *lip])).buffer(0); P2(FACE, pn.difference(unary_union([U.buffer([-.006, -.010, 0][l]), L_.buffer([-.006, -.010, 0][l]), *([] if l == 2 else [affinity.scale(BZ, q, 1, origin=(0, 0)).buffer(-.008) for q in (-1, 1)])])) if l < 2 else pn, open_=LineString([(edge[0][0], .6), *[(p[0], p[1]) for p in edge]]), h=[.05, .08, .08][l], eh=[.025, .030, .012][l], r=.003, depth=.01, extra=[(0., y) for y in (.625, .655, .795, .925, .945)])
    if l < 2:                                          # a dark bay with the radiator, its side members, a cross bar and the latch of the hood
        K9 = (.006, .006, .007); b = lambda c, h, col=K9, **o: m.box(c, h, GEN, col, **{'ro': .9, **o}); b((0, .795, -2.02), (.70, .16, .006)); b((0, .945, -2.13), (.68, .004, .11)); b((0, .645, -2.13), (.68, .004, .11)); [b((q * .655, .795, -2.13), (.004, .15, .11)) for q in (-1, 1)]
        b((0, .795, -2.060), (.400, .140, .012), (.030, .030, .031), ro=.55, me=.4); [b((q * .425, .795, -2.075), (.022, .145, .016), (.018, .018, .019), ro=.6) for q in (-1, 1)]
        if l == 0: [b((x, .795, -2.074), (.0022, .138, .002), (.060, .060, .062), ro=.5, me=.5) for x in np.arange(-.384, .385, .024)]; [b((0, y, -2.076), (.392, .0022, .001), (.045, .045, .047), ro=.5, me=.5) for y in np.arange(.68, .92, .024)]; b((0, .868, -2.17), (.030, .070, .010), (.045, .045, .046), ro=.5, me=.5); b((0, .800, -2.15), (.60, .012, .010), (.020, .020, .021), ro=.6)
    for i, g in enumerate((U, L_)):                    # a slim rolled frame; behind it walls and a sloping shelf run back to a dark slot
        if l == 2: P2(FACE, g, ALLOY, (.62, .62, .60), off=.045, r=0, **KW); P2(FACE, rect(-.60, g.bounds[1] + .044, .60, g.bounds[3] - .018), GEN, (.012, .012, .013), off=.056, r=0, depth=0, ro=.8); continue
        q = shapely.geometry.polygon.orient(g).exterior; c = np.array(shapely.segmentize(q, [.035, .12][l]).coords)[:-1]; c = np.concatenate([[a] if a[0] * b[0] >= 0 or abs(a[0] - b[0]) < 1e-6 else [a, a + (b - a) * (a[0] / (a[0] - b[0]))] for a, b in zip(c, np.roll(c, -1, 0))]); c = np.concatenate([c, c[:1]]); e = np.roll(c[:-1], -1, 0) - np.roll(c[:-1], 1, 0); n = unit(np.stack([-e[:, 1], e[:, 0]], 1)); n = np.concatenate([n, n[:1]])
        R = lambda d, o: (lambda w: np.stack([w[:, 0], w[:, 1], zf(w[:, 0]) - o], 1))(c + n * d); y0, y1 = g.bounds[1], g.bounds[3]; back = R(.020, -.060); f_ = ((c[:, 1] - y0) / (y1 - y0)).clip(0, 1); back[:, 1] = y0 + .024 + (y1 - .015 - y0 - .024) * f_; back[:, 0] *= .975
        pr = [(0, -.004), (.0008, .006), (.0035, .0092), (.0085, .0100), (.0125, .0085), (.0150, .0040), (.0156, -.004)][::[1, 2][l]]; m.grid(np.array([R(*k) for k in pr]), ALLOY, WHT, out=np.tile([0, .8, 60.], (len(pr), 1)), closed=True, **KW)
        fr0 = R(.0156, -.004); m.grid(np.array([fr0, fr0 * .5 + back * .5, back]), ALLOY, (.50, .50, .48), out=np.tile([0, .8, 60.], (3, 1)), closed=True, me=0, ro=.5)
    for s in (-1, 1): P2(FACE, rnd(rect(min(s * .455, s * .608), .698, max(s * .455, s * .608), .759), .006), BLINK, AMBER, flat=1 / 12, off=[-.002, .000, .062][l], r=.004, depth=.055, h=.05, eh=.05, ro=.18)
    t = affinity.scale(tie(0, .792, .172, .072), -1, 1, origin=(0, .796))
    if l < 2: P2(FACE, t, CHROME, (.6, .6, .62), off=.026, r=.003, depth=.026, h=.05, eh=.02, extra=[(0, .795), (0, .81), (0, .78)], **ch); P2(FACE, t.buffer(-.0095, join_style=2), GEN, (.50, .020, .012), off=.0275, r=0, depth=0, h=.05, eh=.02, ro=.22)
    if l < 2:
        for g in text('CHEVROLET', 0, 0, .029, 1.05, 2.15, -1, .20): w = lambda c: [(x, .195 + y / .195) for x, y in c]; q = shapely.geometry.polygon.orient(parts(g)[0]); P2(LET, Polygon(w(q.exterior.coords), [w(k.coords) for k in q.interiors]).buffer(0), ALLOY, (.62, .62, .63), off=[.004, .011, .011][l], r=.001, depth=.005, h=.05, eh=.012, me=.35, ro=.3)
    # bumpers: one pressing, white, bent round the corners
    def bumper(e, x1, zc, prof, wrap):
        n = [57, 15, 9][l]; a = np.linspace(-1, 1, n); rows = []
        for d, y, k in prof:
            r = []
            for s in a:
                q = abs(s) * (x1 + wrap); R = .11; f = x1 - R; dz = .075 * (min(q, f) / .8) ** 1.6 if e < 0 else .012 * (min(q, f) / .8) ** 2
                if q <= f: p = (q, 0); nn = (0, 1)
                else: t_ = min((q - f) / (R * pi / 2), 1); p = (f + R * math.sin(t_ * pi / 2), R * (1 - math.cos(t_ * pi / 2)) + max(q - f - R * pi / 2, 0)); nn = (math.sin(t_ * pi / 2), math.cos(t_ * pi / 2))
                yy = y + k * min(q / x1, 1) ** 2; r.append((np.sign(s) * (p[0] - nn[0] * d) if s else 0., yy, zc - e * (p[1] + dz + nn[1] * d)))
            rows.append(r)
        rows = np.array(rows); m.grid(rows, ALLOY, WHT, out=np.stack([np.zeros(len(rows)), rows[:, n // 2, 1] * 0 + rows[:, n // 2, 1].mean(), np.full(len(rows), zc - e * .5)], 1), **KW)
        if l == 0: m.grid(rows * 1 - np.array([0, 0, -e * -.004]) * 0 + np.array([0, 0, -e * .006]), GEN, (.02, .02, .021), out=np.stack([np.zeros(len(rows)), np.full(len(rows), rows[:, n // 2, 1].mean()), np.full(len(rows), zc + e * 5)], 1), ro=.9)
    bumper(-1, .935, -2.352, [(.045, .628, 0), (.010, .624, 0), (.000, .612, 0), (.000, .570, 0), (.010, .555, 0), (.012, .500, .006), (.022, .452, .022), (.050, .440, .024)][::[1, 1, 2][l]], .10)
    BR = surf(lambda x, y: (x, y, 3.062 - .040 * (np.abs(x) / .985) ** 5 - .055 * ((np.abs(x) - .925) / .063).clip(0, 1) ** 2 - .10 * np.clip(.552 - y, 0, 1)), (0, 0, 1)); fc = [(.182, .438), (.845, .438), (.905, .468), (.955, .520), (.972, .556), (.182, .556)]
    P2(BR, rnd(rect(-.988, .546, .988, .604), .014), ALLOY, CREAM, off=.016, r=.016, depth=.105, h=.12, eh=.03, **KW); [P2(BR, Polygon([(q * x, y) for x, y in fc]).buffer(0), ALLOY, CREAM, off=.002, r=.006, depth=.050, h=.10, eh=.05, **KW) for q in (-1, 1)]
    if l == 0: [m.rod(BR.lift([(q * x, .500)], .000)[0][0], BR.lift([(q * x, .500)], .0085)[0][0], .0125, k=CHROME, col=(.5, .5, .5), me=.9, ro=.25, seg=12) for q in (-1, 1) for x in (.355, .665)]
    if l < 2: m.box((0, .490, 3.010), (.175, .050, .012), GEN, BLK, ro=.9); [m.box((x, y, 2.985), h, GEN, (.030, .030, .031), ro=.6) for x, y, h in ((-.029, .345, (.004, .033, .07)), (.029, .345, (.004, .033, .07)), (0, .374, (.033, .004, .07)), (0, .316, (.033, .004, .07)))]; m.box((0, .345, 2.93), (.028, .028, .004), GEN, BLK, ro=.9); m.box((0, .392, 2.94), (.09, .012, .035), GEN, (.030, .030, .031), ro=.6)
    if l == 0: [m.rod((s * x, y, -2.352 + .075 * (x / .8) ** 1.6 + .002), (s * x, y, -2.352 + .075 * (x / .8) ** 1.6 + .016 - .022), .010, k=CHROME, col=(.5, .5, .52), me=1, ro=.25, seg=8) for s in (-1, 1) for x, y in ((.27, .585), (.27, .490), (.66, .585), (.66, .490))]
    m.box((0, .52, -2.16), (.55, .06, .10), GEN, BLK, ro=.9); m.box((0, .52, 2.96), (.70, .05, .06), GEN, BLK, ro=.9)
    w = -2.362; m.quad([(.152, .458, w), (-.152, .458, w), (-.152, .610, w), (.152, .610, w)], PLATE, (.8, .8, .8), n=(0, 0, -1)); l < 2 and m.box((0, .534, w + .008), (.157, .081, .006), GEN, BLK, b=.003)
    w = 3.044; m.quad([(-.152, .374, w), (.152, .374, w), (.152, .526, w), (-.152, .526, w)], PLATE, (.8, .8, .8), n=(0, 0, 1)); l < 2 and m.box((0, .450, w - .006), (.150, .074, .004), GEN, (.3, .3, .3), b=.002)
    # windscreen in black rubber, wipers, aerial
    wo = Polygon(mir([(x, 1.222 + .006 * (x / .7) ** 2) for x in ys(0, .70, 6)] + [(wsx(1.25), 1.256), *[(float(wsx(y)), y) for y in ys(1.30, 1.66, 5)], (.67, 1.700)])).buffer(0); wi = rnd(Polygon(mir([(x, 1.258 + .006 * (x / .7) ** 2) for x in ys(0, .64, 6)] + [(.716, 1.300), *[(float(wsx(y)) - .038, y) for y in ys(1.36, 1.60, 4)], (.640, 1.662)])).buffer(0), .035)
    P2(WS, wo.difference(wi), GEN, (.010, .010, .011), off=.000, r=.003, depth=.02, h=.09, ro=.40); P2(WS, wi.buffer(.004), GLASS, (.5, .5, .5), off=-.006, r=0, depth=0, h=.12, ro=.03)
    if l < 2:
        for px, ax in ((.085, .44), (-.59, -.25)):     # both arms lie towards the passenger's side, as in the photographs
            f = lambda x, y, o: WS.lift([(x, y)], o)[0][0]; b = V(px, 0, 0); b[2] = float(wz(px, 1.225)) - .040; b[1] = float(cy(px, b[2])); m.rod(b, b + (0, .024, 0), .014, k=CHROME, col=(.5, .5, .52), me=.9, ro=.3); m.tube([b + (0, .020, 0), b * .5 + f(ax, 1.300, .020) * .5 + (0, .006, 0), f(ax, 1.300, .018)], [.0085, .007, .0045], CHROME, (.5, .5, .52), me=.9, ro=.3); m.tube([f(ax + .24, 1.276, .010), f(ax, 1.302, .013), f(ax - .22, 1.288, .010)], .0055, col=BLK, ro=.6)
        b = V(.760, 1.115, -.965); m.rod(b, b + (0, .030, 0), .012, k=CHROME, col=(.5, .5, .52), me=.9, ro=.25); m.tube([b, b + (.004, .74, .035)], [.0030, .0016], CHROME, (.5, .5, .52), me=1, ro=.2)
        c = V(-(float(XS(1.118))) + .006, 1.118, .318); m.rod(c, c - (.030, 0, 0), .034, k=CHROME, col=(.6, .6, .62), me=1, ro=.18, seg=[16, 9][l]); m.rod(c - (.030, 0, 0), c - (.031, 0, 0), .018, k=GEN, col=(.42, .02, .015), ro=.4)      # filler cap behind the driver's door
    # roof: a cushion with its lip over the windscreen and round corners; gutter
    n, k = [49, 15, 9][l], [27, 9, 5][l]; zz = -.455 + .800 * (1 - np.cos(np.linspace(0, pi, k))) / 2; Rw = lambda z: .772 - .035 * np.clip((-.10 - z) / .35, 0, 1) ** 2 - .16 * np.clip((z - .20) / .145, 0, 1) ** 3; top = P1((-.455, 1.706), (-.44, 1.722), (-.38, 1.742), (-.25, 1.764), (-.05, 1.778), (.12, 1.774), (.22, 1.758), (.29, 1.732), (.330, 1.706), (.345, 1.690)); e_ = P1((-.455, 1.698), (-.2, 1.700), (.15, 1.694), (.345, 1.680)); a = np.linspace(0, pi, n); p = 2 / 2.9; sp = lambda v, p: np.sign(v) * np.abs(v) ** p; g = []
    for z in zz: g.append(np.stack([Rw(z) * sp(np.cos(a), p), e_(z) + (top(z) - e_(z)) * np.sin(a).clip(0) ** p, np.full(n, z) - .035 * (z < -.2) * (1 - np.abs(np.cos(a)) ** 2.5) + .028 * (z > .25) * (1 - np.abs(np.cos(a)) ** 2.5)], 1))
    g = np.array(g); m.grid(g, PAINT, BLK, out=np.tile([0, .9, 0], (k, 1))); f0 = g[0]; m.grid(np.array([f0, f0 * [.96, 1, 1] + (0, -.022, .075)]), PAINT, BLK, out=np.tile([0, 3, 0], (2, 1)))
    if l < 2: m.grid(g[1:-1] * [.965, 1, 1] - (0, .034, 0), GEN | IN, (.10, .13, .19), out=np.tile([0, 5, 0], (k - 2, 1)), ro=.8); [m.tube([(s * (float(Rw(z)) + .003), float(e_(z)) - .002, z) for z in ys(-.44, .20, 8)], .009, PAINT, BLK, seg=6) for s in (-1, 1)]
    # back wall with the small window of the first year
    x9 = lambda y: float(CAB([(.50, y)])[0, 0]) + .001; bk = Polygon(mir([(0, .60), *[(x9(y), y) for y in ys(.60, 1.690, 16)], (0, 1.700)])).buffer(0); w0 = rnd(rect(-.520, 1.330, .520, 1.592), .045); P2(BACK, bk.difference(w0) if l < 2 else bk, h=.11, r=.003, depth=.02); P2(BACK, w0.buffer(.012).difference(w0.buffer(-.016)), GEN, (.010, .010, .011), off=.004, r=.003, depth=.01, ro=.5, lod=1); P2(BACK, w0.buffer(-.010) if l < 2 else w0, GLASS, (.5, .5, .5), off=-.006 if l < 2 else .008, r=0, depth=0, h=.2, ro=.03)
    if l < 2: P2(BACK, Polygon(mir([(0, .55), (.80, .55), (.80, 1.25), (.70, 1.66), (0, 1.68)])).buffer(0).difference(w0), GEN | IN, DASHB, off=-.05, r=0, depth=0, h=.18, ro=.6)
    # box: floor of planks and steel strips, front wall
    z0, z1, W = B0 + .002, 2.876, .795; m.quad([(-W, .66, z0), (W, .66, z0), (W, .66, z1), (-W, .66, z1)], PAINT, BLK, n=(0, 1, 0))
    if l == 0:
        for i in range(9): m.box((-.70 + i * .175, .664, (z0 + z1) / 2), (.050, .008, (z1 - z0) / 2 - .035), PAINT, BLK, b=.006)      # a steel floor with pressed ribs
    m.box((0, .93, z0 + .010), (W, .275, .012), PAINT, BLK, b=0); m.quad([(-.86, .45, z0 - .004), (.86, .45, z0 - .004), (.86, 1.2, z0 - .004), (-.86, 1.2, z0 - .004)], PAINT, BLK, n=(0, 0, -1))
    # tailgate, from a straight-on photograph (the letters are pressed 6 mm into the metal, their floor is white): a leaning band on top, under it a hollowed panel, the handle, white letters
    gx = .872; top = rect(-gx, 1.026, gx, RAIL); low, mid, L2 = rect(-gx, .618, gx, .884), rect(-gx, .884, gx, 1.026), lambda *y: unary_union([LineString([(-9, k), (9, k)]) for k in y])
    if l == 2: P2(TAIL_, top, off=-.004, r=0, h=.11, open_=L2(1.026))
    P2(TAIL_, low.difference(unary_union(gate_letters())) if l == 0 else low, off=-.004, r=[.0032, .006, .006][l], depth=.012 if l == 0 else .030, h=[.05, .05, .11][l], eh=[.03, .05, .06][l], open_=L2(.884));
    # the pocket above the letters: a sloping sill, slanting ends, a floor 45 mm in, a sharp fold over it.  Laid out row by row (height, half width of the floor, depth), or the creases come out ragged
    if l == 2: P2(TAIL_, mid, off=-.004, r=0, h=.11, open_=L2(.884, 1.026))
    else:
        dp = .045; k = lambda t: (.884 + .052 * t, .800 - .145 * t, dp * t); rw = [k(0), k(.05), k(.5), k(.93), (.9385, .655, dp), (.968, .655, dp), (.996, .655, dp), (.9995, .655, dp * .93), (1.0, .655, dp * .5), (1.0, .655, dp * .08), (1.0015, .655, -.002), (1.005, .655, -.004), *[(y, .655, -.004) for y in (1.014, 1.026, 1.040, 1.055, 1.070, 1.085, 1.10, 1.12, 1.15, 1.18, 1.205, RAIL - .006)], (RAIL - .001, .655, -.001), (RAIL + .001, .655, .005), (RAIL + .001, .655, .024)] if l == 0 else [k(0), k(1), (1.0, .655, dp), (1.002, .655, -.003), (1.04, .655, -.004), (1.09, .655, -.004), (1.15, .655, -.004), (RAIL, .655, -.002), (RAIL + .001, .655, .024)]; zs = lambda y: float(np.mean(ZE(np.clip(y + np.linspace(-.035, .035, 15), .36, 1.23)))); g = []      # above the fold the same sheet runs on, in one soft bend, to the rolled top edge
        for y, xc, d in rw:
            w = .805 - xc; up = y >= 1.0014; c = [(xc * t, d) for t in ([0, .2, .4, .6, .8, .94] if l == 0 else [0, .5])] + ([(xc - .004, d), (xc + .004, d * (1 - .004 / w)), (xc + w * .5, d * .5), (.8045, d * .02), (.809, 0), (.84, 0), (gx, 0)] if l == 0 else [(xc, d), (.805, 0), (gx, 0)]); c = [(a, d if up else q) for a, q in c]; c = [(-a, q) for a, q in c[:0:-1]] + c; z_ = zs(y) if y > .93 else float(ZE(y)); g.append([(a, y, z_ - .004 - q) for a, q in c])
        m.grid(np.array(g), PAINT, BLK, out=np.tile([0, 1.3, 0.], (len(g), 1)))
    m.box((0, .93, 2.866), (gx - .01, .285, .010), PAINT, BLK); m.quad([(-gx, RAIL - .002, 2.856), (gx, RAIL - .002, 2.856), (gx, RAIL - .002, 2.882), (-gx, RAIL - .002, 2.882)], PAINT, BLK, n=(0, 1, 0)); P2(TAIL_, rect(-.86, .60, .86, 1.2), GEN, (.012, .012, .013), off=-.062, r=0, h=.3, eh=.3, ro=.9)
    if l < 2:
        P2(TAIL_, rnd(rect(-.071, .974, .071, 1.037), .004), GEN, (.012, .012, .013), off=.0055, r=.001, depth=.03, h=.1, ro=.6); P2(TAIL_, rnd(rect(-.064, .996, .064, 1.030), .004), PAINT, off=.0095, r=.003, depth=.008, h=.05, eh=.03)
        m.l = 0                                        # their outlines stay exact at the second level too: rounded to a centimetre they fall apart
        for q in gate_letters(): P2(TAIL_, q.buffer([.002, 0][l]), ALLOY, CREAM, off=[-.0105, .004][l], r=0, depth=0, h=[.06, .5][l], eh=[.016, .06][l], **KW)
        m.l = l
    else: P2(TAIL_, rect(-.606, .740, .606, .875), ALLOY, (.24, .26, .30), off=.012, r=0, **KW)
def gate_letters():
    """CHEVROLET as it is pressed into the tailgate: tall narrow block capitals, evenly spread; sizes in pixels of a straight-on photograph (2.213 mm each), the lower left corner of each letter on the line"""
    R = lambda a, b, c, d: rect(a, b, c, d); k = lambda g: rnd(g, 3.2); d = lambda w, g: k(R(0, 0, w, 61)).difference(g); E = lambda w: unary_union([R(0, 0, 11, 61), R(0, 0, w, 8), R(0, 53, w, 61), R(0, 26.5, w - 3, 34.5)])
    G = dict(C=d(27, R(11, 8, 40, 53)), H=unary_union([R(0, 0, 11, 61), R(24, 0, 35, 61), R(0, 27, 35, 35)]), E=E(26.5), V=Polygon([(0, 61), (11.5, 61), (19, 16), (26.5, 61), (38, 61), (25, 0), (13, 0)]), O=d(31, R(11, 8, 20, 53)), L=unary_union([R(0, 0, 11, 61), R(0, 0, 26, 8)]), T=unary_union([R(0, 53, 35, 61), R(12, 0, 23, 61)]),
        R=unary_union([k(R(0, 27, 33, 61)).union(R(0, 27, 8, 61)).difference(R(11, 35, 22, 53)), R(0, 0, 11, 61), Polygon([(22, 0), (33, 0), (33, 24), (30, 31), (22, 31)])]))
    return [affinity.translate(affinity.scale(G[c].buffer(1.3, join_style=2), .002213, .002213, origin=(0, 0)), (x - 474.5) * .002213, .740) for c, x in zip('CHEVROLET', (202, 264, 335, 392, 463, 533, 602, 658.5, 714))]
# ---------------------------------------------------------------- wheels: all-season tyres, cream rally wheels with slots, a bright trim ring, six nuts and a chrome cap
def wheel(m, c, i):
    l = m.l; s = np.sign(c[0]); hw, rr = .116, .1985; seg = [36, 16, 9][l]; o = V(0, 0, 0); Rc = RT - (.007 if l == 0 else .001); h = Rc - rr; i0 = len(m.T)
    pr = [(-hw * .80, rr), (-hw * .96, rr + .012), (-hw, rr + h * .48), (-hw * .96, rr + h * .80), (-hw * .84, Rc - .010), (-hw * .68, Rc), (hw * .68, Rc), (hw * .84, Rc - .010), (hw * .96, rr + h * .80), (hw, rr + h * .48), (hw * .96, rr + .012), (hw * .80, rr)]
    if l == 0: m.lathe(pr[:5], o, TYRE, BLK, seg, ro=.86); m.lathe(pr[4:8], o, GEN, (.013, .013, .014), seg, ro=.92); m.lathe(pr[7:], o, TYRE, BLK, seg, ro=.86)
    else: m.lathe([pr[j] for j in ((0, 2, 4, 7, 9, 11) if l == 1 else (0, 4, 7, 11))], o, TYRE, BLK, seg, ro=.88)
    if l == 0:
        N = 40
        for q in range(N):
            for x, wx, lz, dz in ((-.052, .0125, .0215, 0), (-.018, .0140, .0215, .5), (.018, .0140, .0215, .0), (.052, .0125, .0215, .5), (-.085, .0150, .0190, .25), (.085, .0150, .0190, .75)): a = (q + dz) / N * 2 * pi; er, et = V(0, math.cos(a), math.sin(a)), V(0, -math.sin(a), math.cos(a)); lo = Rc - .002 - (.006 if abs(x) > .07 else 0); H = RT - lo - (.004 if abs(x) > .07 else 0); m.box(er * (lo + H / 2) + V(x, 0, 0), (wx, H / 2, lz), GEN, BLK, rot=np.stack([V(1, 0, 0), er, et], 1), ro=.9)
    xo, f = s * hw * .84, s * .030; m.lathe([(xo, rr + .006), (xo + s * .007, rr), (xo + s * .003, rr - .010), (xo - s * .030, rr - .030), (f + s * .012, rr - .040), (f, rr - .046)][::[1, 2, 5][l]], o, CHROME, (.62, .62, .64), seg, me=.95, ro=.17); l < 2 and m.lathe([(f, rr - .046), (-xo, rr)], o, ALLOY, (.10, .10, .10), seg, ro=.6)
    disc = Point(0, 0).buffer(rr - .044, quad_segs=[10, 4, 2][l]); cone = P1((0, .030), (.060, .030), (.078, .022), (.100, .014), (.125, .020), (.145, .012), (.156, .000)); D = Fn(lambda u, v: (f + s * cone(np.hypot(u, v)), u, v), (s, 0, 0)); sl = [affinity.rotate(rnd(rect(.112, -.017, .130, .017), .004), a, origin=(0, 0)) for a in np.arange(0, 360, 30)] if l == 0 else []
    m.panel2(D, disc.difference(unary_union(sl)) if sl else disc, ALLOY, CRM, r=0, depth=.008, h=.06, eh=.05, me=0, ro=.35)
    if l < 2: m.lathe([(f + s * .076, .001), (f + s * .072, .022), (f + s * .060, .036), (f + s * .028, .041)][::[1, 3][l]], o, CHROME, (.6, .6, .62), [20, 10][l], me=1, ro=.14); m.lathe([(f + s * .030, .041), (f + s * .029, .058)], o, ALLOY, (.33, .33, .33), [18, 9][l], me=.5, ro=.4); m.lathe([(f - s * .030, .001), (f - s * .030, rr - .03)], o, GEN, (.02, .02, .02), [20, 10][l], ro=.9)
    if l == 0: [m.rod(q, q + V(s * .020, 0, 0), .0105, k=CHROME, col=(.5, .5, .52), seg=6, me=1, ro=.25) for a in range(6) for q in [V(f + s * .026, .0698 * math.cos(a * pi / 3), .0698 * math.sin(a * pi / 3))]]
    m.lathe([(-xo * .6, .02), (-xo * .6, rr - .01)], o, GEN, BLK, [16, 8, 5][l], ro=.95)
    for j in range(i0, len(m.T)): t = m.T[j]; m.T[j] = (t[0] + c, t[1], t[2], *t[3:7], i + 1)
# ---------------------------------------------------------------- inside and underneath
def inside(m):
    l = m.l; o = dict(k=GEN | IN, ro=.62)
    if l == 2: m.box((0, 1.05, -.12), (.70, .25, .40), GEN, BLK); return
    m.box((0, .500, -.24), (.84, .02, .56), GEN | IN, (.016, .018, .024), ro=.95); m.quad([(-.86, .48, -.80), (.86, .48, -.80), (.78, 1.09, -.86), (-.78, 1.09, -.86)], GEN | IN, (.014, .02, .03), n=(0, 0, 1))
    m.loft([(-.250, .800, .660, .060, 5), (-.215, .810, .700, .085, 6), (.05, .800, .700, .085, 6), (.18, .785, .690, .080, 6)], col=SEATB, **o); t = np.linspace(0, 1, 7); bk = lambda x, u, d: V(x, .82 + .44 * u, .115 + .150 * u - d * (1 - .35 * u))
    m.grid(np.array([[bk(x, u, .10 if 0 < u < 1 else .02) for x in np.linspace(-.70, .70, 3)] for u in (0, .06, .5, .93, 1)]), GEN | IN, SEATB, out=np.tile([0, .9, 3], (5, 1)), ro=.6)
    if l == 0:
        for x in np.arange(-.665, .67, .070): m.tube([V(x, .892, -.205), V(x, .896, -.02), V(x, .890, .045)], [.024, .030, .022], GEN | IN, SEATB, seg=6, ro=.6); m.tube([bk(x, .12, .10), bk(x, .5, .112), bk(x, .90, .10)], [.022, .030, .020], GEN | IN, SEATB, seg=6, ro=.6)
    m.loft([(-.800, 1.135, .76, .025, 6), (-.72, 1.150, .78, .045, 6), (-.600, 1.150, .79, .050, 6), (-.560, 1.120, .78, .030, 6)], k=PAINT | IN, col=BLK); m.box((0, .985, -.640), (.78, .150, .060), PAINT | IN, BLK, b=.02)
    if l: return
    m.box((-.375, 1.000, -.578), (.205, .100, .006), GEN | IN, (.010, .010, .011), b=.004, ro=.4); [m.rod((x, y, -.574), (x, y, -.568), r, k=CHROME, col=(.5, .5, .52), me=.8, ro=.3) for x, y, r in ((-.51, 1.015, .055), (-.375, 1.015, .055), (-.24, 1.015, .055))]; m.box((.05, 1.03, -.578), (.090, .030, .006), GEN | IN, BLK, b=.003, ro=.3); m.box((.42, .99, -.578), (.230, .080, .005), GEN | IN, (.010, .010, .012), b=.004, ro=.4)
    c, t = V(-.375, 1.120, -.400), .62; X, U, ax = V(1, 0, 0), V(0, math.cos(t), -math.sin(t)), V(0, math.sin(t), math.cos(t)); m.rod(c - ax * .02, c - ax * .26, .026, k=PAINT | IN, col=BLK); m.tube([c + .205 * (X * math.cos(a) + U * math.sin(a)) for a in np.linspace(0, 2 * pi, 33)], .0115, GEN | IN, SEATB, seg=8, cap=False, ro=.35); m.rod(c - ax * .02, c + ax * .012, .046, k=GEN | IN, col=SEATB, ro=.4); [m.rod(c, c + .20 * (X * math.cos(a) + U * math.sin(a)), [.013, .010], k=GEN | IN, col=SEATB, ro=.4) for a in (-.25, pi + .25)]
    m.rod(c - ax * .10, c - ax * .10 + V(.17, .09, .03), .006, k=CHROME, col=(.5, .5, .52), me=.9, ro=.3); m.box((0, 1.600, -.470), (.110, .028, .010), CHROME, (.4, .4, .41), b=.008, me=.8, ro=.3); m.rod((0, 1.61, -.48), (0, 1.70, -.42), .006, k=CHROME, col=(.4, .4, .41))
def under(m):
    l = m.l; b = lambda c, h, **o: m.box(c, h, GEN, BLK, ro=.9, **o); b((0, .455, -.20), (.80, .030, .60)); b((0, .60, 1.66), (.78, .030, 1.28)); b((0, .50, -1.55), (.50, .06, .60)); [b((s * .42, .455, .36), (.035, .060, 2.51)) for s in (-1, 1)]; m.rod((-.75, RT, ZR), (.75, RT, ZR), .045, col=BLK, seg=[10, 6, 4][l])
    if l: return
    m.lathe([(-.13, .03), (-.08, .11), (.06, .135), (.13, .06), (.16, .03)], V(0, RT, ZR), GEN, BLK, 16, ro=.7); m.rod((0, .36, ZR - .1), (0, .42, -.35), .032, col=BLK); m.rod((-.70, .30, -ZW), (.70, .30, -ZW), .028, col=BLK); b((.0, .38, -.60), (.17, .08, .36), b=.03); m.tube([(.24, .38, -.6), (.24, .36, .55), (.30, .40, 1.36), (.56, .46, 1.81), (.66, .37, 2.42), (.80, .34, 2.62)], .026, col=(.10, .095, .09), round_=.08, ro=.6); b((.24, .355, .10), (.085, .060, .28), b=.05)
    for s in (-1, 1): m.rod((s * .50, .40, .52), (s * .46, RT, ZR), .035, col=BLK); m.rod((s * .62, .32, -ZW + .05), (s * .52, .78, -ZW + .05), .026, col=(.10, .10, .11)); m.rod((s * .55, .34, ZR + .10), (s * .46, .60, ZR - .10), .024, col=(.10, .10, .11))
WHEELS = [(-.800, -ZW), (.800, -ZW), (-.795, ZR), (.795, ZR)]; EYE = [-.375, 1.500, -.045]
def c10(l):
    m = Mesh(l)
    for m.flip in (False, True): body(m)
    m.flip = False; centre(m); inside(m); under(m)
    for i, (x, z) in enumerate(WHEELS): wheel(m, V(x, RT, z), i)
    if l == 0:
        from build_cars import person
        for p, n, col in person(EYE, [0, 1.120, -.400]): m.tri(p, n, np.zeros((len(p), 3, 2)), GEN | IN, col, ro=.8, part=110)
    m.T = [(p + np.array([0, 0, SH]), *r) for p, *r in m.T]; return m
if __name__ == '__main__':
    sg = (-1, 1); write('c10', c10, dict(wheels=[[x, RT, z + SH, RT, .235] for x, z in WHEELS], ground=[.95, -2.39 + SH, 3.065 + SH], ws=[-.90 + SH, 1.262, -.50 + SH, 1.662, .705], eye=[EYE[0], EYE[1], EYE[2] + SH], mir=[[s * .9855, 1.260, -.360 + SH, .083, .061] for s in sg], lamp=dict(h=[[s * .748, .797, -2.24 + SH, .09] for s in sg], t=[[s * .912, .790, 2.98 + SH, .05] for s in sg], r=[[s * .912, .965, 2.98 + SH, .03] for s in sg])))
