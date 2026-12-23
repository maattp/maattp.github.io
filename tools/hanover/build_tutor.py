"""Canadair CT-114 Tutor of the Snowbirds, modelled here from scratch, in the vehicle format of build_cars.py: python build_tutor.py -> apps/hanover/cars/tutor.bin
How: smooth skins (hull, cheeks, canopy, foils) made of rows of points, then `cut`: a flat outline (shapely) seen from the side, top or below splits the triangles it touches.
So paint, lettering and panel lines lie IN the skin (nothing floats above it, nothing can flicker), and a door, an airbrake or the canopy is a piece of the real skin with its own part number.
Frame: nose -z, x right, y up, metres, y = 0 on the ground. Everything below is written in stations `s` (metres behind the tip of the nose); z = s - S0 is applied at the very end.
Parts: 101 nose gear, 102 / 103 main gear left / right, 104 doors shut, 105 / 106 airbrakes, 107 / 108 ailerons, 109 elevator, 110 pilot, 111 rudder, 112 / 113 flaps, 114 canopy; header `hinge`: point, axis, full travel."""
import json, gzip, math, os, sys, numpy as np, shapely
from shapely.geometry import Polygon, LineString, Point, box as rect, MultiPolygon
from shapely.ops import unary_union
from shapely import affinity
from scipy.interpolate import PchipInterpolator as Pch
from build_atv import Mesh as Base, APP, GEN, PAINT, CHROME, GLASS, HEAD, TYRE, ALLOY, LENS, DISC, unit, l2s, V, pi
S0, IN = 4.25, 32
WHITE, RED, BLUE, BLACK, METAL, SEAM = (.80, .80, .785), (.500, .010, .020), (.008, .026, .105), (.018, .018, .020), (.50, .51, .53), (.33, .33, .33)
GREY, DARK, GREEN, BLK, STL_ = (.42, .43, .43), (.035, .036, .038), (.045, .075, .045), (.014, .014, .015), (.45, .45, .46)
def P1(*k): f = Pch(*zip(*k)); lo, hi = k[0][0], k[-1][0]; return lambda t: f(np.clip(t, lo, hi))
# ================================================================ the paint, in one place. Side view: (station, height); plan: (x, station).
# PHOTO = read off the photograph of the real aircraft through a camera fitted to it; MEMORY = not visible there.
BAND_LO = P1((.10, .815), (.55, .930), (1.10, 1.065), (1.60, 1.180), (2.18, 1.275), (2.80, 1.315), (3.65, 1.340), (6.0, 1.340), (9.70, 1.330))        # PHOTO lower edge of the blue band
BAND_HI = P1((.10, .945), (.55, 1.075), (1.10, 1.225), (1.60, 1.340), (2.18, 1.430), (2.80, 1.480), (3.65, 1.515), (6.0, 1.500), (9.70, 1.480))       # PHOTO upper edge
WHITE_LINE = .036                                                                                                                                          # PHOTO white line under the band; all below it is red, all above white
GAPS = [(.82, 2.31), (3.73, 5.20), (8.22, 9.14)]                                                                                                           # PHOTO breaks in the band: Snowbirds, Canada, serial
CANADA, RCAF, ROUNDEL, ARC, SERIAL = (3.97, 4.95, 1.365, .215), (6.06, 6.50), (6.78, 1.41, .245), (7.08, 7.55), (8.43, 8.93, '114000')                  # PHOTO places; the serial is made up
FLAG, DIGIT = (8.34, 1.81, 8.84, 2.09), ('1', 9.315, 1.93, 2.43)                                                                                           # PHOTO on the fin; the digit is a team position
STRIPE, LE_METAL = (1.62, 1.86), .045                                                                                                                      # PHOTO black walkway stripe on the wing's leading part, bare metal leading edge outboard of it
BIRD = [[(0, 1.62), (.10, 1.82), (.17, 2.25), (.20, 2.75), (.42, 3.35), (1.10, 3.98), (2.30, 4.12), (3.95, 4.32), (2.55, 4.62), (1.55, 4.98), (.92, 5.40), (.52, 5.95), (.34, 6.60), (.30, 7.10), (.40, 7.75), (.17, 7.50), (0, 8.05)],
        [(4.15, 4.36), (4.72, 4.42), (4.40, 4.66), (3.55, 4.70)], [(3.25, 4.76), (3.95, 4.80), (3.60, 5.06), (2.75, 5.06)], [(2.30, 5.10), (3.05, 5.14), (2.72, 5.42), (1.75, 5.46)]]   # MEMORY the white bird and its diamond feathers on the red underside (right half)
# PHOTO the team's script, as brush strokes: (station, height above the lower edge of the band, width of the brush)
SCRIPT = (((1.142, 0.206, 0.05), (1.142, 0.233, 0.057), (1.115, 0.246, 0.062), (1.056, 0.229, 0.075), (1.003, 0.184, 0.081), (0.997, 0.12, 0.083), (1.04, 0.063, 0.075), (1.074, 0.003, 0.065), (1.075, -0.046, 0.065), (1.041, -0.091, 0.07), (0.979, -0.115, 0.062), (0.887, -0.118, 0.05), (0.782, -0.101, 0.028), (0.708, -0.091, 0.011)),
 ((1.119, 0.096, 0.04), (1.155, 0.124, 0.038), (1.163, 0.095, 0.035), (1.148, 0.044, 0.033)),
 ((1.162, 0.078, 0.034), (1.193, 0.111, 0.034), (1.227, 0.125, 0.034), (1.239, 0.104, 0.034), (1.223, 0.065, 0.034), (1.226, 0.04, 0.034), (1.256, 0.055, 0.034)),
 ((1.317, 0.136, 0.034), (1.275, 0.099, 0.034), (1.278, 0.045, 0.034), (1.307, 0.031, 0.034), (1.349, 0.066, 0.034), (1.367, 0.111, 0.034), (1.339, 0.138, 0.034), (1.317, 0.136, 0.034)),
 ((1.363, 0.118, 0.034), (1.393, 0.129, 0.034), (1.415, 0.133, 0.034), (1.412, 0.09, 0.034), (1.424, 0.046, 0.034), (1.462, 0.068, 0.034), (1.485, 0.111, 0.034)),
 ((1.485, 0.111, 0.034), (1.488, 0.065, 0.034), (1.508, 0.045, 0.034), (1.54, 0.081, 0.034), (1.548, 0.128, 0.034)),
 ((1.669, 0.206, 0.034), (1.656, 0.231, 0.034), (1.62, 0.211, 0.034), (1.598, 0.139, 0.034), (1.601, 0.066, 0.034), (1.624, 0.039, 0.034), (1.663, 0.063, 0.034), (1.679, 0.098, 0.034), (1.663, 0.121, 0.034)),
 ((1.67, 0.082, 0.034), (1.719, 0.11, 0.034), (1.717, 0.061, 0.034), (1.742, 0.038, 0.034), (1.78, 0.069, 0.034), (1.792, 0.108, 0.034)),
 ((1.742, 0.174, 0.038), (1.748, 0.154, 0.035)),
 ((1.792, 0.108, 0.034), (1.816, 0.096, 0.034), (1.807, 0.055, 0.034), (1.826, 0.027, 0.034), (1.862, 0.049, 0.034)),
 ((1.926, 0.088, 0.034), (1.881, 0.078, 0.034), (1.867, 0.042, 0.034), (1.896, 0.021, 0.034), (1.932, 0.048, 0.034), (1.95, 0.091, 0.034)),
 ((1.983, 0.178, 0.04), (1.955, 0.112, 0.034), (1.95, 0.041, 0.034), (1.97, 0.015, 0.034), (2.004, 0.037, 0.034), (2.042, 0.094, 0.034)),
 ((2.042, 0.094, 0.034), (2.066, 0.121, 0.034), (2.086, 0.07, 0.034), (2.087, 0.025, 0.034), (2.058, 0.002, 0.038), (2.028, 0.026, 0.034)))
# ---------------------------------------------------------------- the hull: half width, height of the widest line, top, bottom, squareness above and below
Wd = P1((0, .0), (.02, .045), (.08, .088), (.16, .118), (.26, .145), (.6, .300), (1.0, .460), (1.5, .620), (2.0, .715), (2.5, .755), (3.2, .770), (4.0, .745), (5.0, .665), (6.0, .570), (7.0, .480), (8.0, .395), (9.0, .315), (9.35, .285), (9.55, .245))
Md = P1((0, .895), (.26, .900), (.6, .93), (1.0, 1.00), (1.5, 1.08), (2.2, 1.12), (4.0, 1.15), (6.0, 1.22), (8.0, 1.33), (9.55, 1.41))
Tp = P1((0, .895), (.02, .94), (.08, .985), (.16, 1.013), (.26, 1.040), (.6, 1.225), (1.0, 1.425), (1.3, 1.560), (1.55, 1.632), (1.9, 1.655), (2.5, 1.665), (3.7, 1.725), (4.6, 1.790), (5.3, 1.815), (6.6, 1.808), (7.6, 1.775), (8.6, 1.735), (9.2, 1.705), (9.42, 1.670), (9.55, 1.625))
Bt = P1((0, .895), (.02, .85), (.08, .805), (.16, .782), (.26, .765), (.6, .665), (1.0, .575), (1.4, .530), (2.0, .512), (3.0, .505), (4.6, .520), (5.6, .570), (6.6, .690), (7.6, .860), (8.6, 1.020), (9.55, 1.160))
Pu = P1((0, 2), (.3, 2.0), (1.2, 2.5), (2.2, 4.2), (3.6, 4.2), (4.6, 3.2), (6.0, 2.6), (8.0, 2.3), (9.55, 2.1)); Pl = P1((0, 2), (.4, 2.05), (1.5, 2.7), (3.0, 3.0), (5.0, 2.8), (7.0, 2.4), (9.55, 2.05))
def ring(s, a, g=0.):                                   # a: 0 = straight down, pi / 2 = the right side, pi = up
    sn, c = np.sin(a), -np.cos(a); up = c > 0; p = np.where(up, Pu(s), Pl(s)); w = Wd(s) - g; return w * np.sign(sn) * np.abs(sn) ** (2 / p), Md(s) + np.where(up, Tp(s) - g - Md(s), Md(s) - Bt(s) - g) * np.sign(c) * np.abs(c) ** (2 / p)
def side(s, y): s, y = np.asarray(s, float), np.asarray(y, float); up = y > Md(s); h = np.where(up, Tp(s) - Md(s), Md(s) - Bt(s)); t = np.clip(np.abs(y - Md(s)) / h, 0, 1); p = np.where(up, Pu(s), Pl(s)); return Wd(s) * (1 - t ** p) ** (1 / p)      # half width at a height
def deck(x, s, top=True): x, s = np.abs(np.asarray(x, float)), np.asarray(s, float); p = Pu(s) if top else Pl(s); q = (1 - np.clip(x / Wd(s), 0, 1) ** p) ** (1 / p); return Md(s) + (Tp(s) - Md(s)) * q if top else Md(s) - (Md(s) - Bt(s)) * q
SILL = P1((2.40, 1.560), (2.70, 1.572), (3.40, 1.625), (3.72, 1.655))        # PHOTO the cockpit rail climbs towards the back
# ---------------------------------------------------------------- foils
def naca(c, t, cam=.0): c = np.asarray(c, float); y = 5 * t * (.2969 * np.sqrt(np.maximum(c, 0)) - .1260 * c - .3516 * c ** 2 + .2843 * c ** 3 - .1036 * c ** 4); return y, cam * 4 * c * (1 - c)
TIP = 5.56; wEX = lambda x: .92 * min(max(0, 1.62 - x), .46); wLE = lambda x: 3.65 + .13 * x - wEX(x); wC0 = lambda x: 2.27 - .1565 * x; wCH = lambda x: wC0(x) + wEX(x); wY = lambda x: .845 + .024 * x + .040 * max(0, x - 2.2); wT = lambda x: (.135 - .025 * x / TIP) * wC0(x) / wCH(x)
def wing(x, c, up): t, k = naca(c, wT(x), .015); q = wCH(x); return V(x, wY(x) + (k + (t if up else -t)) * q - .012 * c * q, wLE(x) + c * q)
TT = 2.07; tLE = lambda x: 8.44 + .20 * x; tCH = lambda x: 1.20 - .27 * x; TY = 2.715
def tail(x, c, up): t, _ = naca(c, .085); q = tCH(x); return V(x, TY + (t if up else -t) * q, tLE(x) + c * q)
F0, F1 = 1.60, 2.70; fLE = lambda y: 7.42 + (y - 1.66) * 1.02; fTE = lambda y: 9.54 + (y - 1.67) * .115
def fin(y, c, up): t, _ = naca(c, .105); q = fTE(y) - fLE(y); return V((t if up else -t) * q, y, fLE(y) + c * q)
# ---------------------------------------------------------------- the mesh
class Mesh(Base):
    def __init__(s, l): super().__init__(l); s.skin = []; s.on = None
    def tri(s, p, n, uv, k, col, me=0., ro=.6, part=None):
        i = len(s.T); super().tri(p, n, uv, k, col, me, ro, part)
        if s.on and len(s.T) > i: s.skin.append((s.on, s.T.pop()))
    def cut(s, on, view, poly, col=None, part=None, k=None, me=None, ro=None, keep=True, small=None):
        """recolour (or give a part, or drop) what lies inside `poly`; views: L R (station, height), T B (x, station)"""
        if poly.is_empty: return
        shapely.prepare(poly); X = dict(L=(2, 1), R=(2, 1), T=(0, 2), B=(0, 2), F=(0, 1), U=(0, 1))[view]; out = []
        for tag, t in s.skin:
            p, n, uv, k_, c_, m_, r_, pt = t
            if tag not in on: out.append((tag, t)); continue
            g = n.sum(1); f = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]); sel = dict(L=f[:, 0] < 0, R=f[:, 0] > 0, T=f[:, 1] > 0, B=f[:, 1] < 0, F=f[:, 2] < 0, U=np.ones(len(f), bool))[view]
            if not sel.any(): out.append((tag, t)); continue
            q = uv if view == 'U' else p[:, :, list(X)]; b = poly.bounds; sel &= (q[:, :, 0].max(1) > b[0]) & (q[:, :, 0].min(1) < b[2]) & (q[:, :, 1].max(1) > b[1]) & (q[:, :, 1].min(1) < b[3])
            if not sel.any(): out.append((tag, t)); continue
            I = np.flatnonzero(sel); A = np.abs((q[I, 1, 0] - q[I, 0, 0]) * (q[I, 2, 1] - q[I, 0, 1]) - (q[I, 1, 1] - q[I, 0, 1]) * (q[I, 2, 0] - q[I, 0, 0])); flat = A < 1e-9; T = shapely.polygons(np.concatenate([q[I], q[I][:, :1]], 1)); mid = shapely.contains_xy(poly, *q[I].mean(1).T)
            ins = np.where(flat, mid, shapely.contains_properly(poly, T)); away = np.where(flat, ~mid, shapely.disjoint(poly, T)); mixd = ~ins & ~away; IN_, OUT = [(p[I[ins]], n[I[ins]], uv[I[ins]])], [(p[~sel], n[~sel], uv[~sel]), (p[I[away]], n[I[away]], uv[I[away]])]
            for j, tr in zip(I[mixd], T[mixd]):
                a, b_, c = q[j]; M = np.linalg.inv(np.array([[b_[0] - a[0], c[0] - a[0]], [b_[1] - a[1], c[1] - a[1]]]))
                for g_, L in ((shapely.intersection(tr, poly), IN_), (shapely.difference(tr, poly), OUT)):
                    if g_.area < 1e-9: continue
                    for h in getattr(g_, 'geoms', [g_]):
                        if h.geom_type != 'Polygon' or h.area < 2e-9: continue
                        w = shapely.get_coordinates(shapely.constrained_delaunay_triangles(h)).reshape(-1, 4, 2)[:, :3]
                        if not len(w): continue
                        e = (w - a) @ M.T; bc = np.stack([1 - e.sum(2), e[..., 0], e[..., 1]], 2); L.append((bc @ p[j], bc @ n[j], bc @ uv[j]))
            for L, new in ((OUT, 0), (IN_, 1)):
                r = [np.concatenate(x) for x in zip(*L)]
                if not len(r[0]) or (new and not keep): continue
                bad = (np.cross(r[0][:, 1] - r[0][:, 0], r[0][:, 2] - r[0][:, 0]) * r[1].sum(1)).sum(1) < 0; r = [np.where(bad[:, None, None], x[:, ::-1], x) for x in r]
                out.append((tag, (r[0], r[1], r[2], k_ if not new or k is None else k, c_ if not new or col is None else col(c_) if callable(col) else col, m_ if not new or me is None else me, r_ if not new or ro is None else ro, pt if not new or part is None else part)))
        s.skin = out
    def both(s, on, poly, **o): s.cut(on, 'L', poly, **o); s.cut(on, 'R', poly, **o)
    def seam(s, on, view, pts, w=.0055, col=None, **o):       # a panel line: a thin dark strip that is part of the skin
        if s.l: return
        g = unary_union([LineString(p).buffer(w / 2, cap_style=2) for p in pts])
        for v in view: s.cut(on, v, g, col or under(), ro=.6, **o)
FINE = lambda l, a, b, c: [a, b, c][l]
G_ = dict(k=ALLOY, me=0, ro=.30)                          # painted skin: the ALLOY class keeps the vertex colour and gives it a clear coat (PAINT would take the livery colour)
smooth = lambda p, n=8: (lambda t, f: f(np.linspace(0, 1, (len(p) - 1) * n + 1)))(0, Pch(np.linspace(0, 1, len(p)), np.array(p, float)))
# ---------------------------------------------------------------- lettering
def outline(txt, font, idx=0, h=160):                     # a system font drawn large, then its edge walked: used only for the Canada wordmark
    from PIL import Image, ImageDraw, ImageFont
    f = ImageFont.truetype(font, h, index=idx); b = f.getbbox(txt); im = Image.new('L', (b[2] - b[0] + 8, b[3] - b[1] + 8)); ImageDraw.Draw(im).text((4 - b[0], 4 - b[1]), txt, font=f, fill=255); a = np.array(im) > 127; R = []
    for y, r in enumerate(a): e = np.flatnonzero(np.diff(np.r_[0, r.astype(int), 0])); R += [rect(e[i], -y - 1.02, e[i + 1], -y + .02) for i in range(0, len(e), 2)]
    return unary_union(R).buffer(1.2).buffer(-1.2).simplify(1.8)
def strokes(T, w): return unary_union([(LineString(p) if len(p) > 1 else Point(p[0])).buffer(w / 2, quad_segs=2, cap_style=1, join_style=1) for p in T])
SANS = {'R': [[(0, 0), (0, 1), (.42, 1), (.58, .9), (.6, .75), (.55, .58), (.42, .5), (0, .5)], [(.34, .5), (.62, 0)]], 'C': [[(.64, .82), (.5, .97), (.32, 1), (.12, .88), (.02, .5), (.12, .12), (.32, 0), (.5, .03), (.64, .18)]], 'A': [[(0, 0), (.32, 1), (.64, 0)], [(.12, .33), (.52, .33)]], 'F': [[(0, 0), (0, 1), (.52, 1)], [(0, .52), (.44, .52)]],
        '1': [[(0, .84), (.12, 1), (.12, 0)]], '4': [[(.46, 0), (.46, 1), (0, .30), (.62, .30)]], '0': [[(.3, 1), (.1, .88), (.02, .5), (.1, .12), (.3, 0), (.5, .12), (.58, .5), (.5, .88), (.3, 1)]], '2': [[(.02, .78), (.12, .95), (.3, 1), (.5, .92), (.56, .74), (.48, .52), (0, 0), (.6, 0)]]}
def sans(t, x0, x1, y, h, w, gap=.32):                    # block letters filling x0..x1, foot at y
    L = [max(p[0] for q in SANS[c] for p in q) - min(p[0] for q in SANS[c] for p in q) for c in t]; tot = sum(L) + gap * (len(t) - 1); k = (x1 - x0 - w) / tot; u = x0 + w / 2; S = []
    for c, a in zip(t, L): lo = min(p[0] for q in SANS[c] for p in q); S += [[(u + (px - lo) * k, y + w / 2 + py * (h - w)) for px, py in q] for q in SANS[c]]; u += (a + gap) * k
    return strokes(S, w)
_l = [(0, 2030), (45, 1167), (156, 1069), (1015, 1220), (899, 900), (919, 827), (1860, 65), (1648, -34), (1614, -113), (1800, -685), (1258, -570), (1185, -608), (1080, -855), (657, -401), (546, -458), (750, -1510), (423, -1321), (332, -1348), (0, -2000)]
LEAF = affinity.scale(Polygon([(x, -y) for x, y in _l] + [(-x, -y) for x, y in _l[::-1]] ).buffer(0), 1 / 4030, 1 / 4030, origin=(0, 0))   # one unit high
at = lambda g, x, y, k=1., kx=None: affinity.translate(affinity.scale(g, kx or k, k, origin=(0, 0)), x, y)
def flag(x0, y0, x1, y1): w = x1 - x0; return [(rect(x0, y0, x1, y1), WHITE), (unary_union([rect(x0, y0, x0 + w / 4, y1), rect(x1 - w / 4, y0, x1, y1), at(LEAF, (x0 + x1) / 2, (y0 + y1) / 2, (y1 - y0) * .80)]), RED)]
def ribbon(p):                                            # a brush stroke: x, y, width
    p = np.array(p, float); q = smooth(p, 6) if len(p) > 2 else p; return unary_union([MultiPolygon([Point(a[0], a[1]).buffer(a[2] / 2, quad_segs=4), Point(b[0], b[1]).buffer(b[2] / 2, quad_segs=4)][:1]).union(Point(b[0], b[1]).buffer(b[2] / 2, quad_segs=4)).convex_hull for a, b in zip(q[:-1], q[1:])])
under = lambda k=.42: (lambda c: tuple(k * v for v in c))
SEAM = under()                                            # a panel line is the paint it runs through, darker
BIG = 50.
def band(s0, s1, a=0., b=1., n=None):                     # a piece of the blue band; a, b: from its lower to its upper edge
    q = np.linspace(s0, s1, n or max(2, int((s1 - s0) / .25) + 2)); f = lambda t: BAND_LO(q) + (BAND_HI(q) - BAND_LO(q)) * t; return Polygon(list(zip(q, f(a))) + list(zip(q, f(b)))[::-1])
def fingers(s, d): return [band(*sorted((s - d * .004, s + d * n)), i / 9 * .98, (i + 1) / 9 * .98 + .02, 2) for i, n in zip((0, 2, 4, 6, 8), (.14, .07, .09, .07, .14))]     # the speed lines at a break
def paint_hull(m):
    l = m.l; q = np.linspace(-.3, 10, 60); low = Polygon([(-.5, -1), (10.2, -1)] + [(x, BAND_LO(x) - WHITE_LINE) for x in q[::-1]]); H = ('hull', 'cheek'); m.both(H, low, col=RED); e = [0.] + [v for g in GAPS for v in g] + [10.]
    for a, b in zip(e[::2], e[1::2]): m.both(('hull',), unary_union([band(a, b)] + ((fingers(a, -1) if a else []) + (fingers(b, 1) if b < 10 else []) if l < 2 else [])), col=BLUE)
    if l == 2: return
    for sd in 'LR':
        mir = lambda g, c: g if sd == 'L' else affinity.scale(g, -1, 1, origin=(c, 0)); c = ROUNDEL[0]; H = ('hull',)
        r = Point(ROUNDEL[0], ROUNDEL[1]); m.cut(H, sd, r.buffer(ROUNDEL[2] + .012), col=WHITE); m.cut(H, sd, r.buffer(ROUNDEL[2]), col=BLUE); m.cut(H, sd, r.buffer(ROUNDEL[2] * .64), col=WHITE); m.cut(H, sd, at(LEAF if l == 0 else LEAF.simplify(.06), ROUNDEL[0], ROUNDEL[1], ROUNDEL[2] * 1.12), col=RED)
        S = [[(s if sd == 'L' else 2.93 - s, h, w) for s, h, w in k] for k in SCRIPT]; S = [[(s, h + float(BAND_LO(s)), w) for s, h, w in k] for k in S]; g = unary_union([ribbon(k) for k in S]).simplify([.0022, .012][l]); m.cut(H, sd, g.buffer(.020, quad_segs=2).simplify([.005, .02][l]), col=WHITE); m.cut(H, sd, g, col=BLUE)
        a, b, y, h = CANADA; w = WORD.simplify([0, 7][l]); k = (b - a) / w.bounds[2]; m.cut(H, sd, mir(affinity.translate(affinity.scale(w, k if sd == 'L' else k, h / w.bounds[3], origin=(0, 0)), a, y), (a + b) / 2) if sd == 'L' else affinity.translate(affinity.scale(w, -k, h / w.bounds[3], origin=(0, 0)), b, y), col=BLUE)
        for g, col in flag(b - .115, y + h * .83, b + .025, y + h * .83 + .070)[1:]: m.cut(H, sd, mir(g, (a + b) / 2), col=col)
        sans = lambda *a: globals()['sans'](*a).simplify([.0004, .008][l]); T = lambda t, x0, x1, y, h, w, col, c0: m.cut(H, sd, sans(t, x0, x1, y, h, w) if sd == 'L' else affinity.scale(sans(t, 2 * c0 - x1, 2 * c0 - x0, y, h, w), -1, 1, origin=(c0, 0)), col=col)
        T('RCAF', *RCAF, 1.365, .120, .021, WHITE, c); T('ARC', *ARC, 1.365, .120, .021, WHITE, c); g = sans(SERIAL[2], SERIAL[0], SERIAL[1], 1.360, .115, .015); m.cut(H, sd, g if sd == 'L' else affinity.scale(g, -1, 1, origin=(sum(SERIAL[:2]) / 2, 0)), col=BLACK)
    X = np.linspace(-1.3, 1.3, 2)
    # panel lines
    ringline = lambda s, y0=0, y1=3: [(s, y0), (s, y1)]
    m.seam(('hull',), 'LR', [ringline(.62), ringline(1.40, 0, 1.6), ringline(2.42, 0, 1.55), ringline(3.62, 1.2, 1.64), ringline(5.36), ringline(7.05, 1.0, 1.9), ringline(8.36), ringline(9.36)]); m.seam(('hull',), 'LR', [[(.62, .80), (1.40, .74), (2.42, .74)], [(5.36, 1.62), (8.36, 1.60)], [(5.36, 1.12), (7.05, 1.12)], [(.62, 1.14), (.95, 1.33), (1.40, 1.45)], [(5.75, 1.62), (5.75, 1.9)], [(6.35, 1.62), (6.35, 1.9)]], w=.004)
    m.seam(('hull',), 'LR', [[(1.66 + i * .035, 1.02), (1.66 + i * .035, 1.12)] for i in range(4)] + [[(1.64 + i * .035, .72), (1.64 + i * .035, .80)] for i in range(4)], w=.011, col=under(.12)); m.both(('hull',), unary_union([Point(5.55, 1.42).buffer(.026), Point(5.92, 1.30).buffer(.02)]), col=BLK)      # PHOTO vents and small openings
    m.seam(('hull',), 'LR', [list(rect(8.52, 1.08, 8.80, 1.24).exterior.coords)], w=.004); m.seam(('cheek',), 'LR', [ringline(3.42), ringline(4.45)], w=.005)
def mirrored(g): return unary_union([g, affinity.scale(g, -1, 1, origin=(0, 0))])
def paint_wing(m, tags, x0):
    l = m.l; full = rect(-6, 3, 6, 7); m.cut(tags, 'B', full, col=RED); e = lambda d: mirrored(Polygon([(STRIPE[1], wLE(STRIPE[1]) - .1), (5.6, wLE(5.6) - .1), (5.6, wLE(5.6) + d), (STRIPE[1], wLE(STRIPE[1]) + d)]))
    if l < 2:
        k = dict(col=METAL, k=ALLOY, me=.85, ro=.34); m.cut(tags, 'T', e(LE_METAL + .035), **k); m.cut(tags, 'B', e(LE_METAL), **k); st = mirrored(Polygon([(STRIPE[0], 3.6), (STRIPE[1], 3.6), (STRIPE[1], wLE(1.8) + .62), (STRIPE[0], wLE(1.8) + .62)])); m.cut(tags, 'T', st, col=BLACK, ro=.8); m.cut(tags, 'B', mirrored(rect(STRIPE[0], 3.6, STRIPE[1], wLE(1.74) + .06)), col=BLACK, ro=.8); m.cut(tags, 'T', mirrored(Polygon([(.4, 2.9), (1.62, 3.2), (1.44, wLE(1.44) + .02), (1.02, 3.60), (.4, 4.0)])), col=RED)
    q = np.linspace(1.5, 8.4, 40); b = mirrored(unary_union([Polygon(b).buffer(0) for b in BIRD]).simplify([0, .03, .12][l])); inn = mirrored(Polygon([(0, 1.5)] + [(.74 * float(Wd(s)), s) for s in q] + [(0, 8.4)])); m.cut(tags, 'B', b, col=WHITE); m.cut(('hull',), 'B', b.intersection(inn), col=WHITE); m.cut(('cheek',), 'B', b.intersection(rect(-1.06, 1, 1.06, 6.6)), col=WHITE)
    if l == 0:
        X = lambda c, a, b: [(a, wLE(a) + c * wCH(a)), (b, wLE(b) + c * wCH(b))]; R = lambda x: [(x, wLE(x) + .03 * wCH(x)), (x, wLE(x) + .74 * wCH(x))]; g = [X(.17, 1.9, 5.45), X(.42, 1.0, 5.45)] + [R(x) for x in (1.30, 2.62, 3.21, 4.35)]; g = [LineString(p) for p in g]; g = mirrored(unary_union([p.buffer(.0028, cap_style=2) for p in g])); m.cut(tags, 'T', g, col=SEAM); m.cut(tags, 'B', g, col=SEAM)
        tab = mirrored(LineString([(3.40, wLE(3.4) + .995 * wCH(3.4)), (3.40, wLE(3.4) + .915 * wCH(3.4)), (4.05, wLE(4.05) + .915 * wCH(4.05)), (4.05, wLE(4.05) + .995 * wCH(4.05))]).buffer(.0028, cap_style=2)); m.cut(tags, 'T', tab, col=SEAM); m.cut(tags, 'B', tab, col=SEAM)
def paint_fin(m):
    if m.l == 2: return
    x0, y0, x1, y1 = FLAG
    for sd in 'LR':
        m.cut(('fin',), sd, rect(x0 - .022, y0 - .022, x1 + .022, y1 + .022), col=(.36, .36, .36)); [m.cut(('fin',), sd, g, col=c) for g, c in flag(*FLAG)]
        if m.l == 0: d, s, a, b = DIGIT; g = affinity.skew(sans(d, s - .07, s + .07, a, b - a, .034) if d != '1' else rect(s - .027, a, s + .027, b), 10 if sd == 'L' else 10, 0, origin=(s, a)); m.cut(('fin',), sd, g if sd == 'L' or d == '1' else affinity.scale(g, -1, 1, origin=(s, 0)), col=BLACK)
    m.seam(('fin',), 'LR', [[(8.05, 1.6), (8.62, 2.62)], [(7.6, 2.02 - .20), (9.0, 1.82 - .06)], [(8.12, 2.32), (9.05, 2.32)]], w=.004); m.seam(('fin',), 'LR', [[(9.62, 1.95), (9.50, 1.95), (9.53, 2.25), (9.66, 2.25)]], w=.004)
# ================================================================ the shapes
def hull(m):
    l = m.l; m.on = 'hull'; q = [np.r_[.262, .34, .45, .6, *np.arange(.8, 2.6, .20), 2.9, 3.3, 3.7, *np.arange(4.1, 9.1, .33), 9.18, 9.30, 9.38, 9.45, 9.51, 9.55], np.r_[.262, .45, .7, 1.0, 1.4, 1.9, 2.4, 3.0, 3.7, 4.5, 5.4, 6.4, 7.4, 8.4, 9.2, 9.42, 9.55], np.r_[.05, .5, 1.2, 2.4, 4.2, 6.2, 8.4, 9.55]][l]; n = [45, 21, 11][l]; a = np.linspace(0, 2 * pi, n); G = np.array([[(*ring(s, t), s) for t in a] for s in q]); m.grid(G, col=WHITE, closed=True, **G_)
    m.on = 'cheek'; k = [(3.0, .985, .955, .190, .300, 2.4), (3.04, .980, .955, .222, .330, 2.35), (3.12, .972, .952, .252, .350, 2.3), (3.4, .965, .945, .290, .368, 2.25), (3.8, .950, .930, .300, .380, 2.2), (4.3, .890, .905, .290, .365, 2.15), (4.8, .780, .885, .280, .320, 2.1), (5.3, .640, .870, .260, .265, 2.0), (5.8, .490, .880, .230, .205, 2.0), (6.3, .250, .95, .180, .120, 2.0)]      # PHOTO the big round cheek: front edge near station 2.9, 1.25 out, fading into the hull behind the wing
    lean = lambda s, x: -.34 * max(0, 1 - (s - 3.0) / .9) * min(1.1, max(0, (1.17 - abs(x)) / .42))      # PHOTO the face of the intake is swept: its inner edge is a good 30 cm ahead of the outer one
    n = [29, 15, 9][l]; t = np.linspace(0, 2 * pi, n)
    for sg in (-1, 1):
        f = lambda s, cx, cy, hx, hy, p: [((x := sg * (cx + hx * np.sign(math.cos(u)) * abs(math.cos(u)) ** (2 / p))), cy + hy * np.sign(math.sin(u)) * abs(math.sin(u)) ** (2 / p), s + lean(s, x)) for u in t]
        K = k if l == 0 else [k[i] for i in ((0, 1, 3, 4, 5, 6, 7, 8) if l == 1 else (0, 3, 5, 7, 8))]
        if l == 0: K = [tuple(Pch([x[0] for x in k], np.array(k))(s)) for s in np.r_[3.0, 3.015, 3.04, 3.08, 3.14, 3.25, np.linspace(3.4, 6.2, 10)]]
        m.grid(np.array([f(*x) for x in K]), col=RED, closed=True, **G_)
        m.on = None                                       # the duct: over the lip and in, to a dark end
        s, cx, cy, hx, hy, p = k[0]; D = [(s, cx, cy, hx, hy, p), (s + .012, cx, cy, hx - .012, hy - .012, p), (s + .05, cx, cy, hx - .022, hy - .022, p)]; m.grid(np.array([f(*x) for x in D]), col=RED, out=np.array([(sg * cx, cy, s + 3)] * 3), closed=True, **G_)
        E = [D[-1], (s + .18, cx + .002, cy + .005, hx - .028, hy - .030, p), (s + .34, cx - .002, cy + .01, hx - .035, hy - .045, p)]; G = np.array([f(*x) for x in E]); P0 = len(m.T); m.grid(G, col=(.09, .09, .09), closed=True, ro=.8); flip(m, P0); m.fan(G[-1][:-1], V(0, 0, -1), col=(.006, .006, .006), ro=1.)
        if l < 2:                                         # splitter: a plate that stands off the side of the hull
            Y = np.linspace(.62, 1.29, [9, 4][l]); W = lambda y, s: float(side(s, y)); fr = lambda y: 2.60 + .36 * abs((y - .955) / .335) ** 2.2; g = np.array([[(sg * (max(W(y, s := fr(y) + (3.02 - fr(y)) * t), .735) + .010 + d), y, s) for y in Y] for t, d in ((0., .010), (.08, .017), (.4, .020), (1., .018))]); m.on = 'cheek'; m.grid(g, col=RED, out=np.array([(0, .95, 3.0)] * 4), **G_); m.on = None; P0 = len(m.T); m.grid(g - V(sg * .008, 0, 0), col=(.12, .01, .012), out=np.array([(sg * 5, .95, 3.0)] * 4), ro=.6)
        m.on = 'cheek'
    m.on = None
    # the tail pipe
    r = [(9.55, None), (9.545, .222), (9.52, .212), (9.30, .200), (8.95, .185)]; n = [33, 17, 9][l]; t = np.linspace(0, 2 * pi, n); R0 = np.array([(*ring(9.55, u), 9.55) for u in t]); c = V(0, 1.408, 0); C = lambda s, q: np.array([(q * math.sin(u), 1.408 - q * math.cos(u), s) for u in t]); m.grid(np.array([R0, C(9.56, .218)]), col=(.16, .15, .14), k=GEN, me=.6, ro=.5, out=np.array([(0, 1.4, 5)] * 2), closed=True); P0 = len(m.T); m.grid(np.array([C(s, q) for s, q in ((9.56, .218), (9.50, .206), (9.2, .196), (8.8, .18))]), col=(.075, .068, .062), closed=True, me=.5, ro=.6); flip(m, P0); m.fan(C(8.8, .18)[:-1], V(0, 0, 1), col=(.010, .009, .009), ro=1.)
    if l == 0: m.lathe_z([(9.02, .002), (8.93, .05), (8.82, .075)], (0, 1.408), (.06, .055, .05), 16)
def flip(m, i):                                           # what is seen from inside
    for j in range(i, len(m.T)): p, n, uv, *r = m.T[j]; m.T[j] = (p[:, ::-1], -n[:, ::-1], uv[:, ::-1], *r)
def lathe_z(m, prof, c, col, seg, x=0, sy=1, cap=False, **o): t = np.linspace(0, 2 * pi, seg + 1); G = np.array([[(c[0] + r * math.cos(u), c[1] + r * math.sin(u) * sy, s) for u in t] for s, r in prof]); s0 = np.array([(c[0], c[1], s) for s, _ in prof]); m.grid(G, col=col, out=np.tile(s0.mean(0), (len(prof), 1)), closed=True, **o)
Mesh.lathe_z = lathe_z
def nose(m):                                              # the lamp in the tip: black ring, reflector, clear dome
    l = m.l
    if l == 2: return
    t = np.linspace(0, 2 * pi, [29, 15][l]); R_ = lambda s, g=0: np.array([(*ring(s, u, g), s) for u in t]); m.grid(np.array([R_(.262), R_(.245, -.004), R_(.222, -.003), R_(.214, .008)]), col=BLK, closed=True, ro=.5)
    r = lambda s, q: np.array([(q * math.sin(u), .90 - q * math.cos(u), s) for u in t]); G = np.array([r(.205, .122), r(.225, .100), r(.262, .060), r(.275, .005)]); P0 = len(m.T); m.grid(G, k=CHROME, col=(.62, .63, .64), closed=True, me=1, ro=.12); flip(m, P0)
    g = r(.225, .062); c = V(0, .9, .216); p = np.stack([np.repeat(c[None], len(g) - 1, 0), g[:-1], g[1:]], 1); m.tri(p, np.tile(V(0, 0, -1), (len(p), 3, 1)), np.stack([.5 + p[..., 0] / .13, .5 + (p[..., 1] - .9) / .13], -1), HEAD, (.8, .8, .8), ro=.2)
    S = [.001, .012, .035, .075, .13, .18, .216] if l == 0 else [.001, .04, .12, .216]; m.grid(np.array([R_(s) for s in S]), k=LENS, col=(.8, .8, .8), closed=True, ro=.05)
def foil(m, f, X, c0, c1, tag, part=0, capa=False, capb=False, front=False, back=False, n=None, col=WHITE, endcol=None):
    """both skins of a wing between two chord fractions (functions of the span), with end ribs, a round nose for a control surface and a dark wall in front of its gap"""
    l = m.l; n = n or [13, 6, 4][l]; m.part = part; u = np.linspace(0, 1, n); C = lambda x: c0(x) + (c1(x) - c0(x)) * (u ** 1.8 if c0(X[0]) < .001 else u); m.on = tag; mid = np.array([f(x, .5 * (c0(x) + c1(x)), True) * .5 + f(x, .5 * (c0(x) + c1(x)), False) * .5 for x in X]); U, L = [np.array([[f(x, c, up) for c in C(x)] for x in X]) for up in (True, False)]
    for G in (U, L): m.grid(G, col=col, out=mid - (G.mean(1) - mid) * 8, **G_)
    m.on = None; ec = endcol or DARK
    for on, i, sg in ((capa, 0, -1), (capb, -1, 1)):
        if on: a = f(X[0], .5, True) - f(X[-1], .5, True); m.grid(np.array([U[i], L[i]]), col=ec, out=np.array([U[i].mean(0) * .5 + L[i].mean(0) * .5 + a * sg * 9] * 2), ro=.6)
    if front and l < 2:                                     # rounded nose of the control
        W = []
        for t in np.linspace(0, pi, [7, 3][l]): W.append([(U[i, 0] + L[i, 0]) / 2 + (U[i, 0] - L[i, 0]) / 2 * math.cos(t) - unit(U[i, 1] - U[i, 0]) * np.linalg.norm(U[i, 0] - L[i, 0]) * .35 * math.sin(t) for i in range(len(X))])
        m.on = tag; m.grid(np.array(W), col=col, out=mid[[len(X) // 2]].repeat(len(W), 0), **G_); m.on = None
    if back: m.grid(np.array([U[:, -1], L[:, -1]]), col=(.05, .05, .05), out=np.array([mid[len(X) // 2]] * 2), ro=.9)
    m.part = 0
def tipcap(m, f, x0, w, tag, part=0, c0=0., c1=1.):
    l = m.l; T = np.linspace(0, pi / 2, [6, 3, 2][l]); n = [13, 6, 4][l]; u = c0 + (c1 - c0) * np.linspace(0, 1, n) ** 1.8; m.on = tag; m.part = part
    for up in (True, False):
        G = []
        for t in T: x = x0 + w * math.sin(t); e = (1 - math.cos(t)) * .10; a = [f(x0, e + (1 - e * 1.4) * c, True) for c in u]; b = [f(x0, e + (1 - e * 1.4) * c, False) for c in u]; d = f(x, .5, True) - f(x0, .5, True); G.append([(p + q) / 2 + ((p - q) if up else (q - p)) / 2 * max(math.cos(t), .02) + d * V(1, 1, 0) for p, q in zip(a, b)])
        G = np.array(G); m.grid(G, col=WHITE, out=np.tile(f(x0 - .3, .5, True) * .5 + f(x0 - .3, .5, False) * .5, (len(G), 1)), **G_)
    m.on = None; m.part = 0
frac = lambda v: (lambda x: (v * wC0(x) + wEX(x)) / wCH(x)); fH, aH, eH = .745, .755, .62      # wEX: the leading edge runs forward at the root (PHOTO); hinge lines stay straight
FLAP, AIL, ELEV = (.93, 3.18), (3.24, 5.30), (.10, 2.00); rH = lambda y: .746 - .109 * (y - 1.73) / .90; RUD = (1.745, 2.625); k_ = lambda v: (lambda x: v)
def wings(m):
    l = m.l; sp = lambda a, b, n: np.linspace(a, b, [n, max(2, n // 2), 2][l])
    for sg in (-1, 1):
        f = lambda x, c, up: wing(x, c, up) * V(sg, 1, 1); o = 107 if sg < 0 else 108; q = 112 if sg < 0 else 113
        if l == 2: foil(m, f, [.5, TIP], k_(0), k_(1), 'wing', n=5); continue
        foil(m, f, sp(.55, FLAP[0], 2), k_(0), k_(1), 'wing', capb=True); foil(m, f, np.r_[FLAP[0], 1.62, 3.18] if l else np.r_[FLAP[0], 1.15, 1.62, np.linspace(1.9, 3.18, 5)], k_(0), frac(fH), 'wing', back=True); foil(m, f, sp(FLAP[1], AIL[0], 2), k_(0), k_(1), 'wing', capa=True, capb=True); foil(m, f, sp(*AIL, 8), k_(0), frac(aH), 'wing', back=True); foil(m, f, sp(AIL[1], 5.45, 2), k_(0), k_(1), 'wing', capa=True); tipcap(m, f, 5.45, .11, 'wing')
        foil(m, f, sp(FLAP[0] + .008, FLAP[1] - .008, 7), frac(fH + .012), k_(1), 'wing', q, True, True, True, n=[7, 4][l], endcol=RED); foil(m, f, sp(AIL[0] + .008, AIL[1] - .008, 6), frac(aH + .012), k_(1), 'wing', o, True, True, True, n=[7, 4][l], endcol=RED)
        g = lambda x, c, up: tail(x, c, up) * V(sg, 1, 1); foil(m, g, sp(0, ELEV[0], 2), k_(0), k_(eH + .3), 'tail'); foil(m, g, sp(*ELEV, 6), k_(0), k_(eH), 'tail', back=True); foil(m, g, sp(ELEV[0] + .006, ELEV[1], 6), k_(eH + .016), k_(1), 'tail', 109, True, True, True, n=[7, 4][l], endcol=WHITE); foil(m, g, sp(ELEV[1], TT, 2), k_(0), k_(eH), 'tail', capb=True, back=True, endcol=WHITE); foil(m, g, sp(ELEV[1] + .008, TT, 2), k_(eH + .016), k_(1), 'tail', 109, False, True, True, n=[7, 4][l], endcol=WHITE)
        if l == 0: P = f(TIP - .02, .30, True); m.lathe_z([(P[2] - .09, .004), (P[2] - .07, .016), (P[2] + .03, .020), (P[2] + .10, .004)], (P[0] + sg * .012, wY(TIP) + .02), (.45, .01, .01) if sg < 0 else (.01, .32, .08), 8, k=ALLOY, ro=.1)
    if l == 2:
        [foil(m, (lambda x, c, up, sg=sg: tail(x, c, up) * V(sg, 1, 1)), [0, TT], k_(0), k_(1), 'tail', n=3) for sg in (-1, 1)]; foil(m, fin, [F0, F1], k_(0), k_(1), 'fin', n=4); return
    foil(m, fin, sp(F0, RUD[0], 2), k_(0), k_(1), 'fin', capb=True, endcol=WHITE); foil(m, fin, sp(*RUD, 5), k_(0), rH, 'fin', back=True); foil(m, fin, sp(RUD[1], 2.74, 2), k_(0), lambda y: rH(y) + .10, 'fin', capa=True, endcol=WHITE); foil(m, fin, sp(RUD[0] + .010, RUD[1] - .010, 4), lambda y: rH(y) + .014, k_(1), 'fin', 111, True, True, True, n=[8, 4][l], endcol=WHITE)
    m.on = 'bullet'; m.loft([(8.42, 2.715, .004, .004, 2), (8.50, 2.715, .030, .030, 2), (8.75, 2.720, .046, .050, 2), (9.00, 2.735, .058, .064, 2), (9.22, 2.758, .066, .080, 2.2), (9.50, 2.762, .066, .080, 2.4), (9.70, 2.760, .054, .070, 2.4), (9.745, 2.756, .036, .050, 2.4)], n=[17, 9][l], col=WHITE, **G_); m.on = None
def tail_paint(m):
    m.cut(('tail',), 'B', rect(-3, 8, 3, 11), col=RED)
    if m.l < 2: e = mirrored(Polygon([(.25, tLE(.25) - .2), (2.3, tLE(2.3) - .2), (2.3, tLE(2.3) + .022), (.25, tLE(.25) + .022)])); [m.cut(('tail',), v, e, col=METAL, me=.85, ro=.34) for v in 'TB']; m.seam(('tail',), 'TB', [[(s * x, tLE(x) + .04), (s * x, tLE(x) + .6 * tCH(x))] for s in (-1, 1) for x in (.55, 1.4)], w=.004)
# ---------------------------------------------------------------- windscreen, canopy, hump
BP = 2.75; pw = lambda t, e: np.sign(t) * np.abs(t) ** e
BOW = lambda a: (lambda f, y: V(f * pw(math.cos(a), 2 / BP), y + (2.045 - y) * abs(math.sin(a)) ** (2 / BP), 2.475 - .065 * abs(math.sin(a))))(float(side(2.45, SILL(2.45))), float(SILL(2.45)))
CROWN = P1((2.40, 2.045), (2.8, 2.080), (3.2, 2.095), (3.7, 2.085), (4.1, 2.050), (4.5, 1.975), (5.0, 1.865), (5.45, 1.79)); REAR = 3.70
def bubble(a, v):                                          # v 0..1: bow to rear frame of the canopy
    s0 = 2.475 + (REAR - 2.475) * v; sn = abs(math.sin(a)); s = s0 - .065 * sn * (1 - v) + .30 * sn ** 1.5 * v; y0 = float(SILL(s0)); w = float(side(s0, y0)); return V(w * pw(math.cos(a), 2 / BP), y0 + (float(CROWN(s)) - y0) * sn ** (2 / BP), s)
HW = P1((REAR, .655), (4.1, .560), (4.6, .40), (5.1, .20), (5.45, .06))
def hump(a, v): s0 = REAR + (5.45 - REAR) * v; sn = abs(math.sin(a)); s = s0 + .30 * sn ** 1.5 * (1 - v) ** 2; w = float(side(REAR, SILL(REAR))) if v == 0 else float(HW(s0)); y0 = float(SILL(REAR)) if v == 0 else float(deck(w, s0)) - .012; return V(w * pw(math.cos(a), 2 / BP), y0 + max(.0, float(CROWN(s)) - y0) * sn ** (2 / BP), s)
def screen(a, v): x = .70 * pw(math.cos(a), 1 / .95); s = 2.475 - .92 * (1 - min(1, abs(x) / .70) ** 1.75) ** (1 / 1.75); b = V(x, float(deck(x, min(s, 2.44))) - .004, s); e = BOW(a); p = b + (e - b) * v; return p + V(0, .035, -.03) * math.sin(v * pi) * abs(math.sin(a)) ** .5
def glasshouse(m):
    l = m.l; n = [31, 15, 9][l]; A = np.linspace(0, pi, n); g = lambda f, vs: np.array([[f(a, v) for a in A] for v in vs]); mid = lambda G: np.array([(0, 1.5, 3.0)] * len(G))
    m.on = 'ws'; G = g(screen, np.linspace(0, 1, [7, 4, 2][l])); m.grid(G, col=WHITE, out=mid(G), **G_); m.on = 'can'; m.part = 114; G = g(bubble, np.linspace(.008, .995, [9, 5, 2][l])); m.grid(G, col=WHITE, out=mid(G), **G_); m.on = 'hump'; m.part = 0; G = g(hump, np.linspace(0, 1, [9, 5, 3][l])); m.grid(G, col=WHITE, out=mid(G), **G_); m.on = None
    ps = [.045, .06, .05][l]; gl = dict(k=GLASS, col=(.02, .02, .02), me=0, ro=.05); W = unary_union([rect(.030, .05, .5 - .024, .93), rect(.5 + .024, .05, .97, .93)]); C = Polygon([(.050, .055), (.95, .055), (.95, .86), (.90, .93), (.10, .93), (.05, .86)])
    for tag, R in (('ws', W), ('can', C)):
        if l == 0: m.cut((tag,), 'U', R.buffer(.008, join_style=2), col=BLK, ro=.6)
        m.cut((tag,), 'U', R, **gl)
    PANE = Polygon([(0, 1.660), (2.27, 1.655), (2.325, 1.685), (2.345, 1.76), (2.335, 1.85), (2.30, 1.93), (2.24, 1.985), (2.12, 2.03), (1.9, 2.3), (0, 2.3)]).buffer(-.03).buffer(.03, quad_segs=4); BOX = rect(-1, 1, 4, 3)      # PHOTO the outline of the side pane
    if l == 0: m.both(('ws',), BOX.difference(PANE), col=BLK, k=GEN, ro=.6)
    m.both(('ws',), BOX.difference(PANE.buffer(.010) if l == 0 else PANE), col=WHITE, **G_)
    if l == 2: return
    for tag, t in list(m.skin):                            # the inside of the frames
        if tag in ('ws', 'can') and t[3] != GLASS: m.T.append((t[0][:, ::-1] - t[1][:, ::-1] * .022, -t[1][:, ::-1], t[2], GEN, DARK, 0, .8, t[7]))
    B = np.array([BOW(a) for a in A]); c = V(0, 1.55, 2.45); sh = lambda P, k: c + (P - c) * V(k, k, 1); o = dict(seg=[5, 3][l], ro=.7, cap=False); m.tube(sh(B, .985) - V(0, 0, .004), .014, col=BLK, **o); m.part = 114; m.tube(sh(B, .965) + V(0, 0, .034), .022, col=BLK, **o); m.tube(sh(B, .992) + V(0, 0, .016), .010, col=BLUE, **o)
    for sg in (-1, 1): m.tube([V(sg * (float(side(s, SILL(s))) - .034), float(SILL(s)) + .022, s) for s in np.linspace(2.51, REAR - .02, 6)], .021, col=BLK, **o)
    P = np.array([bubble(a, .985) for a in A]); m.tube(P * V(.975, 1, 1) - V(0, .018, 0), .014, col=BLK, **o); m.part = 0
    if l == 0: m.both(('hump',), Polygon([(3.5, 1), (3.5, 1.2), (3.6, 1)]), col=WHITE)
def slab(m, o, R, pts, z0, z1, col, ro):                   # an outline with a thickness
    a = np.array([o + R @ V(x, y, z0) for x, y in pts]); b = np.array([o + R @ V(x, y, z1) for x, y in pts]); c = V(*a.mean(0)); A, B_ = np.r_[a, a[:1]], np.r_[b, b[:1]]; k = dict(k=GEN | IN, col=col, ro=ro); m.fan(a, R @ V(0, 0, -1), **k); m.fan(b, R @ V(0, 0, 1), **k); m.grid(np.array([A, B_]), out=np.array([(a.mean(0) + b.mean(0)) / 2] * 2), closed=True, **k)
def cockpit(m):
    l = m.l; o = dict(k=GEN | IN, ro=.9); s = np.linspace(2.42, REAR + .02, [9, 4, 2][l]); m.on = 'hull'; m.on = None; dk = (.030, .032, .034)
    H = [np.array([[sg * v for v in (1,)] for _ in s]) for sg in (-1, 1)]
    for sg in (-1, 1):
        w = side(s, SILL(s)); y = SILL(s); G = np.array([np.c_[sg * w, y, s], np.c_[sg * (w - .045), y - .004, s]]); m.grid(G, col=BLK, out=np.array([(0, 0, 3.)] * 2), ro=.6); J = [np.c_[sg * (w - .045), y - .004, s], np.c_[sg * np.minimum(w - .035, .69), y * 0 + 1.25, s], np.c_[sg * .60 + 0 * s, y * 0 + .84, s]]; m.grid(np.array(J), col=dk, out=np.array([(sg * 5, 1.2, 3.)] * 3), **o)
    if l == 2: m.box((0, 1.35, 3.1), (.60, .30, .55), GEN, BLK); return
    S = np.linspace(1.74, 2.44, 5)                          # the foot wells
    for sg in (-1, 1): m.grid(np.array([[(sg * min(.67, float(side(s, y)) - .035), y, s) for s in S] for y in (.84, 1.0, 1.2, 1.36, 1.50)]), col=dk, out=np.array([(sg * 5, 1.2, 2.)] * 5), **o)
    m.quad([(-.58, .84, 1.74), (.58, .84, 1.74), (.54, 1.50, 1.74), (-.54, 1.50, 1.74)], GEN | IN, dk, n=(0, 0, 1), ro=.9)
    m.quad([(-.62, .84, 1.7), (.62, .84, 1.7), (.62, .84, 3.8), (-.62, .84, 3.8)], GEN | IN, (.05, .052, .054), n=(0, 1, 0), ro=.95)
    A = np.linspace(0, pi, [21, 11][l]); B = np.array([hump(a, 0.) * V(.985, 1, 1) - V(0, .012, -.006) for a in A]); Bk = np.r_[[(.62, .84, 3.80)], B, [(-.62, .84, 3.80), (.62, .84, 3.80)]]; m.grid(np.array([Bk, Bk * V(.02, 0, 0) + V(0, 1.4, 3.86)]), col=(.024, .025, .026), out=np.array([(0, 1.4, 9)] * 2), **o); m.tube(B * V(.99, 1, 1) - V(0, .01, .012), .016, col=BLK, seg=[7, 4][l], cap=False, ro=.7)
    # coaming over the panel, the panel, the console between the seats
    X = np.linspace(-.62, .62, [15, 7][l]); hood = lambda x, s: float(deck(x, min(s, 2.44))) + .035 * (1 - (x / .64) ** 4) - .004; G = np.array([[(x * (.72 if s < 1.9 else .97), hood(x, s), s) for x in X] for s in (1.78, 2.0, 2.2, 2.36, 2.43)]); G[-1, :, 1] -= .018; m.grid(G, col=(.022, .022, .023), out=np.array([(0, 0, 2.2)] * 5), **o); m.grid(np.array([G[-1], np.c_[X * .95, 0 * X + 1.60, 0 * X + 2.395]]), col=BLK, out=np.array([(0, 1.4, 9.)] * 2), **o)
    m.quad([(-.60, 1.12, 2.36), (.60, 1.12, 2.36), (.60, 1.615, 2.385), (-.60, 1.615, 2.385)], GEN | IN, (.055, .058, .062), n=(0, 0, 1), ro=.7); m.box((0, 1.00, 2.78), (.085, .17, .42), GEN | IN, (.045, .047, .05), b=[.02, 0][l], ro=.8)
    if l == 0:
        for cx in (-.33, .33):
            for i, (dx, dy, r) in enumerate([(-.20, .155, .036), (-.10, .155, .044), (.01, .155, .044), (.12, .155, .036), (-.20, .055, .036), (-.10, .050, .044), (.01, .050, .044), (.12, .060, .036)]): c = V(cx + dx, 1.37 + dy, 2.388 + (dy - .15) * .05 - .004); m.rod(c - V(0, 0, .01), c + V(0, 0, .010), r, k=GEN | IN, col=(.016, .016, .017), seg=14, ro=.6); m.rod(c + V(0, 0, .010), c + V(0, 0, .0115), r * .84, k=GEN | IN, col=(.050, .055, .060), seg=14, ro=.35); a = 1.1 * i; e = V(math.cos(a), math.sin(a), 0); m.quad([c + V(0, 0, .0150) - V(-e[1], e[0], 0) * .003, c + V(0, 0, .0150) + e * r * .7, c + V(0, 0, .0150) + V(-e[1], e[0], 0) * .003, c + V(0, 0, .0150) - e * r * .2], GEN | IN, (.75, .75, .72), n=(0, 0, 1), ro=.6)
        [m.box((x, 1.18, 2.985 - .60), (.17, .035, .012), GEN | IN, (.02, .02, .021), b=.004) for x in (-.33, .33)]; [m.box((.0, 1.44 - i * .075, 2.392), (.052, .030, .010), GEN | IN, (.02, .022, .024), b=.004, ro=.4) for i in range(4)]
        [m.box((x, 1.185, z), (.055, .018, .05), GEN | IN, (.02, .02, .02), b=.006) for x in (0,) for z in (2.55, 2.70, 2.85, 3.0)]
        for x in (-.60,): m.box((x + .02, 1.12, 2.80), (.045, .10, .32), GEN | IN, (.045, .047, .05), b=.015); m.rod((x + .03, 1.22, 2.78), (x + .035, 1.33, 2.74), .012, k=GEN | IN, col=STL_); m.box((x + .035, 1.345, 2.735), (.022, .022, .045), GEN | IN, BLK, b=.012)
    for cx in (-.36, .36):                                  # sticks and seats (red head pads: photo)
        m.tube([(cx, .86, 2.72), (cx, 1.05, 2.70), (cx, 1.20, 2.735), (cx, 1.27, 2.735)], [.014, .013, .012, .016], k=GEN | IN, col=BLK, round_=.05, seg=[9, 5][l]); l == 0 and (m.box((cx, 1.305, 2.728), (.020, .040, .022), GEN | IN, BLK, b=.012), [m.rod((cx + d, .90, 2.18), (cx + d, 1.02, 2.14), .012, k=GEN | IN, col=STL_) for d in (-.10, .10)], [m.box((cx + d, 1.03, 2.135), (.045, .05, .010), GEN | IN, (.06, .06, .06), b=.004) for d in (-.10, .10)])
        t = .20; R = np.array([[1, 0, 0], [0, math.cos(t), -math.sin(t)], [0, math.sin(t), math.cos(t)]]); sb = lambda c, h, col, b=.02, **q: m.box(V(cx, 0, 0) + V(0, 1.02, 3.24) + R @ V(*c), h, GEN | IN, col, b=b if l == 0 else 0, rot=R, **{'ro': .85, **q}); pad, fr = (.030, .034, .028), (.055, .058, .060)
        m.box((cx, .99, 3.02), (.215, .10, .235), GEN | IN, fr, b=[.02, 0][l]); m.box((cx, 1.115, 3.00), (.185, .040, .215), GEN | IN, pad, b=[.03, 0][l], ro=.95); sb((0, .30, .06), (.21, .36, .045), fr); sb((0, .28, .005), (.18, .30, .035), pad, .03, ro=.95)
        [sb((s * .205, .33, .03), (.018, .40, .070), fr, .01) for s in (-1, 1)]; slab(m, V(cx, 1.02, 3.24), R, [(-.150, .600), (.150, .600), *[(.150 * math.cos(a), .730 + .150 * math.sin(a)) for a in np.linspace(0, pi, [11, 6][l])]], -.050, .035, (.15, .008, .014), .85); slab(m, V(cx, 1.02, 3.24), R, [(-.185, .560), (.185, .560), *[(.185 * math.cos(a), .735 + .185 * math.sin(a)) for a in np.linspace(0, pi, [11, 6][l])]], .036, .100, (.05, .052, .055), .7)
        if l == 0: [sb((s * .06, .33, -.036), (.022, .26, .004), (.20, .19, .14), .002, ro=.95) for s in (-1, 1)]; [m.box((cx + s * .06, 1.158, 2.98), (.022, .004, .18), GEN | IN, (.20, .19, .14), b=.002, ro=.95) for s in (-1, 1)]; m.box((cx, 1.165, 2.96), (.035, .012, .03), GEN | IN, STL_, b=.004); m.box((cx, 1.10, 2.775), (.035, .030, .012), GEN | IN, (.60, .42, .02), b=.008)
# ---------------------------------------------------------------- wheels, legs, doors
MX, MS, MR, MW = 2.10, 4.52, .235, .062; NS, NR, NW = 1.16, .190, .050; MH, NH = (2.16, .800, 4.52), (0, .800, 1.20)
MWELL = Polygon([(1.31, 4.30), (1.60, 4.22), (1.90, 4.30), (1.98, 4.42), (2.27, 4.44), (2.27, 4.64), (1.96, 4.66), (1.86, 4.76), (1.60, 4.83), (1.31, 4.74)]); NWELL = rect(-.135, .34, .135, 1.30); NOSE_DOOR = 101      # the long door would turn with the leg: give it 115 (its own hinge is in the header) once the game knows that part
def tyre(m, x, y, s, R, w, part, face=0):
    m.part = part; l = m.l; c = V(x, y, s); n = [24, 12, 7][l]; r = R * .56; h = R - r; m.lathe([(-w * .72, r), (-w * .97, r + h * .28), (-w, r + h * .55), (-w * .80, r + h * .86), (-w * .42, R * .995), (0, R), (w * .42, R * .995), (w * .80, r + h * .86), (w, r + h * .55), (w * .97, r + h * .28), (w * .72, r)][::1 if l < 1 else 2], c, GEN, BLK, n, ro=.88)
    if l == 2: m.lathe([(-w * .7, .001), (-w * .7, r)], c, GEN, GREY, n); m.lathe([(w * .7, .001), (w * .7, r)], c, GEN, GREY, n); return
    for sg in (-1, 1):
        m.lathe([(sg * w * .72, r), (sg * w * .78, r * .93), (sg * w * .60, r * .84), (sg * w * .30, r * .70), (sg * w * .34, r * .42), (sg * w * .72, r * .36), (sg * w * .76, r * .20), (sg * w * .74, .001)][::1 if l == 0 else 2] + ([] if l == 0 else [(sg * w * .74, .001)]), c - V(sg * w * .2, 0, 0) * 0, ALLOY, (.17, .17, .175) if part != 101 else (.36, .36, .36), n, me=.2, ro=.45)
        if l == 0:
            for i in range(8): a = i / 8 * 2 * pi; p = c + V(sg * w * .30, math.cos(a) * r * .56, math.sin(a) * r * .56); m.rod(p, p + V(sg * .004, 0, 0), r * .085, col=BLK, seg=5, ro=.9)
    if l == 0: None
def gear(m):
    l = m.l; W = dict(k=ALLOY, col=(.72, .72, .70), ro=.35); C = dict(k=CHROME, col=(.6, .61, .62), me=1, ro=.15); g = [9, 5, 3][l]
    # nose
    tyre(m, 0, NR, NS, NR, NW, 101); h = V(*NH); ax = V(0, NR, NS)
    m.rod(h + V(-.10, 0, 0), h + V(.10, 0, 0), .024, seg=g, **W); m.rod(h, V(0, .47, 1.185), .036, seg=g, **W); m.rod(V(0, .48, 1.186), V(0, .405, 1.18), .026, seg=g, **C)
    [m.tube([(0, .412, 1.18), (sg * .045, .405, 1.178), (sg * .072, .37, 1.172), (sg * .072, NR, NS)], [.022, .020, .017, .020], round_=.03, seg=g, **W) for sg in (-1, 1)]; m.rod(ax - V(.082, 0, 0), ax + V(.082, 0, 0), .017, seg=g, **W)
    if l < 2: m.rod((0, .54, 1.18), (0, .70, .86), .014, seg=g, **W); m.tube([(0, .50, 1.225), (0, .455, 1.275), (0, .41, 1.215)], .010, seg=5, **W)
    ny = lambda s: float(Bt(s)) + .004
    for sg in (-1,):                                        # PHOTO one long red door that hangs from the left edge of the nose bay
        m.part = NOSE_DOOR; S = np.linspace(.36, 1.29, [8, 4, 2][l]); T = lambda s, t, d: V(sg * (.137 + .030 * math.sin(t * 1.9) + d), float(deck(.137, s, False)) - .185 * t, s); m.on = 'nd'; G = np.array([[T(s, t, .006) for s in S] for t in np.linspace(0, 1, [5, 3, 2][l])]); m.grid(G, col=RED, out=np.array([(0, .5, .8)] * len(G)), **G_); m.on = None; I = np.array([[T(s, t, -.006) for s in S] for t in np.linspace(0, 1, [5, 3, 2][l])]); m.grid(I, col=(.62, .62, .60), out=np.array([(sg * 3, .5, .8)] * len(I)), ro=.5)
        if l < 2:
            for a, b in ((G[-1], I[-1]), (G[:, 0], I[:, 0]), (G[:, -1], I[:, -1])): m.grid(np.array([a, b]), col=RED, out=np.array([G.mean((0, 1))] * 2), ro=.4)
    # main: one leg, the wheel on its inner side, a door on the outer side of the leg
    for sg in (-1, 1):
        p = 102 if sg < 0 else 103; tyre(m, sg * MX, MR, MS, MR, MW, p); h = V(sg * MH[0], MH[1], MH[2]); q = V(sg * (MX + .105), MR, MS); k = h + V(sg * .025, -.30, 0)
        m.rod(h - V(0, 0, .11), h + V(0, 0, .11), .030, seg=g, **W); m.rod(h, k, .041, seg=g, **W); m.rod(k, k + V(sg * .006, -.09, 0), .029, seg=g, **C); m.tube([k + V(sg * .006, -.085, 0), q + V(0, .06, 0), q + V(0, -.02, 0)], [.036, .034, .030], seg=g, **W); m.rod(q, V(sg * (MX - .05), MR, MS), .022, seg=g, **W)
        if l < 2: m.tube([h + V(sg * .025, -.22, .035), h + V(sg * .03, -.33, .115), q + V(0, .07, .035)], .012, seg=5, **W); m.rod(h + V(sg * .02, -.16, 0), h + V(-sg * .30, -.005, 0), .017, seg=g, **W)
        if l == 0: m.tube([h + V(sg * .02, -.05, -.045), h + V(sg * .03, -.25, -.055), h + V(sg * .04, -.40, -.070), q + V(-sg * .02, .06, -.06)], .006, col=(.16, .30, .42), seg=6, round_=.04, ro=.5)
        U = np.linspace(-1, 1, [5, 3, 2][l]); D = lambda u, t, d: V(sg * (MH[0] + .165 + .045 * t + d - .012 * u * u), .800 - .055 - .605 * t, MS + .01 + u * (.088 + .045 * math.sin(min(1, t * 1.15) * pi * .62)))
        G, I = [np.array([[D(u, t, d) for u in U] for t in np.linspace(0, 1, [6, 3, 2][l])]) for d in (.006, -.006)]; m.on = 'md'; m.grid(G, col=RED, out=np.array([(0, .4, MS)] * len(G)), **G_); m.on = None; m.grid(I, col=(.62, .62, .60), out=np.array([(sg * 9, .4, MS)] * len(G)), ro=.5)
        if l < 2: [m.grid(np.array([a, b]), col=WHITE, out=np.array([G.mean((0, 1))] * 2), ro=.4) for a, b in ((G[-1], I[-1]), (G[:, 0], I[:, 0]), (G[:, -1], I[:, -1]))]; [m.rod(h + V(sg * .03, -dy, 0), h + V(sg * .175, -dy - .01, 0), .010, seg=5, **W) for dy in (.14, .27)]
    m.part = 0
def well(m, poly, f, depth, view, tag, n, part, wall=(.55, .55, .53), floor=(.40, .41, .40), edge=None, back=False):
    """the skin inside `poly` becomes `part`; behind it a box. f(points, d): on the skin, d metres inwards"""
    m.cut(tag, view, poly.exterior.buffer(.0035) if m.l == 0 else Polygon(), col=under(.15), ro=.8); m.cut(tag, view, poly, part=part)
    if m.l == 2: return
    q = np.array(poly.segmentize(.25 if m.l == 0 else .5).exterior.coords); c = q.mean(0); a, b = f(q, 0.), f(q, depth); P0 = len(m.T); m.grid(np.array([a, b]), col=wall, out=np.array([b.mean(0)] * 2), closed=True, ro=.7); flip(m, P0); t = shapely.get_coordinates(shapely.constrained_delaunay_triangles(poly.segmentize(.25 if m.l == 0 else .5))).reshape(-1, 4, 2)[:, :3]; w = np.array([f(x, depth) for x in t]); nn = f(c[None], 0.)[0] - f(c[None], .1)[0]; m.tri(w, np.tile(unit(nn), (len(w), 3, 1)), np.zeros((len(w), 3, 2)), GEN, floor, ro=.8)
def wells(m):
    low = lambda q, d: np.c_[q[:, 0], np.array([wing(abs(x), (s - wLE(abs(x))) / wCH(abs(x)), False)[1] for x, s in q]) + d, q[:, 1]]; bel = lambda q, d: np.c_[q[:, 0], deck(q[:, 0], q[:, 1], False) + d * np.minimum(1, (Tp(q[:, 1]) - Bt(q[:, 1])) * 2.1 - .30), q[:, 1]]
    for sg in (-1, 1): well(m, affinity.scale(MWELL, sg, 1, origin=(0, 0)), low, .165, 'B', ('wing',), 0, 104)
    well(m, NWELL, bel, .30, 'B', ('hull',), 0, 104)
    # airbrakes: a piece of the side of the rear hull, black inside
    B = AB; r = B.exterior
    for sg, vw, p in ((-1, 'L', 105), (1, 'R', 106)):
        sd = lambda q, d: np.c_[sg * (side(q[:, 0], q[:, 1]) - d), q[:, 1], q[:, 0]]; well(m, B, sd, .085, vw, ('hull',), 0, p, (.02, .02, .021), (.02, .02, .021))
        if m.l < 2: m.part = p; t = shapely.get_coordinates(shapely.constrained_delaunay_triangles(B.buffer(-.006).segmentize(.15))).reshape(-1, 4, 2)[:, :3]; w = np.array([sd(x, .022) for x in t]); m.tri(w, np.tile(V(-sg, 0, 0), (len(w), 3, 1)), np.zeros((len(w), 3, 2)), GEN, (.02, .02, .021), ro=.7); q = np.array(B.segmentize(.15).exterior.coords); m.grid(np.array([sd(q, .001), sd(q, .022)]), col=RED, out=np.array([sd(q, .01).mean(0)] * 2), closed=True, ro=.5); m.part = 0
AB = Polygon([(7.27, 1.005), (8.27, 1.12), (8.27, 1.60), (7.27, 1.60)]).buffer(-.03).buffer(.03, quad_segs=3)
def stores(m):                                              # two smoke tanks on a pale pylon, and their pipes to the tail pipe
    l = m.l; x0, y0, r = .47, .325, .150; n = [19, 9, 6][l]
    for sg in (-1, 1):
        prof = [(3.17, .006), (3.22, .034), (3.32, .070), (3.44, .104), (3.55, .127), (3.70, .144), (3.90, r), (4.55, r), (4.72, .142), (4.84, .126), (4.98, .080), (5.10, .034), (5.15, .006)]; prof = prof if l == 0 else [prof[i] for i in ((0, 2, 4, 6, 7, 9, 12) if l == 1 else (0, 4, 7, 12))]; i = 4 if l == 0 else 2 if l == 1 else 1; j = -4 if l == 0 else -2; dk = (.20, .008, .014)
        for a, b, c in ((0, i + 1, dk), (i, len(prof) + j + 1, GREY), (len(prof) + j, len(prof), dk)): m.lathe_z(prof[a:b], (sg * x0, y0), c, n, k=ALLOY, ro=.42)
        if l < 2: m.box((sg * x0, y0 + .165, 4.20), (.045, .055, .52), k=ALLOY, col=(.62, .61, .57), b=[.012, 0][l], ro=.5)
        if l < 2: m.tube([(sg * .40, .46, 4.80), (sg * .30, .53, 5.05), (sg * .16, float(deck(.16, 5.6, False)) - .012, 5.6), (sg * .15, float(deck(.15, 7.0, False)) - .012, 7.0), (sg * .13, float(deck(.13, 8.6, False)) - .012, 8.6), (sg * .11, float(deck(.11, 9.45, False)) - .012, 9.50), (sg * .10, 1.23, 9.60)], .010, col=STL_, me=.8, ro=.35, seg=[6, 4][l])
    m.box((0, .505, 4.20), (.52, .032, .58), k=ALLOY, col=(.62, .61, .57), b=[.012, 0, 0][l], ro=.5)
    if l == 0: [m.rod((sx * .30 + sz * .03, .472, 4.2 + sz * .5), (sx * .30 + sz * .03, .466, 4.2 + sz * .5), .012, col=BLK, seg=8) for sx in (-1, 1) for sz in (-1, 1)]
def bits(m):
    l = m.l
    if l == 2: return
    for sg in (-1, 1):                                      # PHOTO the long thin strake on the nose
        S = np.linspace(.30, 1.72, [12, 5][l]); w = lambda s: .048 * min(1, (s - .28) / .25, (1.76 - s) / .12); e = lambda s, d, h: V(sg * (float(side(s, .955)) - .006 + d), .955 + h, s)
        for h, out in ((.0035, V(0, -3, 1)), (-.0035, V(0, 3, 1))): m.on = 'strake'; m.grid(np.array([[e(s, 0, h) for s in S], [e(s, w(s) + .006, h * .3) for s in S]]), col=(.05, .008, .012), out=np.array([out] * 2), **G_)
        m.on = None
    blade = lambda x, y, s, h, c, up=1, col=WHITE: m.loft([(s, y + up * h * .5, .001, .004, 2, x), (s + .03, y + up * h * .5, .008, h * .5, 3, x), (s + c * .7, y + up * h * .5, .008, h * .5, 3, x), (s + c, y + up * h * .55, .002, h * .42, 3, x)], k=ALLOY, col=col, n=[9, 5][l], ro=.35)
    blade(0, 1.795, 6.60, .075, .10); blade(0, .52, 2.35, -.0 + .11, .16, -1); blade(0, .56, 5.35, .15, .10, -1, RED)       # aerials: the one on the spine is in the photo
    x = float(side(.52, 1.08)); m.tube([(x - .02, 1.08, .52), (x + .045, 1.08, .47), (x + .045, 1.08, .20)], [.011, .009, .006], col=(.6, .6, .6), me=.6, ro=.3, round_=.03)      # pitot
    if l == 0:
        m.lathe_z([(6.2, .001), (6.22, .03), (6.29, .036), (6.36, .03), (6.38, .001)], (0, float(Bt(6.29)) + .005), (.40, .012, .010), 12, k=ALLOY, ro=.1); m.lathe_z([(9.735, .014), (9.752, .011), (9.758, .001)], (0, 2.752), (.8, .8, .78), 10, k=ALLOY, ro=.1)
        for sg in (-1, 1): m.box((sg * .30, float(side(1.0, 1.36)) * 0 + 1.50, 1.38), (.010, .010, .045), k=GEN, col=BLK, b=.004) if 0 else None
        [m.rod((sg * x, wY(x) - .03, wLE(x) + wCH(x) * .985), (sg * x, wY(x) - .035, wLE(x) + wCH(x) + .12), .0025, col=BLK, seg=4) for sg in (-1, 1) for x in (4.9, 5.15)]
EYE_S = 2.98; EYE = [-.36, 1.790, round(EYE_S - S0, 3)]
def pilot(m):
    from build_cars import person, limb, ball
    e = [EYE[0], EYE[1], EYE_S]; red, blk = (.36, .012, .018), (.02, .02, .02); m.part = 110; ad = lambda s, c, k=GEN | IN, ro=.8: m.tri(s[0], s[1], np.zeros((len(s[0]), 3, 2)), k, c, ro=ro)
    for p, n, col in person(e, [0, 1.235, EYE_S - .275]): ad((p, n), red if col == (.07, .09, .13) else blk if col == (.03, .02, .015) else (.03, .035, .03) if p[..., 1].max() < e[1] - .3 else col)
    for s in (-1, 1): h, k, f = (e[0] + s * .09, 1.20, EYE_S + .08), (e[0] + s * .13, 1.27, EYE_S - .42), (e[0] + s * .10, .92, EYE_S - .72); ad(limb(h, k, .085, .065), red); ad(limb(k, f, .06, .045), red); m.box((f[0], .93, f[2] - .05), (.045, .045, .12), GEN | IN, blk, b=.02)
    ad(ball((e[0], e[1] + .035, e[2] + .085), (.128, .140, .150), 16, 11), (.75, .75, .73), ALLOY, .25); ad(ball((e[0], e[1] + .012, e[2] - .005), (.105, .062, .080), 14, 8), blk, ALLOY, .08); ad(ball((e[0], e[1] - .085, e[2] - .02), (.052, .055, .062), 10, 7), (.03, .03, .032)); m.tube([(e[0], e[1] - .11, e[2] - .06), (e[0] - .02, e[1] - .28, e[2] - .10), (e[0] - .10, e[1] - .50, e[2] + .02)], .016, k=GEN | IN, col=(.05, .05, .05), round_=.08, seg=7); m.box((e[0], e[1] - .33, e[2] - .02), (.12, .15, .03), GEN | IN, (.05, .055, .04), b=.02); m.part = 0
def tutor(l):
    m = Mesh(l); hull(m); nose(m); wings(m); glasshouse(m); H = Polygon([(2.44, 3), *[(s, float(SILL(s))) for s in np.linspace(2.44, REAR, 8)], (REAR, 3)]); m.both(('hull',), H, keep=False); m.cut(('hull',), 'T', mirrored(Polygon([(0, 3.6), (.60, 3.6), (.60, REAR), (float(HW(3.9)) - .06, 3.9), (float(HW(4.05)) - .06, 4.05), (0, 4.12)])), keep=False)
    m.cut(('hull',), 'T', Polygon([(p := screen(a, .02))[[0, 2]] for a in np.linspace(0, pi, 21)] + []).buffer(0), col=(.022, .022, .023), k=GEN, ro=.9)
    paint_hull(m); paint_wing(m, ('wing',), 0); paint_fin(m); tail_paint(m); cockpit(m); gear(m); wells(m); stores(m); bits(m)
    if l == 0: pilot(m)
    m.T += [t for _, t in m.skin]; m.skin = []; return m
def hinges():
    L = {}
    def add(k, a, b, ang, want):                           # want: the sign of one component of the axis
        a, b = V(*a), V(*b); d = unit(b - a); d = d if d[want[0]] * want[1] > 0 else -d; c = (a + b) / 2 - V(0, 0, S0); L[str(k)] = [*(round(float(v), 4) for v in (*c, *d)), ang]
    mid = lambda f, x, c: (f(x, c, True) + f(x, c, False)) / 2; M = V(-1, 1, 1)
    add(101, (-.1, *NH[1:]), (.1, *NH[1:]), 1.60, (0, 1)); add(102, V(*MH) * M - V(0, 0, .1), V(*MH) * M + V(0, 0, .1), 1.52, (2, 1)); add(103, V(*MH) - V(0, 0, .1), V(*MH) + V(0, 0, .1), 1.52, (2, -1))
    b = lambda y: V(float(side(7.27, y)) - .006, y, 7.275); add(105, b(1.06) * M, b(1.55) * M, .96, (1, -1)); add(106, b(1.06), b(1.55), .96, (1, 1))
    for k, f, X, h, ang, w in ((107, wing, AIL, aH, .35, -1), (112, wing, FLAP, fH, .70, 1)): add(k, mid(f, X[0], frac(h + .012)(X[0])) * M, mid(f, X[1], frac(h + .012)(X[1])) * M, ang, (0, w)); add(k + 1, mid(f, X[0], frac(h + .012)(X[0])), mid(f, X[1], frac(h + .012)(X[1])), ang, (0, w))
    q = mid(tail, .0, eH + .016); add(109, q - V(1, 0, 0), q + V(1, 0, 0), .40, (0, -1)); add(111, mid(fin, RUD[0], rH(RUD[0]) + .014), mid(fin, RUD[1], rH(RUD[1]) + .014), .44, (1, 1)); add(114, (-.5, 1.96, 3.76), (.5, 1.96, 3.76), .77, (0, 1)); y = lambda s: float(deck(.137, s, False)); add(115, (-.137, y(.40), .40), (-.137, y(1.25), 1.25), 1.55, (2, 1)); return L
def thin(u, T, err=1e-4, w=.002):                        # the cuts leave many slivers inside one colour: collapse the points that change neither the shape (0.6 mm) nor the shading
    import meshoptimizer as mo
    P = u['p'].astype('f4'); N = u['n'].astype('f4') / 127; ix = T.astype('u4').ravel().copy(); d = np.empty_like(ix); k = mo.simplify_with_attributes(d, ix, P, N.copy(), np.full(3, w, 'f4'), target_index_count=0, target_error=err, options=0); return d[:k].reshape(-1, 3).astype(int)
def write(name='tutor'):
    recs, spans, base = [], [], 0
    for l in range(3):
        m = tutor(l); rows = []
        for p, n, uv, k, col, me, ro, part in m.T: q = np.zeros((len(p) * 3, 15)); q[:, :3] = p.reshape(-1, 3); q[:, 3:6] = unit(n.reshape(-1, 3)); q[:, 6:8] = uv.reshape(-1, 2); q[:, 8] = k; q[:, 9:12] = l2s(np.array(col, float)); q[:, 12] = me; q[:, 13] = ro; q[:, 14] = part; rows.append(q)
        Q = np.concatenate(rows); Q[:, 2] -= S0; see = np.isin(Q[:, 8].astype(int) % 16, [GLASS, LENS])
        if l == 0: S = np.abs(Q[:, :3]).max() / 32767; b = Q[Q[:, 14] != 110]; lo, hi = b[:, :3].min(0), b[:, :3].max(0)
        out = []
        for w in (~see, see):
            q = Q[w]; r = np.zeros(len(q), [('p', '<i2', 3), ('pt', 'u1'), ('k', 'u1'), ('n', 'i1', 3), ('m', 'u1'), ('c', 'u1', 3), ('r', 'u1'), ('uv', '<u2', 2)]); r['p'] = np.round(q[:, :3] / S); r['pt'] = q[:, 14]; r['k'] = q[:, 8]; r['n'] = np.round(q[:, 3:6] * 127); r['m'] = q[:, 12] * 255; r['c'] = np.round(q[:, 9:12].clip(0, 1) * 255); r['r'] = q[:, 13] * 255; keep = q[:, 8].astype(int) % 16 == HEAD; r['uv'] = np.where(keep[:, None], q[:, 6:8].clip(0, 1) * 65535, 32767)
            u, inv = np.unique(np.frombuffer(r.tobytes(), 'V20'), return_inverse=True); T = inv.ravel().reshape(-1, 3); pu = np.frombuffer(u.tobytes(), r.dtype)['p'].astype(int)[T]; T = T[np.linalg.norm(np.cross(pu[:, 1] - pu[:, 0], pu[:, 2] - pu[:, 0]), axis=1) > 0]; v0 = np.frombuffer(u.tobytes(), r.dtype); T = thin(v0, T, [1e-4, 2e-4, 6e-4][l]); o, T = np.unique(T, return_inverse=True); T = T.reshape(-1, 3); u = u[o]; recs.append(u.tobytes()); out.append((base + T.ravel()).astype('<u4')); base += len(u)
        spans.append(out)
    lods, a = [], 0
    for q in spans: lods.append([[a, len(q[0])], [a + len(q[0]), len(q[1])], [0, 0]]); a += len(q[0]) + len(q[1])
    I = np.concatenate([x for q in spans for x in q]); f3 = lambda a: [round(float(v), 3) for v in a]
    h = dict(n=name, s=S, nv=base, ni=len(I), lods=lods, wheels=[], lo=[f3(lo)[0], 0., f3(lo)[2]], hi=f3(hi), tex=False, lamp=dict(h=[[0, .90, round(.2 - S0, 3), .10]], t=[]), ground=f3([hi[0], lo[2], hi[2]]), eye=EYE, prop=None, jet=[0, 1.408, round(9.56 - S0, 3), .218], gear=[[0, NR, round(NS - S0, 3), NR, NW], [-MX, MR, round(MS - S0, 3), MR, MW], [MX, MR, round(MS - S0, 3), MR, MW]], hinge=hinges())
    j = json.dumps(h, default=float).encode(); j += b' ' * (-(len(j) + 4) % 4); f = f'{APP}/cars/{name}.bin'; open(f, 'wb').write(gzip.compress(len(j).to_bytes(4, 'little') + j + b''.join(recs) + I.tobytes(), 9, mtime=0)); print(f"{name}: {np.round(hi - lo, 3).tolist()} m, tris {[(len(q[0]) + len(q[1])) // 3 for q in spans]}, verts {base}, {os.path.getsize(f) // 1024} kB, low point {lo[1]:.3f}"); print(json.dumps(h, default=float))
if __name__ == '__main__':
    WORD = outline('Canada', '/System/Library/Fonts/Supplemental/Baskerville.ttc', 0); b = WORD.bounds; WORD = affinity.translate(WORD, -b[0], -b[1]); write()
