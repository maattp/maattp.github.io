"""A farm tractor of the 1990s with a cab and driven front wheels, about 120 hp, modelled here from scratch: python build_tractor.py -> apps/hanover/cars/tractor.bin
No maker's name or emblem is on it.  Tools come from build_combine.py and build_fj.py.
Frame: nose -z, x right, y up, metres, origin on the ground midway between the axles.  PIN is the hole in the drawbar, which haul.js reads from the file's header."""
from build_combine import *
ZF_, ZR_, RF_, RR_, WF_, WR_, XF_, XR_ = -1.32, 1.32, .64, .90, .37, .49, .88, .925
PIN, EYE_T = [0, .47, 2.42], [0, 2.12, .66]
DK = dict(k=GEN, col=DARK, ro=.7); BK = dict(k=GEN, col=BLACK, ro=.6); PT = dict(k=PAINT, col=GREEN, ro=.38)
def hood(m):
    l = m.l; S = [(-2.46, 1.24, .27, .20, 5), (-2.44, 1.25, .325, .265, 5), (-2.36, 1.27, .36, .315, 5), (-2.10, 1.295, .375, .35, 5), (-1.40, 1.335, .385, .395, 5), (-.70, 1.375, .395, .435, 5), (-.36, 1.395, .40, .455, 5)]; m.loft(S, n=[45, 25, 13][l], **PT)
    m.box((0, 1.245, -2.462), (.285, .205, .012), GEN, BLACK, b=.01, ro=.7)                       # the grille in front, two lamps in it
    if l == 0:
        for q in np.linspace(1.10, 1.40, 11): m.box((0, q, -2.476), (.275, .005, .004), GEN, (.035, .036, .036))
    for s in (-1, 1):
        lampbox(m, (s * .175, 1.345, -2.486), (0, 0, -1), .085, .05)
        m.box((s * .383, 1.28, -1.72), (.010, .20, .50), GEN, BLACK, b=.006, ro=.75)              # the screens at the sides, a yellow stripe over them
        m.box((s * .392, 1.565, -1.20), (.006, .022, .80), GEN, YEL, b=.003, ro=.4)
        if l == 0:
            for q in np.linspace(-2.17, -1.27, 26): m.box((s * .394, 1.28, q), (.003, .185, .006), GEN, (.045, .046, .046), ro=.7)
    m.box((0, .80, -1.20), (.21, .22, 1.02), b=.04, **DK); m.box((0, .78, -.65), (.25, .30, .30), b=.05, **DK)
    if l < 2:
        for s in (-1, 1): m.tube([(s * .24, .92, -1.55), (s * .30, 1.02, -1.0), (s * .28, 1.02, -.5)], .05, GEN, (.05, .05, .052), ro=.6)
        m.tube([(.26, .86, -1.35), (.26, 1.02, -1.35)], .052, GEN, (.45, .45, .44), seg=10, ro=.4); m.box((-.27, .74, -1.20), (.05, .10, .13), GEN, (.10, .10, .10), b=.02)
    for i in range(8): x = (i - 3.5) * .082; m.box((x, .79, -2.56), (.037, .205, .15), GEN, DGREEN, b=.03, ro=.55)          # suitcase weights
    m.box((0, .80, -2.30), (.26, .12, .16), GEN, DGREEN, b=.03, ro=.6)
    # exhaust at the right corner of the cab, air intake at the left
    m.tube([(.475, 1.30, -.60), (.475, 1.70, -.60)], .045, **{**BK, 'k': GEN}); m.tube([(.475, 1.68, -.60), (.475, 1.74, -.60), (.475, 2.28, -.60), (.475, 2.34, -.60)], [.05, .078, .078, .05], GEN, (.040, .040, .041), seg=[18, 9, 5][l], ro=.55); m.tube([(.475, 2.32, -.60), (.475, 2.84, -.60), (.475, 2.98, -.55)], .036, GEN, (.30, .29, .28), seg=[14, 7, 4][l], me=.7, ro=.4, round_=.10)
    m.rod((.36, 1.34, -.60), (.475, 1.34, -.60), .05, **BK)
def axles(m):
    l = m.l; m.box((0, RF_ - .02, ZF_), (.60, .085, .10), b=.03, **DK); m.box((0, RF_ + .06, ZF_), (.16, .16, .20), b=.04, **DK)
    for s in (-1, 1): m.tube([(s * .60, RF_ - .16, ZF_), (s * .60, RF_ + .17, ZF_)], .075, GEN, DGREEN, seg=[14, 8, 5][l]); m.rod((s * .60, RF_, ZF_), (s * .74, RF_, ZF_), .10, k=GEN, col=DGREEN, seg=[16, 8, 5][l])
    if l < 2: m.rod((-.52, RF_ + .02, ZF_ + .17), (.52, RF_ + .02, ZF_ + .17), .020, k=CHROME, col=STEEL, me=.7, ro=.3); m.rod((0, RF_, ZF_ + .1), (0, .72, .3), .05, **DK)
    m.box((0, .86, .55), (.25, .27, .98), GEN, DGREEN, b=.05, ro=.6); m.box((0, .93, 1.36), (.27, .30, .32), GEN, DGREEN, b=.06, ro=.6); m.rod((-.72, RR_, ZR_), (.72, RR_, ZR_), .125, k=GEN, col=DGREEN, seg=[18, 9, 6][l])
    for i, (x, z, R, w, rr, n) in enumerate(((-XF_, ZF_, RF_, WF_, .37, 20), (XF_, ZF_, RF_, WF_, .37, 20), (-XR_, ZR_, RR_, WR_, .50, 23), (XR_, ZR_, RR_, WR_, .50, 23))): tractor_tyre(m, i, x, z, R, w, rr, n)
CYL, CYH = 1.16, 2.60; CW = lambda y: .69 + .10 * (y - CYL) / (CYH - CYL); CF = lambda y: -.33 - .07 * (y - CYL) / (CYH - CYL); CR = lambda y: 1.22 + .10 * (y - CYL) / (CYH - CYL)
def cab(m):
    l = m.l; P = lambda x, y, f: V(x * CW(y), y, CF(y) + (CR(y) - CF(y)) * f); g = dict(k=GLASS, col=(.02, .025, .025), ro=.05); r = .030
    m.box((0, 1.10, .45), (.68, .06, .80), GEN, BLACK, b=.02, ro=.8)
    # posts: at the corners, one behind the door
    for s in (-1, 1):
        for f, a in ((0, 1.16), (.60, 1.16), (1, 1.16)): m.tube([P(s, a, f), P(s, CYH, f)], [r, r * 1.05], **BK)
        for f0, f1 in ((0, .60), (.60, 1)):
            y0 = 1.22 if f0 == 0 else 1.86; q = [P(s, y0, f0), P(s, y0, f1), P(s, CYH, f1), P(s, CYH, f0)]
            if l < 2: m.quad(q, n=(s, 0, 0), **g); m.rod(q[0], q[1], .018, **BK); 
            else: m.quad(q, k=GEN, col=(.03, .038, .04), n=(s, 0, 0), ro=.1)
            if f0: m.quad([P(s, 1.16, f0), P(s, 1.16, f1), P(s, y0, f1), P(s, y0, f0)], GEN, (.055, .055, .056), n=(s, 0, 0), ro=.8); m.quad([P(s * .985, 1.16, f0), P(s * .985, 1.16, f1), P(s * .985, y0, f1), P(s * .985, y0, f0)], GEN, (.055, .055, .056), n=(-s, 0, 0), ro=.8)
        if l == 0: m.rod(P(s * 1.03, 1.70, .54), P(s * 1.03, 1.86, .54), .012, **BK)
    for f, n, yb in ((0, -1, 1.36), (1, 1, 1.62)):
        q = [P(-1, yb, f), P(1, yb, f), P(1, CYH, f), P(-1, CYH, f)]
        if l < 2: m.quad(q, n=(0, 0, n), **g); m.rod(q[0], q[1], .020, **BK)
        else: m.quad(q, k=GEN, col=(.03, .038, .04), n=(0, 0, n), ro=.1)
        for d in (0, 1): w = [P(-1, 1.06, f), P(1, 1.06, f), P(1, yb, f), P(-1, yb, f)]; m.quad([p + V(0, 0, -n * .03 * d) for p in w], k=GEN, col=(.045, .046, .047), n=(0, 0, n * (1 - 2 * d)), ro=.8)
    # the roof: a dark band with the work lamps, a cap over it
    N = [41, 21, 11][l]; a = np.linspace(-pi, pi, N); f = lambda t, p: np.sign(t) * np.abs(t) ** (2 / p); ring = lambda y, w, z0, z1, p=5: np.stack([w * f(np.sin(a), p), np.full(N, y), (z0 + z1) / 2 - (z1 - z0) / 2 * f(np.cos(a), p)], 1); c = np.tile(V(0, 2.7, .45), (4, 1))
    m.grid(np.array([ring(2.575, .80, -.46, 1.36), ring(2.62, .85, -.55, 1.42), ring(2.68, .86, -.56, 1.43), ring(2.70, .85, -.55, 1.42)]), GEN, BLACK, out=c, closed=True, ro=.6); G = np.array([ring(2.70, .875, -.59, 1.45), ring(2.79, .86, -.57, 1.43), ring(2.83, .78, -.47, 1.34), ring(2.85, .60, -.2, 1.1)]); m.grid(G, PAINT, GREEN, out=c, closed=True, ro=.4); m.fan(G[-1][:-1], V(0, 1, 0), k=PAINT, col=GREEN, ro=.4); m.fan(ring(2.70, .875, -.59, 1.45)[:-1], V(0, -1, 0), k=GEN, col=BLACK); m.fan(ring(2.575, .80, -.46, 1.36)[:-1], V(0, -1, 0), k=GEN, col=(.15, .15, .145), ro=.9)
    for s in (-1, 1):
        if l < 2: lampbox(m, (s * .62, 2.645, -.575), (s * .1, -.12, -1), .075, .036); lampbox(m, (s * .62, 2.645, 1.445), (s * .1, -.15, 1), .070, .034, k=GEN, col=(.55, .55, .53))
        # amber lamps on short arms; mirrors
        m.rod((s * .80, 2.30, -.42), (s * 1.06, 2.32, -.46), .012, **BK); m.box((s * 1.10, 2.32, -.46), (.055, .038, .030), GEN, BLACK, b=.008)
        for d in (-1, 1): m.quad([(s * 1.10 + e * .045, 2.32 + u * .028, -.46 + d * .032) for e, u in ((-1, -1), (1, -1), (1, 1), (-1, 1))], BLINK, ORANGE, n=(0, 0, d), ro=.25)
        if l < 2: e = V(s * 1.10, 2.10, -.40); m.box(e, (.085, .155, .020), GEN, BLACK, b=.015, ro=.5); m.rod((s * 1.08, 2.32, -.44), e + V(0, .12, 0), .010, **BK); q = e + V(0, 0, .022); m.quad([q + V(-.07, -.14, 0), q + V(.07, -.14, 0), q + V(.07, .14, 0), q + V(-.07, .14, 0)], MIRROR, (.5, .5, .5), n=(0, 0, 1), me=1, ro=.03)
    beacon(m, (-.62, 2.80, 1.22), 1)
    if l == 0: m.rod((.70, 2.78, 1.2), (.72, 3.45, 1.28), .004, k=GEN, col=BLACK, seg=4); p = [P(0, 2.55, 0) + V(0, 0, -.02), P(.25, 2.05, 0) + V(0, 0, -.018)]; m.tube(p, .006, GEN, BLACK, seg=5)
def fenders(m):
    l = m.l; n = [19, 10, 6][l]; R = RR_ + .085; t = np.linspace(-1.02, 1.20, n)               # from ahead of the wheel over the top to behind it; 0 is straight up
    for s in (-1, 1):
        pr = [(.66, -.04), (.67, .0), (1.13, .0), (1.175, -.02), (1.18, -.09)]; F = lambda x, d, q: V(s * x, RR_ + (R + d) * math.cos(q), ZR_ + (R + d) * math.sin(q)); G = np.array([[F(x, d, q) for q in t] for x, d in pr]); m.grid(G, out=np.tile(V(0, RR_, ZR_), (len(pr), 1)), **PT)
        H = np.array([[F(x, d - .012, q) for q in t] for x, d in pr]); m.grid(H[:, ::-1], GEN, BLACK, out=np.array([F(.9, .6, 0)] * len(pr)) * 1.0, ro=.9)
        # inner wall down to the axle
        for i in range(n - 1): m.quad([F(.665, 0, t[i]), F(.665, 0, t[i + 1]), V(s * .665, max(1.05, F(.665, -.42, t[i + 1])[1]), F(.665, -.30, t[i + 1])[2]), V(s * .665, max(1.05, F(.665, -.42, t[i])[1]), F(.665, -.30, t[i])[2])], GEN, DGREEN, n=(s, 0, 0), ro=.6)
        c = F(.98, .0, 1.16); 
        m.box(c + V(0, .02, .02), (.13, .075, .025), GEN, BLACK, b=.01); z = c[2] + .048; y = c[1] + .02; X = s * .98
        m.quad([(X - .115, y - .055, z), (X + .005, y - .055, z), (X + .005, y + .055, z), (X - .115, y + .055, z)], TAIL, REDL, n=(0, 0, 1), ro=.2); m.quad([(X + .012, y - .055, z), (X + .115, y - .055, z), (X + .115, y + .055, z), (X + .012, y + .055, z)], BLINK, ORANGE, n=(0, 0, 1), ro=.2)
    # steps and tank on the left, battery box on the right
    m.box((-.47, .74, -.02), (.20, .24, .42), GEN, BLACK, b=.05, ro=.55); m.box((.47, .74, -.02), (.20, .24, .42), GEN, BLACK, b=.05, ro=.55)
    if l < 2:
        for i, (x, y) in enumerate(((-.90, .42), (-.86, .68), (-.82, .94))): m.box((x, y, -.10), (.13, .012, .17), GEN, DARK, b=.005, ro=.8)
        for z in (-.28, .08): sheet(m, [(-1.02, .38, z), (-.98, .38, z), (-.68, 1.14, z), (-.74, 1.14, z)], GEN, BLACK, t=.012)
        rail(m, [(-.80, 1.16, -.42), (-.95, 1.30, -.43), (-.95, 1.95, -.43), (-.82, 2.05, -.43)], .013, BLACK, GEN)
def back(m):                                                                    # drawbar, hitch arms, valves for the hoses, the emblem
    l = m.l; m.box((0, .46, 1.72), (.050, .026, .76), GEN, DARK, b=.006, ro=.6); m.box((0, .545, 2.34), (.045, .014, .12), GEN, DARK, b=.005); m.box((0, .50, 2.25), (.045, .05, .03), GEN, DARK)
    if l < 2: m.rod((0, .36, 2.42), (0, .60, 2.42), .016, k=GEN, col=STEEL, seg=10, me=.6, ro=.4); m.tube([(0, .60, 2.42), (.035, .625, 2.42), (0, .65, 2.42), (-.035, .625, 2.42), (0, .60, 2.42)], .006, GEN, STEEL, seg=5, me=.6)
    m.box((0, .78, 1.80), (.17, .13, .03), GEN, BLACK, b=.02); m.rod((0, .76, 1.70), (0, .76, 1.93), .026, k=GEN, col=STEEL, seg=[12, 6, 4][l], me=.6)
    for s in (-1, 1):
        m.tube([(s * .24, .68, 1.52), (s * .40, .74, 2.18)], .032, GEN, DARK, seg=[8, 5, 4][l]); m.rod((s * .33, 1.24, 1.62), (s * .37, .74, 2.02), .020, k=GEN, col=STEEL, seg=[8, 5, 4][l], me=.4); m.rod((s * .22, 1.24, 1.46), (s * .35, 1.25, 1.68), .035, k=GEN, col=DGREEN, seg=[8, 5, 4][l])
        if l == 0: m.tube([(s * .40, .74, 2.15), (s * .40, .74, 2.21)], .055, GEN, DARK, seg=12)
    m.rod((0, 1.12, 1.62), (0, 1.02, 2.02), .024, k=GEN, col=STEEL, seg=[8, 5, 4][l], me=.4); m.box((0, 1.20, 1.60), (.20, .10, .10), GEN, DGREEN, b=.03)
    if l == 0:
        for i in range(6): m.rod(((i % 3 - 1) * .07 + .30, 1.36 + (i // 3) * .07, 1.40), ((i % 3 - 1) * .07 + .30, 1.36 + (i // 3) * .07, 1.47), .018, k=GEN, col=[(.45, .02, .015), (.02, .06, .35), (.45, .32, .02)][i % 3], seg=8)
    m.box((-.40, 1.46, 1.37), (.03, .06, .03), GEN, BLACK); triangle(m, (-.40, 1.52, 1.40), .29)
def inside(m):
    l = m.l
    if l > 1: return
    fl = 1.165; g = (.075, .075, .074); cl = (.035, .035, .036); m.box((0, fl, .45), (.66, .006, .76), GEN, (.032, .032, .033), ro=.95)
    k = np.eye(3); t = .14; k[1:, 1:] = [[math.cos(t), -math.sin(t)], [math.sin(t), math.cos(t)]]
    m.box((0, fl + .16, .74), (.16, .15, .16), GEN, BLACK, b=.03, ro=.8); m.box((0, 1.47, .72), (.25, .055, .24), GEN, cl, b=.045, ro=.92); m.box((0, 1.80, .985), (.24, .31, .05), GEN, cl, b=.045, rot=k, ro=.92)
    for s in (-1, 1): m.box((s * .29, 1.66, .78), (.035, .022, .17), GEN, BLACK, b=.02, ro=.9)
    m.box((0, 1.36, -.24), (.30, .23, .10), GEN, g, b=.05, ro=.8); m.rod((0, 1.42, -.16), (0, 1.76, .04), .040, **BK)
    # dials on the hump, the wheel
    r = np.eye(3); q = .75; r[1:, 1:] = [[math.cos(q), math.sin(q)], [-math.sin(q), math.cos(q)]]; m.box((0, 1.655, -.19), (.20, .012, .075), GEN, BLACK, b=.01, rot=r, ro=.5)
    if l == 0:
        for x, R in ((-.11, .045), (0, .058), (.11, .045)):
            c = V(x, 1.655, -.19) + r @ V(0, .0135, 0); u = r @ V(0, 1, 0); m.tube([c, c + u * .004], R, GEN, (.60, .60, .57), seg=18); m.tube([c, c + u * .005], R * .92, GEN, (.012, .012, .013), seg=18); e = r @ V(R * .5, 0, -R * .6); m.rod(c + u * .007, c + u * .007 + e, .002, k=GEN, col=(.8, .12, .02), seg=4)
    c = V(0, 1.775, .05); ax = unit(V(0, .866, .5)); X = V(1, 0, 0); Y = np.cross(ax, X); a = np.linspace(0, 2 * pi, [33, 15][l]); m.tube([c + .195 * (math.cos(t) * X + math.sin(t) * Y) for t in a], .0145, GEN, (.020, .020, .021), seg=[8, 4][l], cap=False, ro=.6)
    for t in (pi / 2, pi / 2 + 2.1, pi / 2 - 2.1): m.rod(c - ax * .02, c + .19 * (math.cos(t) * X + math.sin(t) * Y), .010, k=GEN, col=BLACK, seg=5)
    m.box((.47, 1.50, .72), (.13, .17, .42), GEN, g, b=.04, ro=.8); m.box((-.53, 1.36, .82), (.09, .16, .34), GEN, g, b=.04, ro=.8)                  # console with the levers on the right
    for i, (z, cc) in enumerate(((.42, (.55, .27, .01)), (.52, (.02, .02, .02)), (.64, (.02, .02, .02)), (.72, (.02, .02, .02)), (.80, (.02, .02, .02)))): p = V(.44, 1.67, z); m.rod(p, p + V(0, .13, -.02), .007, k=GEN, col=STEEL, seg=5, me=.5); m.box(p + V(0, .15, -.023), (.016, .024, .016), GEN, cc, b=.01, ro=.5)
    for x in (-.17, .16, .24): m.box((x, fl + .10, -.17), (.036, .008, .05), GEN, BLACK, b=.004, rot=k)
def tractor(l):
    m = Mesh(l); m.flip = False
    for f in (hood, axles, cab, fenders, back, inside): f(m); m.part = 0
    return m
HEAD_ = H(wheels=[[-XF_, RF_, ZF_, RF_, WF_], [XF_, RF_, ZF_, RF_, WF_], [-XR_, RR_, ZR_, RR_, WR_], [XR_, RR_, ZR_, RR_, WR_]], ground=[1.18, -2.7, 2.4], lo=[-1.18, 0., -2.72], hi=[1.18, 2.86, 2.30], eye=EYE_T, look=.16, pin=PIN, lamp=dict(h=[[s * .175, 1.345, -2.49, .07] for s in (-1, 1)], t=[[s * .93, 1.31, 2.25, .06] for s in (-1, 1)], r=[]))
if __name__ == '__main__': write('tractor', tractor, HEAD_)
