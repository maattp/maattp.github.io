"""A big green combine harvester with its heads, auger and wagon, modelled here from scratch after photographs of working machines: python build_combine.py [part ...] -> apps/hanover/cars/*.bin
  combine    the machine: body, cab, tank, tyres.  eight = the corn head (8 rows of .762 m), draper = the head for wheat and beans (7.6 m), both with the feeder house, turning about the feeder's hinge
  spout      the unloading auger, turning about its elbow.  gwagon = a gravity wagon, gtongue = its tongue.  heapcorn, heapwheat = a heap of grain to be scaled, flowcorn, flowwheat = grain falling
No maker's name or emblem is on it.  Tools (panels on a smooth hull, levels of detail, the file) come from build_fj.py.
Frame: nose -z, x right, y up, metres, origin on the ground midway between the axles; heads and spout have their origin in their hinge (HINGE, ELBOW), which harvest.js repeats."""
import sys
from build_fj import *
from build_fj import P1, Fn, Ring, End, smax, sst, poly, write, Mesh, unit
from build_atv import Mesh as Plain
GREEN, YEL, BLACK, DARK, STEEL, RUBBER = (.030, .150, .030), (.78, .50, .012), (.014, .014, .015), (.030, .031, .032), (.36, .36, .355), (.021, .021, .022)
ORANGE, REDL, DGREEN, TARP, FLOOR = (.62, .20, .02), (.30, .008, .008), (.018, .085, .020), (.022, .021, .020), (.055, .055, .057)
ZF, ZR, RF, RR, WF, WR, XF, XR = -1.80, 1.80, 1.02, .80, .78, .60, 1.60, 1.52
HINGE, ELBOW = V(0, 1.42, -1.65), V(-1.24, 3.36, -1.02)
KG, KY = dict(k=PAINT, col=GREEN, ro=.4), dict(k=GEN, col=YEL, ro=.35)
# ---------------------------------------------------------------- parts used more than once
def tractor_tyre(m, i, x, z, R, w, rr, lugs, rim=YEL):
    m.part = i + 1; c = V(x, R, z); s = np.sign(x) or 1; h = w / 2; l = m.l; seg = [44, 24, 12][l]; Rc = R * (.945 if l < 2 else .98)
    m.lathe([(-h * .78, rr), (-h * .97, rr + (Rc - rr) * .18), (-h * 1.0, rr + (Rc - rr) * .55), (-h * .97, rr + (Rc - rr) * .82), (-h * .86, Rc * .985), (-h * .45, Rc), (0, Rc * 1.004), (h * .45, Rc), (h * .86, Rc * .985), (h * .97, rr + (Rc - rr) * .82), (h * 1.0, rr + (Rc - rr) * .55), (h * .97, rr + (Rc - rr) * .18), (h * .78, rr)][::1 if l < 2 else 2], c, TYRE, RUBBER, seg, ro=.9)
    if l < 2:                                                                   # the lugs: bars from the middle out over the shoulder, left and right set off by half a step, pointing the way it rolls
        H = R - Rc; n = 4 if l == 0 else 3
        for q in range(lugs):
            for sx in (-1, 1):
                a0 = (q + (0 if sx < 0 else .5)) / lugs * 2 * pi; P = []
                for t in np.linspace(0, 1, n):
                    u = -.05 + 1.05 * t; a = a0 - (1 - t) ** 1.15 * .60 / R * h * 1.35; b = .030 + .022 * t; r1 = R * (1 - .010 * t ** 3); r0 = Rc - .012; X = sx * u * h; wd = b / R; k = .74
                    if t == 1: r1 -= H * .30; r0 -= .10
                    P.append([(X, r0, a - wd), (X, r1, a - wd * k), (X, r1, a + wd * k), (X, r0, a + wd)])
                P.append([(sx * h * 1.012, r - .16, a) for _, r, a in P[-1]]); G = np.array([[(c[0] + X, c[1] + r * math.cos(a), c[2] + r * math.sin(a)) for X, r, a in L] for L in P]); m.grid(G, GEN, RUBBER, out=np.array([(c[0] + L[0][0] * .6, c[1] + (Rc - .15) * math.cos(L[0][2] * .5 + L[3][2] * .5), c[2] + (Rc - .15) * math.sin(L[0][2] * .5 + L[3][2] * .5)) for L in P]), flat=True, ro=.88)
    f = lambda t: s * h * t; KA = dict(k=ALLOY, col=rim, me=0., ro=.42)         # the dish: a rolled flange, the well, a cone inwards, the flat ring of nuts, the hub of the final drive
    pr = [(f(.86), rr * 1.03), (f(.90), rr * 1.00), (f(.86), rr * .955), (f(.62), rr * .93), (f(.52), rr * .88), (f(.46), rr * .80), (f(.24), rr * .70), (f(.20), rr * .60), (f(.20), rr * .37), (f(.26), rr * .345)]; sg = [32, 20, 10][l]; m.lathe(pr if l < 2 else pr[::3], c, seg=sg, **KA); m.lathe([(-f(.8), rr * 1.0), (-f(.8), rr * .92), (f(.2), rr * .86)], c, GEN, tuple(v * .5 for v in rim), sg, ro=.6)
    m.lathe([(f(.26), rr * .345), (f(.42), rr * .31), (f(.46), rr * .27), (f(.46), rr * .002)], c, GEN, DGREEN if i < 2 else DARK, [20, 12, 6][l], ro=.45)
    if l == 0:
        for q in range(10): a = q / 10 * 2 * pi; p = c + V(f(.20), math.cos(a) * rr * .49, math.sin(a) * rr * .49); m.rod(p, p + V(s * .030, 0, 0), .017, k=GEN, col=STEEL, seg=6, me=.6, ro=.35)
        for q in range(8): a = (q + .5) / 8 * 2 * pi; p = c + V(f(.33), math.cos(a) * rr * .745, math.sin(a) * rr * .745); m.box(p, (.035, .045, .05), GEN, rim, b=.008, rot=np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]]), ro=.45)
        for q in range(6): a = q / 6 * 2 * pi; p = c + V(f(.46), math.cos(a) * rr * .17, math.sin(a) * rr * .17); m.rod(p, p + V(s * .014, 0, 0), .011, k=GEN, col=STEEL, seg=6, me=.6, ro=.35)
    m.part = 0
def rail(m, pts, r=.017, col=GREEN, k=PAINT, **o):
    if m.l < 2: m.tube(pts, r, k, col, seg=[8, 4, 3][m.l], round_=.07, ro=.45, **o)
def lampbox(m, c, n, w=.075, h=.055, k=HEAD, col=(.75, .75, .73), d=.05, body=BLACK):   # a rectangular work lamp looking along n
    n = unit(V(*n)); r = unit(np.cross([0, 1, 0], n)); u = np.cross(n, r); c = V(*c); R = np.stack([r, u, n], 1); m.box(c - n * d / 2, (w * 1.12, h * 1.14, d / 2), GEN, body, b=.008, rot=R, ro=.5); q = c + n * .004; m.quad([q - r * w - u * h, q + r * w - u * h, q + r * w + u * h, q - r * w + u * h], k, col, n=n, ro=.2)
def round_lamp(m, c, n, r, k=HEAD, col=(.75, .75, .73)):
    n = unit(V(*n)); a = unit(np.cross([0, 1, 0], n)); b = np.cross(n, a); c = V(*c); N = [18, 10, 6][m.l]; t = np.linspace(0, 2 * pi, N + 1); P = np.stack([c + n * .004 + r * (math.cos(q) * a + math.sin(q) * b) for q in t]); uv = np.stack([.5 + .45 * np.cos(t), .5 - .45 * np.sin(t)], 1); m.tri(np.stack([np.repeat(c[None] + n * .016, N, 0), P[:-1], P[1:]], 1), np.tile(n, (N, 3, 1)), np.stack([np.full((N, 2), .5), uv[:-1], uv[1:]], 1), k, col, 0, .2)
    if m.l < 2: m.tube([c - n * .05, c + n * .012], r * 1.12, GEN, BLACK, seg=N, ro=.4)
def beacon(m, c, side):                                                         # amber, flashing: a lamp of the left and right signals at once
    c = V(*c); m.rod(c, c + V(0, .05, 0), .045, k=GEN, col=BLACK, seg=[12, 8, 5][m.l]); a = np.linspace(0, 2 * pi, [13, 9, 6][m.l]); G = np.array([[c + V(r * math.cos(t), y, r * math.sin(t)) for t in a] for y, r in ((.05, .058), (.14, .054), (.17, .035), (.178, .002))]); m.grid(G, BLINK, ORANGE, closed=True, ro=.25)
def triangle(m, c, h, back=1):                                                  # the emblem of slow vehicles
    c = V(*c); q = [c + V(-h * .62, -h * .4, 0), c + V(h * .62, -h * .4, 0), c + V(0, h * .68, 0)]; n = V(0, 0, back); g = lambda k, d: np.array([[c + (p - c) * k + n * d for p in q]]); m.tri(g(1, 0), np.tile(n, (1, 3, 1)), np.zeros((1, 3, 2)), GEN, (.42, .010, .012), ro=.4); m.tri(g(.72, .003), np.tile(n, (1, 3, 1)), np.zeros((1, 3, 2)), GEN, (.95, .16, .01), ro=.5)
def sheet(m, q, k=PAINT, col=GREEN, t=.012, n=None, **o):                       # a flat plate with two sides and a visible edge
    q = np.asarray(q, float); o.setdefault('ro', .45); g = unit(np.cross(q[1] - q[0], q[-1] - q[0])) if n is None else unit(V(*n)); N = len(q)
    for s in (1, -1): p = q + g * s * t / 2; m.tri(np.stack([np.repeat(p[:1], N - 2, 0), p[1:-1], p[2:]], 1), np.tile(g * s, (N - 2, 3, 1)), np.zeros((N - 2, 3, 2)), k, col, **o)
    if m.l == 0:
        for i in range(N): a, b = q[i], q[(i + 1) % N]; e = np.cross(b - a, g); m.quad([a - g * t / 2, b - g * t / 2, b + g * t / 2, a + g * t / 2], k, col, n=e if e @ ((a + b) / 2 - q.mean(0)) > 0 else -e, **o)
# ---------------------------------------------------------------- the hull of the body behind the cab
X0 = P1((1.0, 1.36), (1.3, 1.42), (1.6, 1.50), (1.9, 1.565), (2.2, 1.608), (2.45, 1.620), (2.7, 1.606), (2.9, 1.575), (3.05, 1.530), (3.15, 1.480), (3.3, 1.40))
ZB = P1((1.4, 3.86), (1.7, 4.02), (2.0, 4.12), (2.4, 4.16), (2.8, 4.12), (3.05, 4.05), (3.3, 3.92))
def hull(p):
    x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]; crease = .014 * sst(2.30, 2.36, y - .055 * np.clip(z + 1.6, 0, 6)) - .0                      # a soft step under the stripe
    a = x - X0(y) + .035 * np.clip((z - 1.0) / 3, 0, 2) ** 2 + .05 * np.clip((-1.2 - z) / .7, 0, 1) ** 2 - crease; b = z - ZB(y) + .10 * np.minimum(x / 1.4, 1.2) ** 2.4; return smax(a, b, .30)
SIDE, REAR = Ring(hull, -1.9, 3.45, 1.0, .95, .55), End(hull, 1, 3.0)
def arc(c, r, a, b, n=9): t = np.radians(np.linspace(a, b, n)); return [(c[0] + r[0] * math.cos(q), c[1] + r[1] * math.sin(q)) for q in t]
SEAM = 1.05; TOP = 3.10
FRONTP = poly((-1.93, TOP), (SEAM - .006, TOP), (SEAM - .006, 1.93), *arc((ZR, .92), (1.06, 1.12), 150, 166, 3), (.66, 1.30), (.35, 1.215), (-.12, 1.235), *arc((ZF, 1.03), (1.36, 1.24), 12, 92, 12), (-1.93, 2.27), r=.022)
UE = SIDE.ux(1.02, 1); REARP = poly((SEAM + .006, TOP), (UE, TOP), (UE, 1.80), (3.60, 1.66), (3.10, 1.60), *arc((ZR, .92), (1.10, 1.12), 38, 131, 12), (SEAM + .006, 1.94), r=.022)
BACKP = poly((-1.008, 1.80), (1.008, 1.80), (1.008, 3.02), (.80, 3.10), (-.80, 3.10), (-1.008, 3.02), r=.03)
stripe = lambda a, b, n=16: [(z, 2.36 + .165 * (z + 1.65) - .0135 * (z + 1.65) ** 2) for z in np.linspace(a, b, n)]
def side(m, left):
    m.panel2(SIDE, FRONTP, PAINT, GREEN, r=.018, depth=.07, h=.17, eh=.11, ro=.4); m.panel2(SIDE, REARP, PAINT, GREEN, r=.018, depth=.07, h=.17, eh=.11, ro=.4)
    if m.l < 2:                                                                 # the yellow stripe: a point in front, a band behind
        for a, b in ((-1.62, SEAM - .03), (SEAM + .03, 3.62)):
            z = np.linspace(a, b, 22); y = np.array([stripe(t, t, 1)[0][1] for t in z]); w = .008 + .088 * sst(-1.7, 1.2, z); up = SIDE.lift(np.stack([z, y + w], 1), .0045)[0]; lo = SIDE.lift(np.stack([z, y - w * .55], 1), .0045)[0]; m.grid(np.array([lo, up]), GEN, YEL, out=np.array([lo.mean(0) - [2, 0, 0]] * 2), ro=.35); mid = [SIDE.lift(np.stack([z, y - w * .55 - .035 - q], 1), .0045)[0] for q in (.012, 0)]; m.grid(np.array(mid), GEN, DGREEN, out=np.array([lo.mean(0) - [2, 0, 0]] * 2), ro=.4)
    if m.l == 0:                                                                # grilles, latches and warning labels on the panels
        for z0, z1, y0, y1 in ((2.35, 3.30, 2.02, 2.26),):
            for q in np.linspace(y0, y1, 8): m.ribbon(SIDE, [LineString([(z0 + (q - y0) * .35, q), (z1, q)])], .014, .010, .001, col=BLACK, ro=.6)
        for z, y in ((-.30, 1.42), (.92, 1.62), (1.16, 2.0), (3.05, 1.75)): p, n = SIDE.lift([(z, y)], .004); m.box(p[0], (.012, .022, .045), GEN, BLACK, b=.005, ro=.5)
        for z, y in ((-1.72, 2.92), (-1.70, 2.46), (.80, 2.96)): m.panel2(SIDE, rect(z, y, z + .10, y + .065), GEN, (.70, .70, .66), off=.004, r=0, ro=.5); m.panel2(SIDE, rect(z + .006, y + .035, z + .094, y + .059), GEN, (.75, .42, .02), off=.0055, r=0, ro=.5)
def rear(m):
    m.panel2(REAR, BACKP, PAINT, GREEN, r=.018, depth=.07, h=.16, eh=.10, ro=.4)
    if m.l < 2:
        m.panel2(REAR, poly((-.60, 2.62), (.60, 2.62), (.66, 2.98), (-.66, 2.98), r=.04), PAINT, tuple(v * .8 for v in GREEN), off=.012, r=.010, depth=.012, h=.2, ro=.42); p = REAR([(0, 2.22)])[0]; triangle(m, p + V(0, 0, .02), .34)
        for s in (-1, 1):
            for x, y, w, h, k, col in ((.80, 2.03, .105, .036, TAIL, REDL), (.80, 1.93, .105, .030, BLINK, ORANGE), (.80, 2.34, .070, .018, GEN, (.45, .012, .010)), (.42, 1.90, .05, .035, REV, (.6, .6, .6))): p = REAR([(s * x, y)])[0] + V(0, 0, .012); m.box(p - V(0, 0, .012), (w * 1.1, h * 1.25, .012), GEN, BLACK, b=.006); m.quad([p + V(-w, -h, .002), p + V(w, -h, .002), p + V(w, h, .002), p + V(-w, h, .002)], k, col, n=(0, 0, 1), ro=.2)
    if m.l == 0:
        for q in np.linspace(2.68, 2.92, 9): m.ribbon(REAR, [LineString([(-.52, q), (.52, q)])], .014, .012, .014, col=BLACK, ro=.6)
        c = REAR([(-.72, 2.78)])[0]; m.tube([c - V(0, 0, .02), c + V(0, 0, .05)], .085, GEN, BLACK, seg=18); m.tube([c - V(0, 0, .02), c + V(0, 0, .055)], .06, GEN, (.05, .05, .05), seg=18)
        rail(m, [REAR([(.55, 1.84)])[0] + V(0, 0, .0), V(.55, 1.45, 4.10), V(.90, 1.45, 4.10), REAR([(.90, 1.84)])[0]], .016, BLACK, GEN)
def under(m):                                                                   # what is seen below and behind the panels: frame, axles, cleaning shoe, the chopper with its two spreading discs
    l = m.l; m.box((0, 2.42, .95), (1.36, .66, 2.75), GEN, BLACK, ro=.85); m.box((0, 1.50, .30), (.92, .52, 2.05), GEN, DGREEN, b=.03, ro=.7); m.box((0, 1.66, 2.9), (.98, .34, .95), GEN, DGREEN, b=.03, ro=.7)
    m.box((0, RF + .02, ZF), (1.24, .20, .22), PAINT, GREEN, b=.03, ro=.5); m.box((0, RR + .10, ZR), (1.16, .12, .14), PAINT, GREEN, b=.03, ro=.5)
    for s in (-1, 1): m.box((s * 1.05, RF + .02, ZF), (.17, .36, .30), PAINT, GREEN, b=.05, ro=.5); m.box((s * 1.14, RR + .02, ZR), (.09, .24, .13), PAINT, GREEN, b=.03, ro=.5); m.box((s * .80, 1.80, ZF), (.10, .55, .32), GEN, DGREEN, b=.02, ro=.6)
    if l < 2:
        for s in (-1, 1): m.rod((s * .35, RR + .22, ZR + .16), (s * 1.10, RR + .06, ZR + .16), .030, k=CHROME, col=STEEL, me=.8, ro=.3)
        m.rod((0, 1.22, ZR), (0, RR, ZR), .10, k=GEN, col=DGREEN); m.box((0, 1.06, 1.05), (.86, .10, 1.1), GEN, DARK, b=.03, ro=.8)
        sheet(m, [(-1.02, 1.95, 3.55), (1.02, 1.95, 3.55), (1.10, 1.62, 4.22), (-1.10, 1.62, 4.22)], GEN, BLACK, ro=.7); sheet(m, [(-1.02, 1.95, 3.55), (-1.10, 1.62, 4.22), (-1.10, 1.30, 4.15), (-1.02, 1.32, 3.50)], GEN, DGREEN, ro=.6); sheet(m, [(1.02, 1.95, 3.55), (1.10, 1.62, 4.22), (1.10, 1.30, 4.15), (1.02, 1.32, 3.50)], GEN, DGREEN, ro=.6)
        for s in (-1, 1):
            c = V(s * .52, 1.30, 4.02); m.tube([c - V(0, .03, 0), c + V(0, .01, 0)], .42, GEN, DARK, seg=[26, 12, 8][l], ro=.6); m.tube([c, c + V(0, .12, 0)], .09, GEN, STEEL, seg=[12, 7, 4][l], me=.5)
            if l == 0:
                for q in range(6): a = q / 6 * 2 * pi + .3 * s; d = V(math.cos(a), 0, math.sin(a)); m.box(c + d * .26 + V(0, .055, 0), (.16, .045, .008), GEN, STEEL, rot=np.stack([d, V(0, 1, 0), np.cross(d, [0, 1, 0])], 1), me=.4, ro=.5)
        m.tube([(-.75, 1.62, 3.60), (.75, 1.62, 3.60)], .24, GEN, DARK, seg=[16, 8, 5][l], ro=.6)
    if l == 0:
        for q in np.linspace(-.92, .92, 12): sheet(m, [(q, 1.58, 4.20), (q * 1.10, 1.30, 4.14), (q * 1.02, 1.32, 3.90), (q, 1.60, 3.90)], GEN, DARK, t=.006, ro=.6)
        for s in (-1, 1):                                                       # wide-load lamps on their arms behind
            rail(m, [(s * 1.30, 2.05, 3.62), (s * 1.95, 2.00, 3.80), (s * 2.18, 2.20, 3.84), (s * 2.18, 2.42, 3.84)], .012, BLACK, GEN); m.box((s * 2.18, 2.50, 3.84), (.085, .075, .02), GEN, BLACK, b=.008); m.quad([(s * 2.18 - .075, 2.505, 3.862), (s * 2.18 + .075, 2.505, 3.862), (s * 2.18 + .075, 2.565, 3.862), (s * 2.18 - .075, 2.565, 3.862)], TAIL, REDL, n=(0, 0, 1), ro=.2); m.quad([(s * 2.18 - .075, 2.435, 3.862), (s * 2.18 + .075, 2.435, 3.862), (s * 2.18 + .075, 2.495, 3.862), (s * 2.18 - .075, 2.495, 3.862)], BLINK, ORANGE, n=(0, 0, 1), ro=.2)
# ---------------------------------------------------------------- grain tank, its lids and what stands on the deck behind it
TX0, TX1, TZ0, TZ1, TY = -.98, 1.44, -1.90, .92, 3.70
def tank(m):
    l = m.l; W = dict(k=PAINT, col=GREEN, ro=.42)
    m.box(((1.36 + 1.48) / 2, 3.38, (TZ0 + TZ1) / 2), (.06, .325, (TZ1 - TZ0) / 2), b=.018, **W); m.box((TX0 + .02, 3.38, -.19), (.03, .325, 1.10), b=.01, **W); m.box((.22, 3.38, TZ1 - .02), (1.25, .325, .03), b=.01, **W)
    m.box((.0, 3.38, TZ0 + .05), (1.46, .325, .06), b=.018, **W); m.box((-1.40, 3.38, TZ0 + .36), (.06, .325, .36), b=.018, **W); m.box((-1.20, 3.38, TZ0 + .70), (.25, .325, .03), b=.01, **W); m.box((-1.18, 3.69, TZ0 + .36), (.26, .015, .36), **W)          # in front of the elbow the box is as wide as the machine
    m.box((-1.22, 3.08, 1.5), (.27, .03, 2.45), b=.01, **W)                      # the shelf the auger lies over
    I = dict(k=GEN, col=(.022, .070, .026), ro=.55); x0, x1, z0, z1, yb = TX0 + .06, 1.35, TZ0 + .12, TZ1 - .06, 2.55                          # inside: walls and a floor falling to the middle
    for q, n in (([(x0, yb, z0), (x0, yb, z1), (x0, TY, z1), (x0, TY, z0)], (1, 0, 0)), ([(x1, yb, z0), (x1, yb, z1), (x1, TY, z1), (x1, TY, z0)], (-1, 0, 0)), ([(x0, yb, z0), (x1, yb, z0), (x1, TY, z0), (x0, TY, z0)], (0, 0, 1)), ([(x0, yb, z1), (x1, yb, z1), (x1, TY, z1), (x0, TY, z1)], (0, 0, -1))): m.quad(q, n=n, **I)
    mx = (x0 + x1) / 2; m.quad([(x0, 3.0, z0), (mx, yb, z0), (mx, yb, z1), (x0, 3.0, z1)], n=(1, 1, 0), **I); m.quad([(x1, 3.0, z0), (mx, yb, z0), (mx, yb, z1), (x1, 3.0, z1)], n=(-1, 1, 0), **I)
    if l < 2:
        m.tube([(mx, yb + .16, z0), (mx, yb + .16, z1)], .10, GEN, STEEL, me=.5, ro=.4, cap=False); m.tube([(mx + .25, yb + .2, -.3), (mx + .05, 4.05, -.55)], .13, GEN, (.30, .31, .30), me=.5, ro=.4)                 # cross auger, and the fountain that fills the tank
    y1 = 4.62; A = {}                                                            # the lids stand open: four flaps leaning outwards, dark cloth in the corners between them
    B = [((x0 - .06, TY, z0 + .05), (x0 - .06, TY, z1 - .02), (-.62, 0), y1, .16), ((x1 + .07, TY, z1 - .02), (x1 + .07, TY, z0 + .05), (.60, 0), y1, .16), ((x1 - .02, TY, z0 - .05), (x0 + .02, TY, z0 - .05), (0, -.46), 4.32, .36), ((x0 + .02, TY, z1 + .02), (x1 - .02, TY, z1 + .02), (0, .46), 4.32, .36)]; C = []
    for a, b, (dx, dz), yt, cut in B:
        a, b = V(*a), V(*b); d = unit(b - a); up = V(dx, yt - TY, dz); C.append((a, a + d * cut + up, b - d * cut + up, b)); sheet(m, [a, b, b - d * cut + up, a + d * cut + up], t=.022, **W)
        if l == 0:
            for t in (.0, .98): e = a + d * cut * t + up * t; f = b - d * cut * t + up * t; m.rod(e, f, .018, **W)
            for t in (.33, .67): m.rod(a + (b - a) * t + up * .06 , a + d * cut + (b - a - 2 * d * cut) * t + up * .94, .014, **W)
    for i, j in ((0, 3), (3, 1), (1, 2), (2, 0)):                                # from the end of one flap to the start of the next; the upper edge sags
        p, q = C[i], C[j]; n = [7, 3, 2][l]; lo, h0, h1 = (p[3] + q[0]) / 2, p[2], q[1]; m.grid(np.array([[lo + (h0 - lo) * v + ((h1 - lo) * v - (h0 - lo) * v) * u - V(0, .16 * v * 4 * u * (1 - u), 0) for u in np.linspace(0, 1, n)] for v in (.02, .5, 1)]), GEN, TARP, ro=.95)
def deck(m):                                                                    # engine deck: cooler on the right behind its grille, engine, air cleaner, silencer, hoses, rail
    l = m.l; m.box((.12, 3.10, 2.42), (1.36, .03, 1.50), GEN, DARK, b=.01, ro=.85)
    m.box((1.02, 3.40, 1.86), (.40, .30, .72), PAINT, GREEN, b=.05, ro=.42); m.box((.98, 3.34, 3.05), (.42, .22, .44), PAINT, GREEN, b=.05, ro=.42)
    if l == 0:
        for q in np.linspace(1.24, 2.48, 14): m.box((1.425, 3.42, q), (.006, .22, .012), GEN, BLACK, ro=.7)
        for q in np.linspace(3.24, 3.60, 7): m.box((1.02, q, 1.13), (.34, .008, .006), GEN, BLACK, ro=.7)
    m.box((.10, 3.36, 2.05), (.40, .24, .62), GEN, (.05, .052, .05), b=.06, ro=.6)
    if l < 2:
        m.box((.10, 3.64, 2.05), (.16, .05, .50), GEN, (.16, .16, .16), b=.03, ro=.5, me=.3); m.tube([(-.45, 3.36, 3.35), (.35, 3.36, 3.35)], .17, GEN, BLACK, seg=[20, 10, 5][l], ro=.55); m.tube([(-.55, 3.42, 1.45), (-.55, 3.42, 2.55)], .13, GEN, (.20, .19, .18), seg=[16, 8, 5][l], me=.5, ro=.55); m.tube([(-.55, 3.45, 2.40), (-.55, 3.62, 2.75), (-.55, 3.92, 2.80)], .055, GEN, (.17, .15, .14), seg=[12, 7, 4][l], me=.5, ro=.55, round_=.12)
    if l == 0:
        m.tube([(.35, 3.36, 3.35), (.55, 3.36, 3.35), (.55, 3.40, 2.7), (.42, 3.44, 2.45)], .065, GEN, BLACK, round_=.12); m.tube([(.42, 3.50, 1.6), (.72, 3.55, 1.6)], .05, GEN, BLACK); m.tube([(.1, 3.60, 2.6), (-.1, 3.5, 3.1), (-.1, 3.4, 3.3)], .035, GEN, BLACK, round_=.1)
        for q in range(5): m.tube([(-.4 + q * .05, 3.22, 1.05), (-.38 + q * .06, 3.2, 1.6), (-.3 + q * .05, 3.25, 2.2)], .012, GEN, BLACK, seg=5)
        rail(m, [(-.80, 3.12, 2.95), (-.80, 3.95, 2.95), (-.80, 3.95, 3.75), (-.35, 3.95, 3.86), (-.35, 3.12, 3.86)]); rail(m, [(-.80, 3.55, 2.95), (-.80, 3.55, 3.75), (-.35, 3.55, 3.86)], .012)
    # the cradle the auger lies in
    m.box((-1.24, 3.17, 2.7), (.13, .07, .04), GEN, DGREEN, b=.01)
# ---------------------------------------------------------------- cab
CY0, CY1 = 2.06, 3.62; CB = -1.98
cw = lambda y: .815 + .125 * (np.asarray(y) - CY0) / (CY1 - CY0); cz = lambda y: -2.70 - .20 * (np.asarray(y) - CY0) / (CY1 - CY0)      # half width; where the side stops and the bow of the windscreen starts
bow = lambda y: .36 + .05 * (np.asarray(y) - CY0) / (CY1 - CY0)
def cabwall(t, y):                                                              # round the cab: t 0 middle of the windscreen, 1 corner post, 2 back edge of the door
    y = np.asarray(y, float); t = np.asarray(t, float); f = np.clip(t, 0, 1); a = f * pi / 2 * .80; k = math.sin(pi / 2 * .80); c0 = math.cos(pi / 2 * .80); g = np.clip(t - 1, 0, 1); return cw(y) * np.sin(a) / k, y, cz(y) - bow(y) * (np.cos(a) - c0) / (1 - c0) + g * (CB - cz(y))
WALL = Fn(cabwall, lambda p: p * [1, 0, 1] - [0, 0, -2.4])
def cabin(m):
    l = m.l; T = lambda *p: [WALL([q])[0] for q in p]
    if l < 2: m.panel2(WALL, rect(0, CY0 + .01, .965, CY1), GLASS, (.02, .025, .025), r=0, h=.12, eh=.16, ro=.05, back=False); m.panel2(WALL, rect(1.035, CY0 + .10, 1.86, CY1), GLASS, (.02, .025, .025), r=0, h=.3, eh=.3, ro=.05)
    else: m.panel2(WALL, rect(0, CY0, 1.95, CY1), GEN, (.030, .038, .040), r=0, h=.1, eh=.2, ro=.12)
    if l < 2:
        P = lambda t, a, b: [WALL.lift([(t, y)], -.012)[0][0] for y in np.linspace(a, b, 5)]; m.tube(P(1.0, CY0 - .02, CY1 + .02), .036, GEN, BLACK, seg=[8, 5, 4][l], ro=.55); m.tube(P(1.90, CY0 - .02, CY1 + .02), .055, GEN, BLACK, seg=[8, 5, 4][l], ro=.55)
        if l == 0: m.tube([WALL.lift([(t, CY0 + .08)], -.006)[0][0] for t in np.linspace(1.03, 1.88, 5)], .022, GEN, BLACK, seg=6); m.box(WALL([(1.72, 2.62)])[0] + V(.018, 0, 0), (.012, .075, .022), GEN, BLACK, b=.006)
    # the green sill under the glass, and the box the cab stands on
    y0, y1 = 1.88, CY0 + .015; tt = np.linspace(0, 1.95, [22, 10, 6][l]); S = lambda y, d, yy=None: [WALL.lift([(t, y)], d)[0][0] + V(0, (yy if yy is not None else y) - y, 0) for t in tt]
    m.grid(np.array([S(CY0, .004, y1), S(CY0, .045, y1 - .012), S(CY0, .055, y1 - .05), S(CY0, .050, 1.93), S(CY0, .022, 1.88), S(CY0, -.10, 1.865)]), PAINT, GREEN, out=np.tile(V(0, 1.95, -2.4), (6, 1)), ro=.4); m.box((0, 1.78, -2.52), (.70, .12, .55), GEN, BLACK, b=.03, ro=.8); m.box((.0, 1.90, -1.99), (.92, .10, .10), GEN, BLACK)
def cabroof(m):                                                                 # the cap, the dark visor with its lamps, aerial dome, beacons, mirrors, wipers
    l = m.l; N = [41, 21, 11][l]; a = np.linspace(-pi, pi, N); f = lambda t, p: np.sign(t) * np.abs(t) ** (2 / p)
    ring = lambda y, w, z0, z1, p=4.4: np.stack([w * f(np.sin(a), p), np.full(N, y), (z0 + z1) / 2 - (z1 - z0) / 2 * f(np.cos(a), p)], 1); c = np.tile(V(0, 3.75, -2.6), (4, 1))
    m.grid(np.array([ring(3.60, .985, -3.30, -1.86), ring(3.66, 1.04, -3.42, -1.83), ring(3.76, 1.06, -3.47, -1.82), ring(3.80, 1.04, -3.46, -1.83)]), GEN, BLACK, out=c, closed=True, ro=.5); G = np.array([ring(3.80, 1.055, -3.48, -1.82), ring(3.865, 1.04, -3.46, -1.83), ring(3.905, .97, -3.36, -1.90), ring(3.925, .80, -3.10, -2.1)]); m.grid(G, PAINT, GREEN, out=c, closed=True, ro=.4); m.fan(G[-1][:-1], V(0, 1, 0), k=PAINT, col=GREEN, ro=.4); m.fan(ring(3.60, .985, -3.30, -1.86)[:-1], V(0, -1, 0), k=GEN, col=(.16, .16, .155), ro=.9)
    for s in (-1, 1):
        for i, x in enumerate((.40, .575, .75)): z = -3.455 + .030 * i; round_lamp(m, (s * x, 3.725, z - .018), (s * .12 * i, -.10, -1), .066)
        if l < 2: round_lamp(m, (s * 1.055, 3.715, -3.10), (s, -.1, -.45), .058); round_lamp(m, (s * 1.055, 3.715, -2.05), (s, -.15, .55), .058)
        beacon(m, (s * .92, 3.90, -2.02), s); m.box((s * .99, 3.70, -3.33), (.055, .035, .035), BLINK, ORANGE, b=.01, ro=.25)
        if l < 2:                                                               # mirrors
            e = V(s * 1.36, 3.46, -3.22); rail(m, [(s * 1.0, 3.66, -3.15), (s * 1.30, 3.68, -3.24), e + V(0, .20, 0)], .013, BLACK, GEN); m.box(e, (.095, .19, .045), GEN, BLACK, b=.03, ro=.5); q = e + V(0, 0, .047); m.quad([q + V(-.08, -.17, 0), q + V(.08, -.17, 0), q + V(.08, .17, 0), q + V(-.08, .17, 0)], MIRROR, (.5, .5, .5), n=(0, 0, 1), me=1, ro=.03)
    m.box((0, 3.70, -3.50), (.27, .055, .02), GEN, (.03, .03, .03), b=.01); z0 = -3.12; a2 = np.linspace(0, 2 * pi, [17, 9, 6][l]); m.grid(np.array([[V(r * math.cos(t), y, z0 + r * math.sin(t)) for t in a2] for y, r in ((3.92, .15), (3.99, .155), (4.03, .13), (4.055, .08), (4.062, .003))]), GEN, YEL, closed=True, ro=.35)
    if l == 0:
        m.rod((.62, 3.90, -1.95), (.64, 5.0, -1.90), .004, k=GEN, col=BLACK, seg=4); p = [WALL.lift([(t, y)], .02)[0][0] for t, y in ((.60, 3.58), (.78, 3.20), (.84, 2.80))]; m.tube(p, .006, GEN, BLACK, seg=5); q = [WALL.lift([(t, y)], .016)[0][0] for t, y in ((.80, 3.30), (.86, 2.7), (.88, 2.20))]; m.tube(q, .005, GEN, BLACK, seg=5)
def inside(m):                                                                  # no kind of the inside (IN) here: those parts are hidden from the driver's own seat, and this cab has no other inside
    if m.l > 1: return
    l = m.l; F = dict(ro=.88); fl = 2.02; g = (.050, .050, .052); lt = (.085, .083, .078); b = .02
    G = [[V(x, fl, z) for x in np.linspace(-1, 1, 3) * w] for w, z in ((.42, -3.02), (.70, -2.90), (.78, -2.70), (.80, CB))]; m.grid(np.array(G), GEN, (.030, .030, .031), out=np.tile(V(0, 0, -2.4), (4, 1)), ro=.95)
    m.quad([(-.86, fl, CB + .02), (.86, fl, CB + .02), (.90, 2.66, CB + .02), (-.90, 2.66, CB + .02)], GEN, lt, n=(0, 0, -1), **F); m.quad([(-.90, 2.66, CB + .02), (.90, 2.66, CB + .02), (.94, 3.60, CB + .02), (-.94, 3.60, CB + .02)], GLASS, (.02, .02, .02), n=(0, 0, -1), ro=.05)
    m.box((0, fl + .16, -2.34), (.17, .16, .17), GEN, BLACK, b=.03, ro=.8); m.box((0, 2.44, -2.36), (.255, .055, .25), GEN, (.030, .062, .032), b=.045, ro=.9); bk = np.eye(3); t = .16; bk[1:, 1:] = [[math.cos(t), math.sin(t)], [-math.sin(t), math.cos(t)]]      # the seat, cloth with a green back panel
    m.box((0, 2.80, -2.09), (.245, .33, .055), GEN, (.030, .062, .032), b=.045, rot=bk.T, ro=.9); m.box((0, 3.20, -2.03), (.13, .085, .045), GEN, (.03, .03, .031), b=.035, rot=bk.T, ro=.9)
    for s in (-1, 1): m.box((s * .235, 2.485, -2.34), (.04, .03, .23), GEN, BLACK, b=.02, ro=.9); m.box((s * .225, 2.80, -2.12), (.035, .27, .05), GEN, BLACK, b=.02, rot=bk.T, ro=.9)
    m.box((-.52, 2.27, -2.28), (.20, .25, .22), GEN, g, b=b, ro=.8); m.box((-.52, 2.54, -2.28), (.19, .03, .21), GEN, (.030, .062, .032), b=.02, ro=.9)                  # the small seat on the left
    m.rod((0, fl, -2.92), (0, 2.42, -2.84), .045, k=GEN, col=BLACK, ro=.7); m.rod((0, 2.40, -2.84), (0, 2.66, -2.76), .038, k=GEN, col=BLACK, ro=.7)               # column; the wheel is a body of its own (cwheel)
    for s in (-1, 1): m.box((s * .13, fl + .06, -2.86), (.045, .010, .085), GEN, BLACK, b=.004, rot=np.array([[1, 0, 0], [0, .87, -.5], [0, .5, .87]]), ro=.8)
    m.box((.33, 2.56, -2.42), (.065, .022, .26), GEN, BLACK, b=.02, ro=.85); m.box((.34, 2.48, -2.56), (.085, .055, .22), GEN, g, b=.03, ro=.75); m.box((.34, 2.35, -2.36), (.05, .10, .08), GEN, g, b=.02)                                         # armrest and its console
    m.rod((.33, 2.54, -2.66), (.33, 2.64, -2.70), .012, k=CHROME, col=STEEL, me=.8, ro=.3, seg=8); m.box((.33, 2.685, -2.715), (.030, .050, .040), GEN, (.028, .028, .030), b=.018, ro=.6); 
    if l == 0:
        for i, (x, y, c) in enumerate(((-.014, .025, YEL), (.012, .025, (.55, .55, .53)), (-.014, .0, (.55, .55, .53)), (.012, .0, (.02, .3, .05)), (0, -.025, (.6, .15, .02)))): m.box((.33 + x, 2.69 + y, -2.674), (.008, .008, .004), GEN, c, ro=.5)
        for i in range(8): m.box((.30 + (i % 4) * .026, 2.538, -2.56 + (i // 4) * .035), (.009, .006, .011), GEN, [(.5, .3, .02), (.45, .45, .44), (.03, .25, .05), (.45, .45, .44)][i % 4], b=.003, ro=.5)
        m.tube([(.31, 2.535, -2.50), (.31, 2.552, -2.50)], .022, GEN, BLACK, seg=14); m.box((.385, 2.545, -2.50), (.018, .012, .03), GEN, YEL, b=.004)
        m.box((.72, 2.12, -2.25), (.12, .10, .20), GEN, (.40, .40, .38), b=.02, ro=.6); m.box((-.72, 2.58, -2.02), (.14, .10, .05), GEN, g, b=.02)
        for s in (-1, 1): m.box((s * .45, 3.585, -2.7), (.16, .012, .10), GEN, BLACK, b=.006); m.box((s * .45, 3.572, -2.7), (.13, .004, .07), GEN, (.05, .05, .05))
        m.box((0, 3.58, -2.35), (.30, .016, .22), GEN, (.12, .12, .115), b=.01)
    R = SCREEN; c, r, u, n = (V(*R[k]) for k in 'crun'); m.box(c - n * .018, (R['w'] + .016, R['h'] + .016, .014), GEN, BLACK, b=.008, rot=np.stack([r, u, n], 1), ro=.5); m.rod(c - n * .03, c - n * .03 + V(.22, -.02, -.06), .014, k=GEN, col=BLACK, seg=8); m.quad([c - r * R['w'] - u * R['h'] + n * .001, c + r * R['w'] - u * R['h'] + n * .001, c + r * R['w'] + u * R['h'] + n * .001, c - r * R['w'] + u * R['h'] + n * .001], GEN, (.004, .006, .006), n=n, ro=.15)
def screen():                                                                   # the display on the corner post, turned to the driver
    c = V(.565, 2.83, -2.98); n = unit(V(0, 3.14, -2.40) - c); r = unit(np.cross([0, 1, 0], n)); return dict(c=c.tolist(), r=r.tolist(), u=np.cross(n, r).tolist(), n=n.tolist(), w=.108, h=.0735)
SCREEN = screen(); EYE_ = [0, 3.16, -2.40]
def landing(m):                                                                 # platform, rails, ladder on the left; fire extinguisher; box with the batteries
    l = m.l; Y = 2.00; m.box((-1.42, Y - .02, -2.62), (.50, .022, .60), GEN, DARK, b=.008, ro=.8); m.box((-1.42, Y - .06, -3.21), (.50, .05, .015), **KG); m.box((-1.91, Y - .06, -2.62), (.015, .05, .60), **KG)
    if l == 0:
        for q in np.linspace(-3.12, -2.12, 11): m.box((-1.42, Y + .004, q), (.46, .003, .010), GEN, (.09, .09, .09), ro=.7)
    if l < 2:
        rail(m, [(-1.90, Y, -2.06), (-1.90, Y + 1.0, -2.06), (-1.90, Y + 1.0, -2.80), (-1.90, Y, -2.80)]); rail(m, [(-1.90, Y + .5, -2.06), (-1.90, Y + .5, -2.80)], .012); rail(m, [(-1.02, Y, -3.20), (-1.02, Y + .95, -3.24), (-1.45, Y + .95, -3.24), (-1.45, Y, -3.20)]); rail(m, [(-1.02, Y + .48, -3.22), (-1.45, Y + .48, -3.22)], .012)
        rail(m, [(-1.90, Y - 1.35, -3.26), (-1.90, Y + .85, -3.20), (-1.90, Y + 1.0, -3.02), (-1.90, Y, -2.92)]); rail(m, [(-1.48, Y - 1.35, -3.26), (-1.48, Y + .85, -3.20), (-1.48, Y + .95, -3.06), (-1.48, Y, -3.0)])
        for i in range(5): y = .70 + i * .27; m.box((-1.69, y, -3.25 + .02 * i / 4), (.205, .014, .055), PAINT, GREEN, b=.005, ro=.6)
        for s in (-1.90, -1.48): sheet(m, [(s, .62, -3.31), (s, .62, -3.20), (s, 2.02, -3.14), (s, 2.02, -3.25)], t=.02, k=PAINT, col=GREEN)
        rail(m, [(-1.06, 3.40, CB - .02), (-1.20, 3.40, CB - .10), (-1.20, 2.50, CB - .10), (-1.06, 2.50, CB - .02)], .013)
        rail(m, [(1.06, 3.30, CB - .02), (1.20, 3.30, CB - .10), (1.20, 2.40, CB - .10), (1.06, 2.40, CB - .02)], .013); m.box((1.26, 2.02, -2.42), (.32, .03, .36), GEN, DARK, b=.01, ro=.8); rail(m, [(1.56, 2.02, -2.10), (1.56, 2.62, -2.10), (1.56, 2.62, -2.74), (1.56, 2.02, -2.74)], .014)
        c = V(-1.72, 2.36, -3.30); m.tube([c - V(0, .20, 0), c + V(0, .17, 0)], .062, GEN, (.45, .012, .010), seg=[14, 7, 4][l], ro=.3); m.tube([c + V(0, .17, 0), c + V(0, .24, 0)], .022, GEN, BLACK, seg=6)
    m.box((-1.10, 1.76, -2.62), (.22, .20, .45), GEN, BLACK, b=.03, ro=.7); m.box((1.10, 1.80, -2.30), (.20, .20, .28), GEN, BLACK, b=.03, ro=.7)
def combine(l):
    m = Mesh(l); m.flip = False
    for m.flip in (False, True): side(m, m.flip)
    m.flip = False; rear(m); under(m); tank(m); deck(m)
    for m.flip in (False, True): cabin(m)
    m.flip = False; cabroof(m); inside(m); landing(m)
    for i, (x, z, R, w, rr, n) in enumerate(((-XF, ZF, RF, WF, .53, 20), (XF, ZF, RF, WF, .53, 20), (-XR, ZR, RR, WR, .42, 18), (XR, ZR, RR, WR, .42, 18))): tractor_tyre(m, i, x, z, R, w, rr, n)
    return m
# ---------------------------------------------------------------- heads. Drawn where they are when they work, then moved so that the hinge is the origin
def feeder(m):
    a, b = V(0, 1.42, -1.62), V(0, .80, -4.12); d = unit(b - a); u = unit(np.cross(d, [1, 0, 0])); u *= np.sign(u[1]); R = np.stack([V(1, 0, 0), u, d], 1); L = np.linalg.norm(b - a) / 2
    m.box((a + b) / 2, (.62, .33, L), PAINT, GREEN, b=.02, rot=R, ro=.45); m.box(b + d * .02, (.72, .42, .06), PAINT, GREEN, b=.02, rot=R, ro=.45)
    if m.l < 2:
        for t in (.25, .5, .75): m.box(a + (b - a) * t, (.635, .345, .025), PAINT, GREEN, b=.006, rot=R, ro=.45)
        for s in (-1, 1): m.rod(V(s * .45, .86, -1.75), V(s * .45, .60, -3.55), .055, k=GEN, col=BLACK); m.rod(V(s * .45, .74, -2.7), V(s * .45, .59, -3.75), .032, k=CHROME, col=STEEL, me=.9, ro=.2); m.box(a + d * 1.3 + V(s * .67, .02, 0), (.05, .10, .55), GEN, DGREEN, b=.02, rot=R)
        m.rod(V(-.78, .92, -3.9), V(-1.6, .86, -4.28), .035, k=GEN, col=YEL)
def flights(m, c, x0, x1, r0, r1, pitch, hand, part, col=STEEL):                   # a tube with a screw round it
    m.part = part; l = m.l; m.tube([(x0, c[0], c[1]), (x1, c[0], c[1])], r0, GEN, col, seg=[18, 9, 5][l], me=.5, ro=.45); n = int(abs(x1 - x0) / pitch * [16, 8, 4][l]) + 1; t = np.linspace(0, 1, n); a = hand * t * abs(x1 - x0) / pitch * 2 * pi; X = x0 + (x1 - x0) * t; m.grid(np.array([np.stack([X, c[0] + r * np.cos(a), c[1] + r * np.sin(a)], 1) for r in (r0 * .98, r1)]), GEN, tuple(v * 1.05 for v in col), me=.6, ro=.35); m.part = 0
PITCH, ROWS_ = .762, 8; HALF = PITCH * ROWS_ / 2
def eight(l):
    m = Mesh(l); m.flip = False; feeder(m); W = HALF + .10; K = dict(k=PAINT, col=GREEN, ro=.42); ay, az = .74, -4.66
    m.box((0, 1.22, -4.24), (W, .055, .055), b=.012, **K); m.box((0, .44, -4.26), (W, .05, .05), b=.012, **K)                                  # frame, back wall with the opening for the feeder, trough
    for s in (-1, 1): sheet(m, [(s * .66, .46, -4.27), (s * W, .46, -4.27), (s * W, 1.22, -4.27), (s * .66, 1.22, -4.27)], t=.02, **K)
    q = np.linspace(-.2, 2.5, [9, 5, 3][l]); m.grid(np.array([[V(x, ay - .335 * math.cos(t - .2), az - .335 * math.sin(t - .2) * -1 * -1) for x in (-W, W)] for t in q]), GEN, (.25, .26, .25), me=.5, ro=.45)
    m.grid(np.array([[V(x, y, z) for x in (-W, W)] for y, z in ((.46, -4.28), (.41, -4.45), (.40, -4.66), (.46, -4.88), (.60, -5.0))]), GEN, (.26, .27, .26), me=.5, ro=.45)
    for s in (-1, 1): flights(m, (ay, az), s * (W - .06), s * .55, .115, .285, .55, s, 1)
    m.part = 1; m.tube([(-.56, ay, az), (.56, ay, az)], .135, GEN, STEEL, seg=[16, 8, 5][l], me=.5, ro=.45)
    if l < 2:
        for i in range(6): a = i / 6 * 2 * pi; x = (i % 3 - 1) * .34; d = V(0, math.cos(a), math.sin(a)); m.box(V(x, ay, az) + d * .20, (.14, .085, .008), GEN, STEEL, rot=np.stack([V(1, 0, 0), d, np.cross([1, 0, 0], d)], 1), me=.4)
    m.part = 0
    for i in range(ROWS_):                                                       # a row unit: two deck plates with the slot, a chain with fingers on both sides, the pulling rolls below
        x = -HALF + PITCH * (i + .5)
        for s in (-1, 1):
            m.grid(np.array([[V(x + s * w, y, z) for w in (.018, .20)] for y, z in ((.62, -4.98), (.50, -5.5), (.36, -6.02))]), GEN, (.33, .33, .32), me=.6, ro=.4)
            if l < 2:
                m.box((x + s * .11, .40, -5.62), (.055, .06, .42), GEN, DARK, rot=np.array([[1, 0, 0], [0, .966, .259], [0, -.259, .966]]).T, ro=.7)
                m.rod((x + s * .055, .42, -5.02), (x + s * .055, .22, -5.98), .040, k=GEN, col=(.28, .28, .27), me=.6, ro=.35, seg=[8, 5, 3][l])
            if l == 0:
                L = [V(x + s * .075, .64, -5.00), V(x + s * .075, .385, -6.02), V(x + s * .125, .37, -6.09), V(x + s * .175, .385, -6.02), V(x + s * .175, .64, -5.00)]; m.tube(L, .016, GEN, BLACK, seg=4, cap=False)
                for t in np.linspace(.06, .94, 9): p = L[0] + (L[1] - L[0]) * t; m.box(p + V(-s * .022, .012, 0), (.026, .010, .012), GEN, DARK, ro=.5)
        if l == 0:
            for q in range(4): m.box((x, .33 - q * .055, -5.30 - q * .2), (.09, .008, .012), GEN, STEEL, rot=np.array([[1, 0, 0], [0, .97, .24], [0, -.24, .97]]).T, me=.6)
    for i in range(ROWS_ + 1):                                                   # the dividers: a hood over the drive, a gap, the long snout that runs just over the ground; ridged along the top
        x = -HALF + PITCH * i; end = i in (0, ROWS_); s = 0 if not end else (-1 if i == 0 else 1); n = [21, 11, 7][l]; a = np.linspace(-.10 * pi, 1.10 * pi, n)
        def arch(z, y0, h, w, p=2.3, dx=0., rg=.0): c, q = np.cos(a), np.sin(a); f = lambda t: np.sign(t) * np.abs(t) ** (2 / p); return np.stack([x + dx + w * f(c), y0 + h * f(q) + rg * np.exp(-(c / .16) ** 2), np.full(n, z)], 1)
        w = .262 if not end else .235; dx = s * -.02
        H = [arch(-4.98, .66, .36, w * .92, 3.0, dx), arch(-5.03, .65, .40, w, 2.8, dx, .01), arch(-5.45, .56, .38, w, 2.5, dx, .016), arch(-5.97, .43, .335, w * .97, 2.3, dx, .018)]; m.grid(np.array(H), PAINT, GREEN, out=np.array([(x, .3, q[0][2]) for q in H]), ro=.4)
        T = [arch(-5.985, .425, .325, w * .96, 2.3, dx, .018), arch(-6.25, .355, .27, w * .84, 2.2, dx, .016), arch(-6.60, .255, .195, w * .58, 2.1, dx, .012), arch(-6.95, .155, .115, w * .29, 2.0, dx, .006), arch(-7.12, .10, .062, w * .12, 2.0, dx)]; m.grid(np.array(T), PAINT, GREEN, out=np.array([(x, 0., q[0][2]) for q in T]), ro=.38)
        if l < 2: tip = arch(-7.12, .10, .062, w * .12, 2.0, dx); m.grid(np.array([tip, tip * [1, 1, 0] * .5 + V(x + dx, .10, 0) * .5 + V(0, 0, -7.20), np.tile(V(x + dx, .095, -7.24), (n, 1))]), GEN, BLACK, ro=.5)
        if l == 0: m.grid(np.array([q * [1, 1, 1] + V(0, .0025, 0) for q in (arch(-5.968, .432, .336, w * .975, 2.3, dx, .018), arch(-5.984, .428, .328, w * .965, 2.3, dx, .018))]), GEN, BLACK, out=np.array([(x, .3, -5.97)] * 2), ro=.7); m.box((x + dx, .74, -6.03), (.035, .012, .03), GEN, BLACK, b=.004)
    for s in (-1, 1):                                                            # end shields: tall and round, from the snout back past the auger; marker lamps on them
        X = s * (HALF + .02); O = lambda t: V(s, 0, 0); pr = [(-6.02, .30, .70, .20), (-5.6, .28, .98, .22), (-5.1, .27, 1.24, .20), (-4.7, .27, 1.36, .17), (-4.35, .29, 1.36, .14), (-4.18, .34, 1.28, .10)]
        G = []; N = [13, 7, 5][l]
        for z, y0, y1, w in pr: G.append([V(X + s * w * math.sin(t) ** .8 if t > 0 else X, y0 + (y1 - y0) * (1 - math.cos(t)) / 2, z) for t in np.linspace(0, pi, N)])
        m.grid(np.array(G), PAINT, GREEN, out=np.array([(X - s * .3, .7, q[0]) for q in pr]), ro=.4); sheet(m, [V(X, a_, z) for z, a_ in ((-6.02, .30), (-4.18, .34), (-4.18, 1.28), (-4.35, 1.36), (-4.7, 1.36), (-5.1, 1.24), (-5.6, .98), (-6.02, .70))], t=.014, k=PAINT, col=GREEN)
        if l < 2: m.box((X + s * .06, 1.44, -4.42), (.02, .06, .03), GEN, BLACK); lampbox(m, (X + s * .06, 1.53, -4.42), (0, 0, -1), .06, .045, BLINK, ORANGE, .04); lampbox(m, (X + s * .06, 1.53, -4.40), (0, 0, 1), .06, .045, TAIL, REDL, .01)
        if l == 0: m.box((X + s * .165, .82, -4.62), (.006, .055, .17), GEN, YEL, b=.004, ro=.4)
    for t in m.T: t[0][:] -= HINGE
    return m
REEL = (1.18, -5.62, .56)
def draper(l):
    m = Mesh(l); m.flip = False; feeder(m); W = 3.81; K = dict(k=PAINT, col=GREEN, ro=.42); ay, az = .70, -4.72
    m.box((0, 1.20, -4.26), (W, .06, .06), b=.012, **K); m.box((0, .40, -4.28), (W, .06, .06), b=.012, **K)
    for s in (-1, 1): sheet(m, [(s * .66, .42, -4.29), (s * W, .42, -4.29), (s * W, 1.20, -4.29), (s * .66, 1.20, -4.29)], t=.02, **K)
    m.grid(np.array([[V(x, y, z) for x in (-W, W)] for y, z in ((.44, -4.30), (.36, -4.5), (.34, -4.75), (.32, -5.02), (.22, -5.35), (.11, -5.74))]), GEN, (.25, .26, .25), me=.5, ro=.42); m.box((0, .095, -5.76), (W, .016, .03), GEN, STEEL, me=.7, ro=.35)
    if l == 0:                                                                   # the knife: guards every 3 inches
        n = 100; X = np.linspace(-W + .04, W - .04, n); P = np.stack([np.stack([X - .016, np.full(n, .10), np.full(n, -5.77)], 1), np.stack([X + .016, np.full(n, .10), np.full(n, -5.77)], 1), np.stack([X, np.full(n, .085), np.full(n, -5.89)], 1)], 1); m.tri(P, np.tile(V(0, 1, 0), (n, 3, 1)), np.zeros((n, 3, 2)), GEN, STEEL, .6, .35)
    for s in (-1, 1): flights(m, (ay, az), s * (W - .05), s * .55, .15, .31, .60, s, 1)
    m.part = 1; m.tube([(-.56, ay, az), (.56, ay, az)], .16, GEN, STEEL, seg=[16, 8, 5][l], me=.5, ro=.45)
    if l < 2:
        for i in range(12): a = i / 12 * 2 * pi * 5; d = V(0, math.cos(a), math.sin(a)); m.rod(V(-.5 + i * .09, ay, az) + d * .14, V(-.5 + i * .09, ay, az) + d * .33, .010, k=GEN, col=STEEL, seg=4)
    ry, rz, rr = REEL; m.part = 2; m.tube([(-W + .12, ry, rz), (W - .12, ry, rz)], .075, GEN, BLACK, seg=[14, 8, 5][l], ro=.5)                    # the reel: a dark tube, six bats on spiders, spring tines that hang from them
    for b in range(6):
        a = b / 6 * 2 * pi; d = V(0, math.cos(a), math.sin(a)); t = V(0, -math.sin(a), math.cos(a)); c = V(0, ry, rz) + d * rr; m.tube([c - V(W - .14, 0, 0), c + V(W - .14, 0, 0)], .020, GEN, BLACK, seg=[6, 4, 3][l], ro=.5)
        if l < 2:
            n = 52 if l == 0 else 26; X = np.linspace(-W + .2, W - .2, n); e = V(0, -.18, .03) if False else d * .17 + t * .05; w = V(.005 if l == 0 else .009, 0, 0); A = c + X[:, None] * V(1, 0, 0)
            for q in (w, t * .005): m.tri(np.stack([A - q, A + q, A + e], 1), np.tile(np.cross(unit(q), unit(e)), (n, 3, 1)), np.zeros((n, 3, 2)), GEN, BLACK, 0, .5)
        for X in np.linspace(-W + .16, W - .16, 7 if l < 2 else 3): p = V(X, ry, rz); m.box(p + d * rr * .5, (.008, rr * .5, .024), GEN, BLACK, rot=np.stack([V(1, 0, 0), d, np.cross([1, 0, 0], d)], 1), ro=.5)
        if l == 0:
            for s in (-1, 1): p = V(s * (W - .13), ry, rz); m.tri(np.array([[p, p + d * rr * .98, p + (d * math.cos(1.0472) + t * math.sin(1.0472)) * rr * .98]]), np.tile(V(s, 0, 0), (1, 3, 1)), np.zeros((1, 3, 2)), GEN, (.03, .03, .031), 0, .6)
    m.part = 0
    for s in (-1, 1):                                                            # arms that carry the reel, end dividers with a long point
        X = s * (W - .02); m.box((X - s * .03, 1.22, -4.95), (.035, .055, .72), PAINT, GREEN, b=.012, ro=.42); m.rod(V(X - s * .05, .9, -4.4), V(X - s * .05, 1.16, -5.0), .03, k=CHROME, col=STEEL, me=.8, ro=.3); N = [13, 7, 5][l]
        pr = [(-6.95, .10, .16, .02), (-6.7, .10, .27, .06), (-6.3, .10, .48, .11), (-5.9, .10, .72, .15), (-5.5, .10, .92, .17), (-5.0, .12, 1.06, .18), (-4.5, .16, 1.12, .17), (-4.2, .25, 1.05, .12)]; X = s * (W + .01)
        m.grid(np.array([[V(X + s * w * math.sin(t) ** .8 if t > 0 else X, y0 + (y1 - y0) * (1 - math.cos(t)) / 2, z) for t in np.linspace(0, pi, N)] for z, y0, y1, w in pr]), PAINT, GREEN, out=np.array([(X - s * .3, .5, q[0]) for q in pr]), ro=.4)
        for i in range(len(pr) - 1): a, b = pr[i], pr[i + 1]; sheet(m, [V(X, a[1], a[0]), V(X, b[1], b[0]), V(X, b[2], b[0]), V(X, a[2], a[0])], t=.012, k=PAINT, col=GREEN)
        m.tube([(X, .13, -7.0), (X, .13, -6.93)], [.012, .024], GEN, YEL, seg=8)
        if l < 2: m.box((X, 1.18, -4.42), (.02, .10, .03), GEN, BLACK); lampbox(m, (X, 1.32, -4.42), (0, 0, -1), .06, .045, BLINK, ORANGE, .04); lampbox(m, (X, 1.32, -4.40), (0, 0, 1), .06, .045, TAIL, REDL, .01)
        if l == 0: m.box((X + s * .172, .76, -4.78), (.006, .055, .17), GEN, YEL, b=.004, ro=.4)
    for t in m.T: t[0][:] -= HINGE
    return m
def spout(l):                                                                   # along +z when it lies on the machine
    m = Mesh(l); m.flip = False; L = 6.35; sg = [26, 13, 7][l]; m.tube([(0, -.30, 0), (0, -.02, 0), (0, .05, .10), (0, .05, .34)], .215, PAINT, GREEN, seg=sg, ro=.42); m.tube([(0, .05, .30), (0, .05, L)], .195, PAINT, GREEN, seg=sg, ro=.42, cap=False)
    if l < 2:
        for z in (.34, 2.7, 2.78, L - .25, L): m.tube([(0, .05, z - .018), (0, .05, z + .018)], .222, PAINT, GREEN, seg=sg, ro=.45)
        for s in (-1, 1): m.box((s * .20, .05, 2.74), (.03, .05, .07), GEN, DARK, b=.01)
    n = [9, 5, 3][l]; P = [V(0, .05 - .44 * (1 - math.cos(t)), L + .60 * math.sin(t)) for t in np.linspace(0, 1.15, n)]; m.tube(P, np.linspace(.212, .20, n), GEN, (.024, .024, .025), seg=sg, cap=False, ro=.75); lampbox(m, (0, -.20, L - .5), (0, -1, .35), .06, .045); m.rod((0, -.14, L - .52), (0, -.2, L - .52), .02)
    return m
def cwheel(l):                                                                  # the steering wheel, turning about y
    m = Mesh(l); m.flip = False; n = [33, 17, 9][l]; a = np.linspace(0, 2 * pi, n); m.tube([(math.cos(t) * .205, 0, math.sin(t) * .205) for t in a], .0155, GEN, (.020, .020, .021), seg=[9, 5, 3][l], cap=False, ro=.6)
    for t in (pi / 2, pi / 2 + 2.2, pi / 2 - 2.2): m.tube([(math.cos(t) * .03, -.03, math.sin(t) * .03), (math.cos(t) * .20, 0, math.sin(t) * .20)], [.022, .012], GEN, (.026, .026, .028), seg=6, ro=.6)
    m.tube([(0, -.06, 0), (0, -.012, 0)], .052, GEN, (.022, .022, .023), seg=16, ro=.6); m.tube([(.150, .015, -.06), (.150, .055, -.06)], [.020, .024], GEN, BLACK, seg=10, ro=.5); return m
# ---------------------------------------------------------------- the wagon the grain goes to: a hopper on four wheels
RED = (.36, .018, .014); GW = [(-.92, -1.55), (.92, -1.55), (-.92, 1.55), (.92, 1.55)]; BOX = (1.42, 2.30, 3.05, 1.95)      # half width, half length, rim, where the walls turn in
def gwagon(l):                                                                  # the floor falls to a door low on the right; the tongue is a body of its own (gtongue), because it swings
    m = Mesh(l); m.flip = False; K = dict(k=PAINT, col=RED, ro=.45); X, Z, Y1, Y0 = BOX; a0, a1, fz, f1 = .42, 1.10, .50, .98
    I = (.30, .30, .29)
    for n, q in (((1, 0, 0), [(X, Y0, -Z), (X, Y0, Z), (X, Y1, Z), (X, Y1, -Z)]), ((-1, 0, 0), [(-X, Y0, -Z), (-X, Y0, Z), (-X, Y1, Z), (-X, Y1, -Z)]), ((0, 0, 1), [(-X, Y0, Z), (X, Y0, Z), (X, Y1, Z), (-X, Y1, Z)]), ((0, 0, -1), [(-X, Y0, -Z), (X, Y0, -Z), (X, Y1, -Z), (-X, Y1, -Z)]),
                 ((1, -.3, 0), [(a1, f1, -fz), (a1, f1, fz), (X, Y0, Z), (X, Y0, -Z)]), ((-1, -1, 0), [(a0, f1, -fz), (a0, f1, fz), (-X, Y0, Z), (-X, Y0, -Z)]), ((0, -1, 1), [(a0, f1, fz), (a1, f1, fz), (X, Y0, Z), (-X, Y0, Z)]), ((0, -1, -1), [(a0, f1, -fz), (a1, f1, -fz), (X, Y0, -Z), (-X, Y0, -Z)])):
        q = np.array(q, float); g = unit(np.cross(q[1] - q[0], q[3] - q[0])); g = g if g @ V(*n) > 0 else -g; m.quad(q, n=g, **K); m.quad(q - g * .012, GEN, I, n=-g, me=.0, ro=.7)
    m.quad([(a0, f1, -fz), (a1, f1, -fz), (a1, f1, fz), (a0, f1, fz)], GEN, I, n=(0, 1, 0)); m.quad([(a0, f1 - .01, -fz), (a1, f1 - .01, -fz), (a1, f1 - .01, fz), (a0, f1 - .01, fz)], n=(0, -1, 0), **K)
    for s in (-1, 1): m.box((s * X, Y1, 0), (.035, .035, Z + .03), b=.01, **K); m.box((0, Y1, s * Z), (X + .03, .035, .035), b=.01, **K); m.box((s * X, Y0, 0), (.025, .03, Z), b=.008, **K); m.box((0, Y0, s * Z), (X, .03, .025), b=.008, **K)
    if l < 2:
        for s in (-1, 1):
            for z in (-1.53, -.77, 0, .77, 1.53): m.box((s * (X + .012), (Y0 + Y1) / 2, z), (.022, (Y1 - Y0) / 2, .030), b=.006, **K)
            for x in (-.71, 0, .71): m.box((x, (Y0 + Y1) / 2, s * (Z + .012)), (.030, (Y1 - Y0) / 2, .022), b=.006, **K)
            for z in (-1.3, 1.3): m.rod((s * .62, .72, z), (s * 1.10, 1.42 if s > 0 else 1.70, z * 1.12), .038, **K)
        m.tube([(-X + .05, Y1 - .05, 0), (X - .05, Y1 - .05, 0)], .022, GEN, DGREEN, seg=6)
        rail(m, [(-.62, 3.0, -Z - .13), (-.62, .95, -Z - .13)], .016, RED); rail(m, [(-.24, 3.0, -Z - .13), (-.24, .95, -Z - .13)], .016, RED)
        for i in range(7): m.rod((-.62, 1.05 + i * .30, -Z - .13), (-.24, 1.05 + i * .30, -Z - .13), .013, k=PAINT, col=RED, seg=5)
    # the door with its rack and hand wheel, and the chute under it
    sheet(m, [(1.02, .98, -.45), (1.02, .98, .45), (1.72, .70, .33), (1.72, .70, -.33)], GEN, (.34, .34, .33), me=.4)
    for s in (-1, 1): sheet(m, [(1.02, .98, s * .45), (1.72, .70, s * .33), (1.72, .84, s * .33), (1.08, 1.22, s * .45)], GEN, (.34, .34, .33), me=.4)
    m.box((1.135, 1.20, 0), (.018, .20, .47), GEN, (.40, .40, .39), b=.006, me=.4, ro=.5)
    if l < 2:
        for s in (-.40, .40): m.box((1.17, 1.32, s), (.014, .34, .025), GEN, DARK)
        m.rod((1.21, 1.55, -.62), (1.21, 1.55, .50), .016, k=GEN, col=STEEL, seg=6, me=.5); a = np.linspace(0, 2 * pi, [19, 9][l]); m.tube([(1.21 + .20 * math.cos(t), 1.55 + .20 * math.sin(t), -.62) for t in a], .013, GEN, BLACK, seg=5, cap=False)
        for t in (0, 2.1, 4.2): m.rod((1.21, 1.55, -.62), (1.21 + .19 * math.cos(t), 1.55 + .19 * math.sin(t), -.62), .009, k=GEN, col=BLACK, seg=4)
    for z in (-1.55, 1.55): m.box((0, .52, z), (.72, .055, .055), GEN, DARK, b=.01); m.box((0, .72, z), (.70, .06, .06), GEN, DARK, b=.01); m.box((0, .62, z), (.10, .08, .08), GEN, DARK)
    for s in (-1, 1): m.box((s * .42, .70, 0), (.045, .070, 1.72), GEN, DARK, b=.01)                 # the two rails of the running gear
    triangle(m, (0, 2.35, Z + .04), .30)
    for s in (-1, 1):
        x, y, z = s * 1.12, 1.88, Z + .06; m.box((x, y, z - .02), (.14, .06, .02), GEN, BLACK, b=.01); q = lambda u, v: [(x + u * s - .055, y - .042, z + .003), (x + u * s + .055, y - .042, z + .003), (x + u * s + .055, y + .042, z + .003), (x + u * s - .055, y + .042, z + .003)]; m.quad(q(-.068, 0), TAIL, REDL, n=(0, 0, 1), ro=.2); m.quad(q(.068, 0), BLINK, ORANGE, n=(0, 0, 1), ro=.2)
        for z in (-1.9, 0, 1.9): m.box((s * (X + .04), 2.12, z), (.008, .03, .07), GEN, (.55, .22, .02) if z < 1 else (.45, .012, .010), ro=.3)
    for i, (x, z) in enumerate(GW):
        m.part = i + 1; s = np.sign(x); R, rr, h = .49, .235, .19; c = V(x, R, z); sg = [28, 14, 8][l]; m.lathe([(-h * .8, rr), (-h, rr + .10), (-h * .97, R * .93), (-h * .75, R), (0, R * 1.004), (h * .75, R), (h * .97, R * .93), (h, rr + .10), (h * .8, rr)][::1 if l < 2 else 2], c, TYRE, RUBBER, sg, ro=.9); m.lathe([(s * h * .85, rr * 1.03), (s * h * .8, rr * .93), (s * h * .25, rr * .80), (s * h * .20, rr * .4), (s * h * .5, rr * .30), (s * h * .5, .002)], c, GEN, (.60, .60, .57), sg, ro=.45); m.part = 0
    return m
TONGUE = 2.62                                                                    # from the pivot under the front axle to the pin; it can be pulled out by hand to reach the drawbar, so haul.js stretches it a little
def gtongue(l):                                                                 # origin in the pivot, the pin towards -z
    m = Mesh(l); m.flip = False; g = [8, 5, 4][l]; K = dict(k=GEN, col=DARK, ro=.6)
    for s in (-1, 1): m.tube([(s * .36, 0, .0), (s * .05, .0, -1.30)], .032, GEN, DARK, seg=g, ro=.6)
    m.rod((-.40, 0, 0), (.40, 0, 0), .036, k=GEN, col=DARK, seg=g); m.box((0, 0, -1.72), (.045, .045, .72), b=.008, **K)
    for s in (-1, 1): m.box((0, s * .022, -TONGUE + .06), (.045, .010, .13), b=.004, **K)
    if l < 2: m.tube([(.05, .06, -.6), (.04, .10, -1.6), (.03, .12, -2.35)], .010, GEN, BLACK, seg=4)
    if l == 0: m.tube([(.03, .05, -2.30), (.12, -.05, -2.42), (.06, .02, -2.55)], .006, GEN, STEEL, seg=4, me=.6)
    return m
CORN, WHEAT = (.60, .31, .052), (.52, .30, .105)
def heap(col):                                                                  # from -1 to 1 across, about 1 high in the middle, .3 where it leans against the walls, 0 in the corners
    def f(l):
        m = Mesh(l); m.flip = False; n = [25, 13, 7][l]; g = rng = np.random.default_rng(4); u = np.linspace(-1, 1, n); x, z = np.meshgrid(u, u); r = np.sqrt(x * x * .55 + z * z * .55 + .22 * x * x * z * z); y = np.clip(1.06 - r * 1.02, 0, 1.0) ** 1.15; y = y - .10 * np.exp(-(r / .16) ** 2); lump = np.random.default_rng(3).normal(0, 1, (25, 25)); lump = (lump + np.roll(lump, 1, 0) + np.roll(lump, 1, 1)) / 3; y = y + lump[::24 // (n - 1), ::24 // (n - 1)] * .009 - .035 * l; m.grid(np.stack([x, y, z], -1), GEN, col, out=np.stack([u * 0, u * 0 - 5, u], 1), ro=.85)
        if l == 0: k = 700; p = rng.uniform(-.96, .96, (k, 2)); r = np.sqrt((p ** 2).sum(1) * .55 + .22 * (p ** 2).prod(1)); h = np.clip(1.06 - r * 1.02, 0, 1) ** 1.15 - .10 * np.exp(-(r / .16) ** 2) + .012; c = np.stack([p[:, 0], h, p[:, 1]], 1); a = rng.uniform(0, 6.28, k); s = .012; d = np.stack([np.cos(a) * s, a * 0, np.sin(a) * s], 1); q = np.stack([-np.sin(a) * s, a * 0, np.cos(a) * s], 1); m.tri(np.stack([c - d, c + d, c + q * 1.4 + [0, .02, 0]], 1), np.tile(unit(V(.2, 1, .1)), (k, 3, 1)), np.zeros((k, 3, 2)), GEN, tuple(min(v * 1.5, 1) for v in col), 0, .6)
        m.T = [(p, unit(n * [.6, 2.4, .6]), *q) for p, n, *q in m.T]                 # it is drawn pressed flat (a full tank is half as high as wide): the normals are leant the other way beforehand
        return m
    return f
STEP = .60                                                                       # the falling grain repeats after this many metres, so it can be moved down and set back without a seam
def flow(col):
    def f(l):
        m = Mesh(l); m.flip = False; g = np.random.default_rng(9); n = [54, 26, 10][l]; a = g.uniform(0, 6.28, n); r = np.sqrt(g.uniform(0, 1, n)) * .15; y0 = g.uniform(0, STEP, n); s = g.uniform(.6, 1.5, n) * [.026, .038, .06][l]
        for k in range(6):
            c = np.stack([np.cos(a) * r, -(y0 + k * STEP), np.sin(a) * r], 1); w = np.stack([np.cos(a * 3) * s, a * 0, np.sin(a * 3) * s], 1); h = np.stack([a * 0, s * 2.6, a * 0], 1); v = np.cross(w, [0, 1, 0])
            for q in (w, v): m.tri(np.stack([c - q, c + q, c + h], 1), np.tile(unit(np.stack([np.cos(a), a * 0 + .5, np.sin(a)], 1))[:, None], (1, 3, 1)), np.zeros((n, 3, 2)), GEN, tuple(col), 0, .7); m.tri(np.stack([c - q, c + q, c - h], 1), np.tile(unit(np.stack([np.cos(a), a * 0 + .5, np.sin(a)], 1))[:, None], (1, 3, 1)), np.zeros((n, 3, 2)), GEN, tuple(v_ * .8 for v_ in col), 0, .7)
        return m
    return f
RISE = 1.5                                                                       # chopped straw behind the machine: every bit lies RISE times as far out as the one before it, so the whole fan can be blown up by that much and set back without a seam
def chaff(l):                                                                   # from the spreader at the origin back (+z) and down to the ground, 4.6 m out
    m = Mesh(l); m.flip = False; g = np.random.default_rng(21); n = [46, 24, 10][l]; a = g.uniform(-1.05, 1.05, n); e = -g.uniform(.12, .44, n); d0 = .36 * RISE ** g.uniform(0, 1, n); s = g.uniform(.5, 1.3, n) * [.0075, .010, .017][l]; t = g.uniform(0, 6.28, n)
    for k in range(6):
        d = (d0 * RISE ** k)[:, None]; c = d * np.stack([np.sin(a) * np.cos(e), np.sin(e), np.cos(a) * np.cos(e)], 1); w = d * np.stack([np.cos(t), np.sin(t * 3) * .5, np.sin(t)], 1) * s[:, None]; h = d * np.stack([-np.sin(t), np.cos(t * 2) * .6, np.cos(t)], 1) * s[:, None] * 3.2
        m.tri(np.stack([c - w, c + w, c + h], 1), np.tile(V(0, 1, 0), (n, 3, 1)), np.zeros((n, 3, 2)), GEN, (.56, .43, .22), 0, .9)
    return m
NONE = dict(ws=None, eye=None, mir=None, lamp=None)
H = lambda **o: {**NONE, **o}
PARTS = {
    'combine': (combine, H(rs=1, wheels=[[-XF, RF, ZF, RF, WF], [XF, RF, ZF, RF, WF], [-XR, RR, ZR, RR, WR], [XR, RR, ZR, RR, WR]], ground=[1.98, -3.3, 4.2], lo=[-1.99, 0., -3.45], hi=[1.99, 4.62, 4.25], eye=EYE_, look=.26, screen=SCREEN, hinge_=HINGE.tolist(), elbow=ELBOW.tolist(), column=[0, 2.665, -2.755, .30], tank=[(TX0 + 1.41) / 2, 2.60, (TZ0 + TZ1) / 2 + .03, 1.12, 1.30], lamp=dict(h=[[s * .575, 3.72, -3.47, .07] for s in (-1, 1)], t=[[s * .80, 2.03, 4.14, .07] for s in (-1, 1)], r=[[s * .42, 1.90, 4.12, .04] for s in (-1, 1)]))),
    'eight': (eight, H(wheels=[[0, .74 - HINGE[1], -4.66 - HINGE[2], .30, 1.]], half=HALF, tip=[.10 - HINGE[1], -7.2 - HINGE[2]], cut=-5.75 - HINGE[2], ground=[3.3, -5.6, 0])),
    'draper': (draper, H(wheels=[[0, .70 - HINGE[1], -4.72 - HINGE[2], .32, 1.], [.001, REEL[0] - HINGE[1], REEL[1] - HINGE[2], REEL[2], 1.]], half=3.80, tip=[.08 - HINGE[1], -5.85 - HINGE[2]], cut=-5.80 - HINGE[2], ground=[4., -5.4, 0])),
    'spout': (spout, H(wheels=[], end=[0, -.18, 6.95], ground=[.3, 0, 7])), 'cwheel': (cwheel, H(wheels=[], ground=[.2, -.2, .2])),
    'gwagon': (gwagon, H(wheels=[[x, .49, z, .49, .38] for x, z in GW], ground=[1.35, -2.3, 2.3], lo=[-1.46, 0., -2.45], hi=[1.46, 3.08, 2.37], box=BOX, door=[1.72, .70, 0], tongue=TONGUE, lamp=dict(h=[], t=[[s * 1.05, 1.88, 2.36, .06] for s in (-1, 1)], r=[]))), 'gtongue': (gtongue, H(wheels=[], ground=[.3, -2.6, 0])),
    'chaff': (chaff, H(wheels=[], ground=[.2, 0, .2], rise=RISE)), 'heapcorn': (heap(CORN), H(wheels=[], ground=[1, -1, 1])), 'heapwheat': (heap(WHEAT), H(wheels=[], ground=[1, -1, 1])), 'flowcorn': (flow(CORN), H(wheels=[], ground=[.2, -.2, .2])), 'flowwheat': (flow(WHEAT), H(wheels=[], ground=[.2, -.2, .2])),
}
def out(n):
    f, h = PARTS[n]
    write(n, f, h)
if __name__ == '__main__':
    for n in sys.argv[1:] or PARTS: out(n)
