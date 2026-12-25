"""A round baler for bales of 4 by 5 feet, modelled here from scratch after photographs of working machines: python build_baler.py [part ...] -> apps/hanover/cars/*.bin
  baler   side plates, shields, net box, tongue, wheels; the belts in front of the chamber turn about its middle (part 1), the starter roller about its own (part 2)
  bgate   the tailgate, turning about PIVOT, with its belts.  bpick = the pickup, turning about PICK, with its tines.  bram = a cylinder for the gate, bshaft = the drive shaft, both along -z from the origin, 1 m long, to be stretched
No maker's name is on it.  Tools come from build_fj.py and build_combine.py.
Frame: nose -z, x right, y up, metres, origin on the ground under the axle; bgate and bpick have their origin in their hinge. baler.js reads the hinges from the header."""
import sys
from build_combine import *
RED = (.36, .018, .014); C, RC = (1.32, -.02), .80                               # the middle of the chamber (y, z) and its radius: a bale of 1.52 m with the belts round it
PIVOT, PICK, EYE_B = V(0, 2.40, -.12), V(0, .74, -.86), V(0, .47, -3.05)
REEL_ = V(0, .315, -1.18); RT_ = .255; BLT = (.026, .026, .027); CREAM = (.62, .60, .53)
KP, KD, KB = dict(k=PAINT, col=RED, ro=.42), dict(k=GEN, col=DARK, ro=.6), dict(k=GEN, col=BLACK, ro=.6)
ring = lambda a, b, n, r=RC: [(C[1] + r * math.sin(t), C[0] + r * math.cos(t)) for t in np.radians(np.linspace(a, b, n))]      # (z, y): 0 up, 90 to the back
def ears(P):                                                                    # a plain polygon cut into triangles
    P = [tuple(p) for p in P]; A = sum(P[i][0] * P[(i + 1) % len(P)][1] - P[(i + 1) % len(P)][0] * P[i][1] for i in range(len(P))); P = P if A > 0 else P[::-1]; I = list(range(len(P))); T = []; x = lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    while len(I) > 3:
        for k in range(len(I)):
            i, j, l = I[k - 1], I[k], I[(k + 1) % len(I)]; a, b, c = P[i], P[j], P[l]
            if x(a, b, c) > 1e-12 and not any(x(a, b, P[q]) > -1e-12 and x(b, c, P[q]) > -1e-12 and x(c, a, P[q]) > -1e-12 for q in I if q not in (i, j, l)): T.append((i, j, l)); I.pop(k); break
        else: I.pop(0)
    return P, T + [tuple(I)]
def plate(m, P, x0, x1, b=.0, **o):                                             # an upright plate with the outline P (z, y) between x0 and x1; b: how far its outer edge (x1) is rounded off
    P, T = ears(P); s = np.sign(x1 - x0); P = np.array(P, float); n = len(P)
    if b and m.l < 2:
        d = np.roll(P, -1, 0) - np.roll(P, 1, 0); d /= np.linalg.norm(d, axis=1)[:, None] + 1e-9; Q = P - np.stack([d[:, 1], -d[:, 0]], 1) * b      # drawn in for the rounded edge
    else: Q, b = P, 0
    f = lambda R, x: np.stack([np.full(n, x), R[:, 1], R[:, 0]], 1)
    for R, x, g in ((Q, x1, s), (P, x0, -s)): q = f(R, x); m.tri(np.stack([q[[t[k] for t in T]] for k in range(3)], 1), np.tile(V(g, 0, 0), (len(T), 3, 1)), np.zeros((len(T), 3, 2)), o.get('k', PAINT), o.get('col', RED), ro=o.get('ro', .42))
    a, e, c = f(P, x0), f(P, x1 - s * b), f(Q, x1); L = [(a, e, 0)] + ([(e, c, 1)] if b else [])
    for i in range(n):
        j = (i + 1) % n; g = unit(np.cross(a[j] - a[i], V(1, 0, 0))); mid = (a[i] + a[j]) / 2; g = g if (mid - a.mean(0)) @ g > 0 or n > 8 and False else g
        g = V(0, -(P[j] - P[i])[0], (P[j] - P[i])[1]); g = unit(g)                # outwards of an outline that runs the positive way round
        for u, v, k in L: m.quad([u[i], u[j], v[j], v[i]], o.get('k', PAINT), o.get('col', RED), n=unit(g + V(s, 0, 0) * k), ro=o.get('ro', .42))
def belts(m, a, b, part, r=RC, n=6, out=1):                                     # n belts side by side round the chamber from angle a to b, and the rows of lacing that show how they run
    l = m.l; W = 1.22 / n; k = [int(abs(b - a) / 7) + 2, int(abs(b - a) / 14) + 2, int(abs(b - a) / 28) + 2][l]; R = ring(a, b, k, r)
    for q in range(n) if l < 2 else [None]:
        x0, x1 = (-.61 + q * W + .012, -.61 + (q + 1) * W - .012) if q is not None else (-.6, .6); G = np.array([[(x0, y, z), (x1, y, z)] for z, y in R]); o = np.array([(0, C[0], C[1])] * k); m.grid(G, GEN, BLT, out=o, ro=.75); I = np.array([[(x0, C[0] + (y - C[0]) * .985, C[1] + (z - C[1]) * .985), (x1, C[0] + (y - C[0]) * .985, C[1] + (z - C[1]) * .985)] for z, y in R]); m.grid(I, GEN, BLT, out=np.array([(0, C[0] + (y - C[0]) * 3, C[1] + (z - C[1]) * 3) for z, y in R]), ro=.75)
    if l == 0:
        m.part = part
        for t in np.arange(a + 2, b - 21, 24):
            for q in range(n):
                z, y = ring(t + (q * 7.3 % 20), 0, 1, r + .004)[0]; u = unit(V(0, y - C[0], z - C[1])); w = np.cross(V(1, 0, 0), u); m.box(V(-.61 + (q + .5) * W, y, z), (W / 2 - .018, .003, .012), GEN, (.30, .30, .29), rot=np.stack([V(1, 0, 0), u, w], 1), me=.3, ro=.5)
        m.part = 0
def tyre(m, i, x, R, w, rr):
    m.part = i; h = w / 2; c = V(x, R, 0); s = np.sign(x); sg = [36, 18, 9][m.l]; m.lathe([(-h * .80, rr), (-h, rr + .09), (-h * .98, R * .90), (-h * .80, R * .985), (0, R * .99), (h * .80, R * .985), (h * .98, R * .90), (h, rr + .09), (h * .80, rr)][::1 if m.l < 2 else 2], c, TYRE, RUBBER, sg, ro=.9)
    if m.l == 0:                                                                 # ribs round it, as on implement tyres
        for u in (-.62, -.21, .21, .62): m.lathe([(h * (u - .15), R * .982), (h * (u - .12), R), (h * (u + .12), R), (h * (u + .15), R * .982)], c, GEN, RUBBER, sg, ro=.9)
    m.lathe([(s * h * .88, rr * 1.03), (s * h * .82, rr * .93), (s * h * .20, rr * .84), (s * h * .12, rr * .42), (s * h * .42, rr * .34), (s * h * .42, .002)], c, GEN, CREAM, sg, ro=.45); m.lathe([(-s * h * .8, rr), (-s * h * .5, rr * .8)], c, GEN, tuple(v * .5 for v in CREAM), sg)
    if m.l == 0:
        for q in range(6): a = q * pi / 3; p = c + V(s * h * .16, math.cos(a) * rr * .58, math.sin(a) * rr * .58); m.rod(p, p + V(s * .03, 0, 0), .014, k=GEN, col=STEEL, seg=6, me=.6)
    m.part = 0
def label(m, x, z, y, w, h, col=(.75, .42, .02)):                               # a warning label on a side: coloured head, pale body
    s = np.sign(x)
    if m.l == 0: m.quad([(x, y, z), (x, y, z + w), (x, y + h, z + w), (x, y + h, z)], GEN, (.70, .70, .66), n=(s, 0, 0), ro=.5); x += s * .001; m.quad([(x, y + h * .62, z + .004), (x, y + h * .62, z + w - .004), (x, y + h - .004, z + w - .004), (x, y + h - .004, z + .004)], GEN, col, n=(s, 0, 0), ro=.5)
SPLIT = [(-.12, 2.40), (.16, 1.62), (.36, .80), (.34, .56)]                      # the seam between body and gate, from the hinge down
def baler(l):
    m = Mesh(l); m.flip = False; n = [9, 6, 4][l]
    front = [*SPLIT, (-.30, .56), (-.62, .66), (-.78, .86), (-.86, 1.10), *[(z, y) for z, y in ring(280, 338, n, RC + .13)], (-.26, 2.42)]
    for s in (-1, 1):
        plate(m, front, s * .64, s * .675, .012, **KP)                          # the side plate, and before it the shield over the chains: a flat pressed door with round corners
        door = [(-.92, 1.06), (-.60, .92), (-.02, .92), (.13, 1.04), (.05, 1.62), (-.16, 2.06), (-.36, 2.16), (-.84, 2.10), (-.99, 1.96), (-1.02, 1.30)]; plate(m, door, s * .675, s * .845, .045, **KP)
        if l < 2: plate(m, [(-.88, 1.60), (-.02, 1.60), (-.06, 1.70), (-.88, 1.70)], s * .845, s * .8475, k=GEN, col=(.60, .60, .57)); plate(m, [(-.88, 1.545), (-.0, 1.545), (-.02, 1.575), (-.88, 1.575)], s * .845, s * .8475, k=GEN, col=BLACK)
        if l == 0:
            for z, y in ((-.86, 1.86), (-.10, 1.20)): m.box((s * .848, y, z), (.008, .03, .016), GEN, BLACK, b=.004)
            for i in range(5): m.box((s * .846, 1.10 + i * .035, -.62), (.002, .008, .13), GEN, BLACK)
        label(m, s * .8476, -.84, 1.92, .085, .11); label(m, s * .8476, -.72, 1.92, .085, .11, (.45, .02, .02)); label(m, s * .676, .02, 2.02, .07, .09)
        # the ladder of rollers that keeps the belts apart shows at the front; the rail under the side plate, and the arm down to the stub axle
        m.box((s * .66, .60, -.24), (.045, .055, .62), b=.012, **KP); m.box((s * .74, .58, 0), (.13, .075, .075), GEN, DARK, b=.012); m.box((s * .70, .80, .0), (.035, .20, .11), b=.012, **KP)
        m.tube([(s * .90, .56, 0), (s * .74, .56, 0)], .055, GEN, DARK, seg=[12, 7, 4][l])
        # lamps on an arm behind the wheel, reflectors
        if l < 2: rail(m, [(s * .67, 1.42, .16), (s * .98, 1.42, .18)], .016, BLACK, GEN)
        x, y, z = s * 1.04, 1.42, .20; m.box((x, y, z - .02), (.13, .06, .022), GEN, BLACK, b=.012); q = lambda u: [(x + u * s - .052, y - .042, z + .004), (x + u * s + .052, y - .042, z + .004), (x + u * s + .052, y + .042, z + .004), (x + u * s - .052, y + .042, z + .004)]; m.quad(q(-.062), TAIL, REDL, n=(0, 0, 1), ro=.2); m.quad(q(.062), BLINK, ORANGE, n=(0, 0, 1), ro=.2); m.box((x, y, z - .046), (.045, .035, .005), GEN, ORANGE, ro=.3)
        # a leg of the tongue, from the rail to the eye
        m.tube([(s * .62, .66, -.70), (s * .50, .72, -1.42), (s * .055, .52, -2.42)], .052, k=PAINT, col=RED, seg=[10, 6, 4][l], round_=.10, ro=.45)
        if l < 2: m.rod((s * .60, .72, -.95), (s * .58, 1.12, -1.02), .022, k=GEN, col=DARK); m.rod((s * .605, 1.14, -.78), (s * .60, .62, -.98), .016, k=CHROME, col=STEEL, me=.7, seg=6)
    m.box((0, .56, 0), (.66, .06, .06), GEN, DARK, b=.012); m.box((0, .485, -2.70), (.055, .035, .36), b=.01, **KP); m.box((0, .47, -3.02), (.05, .018, .085), GEN, DARK, b=.008); m.lathe([(-.018, .022), (-.018, .05), (.018, .05), (.018, .022)], (0, .47, -3.05), GEN, STEEL, [14, 8, 5][l]) if False else None
    m.tube([(0, .455, -3.05), (0, .49, -3.05)], .055, GEN, DARK, seg=[16, 9, 5][l])
    # belts behind the front opening, the rollers they run over, the net box above, the starter roller low down
    belts(m, 256, 352, 1, RC + .01)
    for a, r, col in ((252, .055, STEEL), (282, .050, DARK), (308, .050, DARK), (332, .055, DARK), (352, .060, DARK)): z, y = ring(a, a, 1, RC + .075)[0]; m.tube([(-.64, y, z), (.64, y, z)], r, GEN, col, seg=[12, 7, 4][l], me=.3, ro=.5)
    m.part = 2; c = V(0, .67, -.50); m.tube([c - V(.62, 0, 0), c + V(.62, 0, 0)], .085, GEN, DARK, seg=[14, 8, 5][l], me=.3)
    if l < 2:
        for q in range(6): a = q * pi / 3; d = V(0, math.cos(a), math.sin(a)); m.box(c + d * .092, (.60, .013, .009), GEN, STEEL, rot=np.stack([V(1, 0, 0), d, np.cross(V(1, 0, 0), d)], 1), me=.4)
    m.part = 0
    net = [(-1.30, 1.72), (-.98, 1.62), (-.90, 2.08), (-1.02, 2.22), (-1.24, 2.20), (-1.34, 2.08)]; plate(m, net, -.66, .66, .03, **KP); m.box((0, 1.92, -1.335), (.42, .012, .012), GEN, BLACK, b=.005)
    if l < 2:
        m.quad([(-.56, 1.80, -1.326), (.56, 1.80, -1.326), (.56, 1.83, -1.330), (-.56, 1.83, -1.330)], GEN, (.60, .60, .57), n=(0, 0, -1)); label(m, .661, -1.22, 1.92, .08, .10)
    # gear box, its shaft to the left side, the shield over the coupling
    m.box((0, .98, -1.18), (.15, .15, .14), GEN, DARK, b=.03); m.tube([(-.70, .98, -1.14), (0, .98, -1.14)], .038, GEN, DARK, seg=[10, 6, 4][l]); m.tube([(0, .98, -1.32), (0, .98, -1.50)], [.085, .095], GEN, BLACK, seg=[16, 9, 5][l]); m.box((0, .80, -1.18), (.30, .03, .10), b=.01, **KP)
    for s in (-1, 1): m.box((s * .46, .82, -1.18), (.20, .025, .04), b=.008, **KP)
    # jack on the left leg, standing beside the tongue; hoses with their loops; the box with the monitor's cable
    m.tube([(-.30, .16, -2.02), (-.30, .82, -2.02)], .036, GEN, DARK, seg=[10, 6, 4][l]); m.tube([(-.30, .02, -2.02), (-.30, .20, -2.02)], .026, GEN, STEEL, seg=[8, 5, 4][l], me=.5); m.box((-.30, .012, -2.02), (.09, .010, .09), GEN, STEEL, b=.004); m.box((-.24, .60, -2.02), (.07, .05, .04), GEN, DARK, b=.01)
    if l < 2:
        m.rod((-.30, .84, -2.02), (-.12, .84, -2.02), .010, k=GEN, col=STEEL, seg=6); m.rod((-.12, .80, -2.02), (-.12, .92, -2.02), .012, k=GEN, col=BLACK, seg=6)
        for k, dx in enumerate((-.03, .0, .03)): m.tube([(.10 + dx, 1.00, -1.16), (.13 + dx, .86, -1.55), (.09 + dx, .68, -2.2), (.05 + dx, .72, -2.75), (.03 + dx, .98, -3.05)], .011, GEN, BLACK, seg=5, round_=.12)
        rail(m, [(.09, .50, -2.62), (.09, .95, -2.62), (-.09, .95, -2.62), (-.09, .50, -2.62)], .010, DARK, GEN)
    for i, s in ((3, -1), (4, 1)): tyre(m, i, s * 1.10, .56, .42, .235)
    if l < 2:
        for s in (-1, 1): m.box((s * .851, 1.30, -.72), (.003, .022, .05), GEN, (.55, .22, .02), ro=.3)
    # a scale with a pointer on the front of the shield: how thick the bale is. Six marks
    if l == 0:
        m.box((-.52, 1.52, -1.06), (.012, .16, .035), GEN, (.70, .70, .66), b=.004)
        for q in range(6): m.box((-.52, 1.40 + q * .048, -1.0965), (.013, .004, .002), GEN, BLACK)
    return m
def bgate(l):                                                                   # drawn in the frame of the baler, moved to its hinge at the end
    m = Mesh(l); m.flip = False; n = [13, 8, 5][l]; o = PIVOT
    side_ = [(-.10, 2.44), *ring(6, 128, n, RC + .14), (.46, .60), (.37, .60), (.385, .80), (.185, 1.62)]
    for s in (-1, 1):
        plate(m, side_, s * .64, s * .675, .012, **KP); G = ring(18, 118, n, RC + .06)                 # a rib pressed along the edge, and one across
        m.tube([(s * .685, y, z) for z, y in G], .022, k=PAINT, col=RED, seg=[7, 4, 3][l], ro=.45) if l < 2 else None
        if l < 2: m.box((s * .682, 1.30, .50), (.018, .035, .27), b=.01, **KP); label(m, s * .7015, .40, 1.62, .09, .115); m.box((s * .70, .74, .47), (.03, .05, .04), GEN, DARK, b=.01); plate(m, [(.22, 1.70), (.60, 1.70), (.56, 1.80), (.20, 1.80)], s * .675, s * .678, k=GEN, col=(.60, .60, .57))
        m.tube([(s * .60, 2.40, -.12), (s * .72, 2.40, -.12)], .06, GEN, DARK, seg=[14, 8, 5][l])
    belts(m, 8, 122, 1, RC + .01)
    for a, r in ((8, .055), (34, .045), (60, .045), (86, .045), (108, .045), (124, .055)): z, y = ring(a, a, 1, RC + .075)[0]; m.tube([(-.64, y, z), (.64, y, z)], r, GEN, STEEL if a in (60, 108) else DARK, seg=[12, 7, 4][l], me=.3, ro=.5)
    for a in (22, 73, 97): z, y = ring(a, a, 1, RC + .13)[0]; m.box((0, y, z), (.66, .045, .03), b=.01, **KP)                        # cross members
    z, y = ring(73, 73, 1, RC + .165)[0]; triangle(m, (0, y + .10, z + .01), .30)
    if l < 2:
        for s in (-1, 1): z, y = ring(97, 97, 1, RC + .165)[0]; m.box((s * .54, y, z), (.05, .025, .006), GEN, (.45, .012, .010), ro=.3)
        rail(m, [(-.40, C[0] + .10, C[1] + RC + .15), (-.40, C[0] + .02, C[1] + RC + .23), (.40, C[0] + .02, C[1] + RC + .23), (.40, C[0] + .10, C[1] + RC + .15)], .013, BLACK, GEN)
    m.T = [(p - o, *q) for p, *q in m.T]; return m
def bpick(l):
    m = Mesh(l); m.flip = False; o = PICK; X = .93; c = REEL_; n = [11, 7, 4][l]; r1 = .185; B = 17 if l == 0 else 9 if l == 1 else 1; W = 2 * X / B
    cs = lambda a, r: V(0, c[1] + r * math.cos(math.radians(a)), c[2] + r * math.sin(math.radians(a))); P = [V(0, .60, -.72), V(0, .555, -.98), *[cs(a, r1) for a in np.linspace(-8, -172, n)], V(0, .16, -1.02), V(0, .30, -.78)]      # the bands between the tines run from the mouth of the chamber over the top and round the front
    for q in range(B): x0, x1 = -X + q * W + (.022 if l < 2 else 0), -X + (q + 1) * W - (.022 if l < 2 else 0); m.grid(np.array([[p + V(x0, 0, 0), p + V(x1, 0, 0)] for p in P]), GEN, (.34, .34, .33), out=np.array([c + V(0, -.02, .16)] * len(P)), me=.3, ro=.45)
    for s in (-1, 1):
        plate(m, [(-1.40, .32), (-1.32, .16), (-1.10, .10), (-.80, .24), (-.70, .56), (-.74, .80), (-.92, .80), (-1.10, .58), (-1.32, .50)], s * X, s * (X + .035), .008, **KP)
        # the wheel that carries it
        g = V(s * 1.12, .165, -.92); m.lathe([(-.05, .08), (-.055, .15), (0, .165), (.055, .15), (.05, .08)], g, TYRE, RUBBER, [18, 10, 6][l], ro=.9); m.lathe([(.045, .09), (.03, .05), (.03, .002)], g, GEN, CREAM, [14, 8, 5][l]); m.lathe([(-.045, .09), (-.03, .05), (-.03, .002)], g, GEN, CREAM, [14, 8, 5][l]); m.rod(g - V(s * .15, 0, 0), g, .018, k=GEN, col=DARK); m.box(g + V(-s * .13, .13, .04), (.012, .16, .03), GEN, DARK, b=.004)
        if l < 2: m.box((s * (X + .037), .34, -1.10), (.003, .03, .05), GEN, (.55, .22, .02), ro=.3)
        m.box((s * .70, .72, -.84), (.24, .035, .035), b=.01, **KP)
        sheet(m, [(s * X, .22, -.98), (s * .63, .30, -.72), (s * .63, .66, -.70), (s * X, .56, -.98)], GEN, (.30, .30, .29), me=.3)
    # the guard that holds the hay down in the wind: a tube with bent rods
    m.tube([(-X, .66, -1.24), (X, .66, -1.24)], .024, k=PAINT, col=RED, seg=[8, 5, 3][l], ro=.45)
    for s in (-1, 1): m.rod((s * X, .66, -1.24), (s * X, .74, -.90), .018, **KP)
    if l < 2:
        for x in np.linspace(-X + .06, X - .06, 13 if l == 0 else 7): m.tube([(x, .66, -1.24), (x, .60, -1.44), (x, .50, -1.36), (x, .60, -.92)], .008, GEN, STEEL, seg=[5, 3][l], round_=.06, me=.5)
    m.part = 1; m.tube([c - V(X - .02, 0, 0), c + V(X - .02, 0, 0)], .045, GEN, DARK, seg=[8, 5, 3][l])
    for b in range(4):
        a = b * pi / 2; d = V(0, math.cos(a), math.sin(a)); t = V(0, -math.sin(a), math.cos(a)); m.rod(c + d * .135 - V(X - .03, 0, 0), c + d * .135 + V(X - .03, 0, 0), .014, k=GEN, col=DARK, seg=[6, 4, 3][l])
        if l < 2:
            for q in range(1, B): x = -X + q * W; m.tube([c + V(x, 0, 0) + d * .135, c + V(x, 0, 0) + d * .22 + t * .008, c + V(x, 0, 0) + d * RT_ + t * .035], .0055 if l == 0 else .008, GEN, (.40, .40, .39), seg=[4, 3][l], me=.5, cap=False)
    m.part = 0; m.T = [(p - o, *q) for p, *q in m.T]; return m
def bram(l): m = Mesh(l); m.flip = False; g = [12, 7, 4][l]; m.tube([(0, 0, 0), (0, 0, -.62)], .036, GEN, DARK, seg=g, ro=.45); m.tube([(0, 0, -.60), (0, 0, -1)], .019, CHROME, STEEL, seg=g, me=.9, ro=.2); m.tube([(-.03, 0, 0), (.03, 0, 0)], .034, GEN, DARK, seg=g); m.tube([(-.03, 0, -1), (.03, 0, -1)], .030, GEN, DARK, seg=g); return m
def bshaft(l):
    m = Mesh(l); m.flip = False; g = [18, 10, 5][l]; m.tube([(0, 0, 0), (0, 0, -.08), (0, 0, -.50), (0, 0, -.52)], [.075, .062, .050, .044], GEN, BLACK, seg=g, ro=.5); m.tube([(0, 0, -.48), (0, 0, -.92), (0, 0, -1)], [.040, .040, .070], GEN, BLACK, seg=g, ro=.5)
    if l == 0: m.quad([(-.018, .0525, -.30), (.018, .0525, -.30), (.018, .0540, -.20), (-.018, .0540, -.20)], GEN, (.75, .42, .02), n=(0, 1, 0))
    return m
PARTS = {
    # gear: what it stands on in physics.js, the last two its wheels, the first two a prop under the tongue's root for when it is not hitched
    'baler': (baler, H(wheels=[[0, C[0], C[1], .8, 1.2], [.001, .67, -.50, .09, 1.2], [-1.10, .56, 0, .56, .42], [1.10, .56, 0, .56, .42]], gear=[[-.45, .30, -1.0, .30, .2], [.45, .30, -1.0, .30, .2], [-1.10, .56, 0, .56, .42], [1.10, .56, 0, .56, .42]], ground=[1.05, -1.3, .9], lo=[-1.32, 0., -1.36], hi=[1.32, 2.50, .96], pivot=PIVOT.tolist(), pick=PICK.tolist(), eye_=EYE_B.tolist(), cham=[C[0], C[1]], shaft=[0, .98, -1.50], ram=[.735, 1.02, .12], horn=[.735, 1.98 - PIVOT[1], .42 - PIVOT[2]], lamp=dict(h=[], t=[[s * 1.0, 1.42, .21, .06] for s in (-1, 1)], r=[]))),
    'bgate': (bgate, H(wheels=[[0, C[0] - PIVOT[1], C[1] - PIVOT[2], .8, 1.2]], ground=[.7, -.1, 1])), 'bpick': (bpick, H(wheels=[[0, REEL_[1] - PICK[1], REEL_[2] - PICK[2], RT_, 1.8]], ground=[1, -.6, .1])),
    'bram': (bram, H(wheels=[], ground=[.1, -1, 0])), 'bshaft': (bshaft, H(wheels=[], ground=[.1, -1, 0])),
}
if __name__ == '__main__':
    for n in sys.argv[1:] or PARTS: write(n, *PARTS[n])
