"""Bodies and clothes. Rest pose: facing +z, standing, arms 20 degrees off the body, palms in. Left is +x. Each part says how it is cut, coloured and tied to the bones."""
from sdf import *
import head as HD
BONES = 'pelvis spine chest neck head armL foreL handL armR foreR handR thighL shinL footL toeL thighR shinR footR toeR'.split(); PARENT = [-1, 0, 1, 2, 3, 2, 5, 6, 2, 8, 9, 0, 11, 12, 13, 0, 15, 16, 17]; ID = {b: i for i, b in enumerate(BONES)}
AD = np.array([np.sin(np.radians(20)), -np.cos(np.radians(20)), 0])
class Body:
    def __init__(s, kind):
        s.kind = kind; k = s.k = dict(m=1., f=.935, k=.72)[kind]; s.hs = dict(m=1., f=.955, k=.90)[kind]
        M, W, C = (kind == q for q in 'mfk')
        s.hip = np.array([.092 if not W else .094, .93, 0.]) * k; s.knee = np.array([.097, .50, .004]) * k; s.ankle = np.array([.101, .085, -.012]) * k; s.toe = np.array([.106, .028, .118]) * k
        s.sh = np.array([.178 if M else .158 if W else .162, 1.435, -.018]) * k; s.el = s.sh + AD * .290 * k; fd = AD + np.array([0, 0, .10]); fd /= np.linalg.norm(fd); s.wr = s.el + fd * .255 * k; s.fd = fd
        s.neck = np.array([0, 1.485, -.030]) * k; s.headj = np.array([0, 1.568, -.012]) * k; s.hc = np.array([0, 1.568 * k + .099 * s.hs, .012]); s.pel = np.array([0, .98, 0]) * k; s.spine = np.array([0, 1.07, -.012]) * k; s.chest = np.array([0, 1.235, -.018]) * k
        J = [s.pel, s.spine, s.chest, s.neck, s.headj]; m = lambda v: v * np.array([-1, 1, 1]); hand = s.wr
        for g in (lambda v: v, m): J += [g(s.sh), g(s.el), g(hand)]
        for g in (lambda v: v, m): J += [g(s.hip), g(s.knee), g(s.ankle), g(s.toe)]
        s.J = np.array(J)
        if M: T = [(.80, .120, .070, .100), (.88, .166, .096, .126), (.95, .170, .100, .120), (1.02, .158, .102, .104), (1.09, .147, .102, .096), (1.17, .151, .104, .100), (1.26, .163, .112, .106), (1.34, .170, .112, .110), (1.41, .163, .092, .106), (1.455, .128, .070, .090), (1.49, .080, .055, .068), (1.54, .058, .048, .055)]
        elif W: T = [(.80, .120, .070, .100), (.88, .180, .096, .138), (.95, .180, .102, .128), (1.02, .160, .099, .104), (1.10, .142, .094, .092), (1.17, .142, .095, .093), (1.26, .148, .102, .098), (1.34, .154, .100, .102), (1.41, .146, .082, .098), (1.455, .112, .062, .084), (1.49, .068, .050, .062), (1.54, .050, .044, .050)]
        else: T = [(.80, .120, .075, .095), (.88, .158, .100, .120), (.95, .160, .112, .115), (1.02, .154, .118, .102), (1.09, .150, .118, .098), (1.17, .150, .112, .098), (1.26, .152, .106, .100), (1.34, .152, .100, .100), (1.41, .146, .084, .096), (1.455, .116, .066, .084), (1.49, .076, .054, .066), (1.54, .058, .048, .055)]
        s.T = np.array([(y, 0, -.006 - .010 * sm(1.0, 1.3, y), a, b, c) for y, a, b, c in T], F) * k
        g = dict(m=1., f=1.0, k=.94)[kind]; th = dict(m=1., f=1.10, k=.92)[kind]
        s.L = np.array([(.98, .088, 0, .080 * th, .080 * th, .090 * th), (.90, .090, 0, .083 * th, .084 * th, .090 * th), (.82, .090, 0, .081 * th, .083 * th, .085 * th), (.70, .092, .003, .072 * th, .076 * th, .073 * th), (.58, .095, .005, .060 * g, .062 * g, .058 * g), (.50, .097, .004, .053 * g, .056 * g, .049 * g), (.43, .098, -.004, .051 * g, .046 * g, .056 * g), (.35, .099, -.010, .054 * g, .045 * g, .062 * g), (.25, .100, -.012, .045 * g, .040 * g, .050 * g), (.15, .101, -.012, .034 * g, .035 * g, .038 * g), (.085, .102, -.012, .034 * g, .040 * g, .040 * g), (.03, .102, -.012, .034, .040, .040)], F) * k
        a = dict(m=1., f=.82, k=.86)[kind]; s.U = np.array([(.05, 0, 0, .040, .046, .044), (0, 0, 0, .048, .052, .050), (-.10, 0, 0, .046, .050, .047), (-.20, 0, 0, .042, .043, .042), (-.30, 0, 0, .039, .038, .040), (-.33, 0, 0, .036, .035, .036)], F) * k; s.U[:, 3:] *= a; s.O = np.array([(.03, 0, 0, .036, .035, .036), (0, 0, 0, .040, .040, .040), (-.06, 0, 0, .042, .044, .040), (-.15, 0, 0, .034, .037, .033), (-.24, 0, 0, .023, .030, .026), (-.30, 0, 0, .020, .028, .025)], F) * k; s.O[:, 3:] *= a
        s.Ru, s.Ro = frame(s.sh, s.el), frame(s.el, s.wr); s.hand = 1.0 * k * dict(m=1., f=.90, k=.98)[kind]
    def ab(s, p): return np.stack([np.abs(p[..., 0]), p[..., 1], p[..., 2]], -1)
    def torso(s, p, ease=None, n=2.25, top=None):
        T = s.T if ease is None else ease; k = s.k; a = s.ab(p); d = loft(p, T if top is None else T[T[:, 0] < top * k], n, .02 * k)
        return d
    def shoulders(s, p, e=0.):
        k = s.k; a = s.ab(p); w = dict(m=1., f=.80, k=.82)[s.kind]; d = cap(a, (.030 * k, 1.480 * k, -.032 * k), s.sh + np.array([-.020, -.010, 0]) * k, .052 * k * w + e, .048 * k * w + e); return d
    def chestf(s, p, e=0., bust=1.):
        k = s.k; a = s.ab(p)
        if s.kind == 'f': return ell(a, (.066 * k, 1.288 * k, .064 * k), np.array([.062, .064, .054]) * k * bust + e)
        return ell(a, (.075 * k, 1.325 * k, .068 * k), np.array([.074, .056, .028 if s.kind == 'm' else .022]) * k + e)
    def seat(s, p, e=0.): k = s.k; a = s.ab(p); r = np.array([.078, .085, .070 if s.kind == 'f' else .060]) * k + e; return ell(a, (.074 * k, .885 * k, -.078 * k), r)
    def leg(s, p, T=None, n=2.0):
        a = s.ab(p); k = s.k; d = loft(a, s.L if T is None else T, n, .015 * k)
        if T is None: d = smin(d, ell(a, V(.099, .515, .040) * k, V(.026, .030, .020) * k), .024 * k); d = smin(d, ell(a, V(.099, .455, .040) * k, V(.018, .024, .013) * k), .022 * k); d = smin(d, ell(a, V(.090, .340, -.034) * k, V(.026, .075, .034) * k), .03 * k); d = smin(d, ell(a, V(.082, .600, .018) * k, V(.030, .060, .034) * k), .04 * k)      # knee cap, shin, calf, the inner side above the knee
        return d
    def arm(s, p, eu=0., eo=0.):
        a = s.ab(p); U, O = s.U.copy(), s.O.copy(); U[:, 3:] += eu; O[:, 3:] += eo; return smin(loft((a - s.sh.astype(F)) @ s.Ru, U, 2, .01), loft((a - s.el.astype(F)) @ s.Ro, O, 2, .01), .02 * s.k)
    def naked(s, p):
        k = s.k; d = smin(s.torso(p), s.shoulders(p), .05 * k); d = smin(d, s.chestf(p), .04 * k); d = smin(d, s.seat(p), .04 * k); d = smin(d, s.leg(p), .035 * k); return smin(d, s.arm(p), .035 * k)
    # where a bar, a handle or a cup sits in the closed hand (local frame of the hand, metres)
    GRIP = dict(fist=(-.0225, -.0830, 0.), cup=(-.0500, -.0720, .002))
    def handf(s, p, pose='rest'):
        """local frame: -y towards the finger tips, z the thumb side, x out from the body; the palm looks to -x. rest: hanging; fist: round a thin handle; cup: round something 7 cm wide"""
        a = s.ab(p); h = s.hand; q = (a - s.wr.astype(F)) @ s.Ro / h; d = smin(cap(q, (0, .02, 0), (.001, -.018, 0), .0225, .0215), box(q, (.001, -.054, .001), (.0125, .038, .0365), .0115), .024); d = smin(d, ell(q, (-.007, -.044, .0215), (.0135, .029, .0150)), .012); d = smin(d, ell(q, (-.006, -.052, -.026), (.0105, .026, .0100)), .010); fg = None
        A = dict(rest=((13, 24, 17), .20), fist=((58, 88, 62), .03), cup=((20, 44, 36), .04))[pose]
        for i, (z, L, r) in enumerate(((.0275, .072, .0080), (.0092, .080, .0083), (-.0093, .075, .0079), (-.0268, .059, .0069))):
            c = np.radians(np.array(A[0])) * (1 + A[1] * i); o = np.array([.002, -.086 - (.004 if i in (1, 2) else 0), z]); an = 0; g = None; sp = z * (.16 if pose == 'rest' else -.04)
            for j, l in enumerate((.46, .30, .24)): an += c[j]; e = o + np.array([-np.sin(an), -np.cos(an), sp]) * L * l; t = cap(q, o, e, r * (1.02 - .09 * j), r * (1.02 - .09 * (j + 1))); g = t if g is None else smin(g, t, .0030); o = e
            fg = g if fg is None else smin(fg, g, .0012)
        d = smin(d, fg, .0065); T = dict(rest=[(-.004, -.020, .024), (-.013, -.050, .042), (-.018, -.081, .047), (-.021, -.103, .044)], fist=[(-.004, -.020, .024), (-.020, -.046, .040), (-.038, -.066, .036), (-.047, -.084, .021)], cup=[(-.004, -.018, .022), (-.026, -.030, .036), (-.053, -.026, .034), (-.079, -.036, .028)])[pose]
        t = smin(cap(q, T[0], T[1], .0125, .0100), smin(cap(q, T[1], T[2], .0100, .0092), cap(q, T[2], T[3], .0092, .0070), .003), .003); return smin(d, t, .009) * h
    def gripat(s, pose, side): v = s.Ro @ (np.array(s.GRIP[pose]) * s.hand); return v * np.array([side, 1, 1])
    # ---- weights: (bone a, bone b, share of b)
    def w_torso(s, P):
        k = s.k; y = P[:, 1] / k; st = [(1.03, .05, 0, 1), (1.17, .06, 1, 2), (1.475, .035, 2, 3), (1.545, .03, 3, 4)]; A = np.zeros(len(P), int); B = np.zeros(len(P), int); W = np.zeros(len(P), F)
        for y0, r, a, b in st: m = y > y0 - r; A[m], B[m], W[m] = a, b, sm(y0 - r, y0 + r, y[m])
        return A, B, W
    def w_upper(s, P):                            # torso and sleeves in one
        A, B, W = s.w_torso(P); a = s.ab(P); L = P[:, 0] > 0; q = a - s.sh; t = q @ AD; lat = a[:, 0] - s.sh[0]; wa = sm(-.055 * s.k, .055 * s.k, lat + .30 * np.maximum(t, 0) - .25 * np.maximum(0, s.sh[1] - .13 * s.k - a[:, 1])); d_arm = np.linalg.norm(q - np.clip(t, 0, 9)[:, None] * AD, axis=1); wa = wa * ((a[:, 1] > .95 * s.k) | (t > .2 * s.k) & (d_arm < .08 * s.k) & (a[:, 0] > .235 * s.k)); inn = lat < np.maximum(t, 0) * AD[0]; lim = np.interp(t / s.k, [.05, .22], [.135, .088]) * s.k; wa = wa * np.where(inn, sm(1.0, .80, d_arm / lim), sm(.15, .115, np.where(t < .12 * s.k, 0, d_arm / s.k)))
        lo = P[:, 1] < 1.0 * s.k; lg = s.w_leg(P); A[lo], B[lo], W[lo] = lg[0][lo], lg[1][lo], lg[2][lo] * .92; m = wa > .02; A[m] = 2; B[m] = np.where(L[m], ID['armL'], ID['armR']); W[m] = wa[m]; te = (a - s.el) @ s.fd; e = m & (te > -.045 * s.k); A[e] = np.where(L[e], ID['armL'], ID['armR']); B[e] = A[e] + 1; W[e] = sm(-.045 * s.k, .045 * s.k, te[e]); return A, B, W
    def w_arm(s, P):
        A, B, W = s.w_upper(P); a = s.ab(P); L = P[:, 0] > 0; tw = (a - s.wr) @ s.fd; m = tw > -.03 * s.k; A[m] = np.where(L[m], ID['foreL'], ID['foreR']); B[m] = A[m] + 1; W[m] = sm(-.03 * s.k, .022 * s.k, tw[m]); return A, B, W
    def w_leg(s, P):
        k = s.k; y = P[:, 1] / k; ax = np.abs(P[:, 0]) / k; L = P[:, 0] > 0; A = np.zeros(len(P), int); B = np.where(L, ID['thighL'], ID['thighR']); z = P[:, 2] / k; W = sm(1.005, .845, y - .25 * z) * np.maximum(sm(.0, .055, ax), sm(.82, .78, y)); up = y > 1.0; A, B, W = A.copy(), B.copy(), W.copy()
        kn = y < .57; A[kn] = B[kn]; W[kn] = sm(.57, .44, y[kn]); B[kn] = A[kn] + 1; an = y < .14; A[an] = np.where(L[an], ID['shinL'], ID['shinR']); B[an] = A[an] + 1; W[an] = sm(.14, .075, y[an]); hi = y > 1.035; TA = s.w_torso(P); A[hi], B[hi], W[hi] = TA[0][hi], TA[1][hi], TA[2][hi]; return A, B, W
    def w_foot(s, P): L = P[:, 0] > 0; A = np.where(L, ID['footL'], ID['footR']); return A, A + 1, sm(s.toe[2] - .025 * s.k, s.toe[2] + .03 * s.k, P[:, 2])
    def w_skirt(s, P):
        A, B, W = s.w_leg(P); k = s.k; y = P[:, 1] / k; m = y < .98; A[m] = 0; B[m] = np.where(P[m, 0] > 0, ID['thighL'], ID['thighR']); W[m] = sm(.98, .55, y[m]) * .62 * sm(0, .10, np.abs(P[m, 0]) / k); return A, B, W
    def bone(s, b):
        return lambda P: (np.full(len(P), ID[b]), np.full(len(P), ID[b]), np.zeros(len(P), F))
    def fat(s, P):                                # where a heavier person is wider, 0..1 (times 9 cm along the normal)
        k = s.k; y = P[:, 1] / k; x = np.abs(P[:, 0]) / k; z = P[:, 2] / k; f = .92 * np.exp(-((y - 1.07) / .125) ** 2) * (.55 + .45 * sm(-.05, .10, z)); f = np.maximum(f, (.42 if s.kind == 'f' else .20) * np.exp(-((y - 1.29) / .10) ** 2) * (.6 + .4 * sm(0, .08, z))); f = np.maximum(f, (.50 if s.kind == 'f' else .28) * np.exp(-((y - .90) / .13) ** 2)); f = np.maximum(f, .30 * sm(.40, .75, y) * (y < .9)); arm = (s.ab(P) - s.sh) @ AD / k; q = np.linalg.norm(s.ab(P) - s.sh - np.clip((s.ab(P) - s.sh) @ AD, 0, 9)[:, None] * AD, axis=1) / k; m = sm(.0, .05, x - .19) * (q < .12) * (y > .8); f = f * (1 - m) + m * .22 * sm(.55, .20, arm); f = np.maximum(f, .10 * np.exp(-((y - 1.535) / .035) ** 2) * sm(0, -.03, z)); return np.clip(f, 0, 1)
