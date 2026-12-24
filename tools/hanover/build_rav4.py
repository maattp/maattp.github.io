"""A 2013 Toyota RAV4 XLE (North America, fourth generation) -> apps/hanover/cars/rav4.bin.   build_rav4.py [outdir]
Made with the machinery of build_corolla.py (one smooth function for the skin, cut along outlines); here are the shape, the outlines and the parts of this car.
The outlines were read off four studio photographs whose cameras were solved together with 34 points of a mirror-symmetric car (1.9 pixels off on average), scaled by the published wheelbase.
Frame: metres, nose at -z, x right, origin on the ground midway between the axles."""
import sys, os, math, json, gzip, numpy as np, shapely, shapely.affinity, shapely.geometry as sg
import build_corolla as C
from build_corolla import curve
from build_corolla import cs, pc, sm, smax, smin, step, bell, line, unit, Shape, Mesh, GEN, PAINT, CHROME, GLASS, HEAD, TAIL, BLINK, TYRE, ALLOY, LENS, PLATE, MIRROR, DISC, REV, V3, APP, l2s, mo, both, CHR, polar, disc, twin, flat
pi = math.pi; ZW, RT = 1.33, .362
# ---- the lines of the car
ROOF = sm(1e-4, (-1.45, .95), (-1.3, 1.030), (-1.18, 1.098), (-1.06, 1.168), (-.867, 1.293), (-.673, 1.406), (-.5, 1.491), (-.327, 1.561), (-.10, 1.620), (.2, 1.642), (.6, 1.650), (1.0, 1.644), (1.4, 1.620), (1.7, 1.590), (1.9, 1.565), (2.2, 1.525))
DECK = sm(1e-4, (-2.35, .82), (-2.2, .905), (-2.10, .955), (-2.0, 1.000), (-1.896, 1.036), (-1.794, 1.068), (-1.59, 1.112), (-1.385, 1.145), (-1.159, 1.172), (-.95, 1.185), (-.6, 1.17), (0., 1.18), (.6, 1.21), (1.2, 1.25), (1.7, 1.250), (1.95, 1.222), (2.15, 1.196), (2.35, 1.165))
NOSE = sm(2e-6, (.20, -1.95), (.278, -2.060), (.321, -2.140), (.363, -2.190), (.427, -2.232), (.50, -2.251), (.60, -2.251), (.691, -2.228), (.744, -2.203), (.80, -2.175), (.86, -2.155), (.93, -2.125), (1.0, -2.085))
BACK = sm(4e-7, (.25, 2.12), (.33, 2.200), (.40, 2.265), (.46, 2.293), (.54, 2.300), (.60, 2.286), (.65, 2.265), (.72, 2.262), (.86, 2.266), (.98, 2.264), (1.08, 2.256), (1.14, 2.243), (1.18, 2.226), (1.25, 2.19))
PANE = sm(1e-6, (1.0, 2.195), (1.205, 2.092), (1.35, 2.012), (1.50, 1.926), (1.60, 1.868), (1.75, 1.78))                     # the rear window
HALF = cs((-2.3, .800), (-1.95, .848), (-1.6, .872), (-1.2, .884), (-.5, .886), (.2, .888), (.9, .890), (1.4, .888), (1.73, .876), (1.9, .860), (2.1, .832), (2.3, .795))
SIDE = sm(2e-7, (.12, .11), (.20, .075), (.27, .045), (.34, .028), (.44, .026), (.54, .018), (.64, .006), (.74, 0), (.84, .001), (.92, .008), (.99, .024), (1.05, .047), (1.10, .070), (1.163, .098), (1.25, .140), (1.35, .19))
BASE = pc((-2.4, .40), (-2.15, .315), (-1.8, .275), (-.9, .285), (.85, .300), (1.75, .310), (2.0, .345), (2.15, .385), (2.3, .455))
CROWN = lambda z: .035 + .120 * step(-1.0, -2.0, z)
GLASSW = cs((-1.3, .800), (-.9, .794), (-.4, .788), (.2, .788), (1.0, .784), (1.3, .778), (1.6, .766), (1.9, .742), (2.3, .70))
def body0(P):
    x, y, z = np.abs(P[..., 0]), P[..., 1], P[..., 2]; x2 = x * x
    rf, rr = np.hypot(z + ZW - .008, y - .345), np.hypot(z - ZW + .012, y - .350)
    flare = .024 * bell((rf - .47) / .13) * step(.15, .5, y) + .024 * bell((rr - .475) / .13) * step(.15, .5, y)
    side = x - (HALF(z) - SIDE(y - .03 * z * step(.7, 1.0, y)) + flare)
    top = (y - (DECK(z) - CROWN(z) * x2 - .06 * step(-1.0, -2.0, z) * x2 * x2 * x2)) * .95
    front = (NOSE(y) + .36 * x2 + .55 * x2 ** 3 - z) * .92; back = z - (BACK(y) - .17 * x2 - .53 * x2 * x2); pane = (z - (PANE(y) - .34 * x2 - .10 * x2 * x2)) * .87
    low = smax(side, top, .05 + .03 * step(-.8, -1.2, z)); low = smax(low, front, .055 + .07 * step(.55, .85, x)); low = smax(low, back, .055 + .02 * step(.5, .8, x) - .030 * step(1.05, 1.18, y) * step(.75, .55, x)); low = smax(low, BASE(z) - y, .03)
    k = .05 * step(-.45, -1.0, z); zz = z - k * x2; roof = (y - (ROOF(zz) - .075 * x2 - .16 * x2 * x2)) * .86
    d = smax(y - 1.18, 0 * y, .02); w = GLASSW(z) - .27 * d - .60 * d * d; wall = (x - w) * .92
    cab = smax(smax(roof, wall, .045), pane, .040); cab = smax(cab, 1.05 - y, .05)
    return smin(low, cab, .012 + .02 * step(-.75, -1.0, z) + .016 * step(1.80, 1.95, z))
RIDGE = pc((-2.05, .30), (-1.8, .42), (-1.5, .50), (-1.1, .56))            # the raised middle of the bonnet, by z
def body(P):
    x, y, z = np.abs(P[..., 0]), P[..., 1], P[..., 2]
    return body0(P) - np.where((z < -1.0) & (y > .85), .012 * step(.035, -.012, x - RIDGE(z)) * step(-2.05, -1.80, z) * step(-1.05, -1.2, z), 0)
C.body = body
for f in (C.cast, C.decal, C.word): f.__defaults__ = tuple(body if q is not None and getattr(q, '__name__', '') == 'body' else q for q in f.__defaults__)
proud, cast, decal, onto, normal = C.proud, C.cast, C.decal, C.onto, C.normal

# ---- outlines
class Sh(Shape):
    def ok(s, P):
        x, y, z = P[..., 0], P[..., 1], P[..., 2]; return dict(side=x > .40, front=z < -1.55, rear=z > 1.6, top=y > 1.0, lampf=(z < -1.45) & (x > .3), lampr=(z > 1.55) & (x > .2))[s.view]
a_ = lambda *p: [((x + z) * .7071, y) for x, y, z in p]; b_ = lambda *p: [((x - z) * .7071, y) for x, y, z in p]; o = 1.2; S = {}
def ring(z0, y0, pts): return [(pts[0][0], -.1), None, *pts, None, (pts[-1][0], -.1), None]
AF = [(-1.741, .300), (-1.727, .471), (-1.688, .588), (-1.611, .708), (-1.510, .786), (-1.382, .824), (-1.262, .824), (-1.134, .776), (-1.019, .678), (-.943, .542), (-.909, .426), (-.900, .300)]
AR = [(.883, .300), (.903, .490), (.972, .635), (1.075, .745), (1.209, .815), (1.342, .830), (1.488, .782), (1.609, .673), (1.689, .544), (1.732, .400), (1.745, .300)]
S['archF'] = Sh(ring(0, 0, AF), 'side'); S['archR'] = Sh(ring(0, 0, AR), 'side')
S['arcF'] = Sh(ring(0, 0, [(-1.80, .300), (-1.777, .446), (-1.728, .588), (-1.651, .714), (-1.555, .806), (-1.441, .860), (-1.326, .876), (-1.211, .862), (-1.096, .810), (-.982, .706), (-.886, .560), (-.829, .429), (-.805, .300)]), 'side')
S['arcR'] = Sh(ring(0, 0, [(.830, .300), (.840, .479), (.895, .620), (.994, .748), (1.113, .842), (1.232, .888), (1.352, .898), (1.472, .876), (1.592, .802), (1.700, .700), (1.76, .60), (1.80, .45), (1.81, .30)]), 'side')
S['ws'] = Sh([(-o, -.455), (0, -.455), (.3, -.440), (.48, -.410), (.583, -.375), None, (.632, -.62), (.672, -.82), (.700, -.985), None, (.60, -1.065), (.40, -1.115), (.2, -1.140), (0, -1.150), (-o, -1.150), None], 'top', .02)
S['wsG'] = Sh([(-o, -.500), (0, -.500), (.3, -.485), (.46, -.458), (.545, -.425), None, (.590, -.63), (.628, -.82), (.650, -.945), None, (.56, -1.000), (.38, -1.045), (.2, -1.065), (0, -1.072), (-o, -1.072), None], 'top', .035)
S['bl'] = Sh([(-o, 1.206), (0, 1.206), (.30, 1.207), (.50, 1.213), (.655, 1.226), None, (.640, 1.32), (.617, 1.42), (.592, 1.51), (.575, 1.565), None, (.3, 1.60), (0, 1.60), (-o, 1.60), None], 'rear', .012)
S['blG'] = Sh([(-o, 1.232), (0, 1.232), (.30, 1.234), (.48, 1.241), (.595, 1.254), None, (.580, 1.33), (.560, 1.42), (.540, 1.485), None, (.3, 1.500), (0, 1.505), (-o, 1.505), None], 'rear', .035)
S['dlo'] = Sh([(-.945, 1.076), None, (-.930, 1.100), (-.846, 1.172), (-.655, 1.314), (-.457, 1.434), (-.258, 1.515), (-.10, 1.552), (.052, 1.574), (.208, 1.590), (.451, 1.600), (.776, 1.592), (1.138, 1.566), (1.392, 1.536), (1.560, 1.503), None, (1.592, 1.488), (1.570, 1.455), None, (1.480, 1.349), (1.425, 1.316), (1.360, 1.294), (1.231, 1.271), (.959, 1.245), (.555, 1.216), (.221, 1.187), (.043, 1.167), (-.360, 1.135), (-.655, 1.110), None], 'side', .010)
S['gA'] = Sh([(-.590, 1.133), (-.592, 1.240), None, (-.560, 1.285), (-.438, 1.368), (-.198, 1.472), (.052, 1.520), (.165, 1.532), None, (.140, 1.36), (.106, 1.192), None, (-.250, 1.160), None], 'side', .010)
S['gB'] = Sh([(.307, 1.212), (.328, 1.40), (.352, 1.555), None, (.55, 1.562), (.80, 1.553), (1.012, 1.536), None, (.996, 1.40), (.980, 1.264), None, (.65, 1.238), None], 'side', .008)
S['gC'] = Sh([(1.002, 1.266), (1.018, 1.40), (1.034, 1.534), None, (1.088, 1.528), None, (1.140, 1.40), (1.186, 1.280), None], 'side', .006)
S['gQ'] = Sh([(1.243, 1.290), (1.200, 1.41), (1.158, 1.535), None, (1.392, 1.512), (1.555, 1.478), None, (1.470, 1.378), (1.415, 1.336), (1.355, 1.312), None], 'side', .010)
B1 = [(.286, 1.62), (.284, 1.594), (.263, 1.416), (.225, 1.187), (.184, .982), (.180, .850), (.183, .728), (.203, .447), (.212, .28)]
C1 = [(1.130, 1.62), (1.138, 1.572), (1.185, 1.416), (1.231, 1.271), (1.258, 1.175), (1.266, 1.100), (1.261, 1.030), (1.247, .890)]
S['dF'] = Sh([(-.800, .28), (-.816, .426), (-.830, .498), (-.872, .674), (-.890, .849), (-.876, .985), (-.850, 1.070), (-.838, 1.130), None, (-.846, 1.186), (-.655, 1.332), (-.457, 1.452), (-.258, 1.532), (-.10, 1.570), (.052, 1.592), (.285, 1.614), None, *B1[2:], None], 'side')
S['dR'] = Sh([*B1[::-1][:-2], None, (.285, 1.614), (.451, 1.618), (.776, 1.610), (1.134, 1.585), None, *C1[2:], None, (1.247, .800), None, (1.10, .800), (.95, .70), (.88, .56), (.838, .46), (.832, .28), None], 'side')
S['fuel'] = Sh(None, 'side', raw=sg.Point(1.538, 1.071).buffer(.083, 24))
S['lamp'] = Sh(a_((.346, .812, -2.118), (.390, .872, -2.080), (.447, .957, -2.006)) + [None] + a_((.601, .981, -1.915), (.700, .993, -1.830), (.770, 1.001, -1.745), (.806, 1.000, -1.655)) + [None] + a_((.812, .968, -1.672), (.806, .925, -1.735), (.795, .890, -1.795), (.765, .862, -1.845), (.726, .846, -1.890), (.64, .848, -1.955), (.506, .831, -2.045), (.42, .818, -2.090)) + [None], 'lampf', .008)
S['amberF'] = Sh([(-.700, .84), None, (-.700, 1.02), None, (-.55, 1.02), None, (-.55, .84), None], 'lampf')
S['grille'] = Sh([(.108, .800), (.130, .865), (.158, .920), None, (.278, .934), (.360, .944), (.436, .955), None, (.385, .880), (.338, .815), None, (.22, .800), (.15, .796), None], 'front', .006)
S['intakeU'] = Sh([(-o, .696), (0, .696), (.200, .703), (.35, .713), (.458, .724), None, (.436, .690), (.415, .655), (.385, .637), None, (.248, .628), (.1, .624), (-o, .623), None], 'front', .010)
S['intakeL'] = Sh([(-o, .497), (.25, .497), None, (.414, .495), None, (.450, .480), (.505, .444), None, (.49, .434), None, (.25, .434), (-o, .434), None], 'front', .006)
S['strip'] = Sh([(-o, .431), (.25, .431), None, (.505, .429), None, (.530, .409), None, (.516, .394), None, (.25, .390), (-o, .389), None], 'front', .006)
S['fogp'] = Sh([(.648, .604), (.718, .614), (.800, .610), None, (.830, .585), (.834, .52), (.822, .480), (.79, .456), (.745, .452), (.715, .472), (.690, .510), None], 'front', .012)
LT = b_((.798, 1.140, 1.690), (.792, 1.180, 1.700)) + [None] + b_((.784, 1.212, 1.790), (.780, 1.222, 1.890), (.745, 1.212, 2.020), (.673, 1.192, 2.125), (.560, 1.187, 2.185), (.466, 1.183, 2.212), (.380, 1.176, 2.228), (.292, 1.167, 2.238)) + [None] + b_((.337, 1.098, 2.240), (.400, 1.097, 2.225), (.479, 1.093, 2.200), (.550, 1.060, 2.185), (.627, 1.027, 2.155), (.673, 1.030, 2.130), (.715, 1.036, 2.070), (.762, 1.044, 1.980), (.785, 1.090, 1.888), (.796, 1.120, 1.780)) + [None]
S['tail'] = Sh(LT, 'lampr', .008)
S['rev'] = Sh([(.306, 1.158), (.460, 1.173), None, (.489, 1.108), None, (.345, 1.105), None], 'rear', .006)
S['amberR'] = Sh(b_((.678, 1.104, 2.130), (.778, 1.104, 1.955)) + [None] + b_((.774, 1.056, 1.960), (.678, 1.050, 2.130)) + [None], 'lampr', .004)
S['pocket'] = Sh([(-o, 1.098), (.05, 1.098), (.341, 1.094), None, (.315, .98), (.285, .864), None, (.1, .860), (-o, .860), None], 'rear', .012)
S['refl'] = Sh(b_((.767, .636, 2.095), (.653, .634, 2.175)) + [None] + b_((.600, .583, 2.225), (.690, .580, 2.190), (.752, .582, 2.125)) + [None], 'lampr', .006)
ell = lambda x, y, rx, ry, view: Sh(None, view, raw=sg.Polygon([(x + rx * math.cos(a), y + ry * math.sin(a)) for a in np.linspace(0, 2 * pi, 40)[:-1]]))
HF, HR = (.030, 1.013), (1.055, 1.068); S['bowlF'] = ell(HF[0], HF[1], .062, .036, 'side'); S['bowlR'] = ell(HR[0], HR[1], .062, .036, 'side')
HOODX = pc((-2.0, .43), (-1.90, .600), (-1.80, .715), (-1.70, .785), (-1.62, .800), (-1.5, .797), (-1.3, .786), (-1.15, .768), (-1.0, .738), (-.95, .72))
def hood(P):
    x, y, z = P[..., 0], P[..., 1], P[..., 2]; f = np.interp(y, [.929, .940, .966, .985, 1.02], [0, .20, .443, .60, .80]); e = (np.interp(x, [0, .1, .20, .443, .60, .80], [.929, .932, .940, .966, .985, 1.018]) - y) * .9; return np.where((z < -.8) & (y > .80), np.maximum(smax(e, x - np.where(z < -1.62, .81, HOODX(z)), .012), z + 1.180 - .24 * x * x), .06)
LIDX = pc((.60, .664), (.80, .672), (1.03, .6735), (1.20, .668), (1.30, .656), (1.42, .632), (1.51, .606), (1.60, .580), (1.7, .56))
CLF = pc((0, .665), (.40, .668), (.440, .690), (.462, .718), (.500, .7255), (.530, .719), (.552, .700), (.590, .646), (.635, .583), (.679, .492), (.700, .452), (.724, .432), (.760, .420), (.822, .416), (.90, .432)); CLR = pc((0, .587), (.40, .592), (.560, .598), (.600, .614), (.640, .660), (.667, .690), (.700, .698), (.80, .698), (.90, .684))
def lid(P): x, y, z = P[..., 0], P[..., 1], P[..., 2]; return np.where(z > 1.6, x - LIDX(y), .06)
SILL = line((-1.0, .424), (-.816, .426), (-.363, .437), (.203, .448), (.543, .459), (.845, .470), (1.0, .475)); seamF = line((-1.95, .99), (-1.87, .92), (-1.836, .884), (-1.720, .850), (-1.628, .827), (-1.55, .795), (-1.4, .73))
def bumpF(P): y, z = P[..., 1], P[..., 2]; return np.where(z < -1.45, (y - seamF(z)) * .9, .06)
cladF = lambda P: np.where(P[..., 2] < -1.5, (P[..., 1] - CLF(P[..., 0])) * .6, .06); cladR = lambda P: np.where(P[..., 2] > 1.6, (P[..., 1] - CLR(P[..., 0])) * .8, .06); sill = lambda P: np.where((np.abs(P[..., 2]) < 1.0) & (P[..., 0] > .7), P[..., 1] - SILL(P[..., 2]), .06)
rimF = lambda P: P[..., 2] + 1.765 - .06 * (P[..., 1] - .4) ; under = lambda P: P[..., 1] - BASE(P[..., 2]) - .007
well = lambda P: np.where(P[..., 1] < .30, .50 - P[..., 0], -.06)
REG = 'body hood lid doorF doorR bumpF fuel glassW bandW glassB bandB frame gA gB gC gQ lamp amberF tail tailL amberR rev grille intakeU intakeL strip fogp pocket bowlF bowlR refl cladF cladR arcF arcR skF skR skB under gone'.split(); I_ = {n: i for i, n in enumerate(REG)}
CLAD = {'cladF', 'cladR', 'arcF', 'arcR', 'skF', 'skR', 'skB'}
def region(P):
    f = {k: s(P) < 0 for k, s in S.items()}; r = np.zeros(len(P), int); x, y, z = P.T; lo = sill(P) < 0
    def put(n, m): r[m] = I_[n]
    put('skB', lo); put('hood', hood(P) < 0); put('bumpF', (bumpF(P) < 0) & (hood(P) > 0)); put('lid', lid(P) < 0); put('fuel', f['fuel']); put('doorF', f['dF']); put('doorR', f['dR']); put('skF', f['dF'] & lo); put('skR', f['dR'] & lo); put('bowlF', f['bowlF']); put('bowlR', f['bowlR'])
    put('cladR', cladR(P) < 0); put('cladF', cladF(P) < 0); put('arcF', f['arcF'] & (z > -1.77)); put('arcR', f['arcR'] & ~((cladR(P) < 0) & (z > 1.70)))
    put('pocket', f['pocket']); put('frame', f['dlo']); [put(k, f[k]) for k in ('gA', 'gB', 'gC', 'gQ')]; put('bandW', f['ws']); put('glassW', f['ws'] & f['wsG']); put('bandB', f['bl']); put('glassB', f['bl'] & f['blG'])
    put('lamp', f['lamp']); put('tail', f['tail']); put('tailL', f['tail'] & (lid(P) < 0)); put('amberR', f['amberR'] & f['tail']); put('rev', f['rev'] & f['tail']); put('refl', f['refl']); [put(k, f[k]) for k in ('grille', 'intakeU', 'intakeL', 'strip', 'fogp')]
    put('under', under(P) < 0); put('gone', (f['archF'] | f['archR']) & (well(P) < 0)); return r
_p, _k, _g = (.10, .10, .13), (.03, .03, .03), (.05, .10, .10)
COL = {**{k: _p for k in 'body hood lid doorF doorR bumpF fuel pocket bowlF bowlR'.split()}, **{k: _k for k in CLAD}, **{k: _g for k in 'glassW glassB gA gB gC gQ'.split()}, 'lamp': (.7, .7, .7), 'amberF': (.9, .4, 0), 'tail': (.7, 0, 0), 'tailL': (.8, .05, .05), 'amberR': (.9, .4, 0), 'rev': (.9, .9, .9), 'refl': (.5, 0, 0), 'strip': (.6, .6, .6), 'gone': (.0, .0, .0), 'frame': (.0, .0, .0), 'bandW': (.0, 0, 0), 'bandB': (0, 0, 0), 'grille': (.0, .0, .0), 'intakeU': (0, 0, 0), 'intakeL': (0, 0, 0), 'fogp': (.02, .02, .02)}

# ---- hand all this to the machinery
OWN = {**{k: proud(lambda x, y, z: .010) for k in CLAD}, 'strip': proud(lambda x, y, z: .017), 'pocket': proud(lambda x, y, z: -.012 - .024 * step(.87, 1.06, y)), 'bowlF': proud(lambda x, y, z: C.dish(z, y, *HF, .062, .036, .020)), 'bowlR': proud(lambda x, y, z: C.dish(z, y, *HR, .062, .036, .020)),
    **{k: proud(lambda x, y, z: -.005) for k in ('gA', 'gB', 'gC', 'gQ')}, **{k: proud(lambda x, y, z: -.026) for k in ('grille', 'intakeU', 'intakeL')}}
C.S, C.REG, C.I_, C.OWN, C.region = S, REG, I_, OWN, region
C.FLUSH, C.LIPS, C.HOST, C.PANES, C.OPEN, C.POCKET = ('bowlF', 'bowlR'), (*sorted(CLAD), 'strip'), ('bumpF', 'body', 'doorF', 'doorR'), ('gA', 'gB', 'gC', 'gQ'), ('grille', 'intakeU', 'intakeL', 'fogp'), ('pocket',)
C.GLUE = {frozenset(p.split()) for p in ('glassW bandW', 'glassB bandB', 'tail amberR', 'tailL rev', 'tail rev', 'tailL amberR', 'doorF bowlF', 'doorR bowlR')}
_st = C.strokes
C.strokes = lambda t: dict(V=([[(0, 1), (.42, 0), (.84, 1)]], 1.0), X=([[(0, 0), (.80, 1)], [(0, 1), (.80, 0)]], .95), E=([[(.66, 1), (0, 1), (0, 0), (.66, 0)], [(0, .5), (.60, .5)]], .82), **{'4': ([[(.60, 0), (.60, 1), (0, .30), (.82, .30)]], .95)}).get(t) or _st(t)
def skin(h):
    V, T = C.nets(body, np.array([-1.5 * h, .16, -2.34]), [.97, 1.70, 2.36], h); M = C.split((V, T, np.zeros(len(V), bool)), lambda P: P[..., 0], h); V, T, L = M; k = V[T].mean(1)[:, 0] > 0; T = T[k]; V[np.abs(V[:, 0]) < 1e-4, 0] = 0; M = V, T, L
    for F in [under, S['archF'], S['archR'], well] + [S[k] for k in 'ws wsG bl blG dlo gA gB gC gQ lamp tail grille intakeU intakeL strip fogp'.split()] + [hood, lid, S['dF'], S['dR'], bumpF, cladF, cladR, S['arcF'], S['arcR'], sill] + [S[k] for k in 'fuel amberR rev refl pocket bowlF bowlR'.split()]: M = C.split(M, F, h)
    V, T, L = M; R = region(V[T].mean(1)); k = R != I_['gone']; V = onto(V, 5); V[np.abs(V[:, 0]) < 2e-4, 0] = 0; return V, T[k], R[k]
# ---- parts
SIL, SAT = dict(k=ALLOY, col=(.56, .57, .59), me=.8, ro=.28), dict(k=GEN, col=(.50, .505, .515), me=.85, ro=.32); GRY = (.030, .030, .032); BAR = dict(k=GEN, col=(.66, .66, .67), me=.60, ro=.26)
def wheel(m, i, x, z, l):                                                   # 225/65 R17 on the XLE's wheel: five broad spokes that flare into the rim
    s = 1 if x > 0 else -1; X = abs(x); c = (0, RT, z); seg = [40, 20, 12][l]; m.part = 1 + i; w = .1120
    P = lambda q: [((X + a) * s, r) for a, r in q]; lt = lambda q, **o: m.lathe(P(q), c, seg=seg, **o)
    tyre = [(.084, .2300), (.096, .240), (.108, .264), (w, .290), (.1105, .318), (.100, .342), (.086, .3560), (.058, .3612), (0, RT), (-.058, .3612), (-.086, .3560), (-.102, .340), (-w, .290), (-.098, .240), (-.084, .230)]
    lt(tyre if l == 0 else tyre[0:15:3] if l == 1 else [tyre[0], tyre[4], tyre[8], tyre[12]], k=TYRE, col=(.021, .021, .022), ro=.8)
    if l == 2: lt([(.086, .230), (.076, .215), (.066, .10), (.056, .002)], k=ALLOY, col=(.36, .365, .375), me=.6, ro=.4); return
    lt([(.085, .2320), (.0915, .2295), (.0905, .2235), (.083, .2190), (.064, .2130), (.040, .2060), (-.082, .199)] if l == 0 else [(.089, .2315), (.082, .218), (.040, .206), (-.06, .199)], **SIL)
    if l: lt([(.026, .206), (.024, .02)], k=GEN, col=(.045, .045, .047), ro=.6)
    HW = pc((.030, .0225), (.060, .0355), (.080, .0405), (.129, .0445), (.160, .0500), (.185, .0605), (.205, .0745), (.2205, .0850)); n = 9 if l == 0 else 4; r = np.linspace(.026, .2205, n); hw = HW(r); t = (r - .026) / .1945; xo = .0490 + .0375 * t ** 1.5
    # across: wall, bevel, the raised edge, the hollow between, and the same back
    sec = [(-1, -.045), (-1, -.010), (-.90, -.0015), (-.62, 0), (-.30, -.0050), (0, -.0070), (.30, -.0050), (.62, 0), (.90, -.0015), (1, -.010), (1, -.045)] if l == 0 else [(-1, -.03), (-.9, -.003), (.9, -.003), (1, -.03)]
    for j in range(5):
        an = 2 * pi * j / 5 - pi / 2; G = []
        for u, d in sec:
            fl = 1 - .85 * step(.75, 1.0, t); q = r * np.where(np.abs(u * hw / np.maximum(r, .05)) < 1, np.sqrt(np.maximum(1 - (u * hw / np.maximum(r, .05)) ** 2, .1)), .3); q = q * step(.35, .9, t) + r * (1 - step(.35, .9, t)); G.append(np.stack([(X + xo + d * np.where(np.abs(u) < .95, fl, 1)) * s, RT + q * np.sin(an) + u * hw * np.cos(an), z + q * np.cos(an) - u * hw * np.sin(an)], 1))
        G = np.array(G); e = V3(0, math.sin(an), math.cos(an)); e2 = V3(0, math.cos(an), -math.sin(an)); mid = G[len(sec) // 2].copy()
        if l == 0: m.grid(G[1:-1], out=mid.mean(0) - V3(.06 * s, 0, 0), **SIL)
        else: m.grid(G[1:-1], out=mid.mean(0) - V3(.06 * s, 0, 0), **SIL)
        for a, b, sg_ in ((G[0], G[1], -1), (G[-2], G[-1], 1)): m.grid(np.array([a, b]), out=((a + b) / 2).mean(0) - e2 * sg_ * .03, **{**SIL, 'col': (.30, .305, .315)})
    lt([(.0420, .072), (.0440, .040), (.0500, .0335), (.0520, .0325)], **SIL)
    lt([(.0520, .0325), (.0570, .0300), (.0585, .0240), (.0595, .002)], **SIL)
    if l: return
    q = V3((X + .0600) * s, RT, z); e1 = V3(0, 0, 1)                              # the three ovals on the cap
    for cy, a, b, t in ((0, .70, .47, 1.25), (.13, .40, .20, 1.), (-.02, .165, .43, 1.)): f = np.linspace(0, 2 * pi, 13)[:, None]; m.tube(q + e1 * a * .030 * np.cos(f) + V3(0, 1, 0) * .030 * (cy + b * np.sin(f)), .0017 * t, seg=3, cap=False, **CHR)
    for j in range(5):
        a = 2 * pi * j / 5 - pi / 2; q = V3(0, math.sin(a), math.cos(a)) * .0572; cc = (0, RT + q[1], z + q[2]); f = .0490 + .0375 * ((.0572 - .026) / .1945) ** 1.5 - .0066
        m.lathe([((X + f + .0010) * s, .0170), ((X + f + .0022) * s, .0155), ((X + f + .0012) * s, .0140), ((X + f + .0004) * s, .0135)], cc, seg=10, **SIL); m.lathe([((X + f + .0008) * s, .0136), ((X + f + .0007) * s, .0100)], cc, GEN, (.012, .012, .012), 8, ro=.8); m.lathe([((X + f) * s, .0100), ((X + f + .010) * s, .0096), ((X + f + .0135) * s, .0060), ((X + f + .014) * s, .001)], cc, GEN, (.36, .36, .37), 6, me=1., ro=.25)
    lt([(.030, .150), (.030, .072), (.018, .070)], k=DISC, col=(.30, .30, .30), me=.8, ro=.35); lt([(.030, .150), (.006, .150), (.006, .060)], k=DISC, col=(.20, .19, .18), me=.6, ro=.5); lt([(-.055, .198), (-.055, .02)], k=GEN, col=(.02, .02, .02))
    m.part = 120 + i; q = 1 if z < 0 else -1; m.box(((X + .018) * s, RT + .035, z + q * .122), (.034, .060, .032), GEN, (.10, .10, .105), .012, me=.3)
def lampf(m, M):
    s = S['lamp']; F = proud(lambda x, y, z: -.006 - .052 * step(0, .017, -s(np.stack([x, y, z], -1)))); C.sheet(m, M, 'lamp', F, .002, GEN, (.050, .050, .054), ro=.22, me=.6); G = proud(lambda x, y, z: -.030); IN = sg.Polygon([(.346, .812), (.390, .872), (.447, .957), (.601, .981), (.700, .993), (.770, 1.001), (.806, 1.0), (.812, .968), (.806, .925), (.795, .890), (.765, .862), (.726, .846), (.640, .848), (.506, .831), (.420, .818)]).buffer(-.016)
    def f(m):
        def bowl(x, y, r, ax, deep, col): 
            c = cast('front', [(x, y)])[0] + V3(0, 0, .030); ax = V3(*ax)
            polar(m, c, ax, [(-deep, r * .55), (-deep * .7, r * .80), (-.002, r * .97), (.003, r), (.003, r + .005)], 28, k=GEN, col=col, me=.95, ro=.14); polar(m, c, ax, [(.003, r + .005), (-.004, r + .008), (-.05, r * .9)], 28, k=GEN, col=(.05, .05, .054), me=.5, ro=.25); return c, ax
        c, ax = bowl(.725, .932, .050, (.30, .06, -1), .022, (.60, .60, .62)); disc(m, c - unit(ax) * .010, ax, .038, 24, HEAD, (.42, .43, .46), 3, .018)              # the projector in its bright ring
        c, ax = bowl(.592, .905, .041, (.20, .04, -1), .034, (.60, .60, .62)); disc(m, c - unit(ax) * .022, ax, .030, 20, HEAD, (.55, .55, .57), 3, .006); polar(m, c - unit(ax) * .012, ax, [(.012, .002), (.011, .008), (.004, .011), (-.006, .012)], 12, **CHR)
        decal(m, sg.Polygon([(.38, .911), (.40, .99), (.548, .99), (.544, .940), (.528, .931), (.47, .921)]).intersection(IN).intersection(shapely.affinity.translate(IN, 0, -.013)), 'front', .0, GEN, (.60, .60, .62), .02, G, .02, me=.7, ro=.22)       # clear part above
        decal(m, sg.Polygon([(.33, .80), (.380, .880), (.47, .889), (.530, .899), (.548, .872), (.540, .80)]).intersection(IN), 'front', .0, BLINK, (.50, .22, .05), .02, G, .02)                 # the turn signal low in the corner
        decal(m, sg.Polygon([(.36, .881), (.37, .901), (.47, .915), (.545, .928), (.538, .905), (.47, .894)]).intersection(IN.buffer(.006)), 'front', .006, thick=.02, F=G, **BAR)
        decal(m, sg.Polygon([(-1.735, .925), (-1.745, .990), (-1.668, .991), (-1.676, .970)]), 'side', .002, BLINK, (.55, .17, .015), .0, proud(lambda x, y, z: -.012))
        polar(m, cast('front', [(.655, .965)])[0] + V3(0, 0, .045), V3(.3, .1, -1), [(-.02, .010), (.002, .017), (.002, .019), (-.02, .020)], 12, k=GEN, col=(.5, .5, .52), me=.9, ro=.2)
    twin(m, f)
def liners(m, l):
    for s in both:
        for k, (a, b) in dict(archF=(-1.75, -.89), archR=(.88, 1.75)).items():
            q = np.array(S[k].g.buffer(.004).exterior.coords)[:-1]; q = q[q[:, 1] > .28]; q = q[np.argsort(np.arctan2(q[:, 1] - .28, q[:, 0] - (a + b) / 2))][::[2, 6, 12][l]]; q = np.r_[[[q[0, 0], .285]], q, [[q[-1, 0], .285]]]
            out = np.stack([.88 + 0 * q[:, 0], q[:, 1], q[:, 0]], 1); out[:, 0] = np.minimum(cast('side', np.stack([q[:, 0], q[:, 1].clip(.34, 1)], 1))[:, 0] - .012, .9); inn = out.copy(); inn[:, 0] = .50; G = np.array([out, inn]) * [s, 1, 1]; m.grid(G, col=(.016, .016, .016), out=None, ro=.95); cz = V3(0, .36, (a + b) / 2)
            for t in m.T[-2:]: t[1][:] = unit((cz - t[0]) * [0, 1, 1])
            m.fan(inn * [s, 1, 1], V3(s, 0, 0), col=(.014, .014, .014), ro=.95)
EYE = (-.37, 1.355, .02); HUB = (-.37, 1.010, -.46)
def inside(m, l):
    k = GEN + 32; IN, SEAT = C.IN, (.040, .040, .042); PIP = (.075, .075, .08); bx = lambda c, h, col=IN, b=.02, **o: m.box(c, h, k, col, b, **{'ro': .85, **o}); flo = (.030, .030, .031)
    bx((0, .40, .30), (.495, .02, 1.50), flo, 0); bx((0, .40, 0), (.76, .02, .86), flo, 0); bx((0, .66, 1.66), (.60, .02, .46), flo, 0)                             # floor, and the higher one of the boot
    X = np.linspace(-1, 1, [15, 7, 3][l]); prof = [(-1.10, 1.105), (-.98, 1.125), (-.80, 1.128), (-.66, 1.110), (-.610, 1.075), (-.600, 1.010), (-.585, .94), (-.600, .86), (-.68, .74), (-.74, .62), (-.90, .50)]; prof = prof if l == 0 else prof[::3] + [prof[-1]] * (l == 1)
    G = np.array([[(x * (.60 if z < -1.05 else .68 if z < -.95 else .765 if y > .85 else .74), y - .015 * x ** 4 + (.020 * math.exp(-((x + .48) / .24) ** 2) if 1.05 < y and z > -.9 else 0), z - .05 * x * x * (z < -.9)) for x in X] for z, y in prof]); m.grid(G, k, IN, out=V3(0, .7, -1.0), ro=.8)
    for x in both:
        c = x * .37
        if l == 2: bx((c, .68, .08), (.24, .09, .26), SEAT); bx((c, 1.02, .34), (.22, .31, .07), SEAT); continue
        bx((c, .52, .05), (.20, .09, .20), IN, .02); m.loft([(-.23, .675, .20, .055, 3, c), (-.16, .690, .245, .075, 3.4, c), (.06, .668, .250, .078, 3.4, c), (.26, .650, .235, .070, 3, c)], k, SEAT, ro=.92)
        for w, d, col in ((.245, .062, SEAT), (.150, .070, PIP)):
            G = []
            for y, ww, dd, z in ((.65, .86, .9, .245), (.74, 1, 1.08, .260), (.93, 1.0, 1.0, .285), (1.12, .95, .9, .325), (1.23, .82, .75, .352), (1.265, .62, .40, .362)): a = np.linspace(0, 2 * pi, [17, 9, 5][l]); f = lambda t, p=3: np.sign(t) * np.abs(t) ** (2 / p); G.append(np.stack([c + w * ww * f(np.cos(a)), np.full(len(a), y), z + d * dd * f(np.sin(a)) - (.006 if w < .2 else 0)], 1))
            m.grid(np.array(G), k, col, closed=True, ro=.92); m.fan(G[-1][:-1], V3(0, 1, 0), k=k, col=col, ro=.92)
            if l: break
        m.loft([(.335, 1.355, .10, .058, 3, c), (.36, 1.355, .135, .085, 3.2, c), (.415, 1.355, .132, .083, 3.2, c), (.435, 1.355, .10, .055, 3, c)], k, SEAT, ro=.92)
        if l == 0: [m.rod((c + q * .055, 1.23, .375), (c + q * .055, 1.30, .38), .006, k=k, col=(.4, .4, .4), me=.9, ro=.2, seg=6) for q in both]
    bx((0, .665, 1.00), (.62, .085, .25), SEAT, .05); m.box((0, .97, 1.27), (.62, .31, .070), k, SEAT, .05, rot=np.array([[1, 0, 0], [0, .94, -.34], [0, .34, .94]]), ro=.92)       # the rear bench
    if l < 2:
        for x in (-.40, 0, .40): m.loft([(1.34, 1.305, .10, .045, 3, x), (1.37, 1.305, .125, .065, 3, x), (1.41, 1.305, .11, .05, 3, x)], k, SEAT, ro=.92)
        for s in both: bx((s * .640, .86, 1.60), (.04, .20, .26), IN, .03)
        bx((0, .62, -.06), (.105, .12, .54), (.036, .036, .038), .03); bx((0, .765, .16), (.100, .045, .17), (.045, .045, .047), .02)
    c, ax = V3(*HUB), unit(V3(0, .42, .90)); n = [32, 14, 8][l]; e1, e2 = V3(1, 0, 0), np.cross(ax, V3(1, 0, 0)); a = np.linspace(0, 2 * pi, n + 1)[:, None]; m.tube(c + .186 * (np.cos(a) * e1 + np.sin(a) * e2), .0155, k=k, col=(.022, .022, .023), seg=[9, 5, 4][l], cap=False, ro=.6)
    if l: return
    R = np.stack([e1, e2, ax], 1); m.box(c - ax * .035, (.075, .062, .028), k, IN, .02, rot=R); e2 = e2 if e2[1] > 0 else -e2
    for q in ((-1, .05), (1, .05), (-.42, -.91), (.42, -.91)): d = unit(q[0] * e1 + q[1] * e2); m.tube([c - ax * .03 + d * .05, c - ax * .014 + d * .12, c + d * .182], [.017, .013, .012], k=k, col=(.45, .45, .46) if q[1] < 0 else IN, me=.7 if q[1] < 0 else 0, ro=.35, seg=7)
    m.tube([c - ax * .05, c - ax * .22], .035, k=k, col=IN, seg=10); G = np.array([[(c[0] + .20 * math.cos(t), 1.085 + h * math.sin(t), z) for t in np.linspace(0, pi, 13)] for z, h in ((-.90, .02), (-.75, .062), (-.65, .072), (-.635, .062))]); m.grid(G, k, IN, out=V3(c[0], 1.02, -.7), ro=.8)
    bx((0, 1.030, -.590), (.150, .058, .014), (.30, .30, .31), .008, ro=.35, me=.6); bx((0, 1.030, -.576), (.082, .044, .006), (.012, .012, .016), .004, ro=.15); bx((0, .925, -.578), (.130, .030, .014), (.22, .22, .23), .006, ro=.35, me=.5)
    for s in both: bx((s * .128, 1.030, -.572), (.022, .046, .006), (.012, .012, .013), .003); polar(m, V3(s * .100, .925, -.560), V3(0, .1, 1), [(0, .021), (.014, .019), (.016, .002)], 14, k=k, col=(.02, .02, .021), ro=.4); polar(m, V3(s * .70, 1.030, -.600), V3(0, .1, 1), [(0, .050), (.010, .046), (.004, .038), (.002, .002)], 18, k=k, col=(.03, .03, .031), ro=.5)
    m.tube([(0, .73, -.20), (0, .86, -.17)], [.012, .010], k=k, col=(.4, .4, .4), me=.8, seg=8); m.tube([(0, .85, -.173), (0, .87, -.17), (0, .92, -.165), (0, .935, -.165)], [.016, .024, .023, .008], k=k, col=(.4, .4, .41), me=.6, ro=.3, seg=10)
    for s in both: bx((s * .800, .97, -.18), (.020, .015, .42), IN, .01); bx((s * .770, .82, -.12), (.035, .018, .26), IN, .012); bx((s * .780, .84, .66), (.025, .018, .24), IN, .012); bx((s * .38, 1.525, -.24), (.16, .007, .06), (.13, .13, .125), .006)
    m.loft([(-.40, 1.455, .115, .032, 3, 0), (-.385, 1.455, .125, .038, 3, 0), (-.365, 1.455, .125, .038, 3, 0)], k, (.02, .02, .021)); m.rod((0, 1.485, -.39), (0, 1.530, -.44), .008, k=k, col=IN, seg=6)
def rail(m, l):                                                             # one roof rail: a slim bar on two long feet
    zt = line((-.086, .551), (.6, .528), (1.2, .492), (1.66, .455)); top = sm(1e-6, (-.086, 1.616), (-.031, 1.650), (.058, 1.674), (.235, 1.696), (.583, 1.706), (.994, 1.699), (1.408, 1.680), (1.56, 1.660), (1.616, 1.643), (1.662, 1.606)); n = [30, 9, 4][l]; q = np.linspace(-.080, 1.655, n); a = np.linspace(0, 2 * pi, [11, 7, 4][l] + 0); f = lambda t: np.sign(t) * np.abs(t) ** .75
    foot = lambda z: max(float(step(.34, .06, z)), float(step(1.26, 1.54, z))); G = []
    for z in q:
        x, y = float(zt(z)), float(top(z)); yb = min(y - .006, (y - .036) * (1 - foot(z)) + (cast('top', [(x, z)])[0][1] - .004) * foot(z)); w = .0185 + .005 * foot(z); G.append(np.stack([x + w * f(np.cos(a)) - .10 * (y - 1.65) * .3, (y + yb) / 2 + (y - yb) / 2 * f(np.sin(a)), np.full(len(a), z)], 1))
    m.grid(np.array(G), closed=True, **SAT); m.fan(G[0][:-1], V3(0, 0, -1), **SAT); m.fan(G[-1][:-1], V3(0, 0, 1), **SAT)
def outside(m, M, l):
    fine = l == 0
    if fine:
        lampf(m, M)
        for nm, ys, w in (('intakeU', (.640, .658, .676, .694, .712), .0055), ('intakeL', (.447, .463, .479), .0060)): C.slats(m, nm, [[(0, y), (.7, y)] for y in ys], w, .014, (.032, .032, .034), thick=0., ro=.45)
        hx, hy = .0170, .0098; L = []                                       # honeycomb: flat cells, side by side
        for r in range(-1, 11):
            for q in range(-1, 14): cx = .10 + (q * 2 + (r & 1)) * hx; cy = .785 + r * hy * 1.75; L.append([(cx - hx, cy + hy * .55), (cx, cy + hy * 1.18), (cx + hx, cy + hy * .55), (cx + hx, cy - hy * .55)])
        C.slats(m, 'grille', L, .0040, .010, (.026, .026, .028), thick=.010, ro=.35, me=.3); C.slats(m, 'grille', [list(S['grille'].g.exterior.coords)], .011, .004, (.030, .030, .032), thick=.018, ro=.3)
        twin(m, lambda m: decal(m, sg.Polygon([(.121, .848), (.152, .869), (.27, .888), (.415, .906), (.398, .884), (.27, .868), (.16, .853)]), 'front', .004, thick=.016, top=False, **BAR))
        zc = cast('front', [(0, .851)])[0]; nn = normal(zc[None])[0]; C.emblem(m, zc + nn * .001, nn, .113)
        F = proud(lambda x, y, z: -.004 - .046 * step(0, .030, -S['fogp'](np.stack([x, y, z], -1)))); C.sheet(m, M, 'fogp', F, .002, GEN, (.024, .024, .026), ro=.5)
        def fog(m): c = cast('front', [(.757, .541)])[0] + V3(0, 0, .016); ax = V3(.66, 0, -1); polar(m, c, ax, [(-.05, .062), (-.004, .060), (.004, .056), (.003, .052), (-.004, .050)], 24, **{**CHR, 'ro': .16}); disc(m, c - unit(ax) * .003, ax, .050, 22, HEAD, (.55, .55, .57), 2, .012)
        twin(m, fog); q = cast('front', [(.560, .600)], OWN['cladF'])[0]; nn = normal(q[None])[0]; polar(m, q, nn, [(-.001, .030), (.0010, .0292), (.0010, .0280), (-.0006, .0272)], 20, k=GEN, col=GRY, ro=.6)       # the cover over the towing eye
        C.word(m, 'RAV4', -.505, .804, .030, 'rear', .0062, wide=1.36, gap=.16, slant=.16, k=GEN, col=(.68, .68, .69), me=.55, ro=.34); C.word(m, 'XLE', .384, .810, .021, 'rear', .0046, wide=1.25, gap=.24, slant=.14, k=GEN, col=(.68, .68, .69), me=.55, ro=.34)
        q = cast('rear', [(0, 1.150)])[0]; nn = normal(q[None])[0]; C.emblem(m, q + nn * .001, nn, .092)
        for q, w in (('rev', .005),): twin(m, lambda m: decal(m, S[q].g.buffer(w).difference(S[q].g).intersection(TAILR), 'rear', .0010, GEN, (.20, .010, .010), .002, seg=.02, ro=.2))
        # the tail lamp's inside: a deeper red cell on the hatch, a dark line over the amber
        def tl(m):
            RB = dict(k=GEN, col=(.085, .003, .004), ro=.18)
            cell = dict(k=TAIL, col=(.15, .004, .005), ro=.12, uv=(.53125, .8125))
            decal(m, sg.Polygon([(.345, 1.150), (.468, 1.163), (.655, 1.170), (.655, 1.118), (.560, 1.098), (.497, 1.106), (.470, 1.112)]).difference(S['rev'].g.buffer(.010)), 'rear', .0008, **cell)
            decal(m, sg.box(.655, 1.1035, .775, 1.1080), 'rear', .0012, **RB)
        twin(m, tl)
    def lamps2(m):
        if l == 1:
            for x, y, r in ((.725, .932, .046), (.592, .905, .038)): decal(m, sg.Point(x, y).buffer(r, 4), 'front', .003, HEAD, (.55, .55, .57))
            decal(m, sg.Polygon([(.372, .830), (.420, .884), (.500, .897), (.535, .846)]), 'front', .003, BLINK, (.50, .22, .05)); decal(m, sg.Point(.757, .541).buffer(.048, 3), 'front', .003, HEAD, (.55, .55, .57)); decal(m, sg.Polygon([(.121, .848), (.152, .869), (.27, .888), (.415, .906), (.398, .884), (.27, .868)]), 'front', .005, **BAR)
        elif l == 2: decal(m, sg.box(.70, 1.055, .77, 1.105), 'rear', .008, BLINK, (.55, .17, .015), seg=1); decal(m, sg.box(.32, 1.115, .46, 1.160), 'rear', .008, REV, (.55, .56, .58), seg=1); decal(m, sg.box(.55, .88, .775, .97), 'front', .006, HEAD, (.55, .55, .57), seg=1); decal(m, sg.box(.40, .84, .52, .885), 'front', .008, BLINK, (.50, .22, .05), seg=1)
    if l: twin(m, lamps2)
    for y, sg_ in ((1.008, 1), (.560, -1)):                                  # plates
        v = 'rear' if sg_ > 0 else 'front'; F = OWN['pocket'] if sg_ > 0 and fine else body if sg_ > 0 else OWN['cladF']; e = .010
        gy = np.linspace(-.074, .074, 9); gz = np.array([cast(v, [(x, y + t) for x in (0, .08, .15)], F)[:, 2] * sg_ for t in gy]).max(1); k_ = np.polyfit(gy, gz, 1)[0]; k0 = (gz - k_ * gy).max(); zt, zb = (k0 + k_ * .076) * sg_, (k0 - k_ * .076) * sg_; q = np.array([(-.1525, y + .076, zt + sg_ * e), (.1525, y + .076, zt + sg_ * e), (.1525, y - .076, zb + sg_ * e), (-.1525, y - .076, zb + sg_ * e)]); n = unit(np.cross(q[1] - q[0], q[2] - q[0])); n = n * np.sign(n[2] * sg_); U = np.array([(0, 0), (1, 0), (1, 1), (0, 1)], float)
        if sg_ < 0: U[:, 0] = 1 - U[:, 0]
        m.tri(q[[[0, 1, 2], [0, 2, 3]]], np.tile(n, (2, 3, 1)), U[[[0, 1, 2], [0, 2, 3]]], PLATE, (.7, .7, .7), ro=.4)
        if fine: R = np.stack([V3(1, 0, 0), unit(q[0] - q[3]), n], 1); m.box(q.mean(0) - n * .008, (.158, .081, .007), GEN, (.03, .03, .031), .003, rot=R)
    if l < 2:                                                                # wipers
        G_ = proud(lambda x, y, z: .010)
        for a, b, p in (((-.56, -.985), (.09, -1.035), (-.50, -1.070)), ((.05, -1.060), (.55, -.975), (.08, -1.105))):
            t = np.linspace(0, 1, 7)[:, None]; pb = cast('top', np.array(a) * (1 - t) + np.array(b) * t, G_); m.tube(pb, .006, col=(.015, .015, .016), seg=[6, 4][l], ro=.7); t = np.linspace(0, 1, 5)[:, None]; pa = cast('top', np.array(p) * (1 - t) + (np.array(a) * .5 + np.array(b) * .5) * t, proud(lambda x, y, z: .020)); m.tube(pa, [.010, .005], col=(.018, .018, .019), seg=[6, 4][l], ro=.6)
        t = np.linspace(0, 1, 6)[:, None]; m.tube(cast('rear', V3(-.285, 1.282)[None] * (1 - t) + V3(.050, 1.262)[None] * t, G_), .006, col=(.015, .015, .016), seg=5, ro=.7); m.tube(cast('rear', V3(.025, 1.243)[None] * (1 - t) + V3(-.13, 1.275)[None] * t, proud(lambda x, y, z: .018)), [.012, .006], col=(.018, .018, .019), seg=6, ro=.5)
        p = cast('rear', [(.025, 1.243)], G_)[0]; m.box(p, (.022, .016, .014), GEN, (.018, .018, .019), .006, ro=.5)
    def side(m):
        rail(m, l)
        q = curve([(-.930, 1.080), (-.655, 1.110), (-.360, 1.135), (.043, 1.167), (.221, 1.187), (.555, 1.216), (.959, 1.245), (1.231, 1.271), (1.360, 1.294), (1.425, 1.316), (1.480, 1.349), (1.570, 1.455), (1.588, 1.482)], 4)[::[1, 5, 14][l]]        # the bright line under the windows, up to the tip of the rearmost
        m.tube(cast('side', q) + V3(.0005, -.004, 0), .0056, seg=[5, 4, 3][l], **CHR)
        for z0, z1, y in ((HF[0] - .130, HF[0] + .130, HF[1]), (HR[0] - .127, HR[0] + .127, HR[1])):                      # handles
            if l == 2: continue
            t = np.linspace(0, 1, [13, 4][l]); a = np.linspace(0, 2 * pi, [9, 6][l]); z = z0 + (z1 - z0) * t; p = cast('side', np.stack([z, y + .008 * t + .003 * np.sin(t * pi)], 1)); h = .0255 * np.minimum(1, np.sin(t * pi) * 3.2) ** .7 + .001; ry = .0145 * np.minimum(1, .45 + np.sin(t * pi) * 1.4); rx = .0085 * np.minimum(1, .4 + np.sin(t * pi) * 1.6)
            m.grid(np.array([np.stack([p[i, 0] + h[i] + rx[i] * np.cos(a), p[i, 1] + ry[i] * np.sin(a), np.full(len(a), z[i])], 1) for i in range(len(t))]), PAINT, (1, 1, 1), closed=True)
        c = V3(.900, 1.182, -.650); na, nv = [(25, 8), (11, 4), (7, 3)][l]; a = np.linspace(0, 2 * pi, na); G = []; f = lambda t, p=3.4: np.sign(t) * np.abs(t) ** (2 / p)      # mirror
        for v in np.linspace(0, 1, nv):
            r = max(math.sin(v * pi / 2) ** .50, .02); z = -.095 + .155 * (1 - math.cos(v * pi / 2)); ex = .106 * r; ey = .076 * r; px = c[0] + ex * f(np.cos(a)) - .012 * (1 - v); py = c[1] + ey * f(np.sin(a)) * (1 - .22 * (np.cos(a) > 0) * np.abs(np.cos(a))) - .004 * (1 - v); G.append(np.stack([px, py, c[2] + z + .020 * np.maximum(-np.cos(a), 0) * v], 1))
        G = np.array(G); lowr = np.sin(a) < -.30; j = np.where(lowr)[0]; m.grid(G, PAINT, (1, 1, 1), closed=True, out=c)
        if l < 2: m.grid((c + (G - c) * [1.012, 1.02, 1.012])[:, j[0]:j[-1] + 1], GEN, (.018, .018, .019), out=c, ro=.5)                                              # its lower half is black
        rim = G[-1]; cc = rim.mean(0); in1 = cc + (rim - cc) * .93 - V3(0, 0, .004); in2 = cc + (rim - cc) * .90 - V3(0, 0, .016)
        if l == 0: m.grid(np.array([rim, in1, in2]), GEN, (.02, .02, .021), closed=True, out=cc + V3(0, 0, -.1)); m.grid((c + (G - c) * [1.022, 1.022, 1.022])[2:6, [q for q in range(na) if -.55 < math.sin(a[q]) < -.05 and math.cos(a[q]) > 0]], BLINK, (.55, .30, .12), out=c, ro=.15)
        m.fan((in2 if l == 0 else rim)[:-1], V3(0, 0, 1), k=MIRROR, col=(.5, .5, .5), ro=.02, me=1.)
        m.loft([(-.740, 1.115, .010, .010, 2.5, .775), (-.725, 1.112, .060, .018, 2.5, .812), (-.660, 1.115, .060, .018, 2.5, .815), (-.640, 1.118, .010, .010, 2.5, .790)], col=(.018, .018, .019), ro=.5)
    twin(m, side)
    # the spoiler: the roof carried on past the glass, with a lip that hangs over it
    half = [np.r_[np.linspace(0, .46, 10), np.linspace(.485, .580, 8)], np.r_[0, .25, .46, .53, .580], np.r_[0, .46, .580]][l]; xs = np.r_[-half[:0:-1], half]; G = []; EDGE = lambda u: 1.984 - .070 * u * u - .26 * float(step(.50, .62, u)); YT = lambda u, z: float(ROOF(z)) - .060 * u * u - .10 * u ** 4 + .003
    for x in xs:
        u = abs(x); e = EDGE(u); w = float(step(.48, .58, u)); z0 = 1.690 - .02 * w; dk = lambda z: cast('top', [(x, z)])[0][1]; pn = lambda y: cast('rear', [(x, y)])[0][2]; y0 = dk(z0) + .0008; e = max(e, z0 + .03); zm = (z0 + e) / 2; ye = YT(u, e) - .020 * w; ym = (max(YT(u, zm), dk(zm) + .002)); yb = 1.500 - .05 * u * u; zb = pn(yb)
        G.append(np.array([(x, y, z) for z, y in ((z0, y0), ((z0 + zm) / 2, max((y0 + ym) / 2 + .001, dk((z0 + zm) / 2) + .001)), (zm, ym), (e - .014, max(ye + .002, dk(e - .014) + .002)), (e - .004, ye - .001), (e, ye - .006), (e - .001, ye - .015), (e - .008, ye - .019), (max((e + zb) / 2, zb + .004), (ye - .019 + yb) / 2 - .006), (zb - .004, yb))]))
    m.grid(np.array(G), PAINT, (1, 1, 1))
    for q, s in ((G[0], -1), (G[-1], 1)): m.fan(q, V3(s, 0, 0), k=PAINT, col=(1, 1, 1))
    m.box((0, YT(0, 1.984) - .0105, 1.9835), (.138, .0065, .0035), TAIL, (.30, .006, .006), 0, me=1., ro=.2)
    if l < 2:
        x = .555; m.tube([V3(x - .02, .375, 1.95), V3(x, .355, 2.12), V3(x, .335, 2.235)], .030, seg=[18, 8][l], cap=False, k=GEN, col=(.30, .30, .31), me=.9, ro=.3); m.tube([V3(x, .336, 2.232), V3(x, .355, 2.10)], .026, col=(.012, .011, .011), seg=[18, 8][l], cap=False, ro=.9)
        m.box((.30, .33, 1.86), (.30, .075, .11), GEN, (.05, .05, .052), .04, me=.4, ro=.6); m.box((0, .36, ZW), (.55, .035, .04), GEN, (.03, .03, .031), .01); m.box((0, .30, -1.45), (.40, .06, .25), GEN, (.03, .03, .031), .03)
    if l == 0:
        y = float(ROOF(1.60)); m.loft([(1.545, y + .002, .008, .004, 2.4, 0), (1.575, y + .008, .022, .014, 2.4, 0), (1.62, y + .010, .020, .022, 2.4, 0), (1.655, y - .001, .010, .012, 2.4, 0)], GEN, (.016, .016, .017), ro=.5); m.tube([(0, y + .02, 1.612), (0, y + .06, 1.640), (0, y + .205, 1.742)], [.0050, .0036, .0028], col=(.015, .015, .016), seg=6)
TAILR = sg.box(.2, .9, .66, 1.3)
def shell(m, M, l):
    O = C.panels(M, [.0011, .0034, .012][l], [.6, .15, .02][l], l == 0); ST = C.edges(O) if l == 0 else []; blk = dict(k=GEN, col=(.014, .014, .015), ro=.18); RED = dict(k=TAIL, col=(.30, .006, .006), ro=.2)
    look = {**{k: dict(k=PAINT, col=(1, 1, 1)) for k in 'body hood lid doorF doorR bumpF fuel pocket bowlF bowlR'.split()}, **{k: dict(k=GEN, col=GRY, ro=.62) for k in CLAD}, **{k: dict(k=GLASS, col=C.GLS, ro=.03) for k in ('glassW', 'gA')}, **{k: dict(k=GLASS, col=(.016, .018, .019), ro=.03) for k in ('glassB', 'gB', 'gC', 'gQ')}, 'bandW': blk, 'bandB': blk, 'frame': dict(k=GEN, col=(.014, .014, .015), ro=.25), 'under': dict(k=GEN, col=(.020, .020, .021), ro=.9), 'strip': SAT,
        'lamp': dict(k=LENS, col=(.6, .6, .6), ro=.03) if l == 0 else dict(k=GEN, col=(.12, .12, .125), ro=.12, me=.5), **{k: dict(k=GEN, col=(.010, .010, .011), ro=.7) for k in ('grille', 'intakeU', 'intakeL', 'fogp')}, 'tail': RED, 'tailL': RED, 'refl': dict(k=GEN, col=(.13, .005, .006), ro=.15), 'amberR': dict(k=BLINK, col=(.50, .11, .010), ro=.2), 'rev': dict(k=REV, col=(.55, .56, .58), ro=.2)}
    for q, (V, N, T, _) in O.items():
        if q == 'fogp' and l == 0: continue
        uv = np.zeros((len(V), 2))
        if q in ('tail', 'tailL'): uv = uv + [.53125, .9375 if q == 'tail' else .8125]
        elif q == 'amberR': uv = uv + [.5 / 12, .5 / 6]
        elif q == 'lamp': u, v = S['lamp'].uv(V); uv = (.5 + (np.stack([u, v], 1) - [-.86, .92]) / .30).clip(0, 1)
        for s in both: m.tri((V * [s, 1, 1])[T], (N * [s, 1, 1])[T], uv[T], **look[q])
    for q, p, n, pt in ST:
        p, n = np.array(p), np.array(n); c = look[q]; o_ = dict(k=PAINT, col=(1, 1, 1)) if pt and c['k'] == PAINT else dict(k=GEN, col=c['col'] if c['k'] not in (PAINT, GLASS, LENS, TAIL) and pt else C.DARK, ro=.5)
        for s in both: m.tri((p * [s, 1, 1])[[[0, 1, 2], [0, 2, 3]]], (n * [s, 1, 1])[[[0, 1, 2], [0, 2, 3]]], np.zeros((2, 3, 2)), **o_)
def car(M, l):
    m = Mesh(l); shell(m, M, l); liners(m, l); outside(m, M, l); inside(m, l); ZZ = []
    for i, (x, z) in enumerate(((-.783, -ZW), (.783, -ZW), (-.783, ZW), (.783, ZW))): wheel(m, i, x, z, l); ZZ.append((x, z, .224))
    m.part = 110
    if l == 0:
        for p, n, col in C.person(EYE, HUB): m.tri(p, n, np.zeros((len(p), 3, 2)), GEN + 32, col, ro=.8)
    m.part = 0; return m, ZZ
HEADER = dict(n='rav4', ground=.89, ws=[-1.03, 1.165, -.41, 1.525, .67], eye=list(EYE), mir=[[s * .898, 1.180, -.602, .085, .056] for s in both],
    lamp=dict(h=[[s * .69, .925, -1.88, .06] for s in both], t=[[s * .72, 1.13, 2.06, .05] for s in both], r=[[s * .39, 1.14, 2.235, .04] for s in both]))
if __name__ == '__main__': C.write(sys.argv[1] if len(sys.argv) > 1 else f'{APP}/cars', lambda: skin(.0130), car, HEADER, RT)
