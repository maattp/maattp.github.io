"""A 2010 Toyota Corolla S sedan (North America), modelled here from scratch and written in the vehicle format of build_cars.py -> apps/hanover/cars/corolla.bin.   build_corolla.py [outdir]
The skin is one smooth function body(P) = 0: crowned sheets for bonnet, roof, sides and ends, joined with rounded edges.  It is meshed on a fine grid, cut along the outlines of doors, lamps and windows (fields: < 0 inside), thinned,
and then every panel edge gets a small round and a wall going in, so gaps are real and closed at the back.  Normals come from the function, not from the triangles, which keeps reflections clean at every level of detail.
Frame: metres, nose at -z, x right, origin on the ground midway between the axles.  Only x >= 0 is worked out; the other side is its mirror image."""
import sys, os, math, json, gzip
import numpy as np, meshoptimizer as mo
from scipy.interpolate import CubicSpline, PchipInterpolator, make_smoothing_spline
pi = math.pi; ZW, RT = 1.30, .316                                           # half the wheelbase, tyre radius
def ext(s, a, b):                                                           # a spline that goes on straight beyond its ends
    d = s.derivative(); ya, yb, da, db = float(s(a)), float(s(b)), float(d(a)), float(d(b))
    return lambda t: np.where(t < a, ya + (t - a) * da, np.where(t > b, yb + (t - b) * db, s(np.clip(t, a, b))))
def cs(*p): t, v = np.array(p, float).T; return ext(CubicSpline(t, v, bc_type='natural'), t[0], t[-1])
def pc(*p): t, v = np.array(p, float).T; return ext(PchipInterpolator(t, v), t[0], t[-1])
def sm(lam, *p): t, v = np.array(p, float).T; return ext(make_smoothing_spline(t, v, lam=lam), t[0], t[-1])
def smax(a, b, r): r = r * 1.5; h = np.maximum(r - np.abs(a - b), 0) / r; return np.maximum(a, b) + h * h * h * r / 6      # smooth to the second derivative, or reflections break where a rounding starts
def smin(a, b, r): return -smax(-a, -b, r)
def step(a, b, t): u = np.clip((t - a) / (b - a), 0, 1); return u * u * u * (10 - u * (15 - 6 * u))
bell = lambda t: np.exp(-t * t)
# ---- the lines of the car
ROOF = sm(3e-4, (-1.40, .845), (-1.25, .930), (-1.11, 1.012), (-1.0, 1.077), (-.89, 1.142), (-.742, 1.228), (-.594, 1.303), (-.446, 1.361), (-.298, 1.405), (-.15, 1.434), (.058, 1.457), (.309, 1.467), (.442, 1.468), (.59, 1.465), (.738, 1.458), (.886, 1.444), (1.0, 1.426), (1.094, 1.398), (1.182, 1.361), (1.33, 1.300), (1.478, 1.236), (1.626, 1.170), (1.774, 1.100), (1.95, 1.015))
DECK = sm(2e-4, (-2.3, .70), (-2.185, .735), (-2.09, .783), (-2.029, .808), (-1.926, .849), (-1.778, .899), (-1.63, .936), (-1.482, .965), (-1.334, .988), (-1.2, 1.006), (-1.0, 1.05), (-.6, 1.12), (0., 1.16), (1.0, 1.16), (1.5, 1.135), (1.7, 1.113), (1.85, 1.097), (1.98, 1.088), (2.10, 1.081), (2.2, 1.076), (2.35, 1.068))
NOSE = sm(2e-6, (.10, -2.165), (.17, -2.190), (.235, -2.208), (.353, -2.226), (.46, -2.220), (.56, -2.178), (.641, -2.134), (.73, -2.088), (.82, -2.032))
TAIL_ = sm(1e-7, (.10, 2.235), (.20, 2.262), (.30, 2.297), (.40, 2.315), (.50, 2.320), (.57, 2.313), (.615, 2.294), (.65, 2.256), (.68, 2.224), (.72, 2.212), (.80, 2.206), (.90, 2.200), (1.0, 2.192), (1.10, 2.182))
HALF = cs((-2.3, .835), (-1.9, .860), (-1.3, .872), (-.9, .872), (-.2, .876), (.6, .878), (1.3, .872), (1.6, .850), (1.9, .818), (2.3, .768))
SIDE = sm(6e-9, (.12, .030), (.20, .010), (.27, .006), (.34, .014), (.44, .013), (.56, .003), (.66, .000), (.75, .010), (.82, .027), (.88, .048), (.93, .066), (.965, .086), (1.0, .120), (1.05, .19), (1.10, .28))
BASE = pc((-2.3, .235), (-2.1, .225), (-1.6, .215), (-.9, .200), (.9, .205), (1.7, .235), (2.0, .265), (2.3, .300))
CROWN = lambda z: .055 + .145 * step(-.95, -2.15, z)
belt = lambda z: .055 * np.clip(z, -1.0, 1.7)
def body0(P):
    x, y, z = np.abs(P[..., 0]), P[..., 1], P[..., 2]; x2 = x * x
    rf, rr = np.hypot(z + ZW, y - .315), np.hypot(z - ZW + .012, y - .335)
    flare = .013 * bell((rf - .405) / .045) * step(.2, .42, y) + .013 * bell((rr - .405) / .050) * step(.2, .45, y)
    side = x - (HALF(z) - SIDE(y - belt(z) * step(.45, .85, y)) + flare)
    bt = step(1.45, 2.0, z); top = (y - (DECK(z) - CROWN(z) * (1 - bt) * x2 - bt * (.062 * x2 + .36 * x2 * x2))) * .95      # the boot lid is flat across and falls away at its sides
    front = (NOSE(y) + .37 * x2 + .19 * x2 ** 3 - z) * .93; back = z - (TAIL_(y) - .17 * x2 - .26 * x2 ** 3)
    low = smax(side, top, .11); low = smax(low, front, .12 + .06 * step(.55, .85, x)); low = smax(low, back, .10 + .06 * step(.5, .8, x) - .072 * step(.90, 1.0, y) * step(.66, .52, x)); low = smax(low, BASE(z) - y, .03)
    k = .05 * step(-.1, -.9, z) - .13 * step(.6, 1.2, z); zz = z - k * x2; roof = (y - (ROOF(zz) - .45 * step(1.75, 2.15, z) - .085 * x2 - .12 * x2 * x2)) * .90
    d = smax(y - .965, 0 * y, .04); w = GLASSW(z) - .36 * d - .45 * d * d; wall = (x - w) * .93
    cab = smax(smax(roof, wall, .045 + .04 * step(-.7, -.1, z)), .86 - y, .05); return smin(low, cab, .035 + .10 * step(1.0, 1.5, z) + .05 * step(-.85, -1.15, z))
GLASSW = cs((-1.4, .70), (-1.1, .765), (-.95, .790), (-.4, .806), (.2, .808), (.6, .803), (1.0, .790), (1.2, .775), (1.5, .735), (1.8, .68))
def line(*p): t, v = np.array(p, float).T; return lambda u: np.interp(u, t, v)
RIDGE = pc((.50, .345), (.536, .384), (.581, .451), (.645, .506), (.719, .552), (.756, .578), (.80, .60))                      # x by y: the crease beside the lamp
LIPF = pc((.38, .236), (.436, .262), (.523, .271), (.611, .283), (.73, .297), (.777, .310), (.80, .326), (.83, .330), (.90, .331)) # y by x: upper edge of the front lip
LIPR = pc((0, .437), (.56, .438), (.607, .428), (.65, .411), (.687, .415), (.707, .434), (.722, .462), (.74, .470), (.90, .448))   # and of the rear one
SKIRT = pc((-1.0, .350), (-.846, .350), (-.80, .296), (-.774, .280), (.2, .303), (.70, .317), (.785, .346), (.832, .395), (.94, .401), (1.0, .401))
HANDLE = ((.075, .873), (1.022, .917))
def body(P):                                                                # without the parts that stand proud or lie deeper: those have a field of their own, below
    x, y, z = np.abs(P[..., 0]), P[..., 1], P[..., 2]
    return body0(P) + np.where(z < -1.5, .013 * step(-.050, .090, x - RIDGE(y)) * step(.47, .62, y) * step(.88, .74, y) * step(.84, .60, x), 0)
def proud(t):                                                               # the skin moved out by t(x, y, z)
    return lambda P: body(P) - t(np.abs(P[..., 0]), P[..., 1], P[..., 2])
dish = lambda u, v, cu, cv, ru, rv, d: -d * step(1.0, .45, np.hypot((u - cu) / ru, (v - cv) / rv))
OWN = dict(lipF=proud(lambda x, y, z: .007 + .028 * step(.42, .62, x) - .014 * step(-1.95, -1.62, z)), lipR=proud(lambda x, y, z: .010), skirt=proud(lambda x, y, z: .012), pocket=proud(lambda x, y, z: -.024),
    bowlF=proud(lambda x, y, z: dish(z, y, .075, .873, .062, .043, .022)), bowlR=proud(lambda x, y, z: dish(z, y, 1.022, .917, .062, .043, .022)), dimple=proud(lambda x, y, z: dish(x, y, .664, .463, .048, .046, .026)))
for k in ('gA', 'gB', 'gQ'): OWN[k] = proud(lambda x, y, z: -.005)
for k in ('grille', 'intake'): OWN[k] = proud(lambda x, y, z: -.026)
E_ = np.eye(3) * .0015
def grad(F, P): return np.stack([F(P + e) - F(P - e) for e in E_], -1) / .003
def onto(P, n=2, F=None):                                                   # slide points onto the skin
    F = F or body
    for _ in range(n): g = grad(F, P); P = P - (F(P) / ((g * g).sum(-1) + 1e-9))[..., None] * g
    return P
unit = lambda v: v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)
normal = lambda P, F=None: unit(grad(F or body, P))
def nets(F, lo, hi, h):
    """triangles of F = 0 on a grid (surface nets), slid onto the function"""
    n = np.ceil((np.array(hi) - lo) / h).astype(int) + 1; ax = [lo[k] + h * np.arange(n[k]) for k in range(3)]; D = np.empty(n, 'f4')
    for i in range(n[0]): D[i] = F(np.stack(np.broadcast_arrays(ax[0][i], ax[1][:, None], ax[2][None]), -1))
    S = D < 0; m = n - 1; c = np.zeros(m, 'i1'); sl = lambda a, b: slice(a, n[b] - 1 + a)
    for i in (0, 1):
        for j in (0, 1):
            for k in (0, 1): c += S[sl(i, 0), sl(j, 1), sl(k, 2)]
    act = (c > 0) & (c < 8); idx = np.full(m, -1, 'i8'); C = np.argwhere(act); idx[act] = np.arange(len(C)); V = np.zeros((len(C), 3)); w = np.zeros(len(C))
    for a in range(3):
        for u in (0, 1):
            for v in (0, 1):
                o = np.zeros(3, int); o[(a + 1) % 3], o[(a + 2) % 3] = u, v; e = np.eye(3, dtype=int)[a]; p, q = C + o, C + o + e; d0, d1 = D[tuple(p.T)], D[tuple(q.T)]; s = (d0 < 0) != (d1 < 0); t = d0[s] / (d0[s] - d1[s]); V[s] += p[s] + t[:, None] * e; w[s] += 1
    V = V / w[:, None] * h + lo; T = []
    for a in range(3):
        b, c_ = (a + 1) % 3, (a + 2) % 3; s0 = [slice(1, m[k]) for k in range(3)]; s0[a] = slice(0, m[a]); s1 = list(s0); s1[a] = slice(1, m[a] + 1); A, B = S[tuple(s0)], S[tuple(s1)]; I = np.argwhere(A != B); off = np.ones(3, int); off[a] = 0; I = I + off; f = A[tuple((I - off).T)]; eb, ec = np.eye(3, dtype=int)[b], np.eye(3, dtype=int)[c_]
        q = [idx[tuple((I - x).T)] for x in (eb + ec, ec, 0 * eb, eb)]; q = np.stack(q, 1); q[~f] = q[~f][:, ::-1]; T += [q[:, [0, 1, 2]], q[:, [0, 2, 3]]]
    return onto(V, 3, F), np.concatenate(T)
# ---- outlines, read off photographs with solved cameras: where panels, lamps and windows end
import shapely, shapely.geometry as sg, shapely.affinity
from build_atv import Mesh, GEN, PAINT, CHROME, GLASS, HEAD, TAIL, BLINK, TYRE, ALLOY, LENS, PLATE, MIRROR, DISC, MAN, V as v3, l2s, APP
from build_cars import person; REV = 15
def curve(p, n=14):                                                         # a smooth line through points; None between points marks a corner
    runs, r = [], []
    for q in p:
        if q is None: runs.append(r); r = [r[-1]]
        else: r.append(q)
    runs.append(r); o = []
    for r in runs:
        r = np.array(r, float)
        if len(r) < 3: o.append(r); continue
        t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(r, axis=0), axis=1) ** .5)]; u = np.unique(np.concatenate([np.linspace(a, b, n) for a, b in zip(t[:-1], t[1:])])); o.append(CubicSpline(t, r)(u))
    return np.concatenate(o)
class Shape:                                                                # signed distance to a rounded outline in one of the four views
    def __init__(s, p, view, r=.0, grow=0., raw=None):
        s.view = view; g = sg.Polygon(curve(p + [None, p[0]])) if raw is None else raw; g = g.buffer(0)
        if r: g = g.buffer(-r).buffer(2 * r).buffer(-r)
        if grow: g = g.buffer(grow)
        s.g = g; b = np.array(g.segmentize(.02).exterior.coords); s.a, s.d = b[:-1], np.diff(b, axis=0); s.l = (s.d ** 2).sum(1) + 1e-18; s.lo, s.hi = b.min(0) - .06, b.max(0) + .06
    def uv(s, P):
        x, y, z = P[..., 0], P[..., 1], P[..., 2]; w = s.view
        return dict(side=(z, y), front=(x, y), rear=(x, y), top=(x, z), lampf=((x + z) * .7071, y), lampr=((x - z) * .7071, y))[w]
    def ok(s, P):
        x, y, z = P[..., 0], P[..., 1], P[..., 2]; return dict(side=x > .40, front=z < -1.55, rear=z > 1.7, top=y > .74, lampf=(z < -1.3) & (x > .3), lampr=(z > 1.5) & (x > .2))[s.view]
    def __call__(s, P):
        u, v = s.uv(P); o = np.full(u.shape, .06); m = s.ok(P) & (u > s.lo[0]) & (u < s.hi[0]) & (v > s.lo[1]) & (v < s.hi[1]); q = np.stack([u[m], v[m]], -1)
        if len(q):
            d = np.empty(len(q))
            for i in range(0, len(q), 20000): w = q[i:i + 20000, None] - s.a[None]; t = ((w * s.d).sum(-1) / s.l).clip(0, 1); d[i:i + 20000] = np.sqrt(((w - t[..., None] * s.d) ** 2).sum(-1).min(1))
            o[m] = np.where(shapely.contains_xy(s.g, q[:, 0], q[:, 1]), -d, d)
        return o
def pts(t, a, b): f = [float(w) for w in t.replace(',', ' ').split()]; return [(f[i + a], f[i + b]) for i in range(0, len(f), 3)]
arch = lambda z, y, r, w: [(z - w, -.1), (z - w, .24), None, (z - w, .24), (z - w * .985, .385), (z - w * .84, .52), (z - w * .60, .615), (z - w * .30, r - .012), (z, r), (z + w * .30, r - .012), (z + w * .60, .615), (z + w * .84, .52), (z + w * .985, .385), (z + w, .24), None, (z + w, -.1), None]
o = 1.2                                                                     # beyond the middle: outlines that cross it
S = {}
S['archF'] = Shape([(-1.678, -.1), None, (-1.678, .217), (-1.667, .370), (-1.620, .509), (-1.534, .605), (-1.424, .662), (-1.301, .679), (-1.178, .660), (-1.080, .603), (-1.000, .505), (-.949, .394), (-.927, .284), (-.924, .214), None, (-.924, -.1), None], 'side')
S['archR'] = Shape([(.916, -.1), None, (.916, .219), (.922, .385), (.960, .510), (1.041, .620), (1.150, .682), (1.288, .706), (1.412, .686), (1.523, .623), (1.594, .546), (1.638, .447), (1.653, .350), (1.653, .274), None, (1.653, -.1), None], 'side')
S['ws'] = Shape([(-o, -.414), (0, -.414), (.25, -.404), (.45, -.372), (.568, -.317), None, (.604, -.387), (.655, -.570), (.677, -.718), (.692, -.837), (.697, -.962), (.690, -1.088), None, (.632, -1.204), (.52, -1.275), (.374, -1.325), (.2, -1.343), (0, -1.350), (-o, -1.350), None], 'top', .022)
S['wsG'] = Shape([(-o, -.456), (0, -.456), (.25, -.446), (.44, -.414), (.540, -.368), None, (.570, -.420), (.622, -.590), (.644, -.730), (.656, -.850), (.655, -.950), None, (.60, -1.03), (.45, -1.095), (.25, -1.128), (0, -1.138), (-o, -1.138), None], 'top', .03)
S['bl'] = Shape([(-o, 1.052), (0, 1.052), (.2, 1.042), (.39, 1.012), (.495, .982), None, (.536, 1.107), (.568, 1.256), (.594, 1.396), (.616, 1.533), (.624, 1.629), None, (.597, 1.690), (.524, 1.725), (.348, 1.768), (0, 1.790), (-o, 1.790), None], 'top', .04)
S['blG'] = Shape([(-o, 1.09), (0, 1.09), (.2, 1.08), (.37, 1.052), (.452, 1.030), None, (.490, 1.140), (.520, 1.270), (.548, 1.400), (.572, 1.530), (.580, 1.62), None, (.54, 1.665), (.45, 1.700), (.30, 1.730), (0, 1.748), (-o, 1.748), None], 'top', .05)
S['dlo'] = Shape([(-.966, .950), None, (-.946, .972), (-.853, 1.038), (-.757, 1.102), (-.635, 1.190), (-.484, 1.271), (-.331, 1.328), (-.164, 1.358), (.004, 1.370), (.214, 1.378), (.424, 1.379), (.564, 1.374), (.703, 1.362), (.842, 1.339), (.938, 1.298), (1.018, 1.236), (1.085, 1.167), (1.137, 1.099), (1.174, 1.050), None, (.691, 1.035), (.209, 1.016), (-.410, .966), (-.685, .942), (-.86, .931), (-.95, .932), None], 'side', .010)
S['gA'] = Shape([(-.690, .966), (-.690, 1.068), None, (-.675, 1.082), (-.551, 1.172), (-.414, 1.248), (-.275, 1.303), (-.136, 1.331), (.020, 1.343), (.171, 1.348), None, (.187, 1.335), (.150, 1.180), (.113, 1.030), None, (-.250, 1.001), (-.690, .963), None], 'side', .008)
S['gB'] = Shape([(.292, 1.041), (.300, 1.200), (.311, 1.350), None, (.493, 1.356), (.702, 1.345), (.822, 1.322), None, (.808, 1.180), (.788, 1.057), None], 'side', .008)
S['gQ'] = Shape([(.832, 1.059), (.850, 1.200), (.868, 1.300), None, (.950, 1.258), (1.031, 1.186), (1.092, 1.120), (1.132, 1.072), None], 'side', .006)
S['dF'] = Shape([(-.847, 1.02), (-.857, .952), (-.885, .886), (-.901, .778), (-.900, .684), (-.889, .546), (-.866, .421), (-.847, .338), (-.827, .296), (-.792, .279), None, (.054, .295), (.210, .300), None, (.189, .471), (.178, .610), (.176, .747), (.187, .883), (.202, 1.017), (.204, 1.04), None], 'side', .015)
S['dR'] = Shape([(.204, 1.05), (.202, 1.017), (.187, .883), (.176, .747), (.178, .610), (.189, .471), (.210, .300), None, (.48, .308), (.700, .314), (.755, .333), (.824, .406), (.959, .594), (1.096, .743), (1.166, .824), (1.208, .898), (1.213, .945), (1.198, .993), (1.174, 1.050), (1.15, 1.09), None], 'side')
S['fuel'] = Shape([(1.336, 1.003), None, (1.548, 1.003), None, (1.548, .861), None, (1.336, .861), None], 'side', .035)
S['lamp'] = Shape(pts('.526,.579,-2.060 .523,.600,-2.048 .524,.624,-2.035 .534,.680,-1.997 .553,.722,-1.957 .578,.756,-1.912', 0, 1) and [((x + z) * .7071, y) for x, y, z in ((.526, .579, -2.060), (.524, .624, -2.035), (.534, .680, -1.997), (.553, .722, -1.957), (.578, .753, -1.912))] + [None] + [((x + z) * .7071, y) for x, y, z in ((.634, .767, -1.864), (.687, .775, -1.813), (.755, .784, -1.732), (.797, .792, -1.652), (.821, .794, -1.572))] + [None] + [((x + z) * .7071, y) for x, y, z in ((.834, .764, -1.591), (.839, .728, -1.645), (.834, .690, -1.710), (.803, .664, -1.786), (.766, .644, -1.855), (.721, .623, -1.915), (.668, .608, -1.965), (.590, .590, -2.029))] + [None], 'lampf', .010)
S['amberF'] = Shape([((.80 - 1.70) * .7071, .60), ((.80 - 1.665) * .7071, .84), None, (-.45, .84), None, (-.45, .60), None], 'lampf')
S['grille'] = Shape([(-o, .690), (.079, .692), (.250, .699), (.392, .704), (.434, .700), None, (.417, .649), (.391, .603), None, (.355, .578), (.290, .571), (.200, .566), None, (.119, .558), (.05, .545), (0, .543), (-o, .543), None], 'front', .010)
S['intake'] = Shape([(-o, .394), (.25, .394), (.458, .393), None, (.459, .361), (.435, .316), (.406, .294), None, (.306, .286), (.112, .282), (-o, .281), None], 'front', .012)
S['fog'] = Shape([(.649, .321), None, (.672, .356), (.702, .393), (.733, .420), (.765, .437), (.792, .443), None, (.7925, .398), (.787, .355), (.776, .336), None, (.732, .327), (.677, .322), None], 'front', .006)
R_ = lambda x, z: (x - z) * .7071
S['tail'] = Shape([(R_(x, z), y) for x, y, z in ((.789, .927, 1.876), (.779, .940, 1.896), (.747, .954, 1.975), (.683, .960, 2.061), (.597, .963, 2.113))] + [None] + [(R_(x, z), y) for x, y, z in ((.527, .963, 2.134), (.502, .947, 2.145), (.470, .904, 2.160), (.430, .828, 2.172), (.400, .785, 2.177))] + [None] + [(R_(x, z), y) for x, y, z in ((.474, .764, 2.163), (.573, .768, 2.139), (.620, .774, 2.124), (.664, .789, 2.106), (.701, .806, 2.081), (.748, .819, 2.032), (.780, .826, 1.977), (.792, .835, 1.945), (.795, .877, 1.909))] + [None], 'lampr', .012)
ell = lambda x, y, rx, ry, view: Shape(None, view, raw=sg.Polygon([(x + rx * math.cos(a), y + ry * math.sin(a)) for a in np.linspace(0, 2 * pi, 40)[:-1]]))
S['amberR'] = ell(.640, .868, .035, .045, 'rear'); S['rev'] = ell(.503, .850, .042, .040, 'rear')
S['bowlF'] = ell(.075, .873, .062, .043, 'side'); S['bowlR'] = ell(1.022, .917, .062, .043, 'side'); S['dimple'] = ell(.664, .463, .048, .046, 'rear')
S['pocket'] = Shape([(-o, .951), (0, .951), (.370, .951), None, (.322, .850), None, (.278, .748), None, (0, .748), (-o, .748), None], 'rear', .008)
HOODX = pc((-1.95, .572), (-1.915, .600), (-1.86, .652), (-1.819, .690), (-1.736, .738), (-1.64, .770), (-1.52, .787), (-1.43, .791), (-1.339, .785), (-1.26, .772), (-1.20, .752), (-1.152, .730), (-1.088, .698), (-.9, .68))
def hood(P):                                                                # < 0 on the bonnet: behind the front edge, inside the side edges
    x, y, z = P[..., 0], P[..., 1], P[..., 2]; f = np.interp(x, [0, .08, .2, .344, .44, .50, .548, .60, .8], [-2.032, -2.030, -2.012, -1.982, -1.955, -1.936, -1.922, -1.908, -1.85]); return np.where((z < -.8) & (y > .60), np.maximum(smax((f - z) * .8, x - HOODX(z), .02), z + 1.075), .06)
LIDX = pc((.60, .420), (.64, .432), (.672, .470), (.692, .518), (.726, .561), (.761, .584), (.85, .600), (.967, .602), (1.02, .594), (1.062, .572), (1.12, .565), (1.4, .56))
def lid(P): x, y, z = P[..., 0], P[..., 1], P[..., 2]; return np.where((z > 1.6) & (y > .60), smax(x - LIDX(y), .672 - y, .06), .06)
seamF = line((-1.95, .800), (-1.85, .740), (-1.748, .686), (-1.674, .654), (-1.561, .604), (-1.4, .53)); seamR = line((1.30, .610), (1.36, .660), (1.391, .693), (1.415, .713), (1.439, .727), (1.47, .736), (1.509, .741), (1.60, .744), (1.70, .746), (1.788, .752), (1.825, .762), (1.858, .778), (1.90, .806), (1.937, .838), (2.0, .885), (2.05, .90))
def bumpF(P): y, z = P[..., 1], P[..., 2]; return np.where((z < -1.45), (y - seamF(z)) * .85, .06)
lipF = lambda P: np.where((P[..., 2] < -1.5) & (P[..., 0] > .30), P[..., 1] - LIPF(P[..., 0]), .06); lipR = lambda P: np.where(P[..., 2] > 1.6, P[..., 1] - LIPR(P[..., 0]), .06); skirt = lambda P: np.where((np.abs(P[..., 2]) < 1.0) & (P[..., 0] > .7), P[..., 1] - SKIRT(P[..., 2]), .06)
def bumpR(P): y, z = P[..., 1], P[..., 2]; return np.where((z > 1.25), (y - seamR(z)) * .9, .06)
under = lambda P: P[..., 1] - BASE(P[..., 2]) - .007
well = lambda P: np.where(P[..., 1] < .30, .50 - P[..., 0], -.06)
REG = 'body hood lid doorF doorR bumpF bumpR fuel glassW bandW glassB bandB frame gA gB gQ lamp tail tailL amberR rev grille intake fog under gone lipF lipR skirt pocket bowlF bowlR dimple'.split(); I_ = {n: i for i, n in enumerate(REG)}
SMOOTH = dict(lipF='bumpF', lipR='bumpR', skirt='body', pocket='lid', bowlF='doorF', bowlR='doorR', dimple='bumpR')
def region(P):
    f = {k: s(P) < 0 for k, s in S.items()}; r = np.zeros(len(P), int); x, y, z = P.T
    def put(n, m): r[m] = I_[n]
    put('bumpF', bumpF(P) < 0); put('bumpR', bumpR(P) < 0); put('hood', hood(P) < 0); put('lid', lid(P) < 0); put('fuel', f['fuel']); put('skirt', skirt(P) < 0); put('lipF', lipF(P) < 0); put('lipR', lipR(P) < 0); put('doorF', f['dF']); put('doorR', f['dR']); put('pocket', f['pocket']); put('bowlF', f['bowlF']); put('bowlR', f['bowlR']); put('dimple', f['dimple'])
    put('frame', f['dlo']); put('gA', f['gA']); put('gB', f['gB']); put('gQ', f['gQ']); put('bandW', f['ws']); put('glassW', f['ws'] & f['wsG']); put('bandB', f['bl']); put('glassB', f['bl'] & f['blG'])
    put('lamp', f['lamp']); put('tail', f['tail']); put('tailL', f['tail'] & (lid(P) < 0)); put('amberR', f['amberR']); put('rev', f['rev']); put('grille', f['grille']); put('intake', f['intake']); put('fog', f['fog'])
    put('under', under(P) < 0); put('gone', (f['archF'] | f['archR']) & (well(P) < 0)); return r
# ---- cutting
def split(M, F, h, snap=True):
    V, T, L = M; d = F(V)
    if snap:
        i = np.where((np.abs(d) < .24 * h) & (np.abs(d) > 1e-7) & ~L)[0]; near = np.zeros(len(V), bool); s = np.sign(d); a = s[T]; near[T[(a.min(1) < 0) & (a.max(1) > 0)].ravel()] = True; i = i[near[i]]
        if len(i):
            P = V[i]
            for _ in range(2): n = normal(P); g = grad(F, P); g -= (g * n).sum(-1, keepdims=True) * n; P = onto(P - (F(P) / np.maximum((g * g).sum(-1), .05))[:, None] * g, 1)
            ok = np.linalg.norm(P - V[i], axis=1) < .45 * h; V[i[ok]] = P[ok]; d[i[ok]] = 0; L[i[ok]] = True
    d[np.abs(d) < 1e-7] = 0; s = np.sign(d); a = s[T]; E = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]); x = s[E[:, 0]] * s[E[:, 1]] < 0; k = np.sort(E[x], 1); u, inv = np.unique(k, axis=0, return_inverse=True); inv = inv.ravel()
    if not len(u): return V, T, L
    t = (d[u[:, 0]] / (d[u[:, 0]] - d[u[:, 1]]))[:, None]; P = V[u[:, 0]] * (1 - t) + V[u[:, 1]] * t; P = onto(P, 1)
    if snap:
        n = normal(P); g = grad(F, P); g -= (g * n).sum(-1, keepdims=True) * n; st = (F(P) / np.maximum((g * g).sum(-1), .05))[:, None] * g; st *= np.minimum(1, .3 * h / (np.linalg.norm(st, axis=1, keepdims=True) + 1e-9)); P = onto(P - st, 1)
    m = np.full(len(E), -1); m[x] = len(V) + inv; m = m.reshape(3, -1).T; V = np.r_[V, P]; L = np.r_[L, np.ones(len(P), bool)]; c = (m >= 0).sum(1); out = [T[c == 0]]
    q = T[c == 1]; mm = m[c == 1]; r = mm.argmax(1); j = np.arange(len(q)); A, B, C, X = q[j, r], q[j, (r + 1) % 3], q[j, (r + 2) % 3], mm[j, r]; out += [np.stack([A, X, C], 1), np.stack([X, B, C], 1)]
    q = T[c == 2]; mm = m[c == 2]; r = (mm < 0).argmax(1); j = np.arange(len(q)); A, B, C = q[j, r], q[j, (r + 1) % 3], q[j, (r + 2) % 3]; X, Y = mm[j, (r + 1) % 3], mm[j, (r + 2) % 3]; out += [np.stack([X, C, Y], 1), np.stack([A, B, X], 1), np.stack([A, X, Y], 1)]      # X on BC, Y on CA
    return V, np.concatenate(out), L
def skin(h):
    V, T = nets(body, np.array([-1.5 * h, .12, -2.32]), [.94, 1.50, 2.38], h); M = V, T, np.zeros(len(V), bool); M = split(M, lambda P: P[..., 0], h); V, T, L = M; k = V[T].mean(1)[:, 0] > 0; T = T[k]; V[np.abs(V[:, 0]) < 1e-4, 0] = 0; M = V, T, L
    for F in [under, S['archF'], S['archR'], well] + [S[k] for k in 'ws wsG bl blG dlo gA gB gQ lamp tail grille intake fog'.split()] + [hood, lid, S['dF'], S['dR'], bumpF, bumpR, lipF, lipR, skirt] + [S[k] for k in 'fuel amberR rev pocket bowlF bowlR dimple'.split()]: M = split(M, F, h)
    V, T, L = M; R = region(V[T].mean(1)); k = R != I_['gone']; V = onto(V, 5); V[np.abs(V[:, 0]) < 2e-4, 0] = 0; return V, T[k], R[k]
def thin(V, T, N, err, w, n=100):                                           # meshoptimizer, error in metres
    for _ in range(4): T = thin1(V, T, N, err, w, n)
    return T
def thin1(V, T, N, err, w, n):
    ix = T.astype('u4').ravel().copy(); d = np.empty_like(ix); k = mo.simplify_with_attributes(d, ix, V.astype('f4'), N.astype('f4'), np.full(3, w, 'f4'), target_index_count=max(n * 3, 12), target_error=err, options=mo.SIMPLIFY_ERROR_ABSOLUTE); return d[:k].reshape(-1, 3).astype('i8')
def panels(M, err, w, fine):
    """thin the whole skin at once, every region with corners of its own, so neighbours keep the same border -> [name, points, normals, triangles, id of each point in the skin]"""
    V, T, R = M; k = T.ravel() * 64 + np.repeat(R, 3); u, inv = np.unique(k, return_inverse=True); T2 = inv.reshape(-1, 3); V2 = V[u // 64].copy(); r = u % 64; N = normal(V2)
    if fine:
        for q in FLUSH: m = r == I_[q]; V2[m] = onto(V2[m], 3, OWN[q]); N[m] = normal(V2[m], OWN[q])
    T2 = thin(V2, T2, N, err, w); o = {}
    for i, q in enumerate(REG):
        t = T2[r[T2[:, 0]] == i]
        if len(t): j, t = np.unique(t, return_inverse=True); o[q] = [V2[j], N[j], t.reshape(-1, 3), u[j] // 64]
    return o
GLUE = {frozenset(p.split()) for p in ('glassW bandW', 'glassB bandB', 'tail amberR', 'tailL rev', 'tail rev', 'tailL amberR', 'doorF bowlF', 'doorR bowlR', 'bumpR dimple', 'lipR dimple')}
DARK = (.012, .012, .013)
FLUSH, LIPS, HOST, PANES, OPEN, POCKET = ('bowlF', 'bowlR', 'dimple'), ('lipF', 'lipR', 'skirt'), ('bumpF', 'bumpR', 'body'), ('gA', 'gB', 'gQ'), ('grille', 'intake', 'fog'), ('pocket',)     # build_rav4.py has its own
def edges(O):
    """gives every panel a rounded edge and a wall going in -> [points 4 x 3, normals, painted?] strips, and moves the borders of the panels"""
    who = {}; out = []
    B = {}
    for q, (V, N, T, id_) in O.items():
        E = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]); third = np.concatenate([T[:, 2], T[:, 0], T[:, 1]]); u, inv, n = np.unique(np.sort(E, 1), axis=0, return_inverse=True, return_counts=True); m = n[inv.ravel()] == 1; B[q] = E[m], third[m]
        for a, b in E[m]: who.setdefault((min(id_[a], id_[b]), max(id_[a], id_[b])), []).append(q)
    at = {}
    for q in LIPS: V, N, T, id_ = O[q]; at.update(zip(id_, onto(V, 3, OWN[q])))
    V, N, T, id_ = O['under']
    for i, j in enumerate(id_):
        if j in at: V[i] = at[j]                                            # the floor follows the lips out
    for q, (V, N, T, id_) in O.items():
        E, th = B[q]; P0 = V.copy(); own = OWN.get(q); flush = q in FLUSH
        if own and not flush: V[:] = onto(V, 3, own); N[:] = normal(V, own)
        n = len(V); A = np.zeros((n, 3, 3)); rhs = np.zeros((n, 3)); g = np.zeros(n); bv = np.zeros(n); D = np.zeros(n); O_ = np.zeros((n, 3)); todo = []
        for (a, b), t in zip(E, th):
            if P0[a, 0] < 1e-6 and P0[b, 0] < 1e-6: w = None
            else: s = [x for x in who[(min(id_[a], id_[b]), max(id_[a], id_[b]))] if x != q]; w = s[0] if s else 'arch'
            d = V[b] - V[a]; m = np.cross(N[a] + N[b], d); m /= np.linalg.norm(m) + 1e-12; m *= np.sign(m @ (V[t] - V[a])) or 1
            sink = q in PANES + OPEN + POCKET; e = None
            if w is None or sink or frozenset((q, w)) in GLUE or 'under' in (q, w): pass
            elif w == 'arch': e = (0, .005, .024)
            elif w in PANES: e = (0, .001, .0055)
            elif w in OPEN: e = (0, .005, .0265)
            elif w in POCKET: e = (0, .003, .0245)
            elif q in LIPS: e = (0, .003, .014 if w not in HOST else .003)
            elif w in LIPS and q in HOST: pass
            elif 'frame' in (q, w) or 'bandW' in (q, w) or 'bandB' in (q, w): e = (.0010, .0012, .010)
            else: e = (.0017, .0018, .015)
            for v in (a, b):
                A[v] += np.outer(m, m)
                if e: rhs[v] += m * (e[0] + e[1]); g[v] = max(g[v], e[0]); bv[v] = max(bv[v], e[1]); D[v] = max(D[v], e[2]); O_[v] -= m
            if e: todo.append((a, b, w))
        if not todo: continue
        i = np.unique([t[:2] for t in todo]); A += np.einsum('ni,nj->nij', N, N) + np.eye(3) * 1e-3; s = np.linalg.solve(A[i], rhs[i][..., None])[..., 0]; L = np.linalg.norm(s, axis=1); cap = 2.2 * (g[i] + bv[i]); s *= np.minimum(1, cap / (L + 1e-9))[:, None]; f = (g[i] / (g[i] + bv[i] + 1e-9))[:, None]
        r0, r1, r2 = P0 * 0, P0 * 0, P0 * 0; w = unit(O_[i]); keep = V[i].copy(); r0[i] = keep + s; r1[i] = keep + s * f - N[i] * bv[i, None]; r2[i] = P0[i] - N[i] * D[i, None]; V[i] = r0[i]; nw = P0 * 0; nw[i] = w; n1 = unit(N * .45 + nw)
        for a, b, w in todo:
            out.append((q, [r0[a], r0[b], r1[b], r1[a]], [N[a], N[b], n1[b], n1[a]], True)); out.append((q, [r1[a], r1[b], r2[b], r2[a]], [nw[a], nw[b], nw[b], nw[a]], q in LIPS or w in POCKET + ('arch',)))
    return out
# ---- things laid on the skin
VIEW = dict(front=((0, 1, -2.6), (0, 0, 1)), rear=((0, 1, 2.6), (0, 0, -1)), side=((1.2, 1, 2), (-1, 0, 0)), top=((0, 1.7, 2), (0, -1, 0)))
def cast(view, Q, F=body):
    """points of a view (u, v) -> points on the skin"""
    Q = np.asarray(Q, float); u, v = Q[..., 0], Q[..., 1]; o_ = np.zeros(u.shape)
    if view in ('front', 'rear'): P = np.stack([u, v, o_ + VIEW[view][0][2]], -1)
    elif view == 'side': P = np.stack([o_ + 1.2, v, u], -1)
    else: P = np.stack([u, o_ + 1.7, v], -1)
    d = np.array(VIEW[view][1], float)
    for _ in range(400):
        f = F(P); P = P + np.clip(f * .5, -.004, .03)[..., None] * d
        if np.abs(f).max() < 1e-5: break
    return P
def flat(g):                                                                # triangles of a shapely area
    import mapbox_earcut as ec; r = []
    for p in getattr(g, 'geoms', [g]):
        if p.area < 1e-9: continue
        rings = [np.array(q.coords)[:-1] for q in (p.exterior, *p.interiors)]; v = np.concatenate(rings); t = ec.triangulate_float64(v, np.cumsum([len(q) for q in rings]).astype('u4')).reshape(-1, 3); r.append((v, t, rings))
    return r
def decal(m, g, view, lift, k, col, thick=0., F=body, seg=.03, uv=None, top=False, **o_):
    """an area drawn in a view, laid on the skin, `lift` above it, with sides `thick` deep"""
    for v, t, rings in flat(g.segmentize(seg)):
        p = cast(view, v, F); n = normal(p, F); p = p + n * lift; b0, b1 = v.min(0), v.max(0); q = (v - b0) / (b1 - b0 + 1e-9) if uv is None else np.tile(uv, (len(v), 1)); m.tri(p[t], n[t], q[t], k, col, **o_)
        if thick:
            j = 0
            for r in rings:
                i = np.arange(len(r)) + j; i2 = np.roll(i, -1); j += len(r); e = p[i2] - p[i]; w = unit(np.cross(e, n[i])); a = p[i], p[i2], p[i2] - n[i2] * thick, p[i] - n[i] * thick; ar = np.sum(r[:, 0] * np.roll(r[:, 1], -1) - r[:, 1] * np.roll(r[:, 0], -1)); c = p[i].mean(0)
                w *= np.sign((w * (p[i] - c)).sum()) * (1 if j == len(r) else -1) or 1
                up = w[:, 1] > -.2 if top else w[:, 1] < 9
                for x in ((0, 1, 2), (0, 2, 3)): m.tri(np.stack([a[y] for y in x], 1)[up], np.repeat(w[:, None], 3, 1)[up], np.zeros((up.sum(), 3, 2)), k, col, **o_)
# ---- parts
CHR, ALU, GLS = dict(k=GEN, col=(.62, .62, .64), me=1., ro=.10), dict(k=ALLOY, col=(.50, .51, .53), me=.75, ro=.30), (.035, .045, .045)
IN, SEAT_, TRIM = (.034, .034, .036), (.050, .050, .053), (.30, .30, .31)
both = (-1, 1)
def wheel(m, i, x, z, l):                                                   # 205/55 R16 on the ten-spoke wheel of the S: spokes in five pairs
    s = 1 if x > 0 else -1; X = abs(x); c = (0, RT, z); seg = [48, 20, 12][l]; m.part = 1 + i; R0 = .2145; w = .1025
    P = lambda q: [((X + a) * s, r) for a, r in q]; lt = lambda q, **o: m.lathe(P(q), c, seg=seg, **o)
    tyre = [(.078, R0), (.090, .224), (.0995, .246), (w, .264), (.0985, .286), (.088, .3035), (.074, .3125), (.050, .3155), (0, RT), (-.050, .3155), (-.074, .3125), (-.090, .300), (-w, .262), (-.090, .224), (-.078, R0)]
    lt(tyre if l == 0 else tyre[0:15:3] if l == 1 else [tyre[0], tyre[4], tyre[8], tyre[12]], k=TYRE, col=(.021, .021, .022), ro=.8)
    if l == 2: lt([(.080, R0), (.066, .200), (.070, .10), (.078, .002)], k=ALLOY, col=(.34, .345, .355), me=.6, ro=.4); return
    lt([(.079, .2165), (.0845, .2145), (.0835, .2085), (.076, .2045), (.062, .1985), (.040, .1905), (-.076, .184)] if l == 0 else [(.082, .2165), (.076, .203), (.040, .190), (-.05, .184)], **ALU)
    if l: lt([(.030, .190), (.028, .02)], k=GEN, col=(.05, .05, .052), ro=.6)
    n = 9 if l == 0 else 3
    for j in range(5):
        for q in both:
            t = np.linspace(0, 1, n); r = .040 + t * (.2025 - .040); an = 2 * pi * j / 5 + pi / 2 + q * (.345 - .040 * t); hw = .0125 + .0150 * t ** 1.15; xo = .0745 - .014 * (1 - t) ** 2 + .012 * np.sin(t * pi) * .55
            sec = [(-1, -.030), (-1, -.0075), (-.92, -.0060), (-.12, 0), (.12, 0), (.92, -.0045), (1, -.0060), (1, -.030)] if l == 0 else [(-1, -.018), (-.9, -.004), (.9, -.003), (1, -.018)]; sec = sec if q > 0 else [(-u, d) for u, d in sec[::-1]]; G = []
            for u, d in sec: G.append(np.stack([(X + xo + d) * s, RT + r * np.sin(an) + u * hw * np.cos(an), z + (r * np.cos(an) - u * hw * np.sin(an))], 1))
            G = np.array(G)
            for a in range(len(sec) - 1): m.grid(G[a:a + 2], out=np.stack([(G[a:a + 2, :, 0].mean(1) - .05 * s), G[a:a + 2, :, 1].mean(1) - 0, G[a:a + 2, :, 2].mean(1)], 1) if 0 < a < len(sec) - 2 else (G[0] + G[-1]).mean(0) * .5 + np.array([-.01 * s, 0, 0]), **ALU)
    lt([(.020, .066), (.052, .064), (.060, .058), (.061, .036), (.068, .033)], **ALU); lt([(.068, .033), (.074, .030), (.076, .022), (.077, .002)], **ALU)
    if l: return
    lt([(.0775, .013), (.0785, .012), (.0785, .009), (.0775, .008)], **CHR)
    for j in range(5): a = 2 * pi * j / 5 - pi / 2; q = V3(0, math.sin(a), math.cos(a)) * .0500; m.lathe([((X + .050) * s, .0105), ((X + .0675) * s, .0100), ((X + .072) * s, .0065), ((X + .0725) * s, .001)], (0, RT + q[1], z + q[2]), GEN, (.30, .30, .31), 8, me=1., ro=.3)
    lt([(.034, .150), (.034, .070), (.020, .068)], k=DISC, col=(.30, .30, .30), me=.8, ro=.35); lt([(.034, .150), (.012, .150), (.012, .060)], k=DISC, col=(.20, .19, .18), me=.6, ro=.5); lt([(-.05, .183), (-.05, .02)], k=GEN, col=(.02, .02, .02))
    m.part = 120 + i; q = 1 if z < 0 else -1; m.box(((X + .022) * s, RT + .035, z + q * .122), (.034, .058, .030), GEN, (.10, .10, .105), .012, me=.3)
V3 = lambda *a: np.array(a, float)
def polar(m, c, ax, prof, seg, **o):                                        # a dish turned round an axis through c: (depth along the axis, radius)
    ax = unit(np.asarray(ax, float)); x = unit(np.cross(ax, [0, 1, 0])); y = np.cross(x, ax); a = np.linspace(0, 2 * pi, seg + 1); G = np.array([np.asarray(c) + ax * d + r * (np.cos(a)[:, None] * x + np.sin(a)[:, None] * y) for d, r in prof]); m.grid(G, closed=True, out=np.asarray(c) - ax * .5 if o.pop('front', True) else np.asarray(c) + ax * .5, **o)
def disc(m, c, ax, r, seg, k, col, rings=2, dome=0., **o):                          # a round face with uv over the whole lamp
    ax = unit(np.asarray(ax, float)); x = unit(np.cross([0, 1, 0], ax)); y = np.cross(ax, x); a = np.linspace(0, 2 * pi, seg + 1); rr = np.linspace(0, 1, rings + 1); P = np.array([[np.asarray(c) + ax * dome * (1 - q * q) + r * q * (math.cos(t) * x + math.sin(t) * y) for t in a] for q in rr]); U = np.array([[(.5 + .5 * q * math.cos(t), .5 + .5 * q * math.sin(t)) for t in a] for q in rr])
    for i in range(rings):
        for j in range(seg):
            for t in (((i, j), (i + 1, j), (i + 1, j + 1)), ((i, j), (i + 1, j + 1), (i, j + 1))): m.tri([[P[q] for q in t]], np.tile(ax, (1, 3, 1)), [[U[q] for q in t]], k, col, **o)
def sheet(m, M, q, F, err, k, col, mirror=True, **o):                        # one region of the fine skin, pushed onto another function
    V, T, R = M; t = T[R == I_[q]]; j, t = np.unique(t, return_inverse=True); v = V[j].copy(); t = t.reshape(-1, 3); v = onto(v, 6, F); n = normal(v, F); t = thin(v, t, n, err, .02)
    for s in both if mirror else (1,): m.tri((v * [s, 1, 1])[t], (n * [s, 1, 1])[t], np.zeros((*t.shape, 2)), k, col, **o)
def twin(m, f):                                                              # builds f on the right and mirrors it
    q = Mesh(m.l); q.part = m.part; f(q)
    for p, n, uv, *r in q.T: m.T.append((p, n, uv, *r)); m.T.append((p * [-1, 1, 1], n * [-1, 1, 1], uv, *r))
def lampf(m, M, l):
    s = S['lamp']; F = proud(lambda x, y, z: -.006 - .050 * step(0, .035, -s(np.stack([x, y, z], -1))))
    sheet(m, M, 'lamp', F, .002, GEN, (.030, .030, .033), ro=.25, me=.5)
    def f(m):
        for (x, y, z), r, d in (((.590, .665, -1.968), .050, .030), ((.695, .698, -1.880), .056, .034)):
            c = V3(x, y, z); ax = V3(.22, .03, -1); c = c + V3(0, 0, .046); polar(m, c, ax, [(-.030, .030), (-.022, r * .80), (-.002, r * .97), (.002, r), (.002, r + .004)], 28, k=GEN, col=(.62, .62, .64), me=.95, ro=.16); polar(m, c, ax, [(.002, r + .004), (-.004, r + .007), (-.030, r * .85), (-.06, r * .5)], 28, k=GEN, col=(.045, .045, .048), me=.5, ro=.25); disc(m, c - unit(ax) * .010, ax, r * .84, 24, HEAD, (.55, .55, .57), 3, .012)
            polar(m, c, ax, [(.012, .002), (.011, .009), (.004, .013), (-.006, .014)], 14, **CHR)
        c = V3(.788, .738, -1.715); ax = V3(.55, .05, -.83); disc(m, c, ax, .030, 20, BLINK, (.55, .17, .015), 2, .006); polar(m, c, ax, [(-.01, .030), (.004, .033), (.004, .038), (-.02, .040)], 20, k=GEN, col=(.5, .5, .52), me=.95, ro=.2)
    twin(m, f)
def slats(m, name, L, w, depth, col, view='front', thick=.010, **o):        # bars across an opening, on a surface `depth` below the skin
    g = S[name].g.buffer(.004); F = proud(lambda x, y, z: -depth); U = shapely.union_all([sg.LineString(q).buffer(w / 2, cap_style='flat') for q in L]).intersection(g).intersection(sg.box(0, 0, 2, 2))
    twin(m, lambda m: decal(m, U, view, 0, GEN, col, thick, F, .11, top=True, **o))
def strokes(t):                                                             # simple capitals, 1 high, as strokes
    a = lambda c, r, p, q, n=14: [(c[0] + r[0] * math.cos(math.radians(u)), c[1] + r[1] * math.sin(math.radians(u))) for u in np.linspace(p, q, n)]
    return dict(C=([a((.45, .5), (.45, .5), 48, 312)], .95), O=([a((.47, .5), (.47, .5), 0, 360, 24)], 1.1), R=([[(0, 0), (0, 1), (.42, 1)] + a((.42, .73), (.30, .27), 90, -90, 9) + [(0, .46)], [(.40, .46), (.75, 0)]], .92), L=([[(0, 1), (0, 0), (.62, 0)]], .78), A=([[(0, 0), (.42, 1), (.84, 0)], [(.15, .33), (.69, .33)]], 1.0), S=([a((.38, .74), (.34, .26), 30, 270, 10) + a((.38, .24), (.36, .26), 88, -150, 10)], .85))[t]
def word(m, text, u, v, h, view, w, gap=.16, flip=1, slant=0., wide=1., F=body, lift=.0025, **o):
    L = []; x = 0
    for ch in text:
        st, a = strokes(ch); L += [sg.LineString([((x + p * wide + slant * q), q) for p, q in s]).buffer(w / 2 / h, cap_style='flat', join_style='mitre') for s in st]; x += a * wide + gap
    g = shapely.affinity.affine_transform(shapely.union_all(L), [h * flip, 0, 0, h, u, v]); decal(m, g, view, lift, thick=lift, seg=.02, F=F, **{**CHR, **o})
def emblem(m, c, n, h):                                                      # three ovals on a small dish
    n = unit(n); x = V3(1, 0, 0); y = unit(np.cross(n, x)); y = y if y[1] > 0 else -y; r = h * .062
    def oval(cy, a, b, t): q = np.linspace(0, 2 * pi, 27)[:, None]; m.tube(c + x * a * h * np.cos(q) + y * h * (cy + b * np.sin(q)) + n * (.004 - .004 * abs(np.sin(q)) * 0), r * t, seg=5, cap=False, **CHR)
    oval(0, .70, .47, 1.25); oval(.13, .40, .20, 1.); oval(-.02, .165, .43, 1.)
def liners(m, l):
    for s in both:
        for k, (a, b) in dict(archF=(-1.70, -.90), archR=(.89, 1.68)).items():
            q = np.array(S[k].g.buffer(.004).exterior.coords)[:-1]; q = q[q[:, 1] > .20]; q = q[np.argsort(np.arctan2(q[:, 1] - .2, q[:, 0] - (a + b) / 2))][::[2, 6, 12][l]]; q = np.r_[[[q[0, 0], .212]], q, [[q[-1, 0], .212]]]
            out = np.stack([.864 + 0 * q[:, 0], q[:, 1], q[:, 0]], 1); out[:, 0] = np.minimum(cast('side', np.stack([q[:, 0], q[:, 1].clip(.27, 1)], 1))[:, 0] - .012, .9); inn = out.copy(); inn[:, 0] = .50; G = np.array([out, inn]) * [s, 1, 1]
            m.grid(G, col=(.016, .016, .016), out=None, ro=.95); cz = V3(0, .32, (a + b) / 2)
            for t in m.T[-2:]: t[1][:] = unit((cz - t[0]) * [0, 1, 1])      # faces the wheel
            m.fan(inn * [s, 1, 1], V3(s, 0, 0), col=(.014, .014, .014), ro=.95)
def inside(m, l):
    k = GEN + 32; bx = lambda c, h, col=IN, b=.02, **o: m.box(c, h, k, col, b, **{'ro': .85, **o})
    bx((0, .315, .30), (.495, .02, 1.40), (.030, .030, .031), 0); bx((0, .315, 0), (.74, .02, .90), (.030, .030, .031), 0)              # floor
    X = np.linspace(-1, 1, [15, 7, 3][l]); prof = [(-1.24, .925), (-1.05, .972), (-.80, .985), (-.62, .962), (-.560, .925), (-.545, .86), (-.585, .73), (-.64, .60), (-.70, .50), (-.90, .40)]; prof = prof if l == 0 else prof[::3] + [prof[-1]] * (l == 1)
    G = np.array([[(x * (.60 if z < -1.2 else .66 if z < -1 else .735 if y > .7 else .70), y - (.03 if z < -1 else 0) + (.012 * math.exp(-((x + .47) / .24) ** 2) if .9 < y and z > -.9 else 0) - .018 * x ** 4, z - .05 * x * x * (z < -.9) + (.035 * math.exp(-((x) / .20) ** 2) if y < .9 else 0)) for x in X] for z, y in prof]); m.grid(G, k, IN, out=V3(0, .6, -1.0), ro=.8)
    for x in both:                                                          # seats
        c = x * .36
        if l == 2: bx((c, .56, .12), (.24, .09, .26), SEAT_); bx((c, .90, .36), (.22, .30, .07), SEAT_); continue
        m.loft([(-.17, .555, .20, .055, 3, c), (-.10, .570, .245, .075, 3.4, c), (.10, .550, .250, .078, 3.4, c), (.30, .530, .235, .070, 3, c)], k, SEAT_, ro=.92)
        for w, d, col in ((.245, .062, SEAT_), (.150, .070, (.075, .075, .08))):                       # back, then its middle panel
            G = []
            for y, ww, dd, z in ((.54, .86, .9, .285), (.62, 1, 1.08, .300), (.80, 1.0, 1.0, .325), (.98, .95, .9, .365), (1.08, .82, .75, .392), (1.115, .62, .40, .402)): a = np.linspace(0, 2 * pi, [17, 9, 5][l]); f = lambda t, p=3: np.sign(t) * np.abs(t) ** (2 / p); G.append(np.stack([c + w * ww * f(np.cos(a)), np.full(len(a), y), z + d * dd * f(np.sin(a)) - (.006 if w < .2 else 0)], 1))
            m.grid(np.array(G), k, col, closed=True, ro=.92); m.fan(G[-1][:-1], V3(0, 1, 0), k=k, col=col, ro=.92)
            if l: break
        m.loft([(.375, 1.205, .10, .058, 3, c), (.40, 1.205, .135, .082, 3.2, c), (.455, 1.205, .132, .080, 3.2, c), (.475, 1.205, .10, .055, 3, c)], k, SEAT_, ro=.92)
        if l == 0: [m.rod((c + q * .055, 1.08, .415), (c + q * .055, 1.15, .42), .006, k=k, col=TRIM, me=.9, ro=.2, seg=6) for q in both]
    bx((0, .545, 1.02), (.495, .085, .25), SEAT_, .05); [bx((s * .575, .93, 1.335), (.085, .20, .07), SEAT_, .04) for s in both]; m.box((0, .84, 1.30), (.495, .29, .075), k, SEAT_, .05, rot=np.array([[1, 0, 0], [0, .94, -.34], [0, .34, .94]]), ro=.92); bx((0, 1.055, 1.565), (.64, .012, .20), IN, 0); bx((0, .72, 1.42), (.495, .33, .012), IN, 0); bx((0, .89, 1.43), (.68, .16, .012), IN, 0)
    if l < 2:
        for x in (-.36, 0, .36): m.loft([(1.33, 1.145, .10, .045, 3, x), (1.36, 1.145, .125, .062, 3, x), (1.40, 1.145, .11, .05, 3, x)], k, SEAT_, ro=.92)
        bx((0, .50, -.02), (.095, .10, .56), (.040, .040, .042), .03); bx((0, .625, .22), (.090, .040, .16), (.045, .045, .047), .02)
    c, ax = V3(-.36, .885, -.415), unit(V3(0, .42, .90)); n = [32, 14, 8][l]; e1, e2 = V3(1, 0, 0), np.cross(ax, V3(1, 0, 0)); a = np.linspace(0, 2 * pi, n + 1)[:, None]; m.tube(c + .186 * (np.cos(a) * e1 + np.sin(a) * e2), .0155, k=k, col=(.022, .022, .023), seg=[9, 5, 4][l], cap=False, ro=.6)
    if l == 0:
        R = np.stack([e1, e2, ax], 1); m.box(c - ax * .035, (.070, .062, .028), k, IN, .02, rot=R); e2 = e2 if e2[1] > 0 else -e2
        for q in ((-1, .10), (1, .10), (-.55, -.85), (.55, -.85)): d = unit(q[0] * e1 + q[1] * e2); m.tube([c - ax * .03 + d * .05, c - ax * .014 + d * .12, c + d * .182], [.017, .013, .012], k=k, col=TRIM if q[1] < 0 else IN, me=.6 if q[1] < 0 else 0, ro=.35, seg=7)
        m.tube([c - ax * .05, c - ax * .22], .035, k=k, col=IN, seg=10)
        G = np.array([[(-.36 + .19 * math.cos(t), .945 + h * math.sin(t), z) for t in np.linspace(0, pi, 13)] for z, h in ((-.86, .02), (-.70, .058), (-.60, .066), (-.585, .058))]); m.grid(G, k, IN, out=V3(-.36, .9, -.7), ro=.8)      # hood over the dials
        for x, r in ((-.45, .052), (-.27, .052), (-.36, .040)): polar(m, V3(x, .940, -.635), V3(0, .25, 1), [(.004, r + .005), (.007, r), (.002, r - .003), (.001, .002)], 20, k=k, col=(.04, .04, .045), ro=.3)
        bx((0, .845, -.528), (.100, .050, .012), (.012, .012, .014), .006, ro=.2); bx((0, .735, -.542), (.100, .045, .014), (.16, .16, .165), .006, ro=.35, me=.5)
        for x in (-.062, 0, .062): polar(m, V3(x, .735, -.526), V3(0, .1, 1), [(0, .021), (.014, .019), (.016, .002)], 14, k=k, col=(.02, .02, .021), ro=.4)
        for x in (-.70, -.05, .05, .70): bx((x, .915, -.565), (.042, .026, .012), (.015, .015, .016), .006)
        m.tube([(0, .60, -.13), (0, .74, -.10)], [.012, .010], k=k, col=TRIM, me=.8, seg=8); m.tube([(0, .73, -.103), (0, .75, -.10), (0, .80, -.095), (0, .815, -.095)], [.016, .024, .023, .008], k=k, col=(.02, .02, .021), seg=10)
        for s in both: bx((s * .775, .845, -.18), (.020, .015, .42), IN, .01); bx((s * .740, .675, -.12), (.035, .018, .26), IN, .012); bx((s * .765, .70, .62), (.025, .018, .24), IN, .012); bx((s * .37, 1.355, -.27), (.16, .007, .06), (.13, .13, .125), .006)
        m.loft([(-.36, 1.305, .115, .030, 3, 0), (-.345, 1.305, .125, .036, 3, 0), (-.325, 1.305, .125, .036, 3, 0)], k, (.02, .02, .021)); m.rod((0, 1.335, -.35), (0, 1.375, -.40), .008, k=k, col=IN, seg=6)
def outside(m, M, l):
    fine = l == 0
    if fine:
        lampf(m, M, l)
        slats(m, 'intake', [[(0, y), (.6, y)] for y in (.302, .325, .348, .371)], .0085, .012, (.035, .035, .037), thick=.016, ro=.45)
        L = [[(x - .4, y0), (x + .4, y0 + q * .40)] for q in both for x in np.arange(-.6, 1.2, .0475) for y0 in ((.6225 - .2 if q > 0 else .6225 + .2),)]; slats(m, 'grille', L, .0052, .008, (.040, .040, .043), thick=.014, ro=.35, me=.4)
        g = S['grille'].g; slats(m, 'grille', [list(g.exterior.coords)], .014, .005, (.030, .030, .032), thick=.016, ro=.3)
        zc = cast('front', [(0, .672)])[0][2]; polar(m, V3(0, .672, zc + .004), V3(0, .12, -1), [(.006, .002), (.006, .044), (-.004, .052), (-.02, .054)], 24, k=GEN, col=(.03, .03, .032), ro=.3); emblem(m, V3(0, .672, zc - .004), V3(0, .12, -1), .074)
        word(m, 'S', -.285, .600, .034, 'front', .0065, flip=-1, F=proud(lambda x, y, z: -.004), k=GEN, col=(.45, .012, .015), me=.2, ro=.3, slant=.2)
        F = proud(lambda x, y, z: -.004 - .030 * step(0, .035, -S['fog'](np.stack([x, y, z], -1)))); sheet(m, M, 'fog', F, .002, GEN, (.024, .024, .026), ro=.5)
        def fog(m): c = V3(.748, .383, -1.948); ax = V3(.40, 0, -1); polar(m, c, ax, [(-.03, .046), (.010, .042), (.012, .038), (.004, .036)], 22, k=GEN, col=(.05, .05, .053), ro=.35); disc(m, c + unit(ax) * .002, ax, .036, 20, HEAD, (.55, .55, .57), 2, .010)
        twin(m, fog)
        word(m, 'COROLLA', -.548, 1.000, .024, 'rear', .0058, wide=1.25, gap=.20, slant=.12, k=GEN, col=(.66, .66, .67), me=.55, ro=.38); word(m, 'S', .500, 1.000, .030, 'rear', .0062, slant=.2, k=GEN, col=(.66, .66, .67), me=.55, ro=.38)
        q = cast('rear', [(0, 1.018)])[0]; emblem(m, q + normal(q[None])[0] * .001, normal(q[None])[0], .062)
        for q, w in (('amberR', .007), ('rev', .006)): twin(m, lambda m: decal(m, S[q].g.buffer(w).difference(S[q].g), 'rear', .0012, GEN, (.50, .50, .52), .003, seg=.02, me=.95, ro=.14))
    def lamps2(m):                                                          # farther away a lamp is painted on
        if l == 1:
            for x, y, r in ((.605, .668, .044), (.700, .700, .048)): decal(m, sg.Point(x, y).buffer(r, 4), 'front', .003, HEAD, (.55, .55, .57))
            decal(m, sg.Point(.79, .738).buffer(.028, 4), 'front', .003, BLINK, (.55, .17, .015)); decal(m, sg.Point(.752, .383).buffer(.034, 3), 'front', .003, HEAD, (.55, .55, .57))
        elif l == 2: decal(m, sg.box(.60, .835, .665, .895), 'rear', .008, BLINK, (.55, .17, .015), seg=1); decal(m, sg.box(.46, .815, .535, .875), 'rear', .008, REV, (.55, .56, .58), seg=1); decal(m, sg.box(.60, .655, .735, .735), 'front', .006, HEAD, (.55, .55, .57), seg=1); decal(m, sg.box(.76, .705, .82, .76), 'front', .008, BLINK, (.55, .17, .015), seg=1)
    if l: twin(m, lamps2)
    # plates
    for y, sg_, tilt in ((.803, 1, .12), (.475, -1, .10)):
        v = 'rear' if sg_ > 0 else 'front'; F = OWN['pocket'] if sg_ > 0 and fine else body; e = .010
        gy = np.linspace(-.076, .076, 9); gz = np.array([cast(v, [(x, y + t) for x in (0, .08, .15)], F)[:, 2] * sg_ for t in gy]).max(1); k_ = np.polyfit(gy, gz, 1)[0]; k0 = (gz - k_ * gy).max(); zt, zb = (k0 + k_ * .076) * sg_, (k0 - k_ * .076) * sg_; q = np.array([(-.1525, y + .076, zt + sg_ * e), (.1525, y + .076, zt + sg_ * e), (.1525, y - .076, zb + sg_ * e), (-.1525, y - .076, zb + sg_ * e)]); n = unit(np.cross(q[1] - q[0], q[2] - q[0])); n = n * np.sign(n[2] * sg_); U = np.array([(0, 0), (1, 0), (1, 1), (0, 1)], float)
        if sg_ < 0: U[:, 0] = 1 - U[:, 0]
        m.tri(q[[[0, 1, 2], [0, 2, 3]]], np.tile(n, (2, 3, 1)), U[[[0, 1, 2], [0, 2, 3]]], PLATE, (.7, .7, .7), ro=.4)
        if fine: R = np.stack([V3(1, 0, 0), unit(q[0] - q[3]), n], 1); m.box(q.mean(0) - n * .008, (.158, .081, .007), GEN, (.03, .03, .031), .003, rot=R)
    if l < 2:                                                                # wipers, lying at the foot of the glass
        G_ = proud(lambda x, y, z: .010)
        for a, b, p in (((-.50, -1.215), (.06, -1.045), (-.44, -1.245)), ((.08, -1.235), (.55, -1.03), (.12, -1.275))):
            t = np.linspace(0, 1, 7)[:, None]; pb = cast('top', np.array(a) * (1 - t) + np.array(b) * t, G_); m.tube(pb, .006, col=(.015, .015, .016), seg=[6, 4][l], ro=.7); t = np.linspace(0, 1, 5)[:, None]; pa = cast('top', np.array(p) * (1 - t) + (np.array(a) * .5 + np.array(b) * .5) * t, proud(lambda x, y, z: .020)); m.tube(pa, [.010, .005], col=(.018, .018, .019), seg=[6, 4][l], ro=.6)
    def side(m):
        for z0, z1, y in ((-.052, .190, .879), (.905, 1.120, .921)):                      # handles
            if l == 2: continue
            t = np.linspace(0, 1, [13, 4][l]); a = np.linspace(0, 2 * pi, [13, 6][l]); z = z0 + (z1 - z0) * t; p = cast('side', np.stack([z, y + .004 * np.sin(t * pi)], 1)); h = .0245 * np.minimum(1, np.sin(t * pi) * 3.2) ** .7 + .001; ry = .0135 * np.minimum(1, .45 + np.sin(t * pi) * 1.4); rx = .0085 * np.minimum(1, .4 + np.sin(t * pi) * 1.6)
            m.grid(np.array([np.stack([p[i, 0] + h[i] + rx[i] * np.cos(a), p[i, 1] + ry[i] * np.sin(a), np.full(len(a), z[i])], 1) for i in range(len(t))]), PAINT, (1, 1, 1), closed=True)
        c = V3(.912, 1.030, -.742); na, nv = [(25, 9), (11, 4), (7, 3)][l]; a = np.linspace(0, 2 * pi, na); G = []; f = lambda t, p=3.6: np.sign(t) * np.abs(t) ** (2 / p)      # mirror
        for v in np.linspace(0, 1, nv):
            r = max(math.sin(v * pi / 2) ** .50, .02); z = -.078 + .135 * (1 - math.cos(v * pi / 2)); ex = .104 * r; ey = .066 * r; px = c[0] + ex * f(np.cos(a)) + .010 * (1 - v); py = c[1] + ey * f(np.sin(a)) * (1 - .16 * (np.cos(a) > 0) * np.abs(np.cos(a))) - .006 * (1 - v); G.append(np.stack([px, py, c[2] + z + .018 * np.maximum(-np.cos(a), 0) * v], 1))
        m.grid(np.array(G), PAINT, (1, 1, 1), closed=True, out=c); rim = G[-1]; cc = rim.mean(0); in1 = cc + (rim - cc) * .93 - V3(0, 0, .004); in2 = cc + (rim - cc) * .90 - V3(0, 0, .016)
        if l == 0: m.grid(np.array([rim, in1, in2]), GEN, (.02, .02, .021), closed=True, out=cc + V3(0, 0, -.1)); 
        m.fan((in2 if l == 0 else rim)[:-1], V3(0, 0, 1), k=MIRROR, col=(.5, .5, .5), ro=.02, me=1.)
        m.loft([(-.800, .957, .010, .010, 2.5, .800), (-.785, .957, .055, .016, 2.5, .838), (-.735, .955, .055, .016, 2.5, .840), (-.715, .955, .010, .010, 2.5, .815)], col=(.018, .018, .019), ro=.5)
    twin(m, side)
    # boot wing of the S
    # a thick flat blade over a slim gap, solid feet from .42 to .56 out, and beyond them a flat fin that runs forward and outward to a point over the wing
    d56 = cast('top', [(.56, 2.05)])[0][1]; half = [np.r_[np.linspace(0, .38, 9), np.linspace(.405, .60, 14), np.linspace(.615, .712, 7)], np.r_[0, .25, .40, .45, .50, .55, .60, .712], np.r_[0, .45, .56, .712]][l]; xs = np.r_[-half[:0:-1], half]; G = []
    for x in xs:
        u = abs(x); f = float(step(.475, .575, u)); g = float(step(.400, .445, u)); zl = 2.012 - .16 * u * u - .035 * float(step(.50, .71, u)); ed = 2.190 - .17 * u * u - .26 * u ** 6; zt = ed + .004 - .030 * g - .175 * max(0, (u - .555) / .157); zt = max(zt, zl + .012)
        dk = lambda z: cast('top', [(x, min(z, ed - .050))])[0][1]
        yt, yl = (1.127 - .012 * u * u) * (1 - f) + (dk(zt) + .015) * f, dk(zl) + .032 * (1 - f) + .010 * f; zb, zm = zt - .013 * (1 - f) - .003 * f, (zl + zt) / 2; bt, bl = (yt - .031) * (1 - g) + (dk(zb) - .006) * g, (yl - .013) * (1 - g) + (dk(zl) - .006) * g
        w = float(step(.555, .61, u)); fin = max(d56 + .016 - .17 * (u - .56), dk(zm) + .008); yt, yl = yt * (1 - w) + fin * w, yl * (1 - w) + (fin - .002) * w; bt, bl = bt * (1 - w) + (yt - .010) * w, bl * (1 - w) + (yl - .009) * w; ym = (yl + yt) / 2 + .004 - .002 * w; r = .0035; loop = [(zl, (yl + bl) / 2), (zl + r, yl - .0008), (zl + 3 * r, yl + .0006), (zm, ym), (zt - 3 * r, yt - .0003), (zt - r, yt), (zt, yt - r), (zt - .0015, yt - 2.4 * r), (zb, bt + r), (zb - r, bt), (zm, (bt + bl) / 2 if g < .5 else (min(dk(zm) - .006, (bt + bl) / 2) * (1 - w) + (bt + bl) / 2 * w)), (zl + 2 * r, bl), (zl, (yl + bl) / 2)]; G.append(np.array([(x, y, z) for z, y in loop]))
    m.grid(np.array(G), PAINT, (1, 1, 1), closed=True)
    for q, s in ((G[0], -1), (G[-1], 1)): m.fan(q[:-1], V3(s, 0, 0), k=PAINT, col=(1, 1, 1))
    # the bar over the plate, in the car's colour
    n = [25, 9, 5][l]; xs = np.linspace(-.385, .385, n); a = np.linspace(-pi / 2, pi / 2, [9, 5, 3][l]); G = []
    for x in xs:
        w = 1 - float(step(.34, .385, abs(x))); r = cast('rear', [(x, .962)])[0]; G.append(np.stack([np.full(len(a), x), .962 + .0125 * np.sin(a) * (.5 + .5 * w), r[2] - .004 + (.003 + .019 * w) * np.maximum(np.cos(a), 0) ** .6], 1))
    m.grid(np.array(G), PAINT, (1, 1, 1))
    m.box((0, 1.1105, 2.1865), (.112, .0085, .0035), TAIL, (.30, .006, .006), 0, me=1., ro=.2)
    if l < 2:
        x = .545; ax = V3(0, -.06, 1); m.tube([V3(x, .300, 2.02), V3(x, .285, 2.262)], .031, seg=[20, 8][l], cap=False, **CHR); m.tube([V3(x, .286, 2.255), V3(x, .300, 2.02)], .027, col=(.012, .011, .011), seg=[20, 8][l], cap=False, ro=.9); m.fan([(x + .027 * math.cos(t), .299 + .027 * math.sin(t), 2.05) for t in np.linspace(0, 2 * pi, 9)[:-1]], V3(0, 0, 1), col=(.006, .006, .006))
    if l == 0: m.loft([(.915, 1.440, .010, .010, 2.4, 0), (.945, 1.452, .015, .018, 2.4, 0), (1.0, 1.440, .012, .018, 2.4, 0), (1.03, 1.424, .004, .008, 2.4, 0)], PAINT, (1, 1, 1))
def shell(m, M, l):
    O = panels(M, [.0010, .0032, .011][l], [.6, .15, .02][l], l == 0); ST = edges(O) if l == 0 else []; blk = dict(k=GEN, col=(.014, .014, .015), ro=.18)
    look = {**{k: dict(k=PAINT, col=(1, 1, 1)) for k in 'body hood lid doorF doorR bumpF bumpR fuel lipF lipR skirt pocket bowlF bowlR dimple'.split()}, **{k: dict(k=GLASS, col=GLS, ro=.03) for k in 'glassW glassB gA gB gQ'.split()}, 'bandW': blk, 'bandB': blk, 'frame': dict(k=GEN, col=(.018, .018, .019), ro=.38), 'under': dict(k=GEN, col=(.020, .020, .021), ro=.9),
        'lamp': dict(k=LENS, col=(.6, .6, .6), ro=.03) if l == 0 else dict(k=GEN, col=(.075, .075, .08), ro=.12, me=.4), **{k: dict(k=GEN, col=(.010, .010, .011), ro=.7) for k in ('grille', 'intake', 'fog')}, 'tail': dict(k=TAIL, col=(.30, .006, .006), ro=.2), 'tailL': dict(k=TAIL, col=(.30, .006, .006), ro=.2), 'amberR': dict(k=BLINK, col=(.55, .17, .015), ro=.2), 'rev': dict(k=REV, col=(.55, .56, .58), ro=.2)}
    for q, (V, N, T, _) in O.items():
        if q == 'fog' and l == 0: continue
        uv = np.zeros((len(V), 2))
        if q in ('lamp', 'tail', 'tailL', 'amberR', 'rev'): u, v = S['lamp' if q == 'lamp' else 'tail'].uv(V); uv = np.stack([u, v], 1); uv = (uv - uv.min(0)) / (np.ptp(uv, 0) + 1e-9); uv = uv * 0 + [.53125, .9375 if q == 'tail' else .8125] if q in ('tail', 'tailL') else uv * 0 + [.5 / 12, .5 / 6] if q == 'amberR' else uv * 0 if q == 'rev' else (.5 + (np.stack([u, v], 1) - [-.838, .698]) / .30).clip(0, 1) if q == 'lamp' else uv      # the shader draws a row of LEDs from uv; one value for the whole lamp gives an even glow
        for s in both: m.tri((V * [s, 1, 1])[T], (N * [s, 1, 1])[T], uv[T], **look[q])
    for q, p, n, pt in ST:
        p, n = np.array(p), np.array(n); c = look[q]; o_ = dict(k=PAINT, col=(1, 1, 1)) if pt and c['k'] == PAINT else dict(k=GEN, col=c['col'] if c['k'] not in (PAINT, GLASS, LENS, TAIL) and pt else DARK, ro=.5)
        for s in both: m.tri((p * [s, 1, 1])[[[0, 1, 2], [0, 2, 3]]], (n * [s, 1, 1])[[[0, 1, 2], [0, 2, 3]]], np.zeros((2, 3, 2)), **o_)
def car(M, l):
    m = Mesh(l); shell(m, M, l); liners(m, l); outside(m, M, l); inside(m, l); ZZ = []
    for i, (x, z) in enumerate(((-.765, -ZW), (.765, -ZW), (-.765, ZW), (.765, ZW))): wheel(m, i, x, z, l); ZZ.append((x, z, .205))
    m.part = 110
    if l == 0:
        for p, n, col in person((-.36, 1.215, .10), (-.36, .885, -.415)): m.tri(p, n, np.zeros((len(p), 3, 2)), GEN + 32, col, ro=.8)
    m.part = 0; return m, ZZ
def write(out, skin_=lambda: skin(.0115), car=None, head=None, RT=RT):
    M = skin_(); car = car or globals()['car']; recs, segs, base = [], [], 0; n_ = []
    for l in range(3):
        m, ZZ = car(M, l); rows = []
        for p, n, uv, k, col, me, ro, part in m.T:
            q = np.zeros((len(p) * 3, 15)); q[:, 0:3] = p.reshape(-1, 3); q[:, 3:6] = unit(n.reshape(-1, 3)); q[:, 6:8] = uv.reshape(-1, 2); q[:, 8] = k; q[:, 9:12] = l2s(np.array(col, float)); q[:, 12] = me; q[:, 13] = ro; q[:, 14] = part.reshape(-1) if isinstance(part, np.ndarray) else part; rows.append(q)
        Q = np.concatenate(rows)
        if l == 0: Sc = np.abs(Q[:, :3]).max() / 32767; b = Q[(Q[:, 14] < 100)]; lo, hi = b[:, :3].min(0), b[:, :3].max(0)
        see = np.isin(Q[::3, 8] % 32, (GLASS, LENS)); lod = []
        for w in (~see, see):
            q = Q[np.repeat(w, 3)]; r = np.zeros(len(q), [('p', '<i2', 3), ('pt', 'u1'), ('k', 'u1'), ('n', 'i1', 3), ('m', 'u1'), ('c', 'u1', 3), ('r', 'u1'), ('uv', '<u2', 2)]); r['p'] = np.round(q[:, :3] / Sc); r['pt'] = q[:, 14]; r['k'] = q[:, 8]; r['n'] = np.round(q[:, 3:6] * 127); r['m'] = q[:, 12] * 255; r['c'] = np.round(q[:, 9:12].clip(0, 1) * 255); r['r'] = q[:, 13] * 255; keep = np.isin(q[:, 8], [HEAD, TAIL, PLATE, LENS, BLINK, REV]); r['uv'] = np.where(keep[:, None], q[:, 6:8].clip(0, 1) * 65535, 0)
            u, inv = np.unique(np.frombuffer(r.tobytes(), 'V20'), return_inverse=True); t = inv.ravel().reshape(-1, 3); t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])]; t = mo.optimize_vertex_cache(np.zeros(t.size, 'u4'), t.astype('u4').ravel(), t.size, len(u)) if 0 else t.astype('u4').ravel(); recs.append(u.tobytes()); segs.append(base + t); base += len(u); lod.append([sum(map(len, segs[:-1])), len(t)])
        n_.append(lod + [[0, 0]])
    I = np.concatenate(segs).astype('<u4'); f3 = lambda a: [round(float(v), 3) for v in a]
    lamp = dict(h=[[s * .65, .682, -1.96, .06] for s in both], t=[[s * .70, .87, 2.10, .05] for s in both], r=[[s * .50, .846, 2.19, .04] for s in both])
    h = dict(n='corolla', s=Sc, nv=base, ni=len(I), lods=n_, wheels=[[x, RT, z, RT, w] for x, z, w in ZZ], lo=[f3(lo)[0], 0., f3(lo)[2]], hi=f3(hi), tex=False, ground=f3([.88, lo[2], hi[2]]), ws=[-1.10, 1.01, -.42, 1.375, .665], eye=[-.36, 1.215, .06], mir=[[-.912, 1.030, -.70, .092, .058], [.912, 1.030, -.70, .092, .058]], lamp=lamp)
    if head: h.update(head); h['ground'] = f3([head['ground'], lo[2], hi[2]])
    j = json.dumps(h, default=float).encode(); j += b' ' * (-(len(j) + 4) % 4); f = f"{out}/{h['n']}.bin"; open(f, 'wb').write(gzip.compress(len(j).to_bytes(4, 'little') + j + b''.join(recs) + I.tobytes(), 9, mtime=0)); print(f"{h['n']}: {np.round(hi - lo, 3).tolist()} m, tris {[[s[1] // 3 for s in q[:2]] for q in n_]}, {base} points, {os.path.getsize(f) // 1024} KB")
if __name__ == '__main__': write(sys.argv[1] if len(sys.argv) > 1 else f'{APP}/cars')
