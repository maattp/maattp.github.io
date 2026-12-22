"""The wardrobe: every part as [name, field, box, spacing, triangles at three levels, material, weights]. A piece is a list of parts."""
from body import *
B = {k: Body(k) for k in 'mfk'}; N1, N2 = Noise(11), Noise(12)
def sc(T, k): return np.array(T, F) * k
def rows(k, *r): return np.array([(y, 0, z, a, b, c) for y, z, a, b, c in r], F) * k
def shoe(b, boot=False, slim=False, sandal=False):
    k = b.k * (1 if b.kind != 'k' else 1.06); A = b.ankle; w = .90 if slim else 1.06 if boot else 1.
    def loc(p): a = b.ab(p); q = (a - np.array([A[0], 0, A[2]], F)) @ rot('y', 7) / k; return q          # toes a little out
    def outline(z): return spline(z, [-.075, -.060, -.03, .03, .09, .135, .170, .195, .208], np.array([[0, .016], [0, .028], [0, .034], [.001, .035], [.004, .045], [.003, .048], [-.002, .043], [-.008, .030], [-.010, .012]]) * np.array([1, w]))
    H = .012 if slim else .034 if boot else .028
    def foot(p, e, y0, top): 
        q = loc(p); O = outline(q[..., 2]); x = np.abs(q[..., 0] - O[..., 0]) - O[..., 1] - e; ze = np.maximum(-.078 - e - q[..., 2], q[..., 2] - .207 - e); h = spline(q[..., 2], [-.08, -.02, .02, .06, .10, .15, .19, .21], top); d = smax(smax(x, ze, .012), smax(q[..., 1] - h, y0 - q[..., 1], .004), .030); return d * k
    up = lambda p: smin(foot(p, 0, .008, [.075, .085, .092, .080, .062, .052, .044, .036]), cap(loc(p), (0, .06, -.01), (0, .155 if boot else .098, -.014), .046, .050 if boot else .044) * k, .02 * k)
    if boot or not slim: upc = lambda p: smax(up(p), (loc(p)[..., 1] - (.150 if boot else .100)) * k, .004)
    else: upc = lambda p: smax(foot(p, -.001, .006, [.055, .058, .050, .034, .030, .034, .030, .026]), -ell(loc(p), (0, .062, .035), (.030, .030, .085)) * k, .004)
    sole = lambda p: foot(p, .004, 0, [H, H, H, H * .95, H * .92, H * .95, H * 1.05, H * 1.2]); return upc, sole
def fold(p, amp, f=(22, 9, 22)): q = p * V(*f); w = np.stack([N2(p * 9 + 2), N2(p * 9 + 11), N1(p * 9 + 21)], -1) * .55; n = N1(q + w); m = N2(q * 1.9 + w + 5); r = 1 - np.sqrt(n * n + .01) * 2.2; return amp * (np.clip(r, -1, 1) * .9 + .4 * m)
def tight(p, b, y, r): return np.exp(-((p[..., 1] / b.k - y) / r) ** 2)
# ---- tops
def top(b, T, sl, sleeve, rib=True, n=2.3, neckc=None, hem=None, amp=.004, bust=1.03, wave=.004, collar=False, open_=False, e=0.):
    """T: torso rows; sl: sleeve end along the arm (m); sleeve: radii (at the shoulder, at its end)"""
    k = b.k; T = rows(k, *T); y0 = T[0, 0]; L = np.linalg.norm(b.el - b.sh) / k; e0, e1 = sleeve; long_ = sl > L; H0 = rows(k, *(HIPS(b, .012) + ((.80, 0, *(np.array([.168, .104, .120]) * (1.06 if b.kind == 'f' else 1))),)))
    def f(p, bare=False):
        a = b.ab(p); d = loft(p, T, n, .006 * k); d = smin(d, b.shoulders(p, .010 * k), .05 * k); d = smin(d, b.chestf(p, (.010 + e) * k, bust), .07 * k); d = d if b.kind != 'f' else smin(d, ell(p, V(0, 1.283, .060) * k, V(.084, .062, .056 + e) * k), .06 * k); d = d if b.kind != 'f' else smin(d, ell(p, V(0, 1.185, .036) * k, V(.108, .120, .070 + e) * k), .07 * k); q = (a - b.sh.astype(F)) @ b.Ru
        U = np.array([(.045, 0, 0, .036 + e0 * .5, .038 + e0 * .5, .038 + e0 * .5), (0, 0, 0, .044 + e0 * .8, .048 + e0 * .8, .046 + e0 * .8), (-.10, 0, 0, .046 + e0, .050 + e0, .048 + e0), (-min(sl, L + .03), 0, 0, *(np.array([.040, .043, .042]) + (e1 if not long_ else (e0 + e1) / 2)))], F) * k; s = smax(loft(q, U, 2.1, .004 * k), np.linalg.norm((q - V(-.004, -.030, 0) * k) * V(1, 1, 1), axis=-1) - (.066 + e0 * .8) * k - 9 * np.maximum(-.03 * k - q[..., 1], 0), .020 * k)
        if long_: q2 = (a - b.el.astype(F)) @ b.Ro; s = smin(s, loft(q2, np.array([(.03, 0, 0, *(np.array([.040, .042, .041]) + e1)), (-.06, 0, 0, *(np.array([.042, .044, .041]) + e1)), (-(sl - L) * .7, 0, 0, *(np.array([.035, .038, .034]) + e1)), (-(sl - L), 0, 0, *(np.array([.026, .032, .028]) + e1 * .8))], F) * k, 2.1, .004 * k), .012 * k)
        d = smin(d, s, .036 * k); y = p[..., 1] / k; hp = smin(smin(loft(p, H0, 2.4, .02 * k), b.seat(p, .010 * k), .035 * k) - (.015 + e) * k, b.leg(p) - (.021 + e) * k, .03 * k) + .05 * k * sm(.93, 1.14, y) ** 1.3; d = np.where(y < 1.12, smin(d, smax(hp, y0 - p[..., 1], .002), .03 * k), d); an = np.arctan2(p[..., 0], p[..., 2] + 1e-6); W = sm(1.30, 1.0, y); t = q @ V(0, -1, 0) / k
        d = d - k * (wave * W * np.sin(an * 7 + 3 * N1(p * 6)) + (0 if bare else 1) * fold(p, amp, (13, 11, 13)) * (.35 + .9 * W + .8 * np.exp(-((t - .26) / .07) ** 2) * (a[..., 0] > b.sh[0]) + .8 * tight(p, b, 1.03, .07)))
        if neckc and not bare: d = smax(d, -ell(p, np.array(neckc[0]) * k, np.array(neckc[1]) * k), .004 * k)
        ins = smin(b.torso(p) , b.arm(p), .02) - .004 * k                                # the hem and the cuffs are open a little way in
        lo = np.maximum(p[..., 1] - (y0 + .025 * k), ins); d = smax(d, -np.where(a[..., 0] < .24 * k, lo, 9), .002)
        if open_: g = .026 + .052 * sm(1.44, .95, y); d = smax(d, -np.maximum(np.abs(p[..., 0]) - g * k, -p[..., 2]), .008 * k)
        return d
    if neckc and rib and not open_:          # the knitted band round the neck
        def band(p): e = ell(p, np.array(neckc[0]) * k, np.array(neckc[1]) * k); q = f(p, True); return smax(np.maximum(q - .0016, -.0042 - q), np.maximum(e - .0145 * k, -.0010 * k - e), .0012)
        f.rib = band
    return f
def collar(b, e=.012):
    k = b.k; R = rot('x', 16)
    def f(p):
        q = (p - np.array([0, 1.500, -.020], F) * k) @ R / k; r = np.stack([q[..., 0] / (.064 + e + q[..., 1] * -.05), q[..., 2] / (.062 + e)], -1); d = np.abs((np.linalg.norm(r, axis=-1) - 1) * .066) - .0042; d = smax(d, np.abs(q[..., 1] - .002) - .024 - .010 * sm(.02, .07, q[..., 2]), .003); d = np.maximum(d, -(np.abs(q[..., 0]) - .010 + .5 * np.minimum(q[..., 1] - .012, 0) - 9 * (q[..., 2] < 0))); return d * k
    return f
def sleeve_arm(b, cut):                          # the bare arm below a sleeve that ends `cut` metres down the arm
    return lambda p: smax(b.arm(p), (cut - .032) * b.k - (b.ab(p) - b.sh.astype(F)) @ AD.astype(F), .002)
def bx(b, x, y0, y1, z=.24): k = b.k; return ((-x * k, y0 * k, -z * k), (x * k, y1 * k, z * k))
def upper(b, f, box_, tris, mat, cut, extra=(), arm=True):
    k = b.k; P = [('top', f, box_, .0055 * k, tris and (int(tris[0] * 1.15), *tris[1:]), mat, b.w_upper)]
    if hasattr(f, 'rib'): P.append(('rib', f.rib, bx(b, .13, 1.38, 1.58, .16), .0036 * k, (960, 90, 0), 'coat', b.w_torso))
    if arm and cut < .5: P.append(('arm', sleeve_arm(b, cut), bx(b, .42, .84, 1.46), .0052 * k, (520, 130, 40), 'skin', b.w_arm))
    return P + list(extra)
TEE = ((.855, -.005, .184, .124, .134), (.95, -.006, .182, .124, .130), (1.05, -.010, .173, .124, .114), (1.15, -.013, .169, .124, .110), (1.26, -.016, .174, .126, .116), (1.34, -.016, .180, .122, .118), (1.41, -.016, .170, .100, .112), (1.455, -.016, .136, .080, .096), (1.488, -.018, .092, .068, .078))
SHIRT = ((.815, -.004, .190, .128, .140), (.95, -.006, .186, .128, .134), (1.05, -.010, .178, .130, .118), (1.15, -.013, .175, .130, .114), (1.26, -.016, .180, .130, .120), (1.34, -.016, .184, .126, .122), (1.41, -.016, .174, .104, .114), (1.455, -.016, .140, .084, .098), (1.492, -.018, .092, .070, .078))
HOOD = ((.89, -.004, .172, .120, .132), (.925, -.004, .186, .134, .142), (1.05, -.010, .186, .138, .124), (1.15, -.013, .184, .138, .122), (1.26, -.016, .188, .138, .128), (1.34, -.016, .192, .134, .130), (1.41, -.016, .182, .112, .124), (1.455, -.016, .148, .092, .110), (1.495, -.018, .098, .080, .092))
FTEE = ((.875, -.005, .190, .112, .142), (.95, -.006, .184, .112, .134), (1.02, -.009, .164, .108, .112), (1.10, -.012, .152, .104, .101), (1.17, -.014, .150, .104, .101), (1.26, -.016, .158, .112, .108), (1.34, -.016, .162, .108, .110), (1.41, -.016, .152, .090, .104), (1.455, -.016, .118, .070, .090), (1.485, -.018, .076, .060, .072))
BLOUSE = ((.90, -.005, .190, .122, .142), (.98, -.007, .182, .122, .126), (1.08, -.011, .166, .118, .110), (1.17, -.014, .160, .114, .108), (1.26, -.016, .162, .116, .110), (1.34, -.016, .162, .108, .110), (1.41, -.016, .148, .090, .104), (1.455, -.016, .110, .070, .090), (1.480, -.018, .072, .060, .072))
CARD = ((.80, -.004, .200, .128, .152), (.95, -.006, .194, .128, .144), (1.05, -.010, .172, .122, .116), (1.15, -.013, .162, .118, .110), (1.26, -.016, .170, .124, .116), (1.34, -.016, .172, .118, .118), (1.41, -.016, .162, .100, .112), (1.455, -.016, .126, .080, .096), (1.490, -.018, .080, .066, .076))
KTEE = ((.83, -.005, .180, .136, .130), (.95, -.006, .176, .136, .126), (1.05, -.010, .170, .134, .114), (1.15, -.013, .166, .128, .110), (1.26, -.016, .166, .120, .112), (1.34, -.016, .166, .112, .110), (1.41, -.016, .156, .094, .104), (1.455, -.016, .124, .074, .090), (1.485, -.018, .084, .062, .072))
NECK = ((0, 1.522, .022), (.080, .050, .086)); FNECK = ((0, 1.530, .040), (.086, .072, .098)); VN = ((0, 1.512, .055), (.054, .095, .085))
# ---- trousers and the like
def legs(b, L, T, amp, waist, crotch=.80, n=2.15, ank=0.):
    k = b.k; L = np.array(L, F) * k; T = rows(k, *T)
    def f(p):
        a = b.ab(p); y = p[..., 1] / k; d = smin(loft(p, L, n, .004 * k) if 0 else loft(a, L, n, .004 * k), loft(p, T, 2.4, .006 * k), .035 * k); d = smin(d, b.seat(p, .010 * k), .035 * k); wr = .9 * tight(p, b, .52, .06) * (p[..., 2] < .03) + .55 * tight(p, b, .82, .06) + ank * sm(.27, .10, y); d = d - k * (fold(p, amp, (11, 17, 11)) * (.25 + wr) + ank * .5 * amp * np.sin(y * 150 + 3 * N1(p * 14)) * sm(.24, .12, y)); return smax(d, p[..., 1] - waist * k, .004 * k)
    return f
def inseam(L, e): return [(y, cx, cz, a + e(y), bb + e(y), c + e(y)) for y, cx, cz, a, bb, c in L]
HIPS = lambda b, e: tuple((y, z, a + e, f_ + e, r + e) for y, z, a, f_, r in ((float(q[0]) / b.k, float(q[2]) / b.k, *(q[3:] / b.k)) for q in b.T) if .86 < y < 1.10)
def trousers(b, cut, amp, waist=1.035, hem=.035, ank=1.):
    L = [(y, cx, cz, *(np.array([a, bb, c]) + e)) for (y, cx, cz, a, bb, c), e in zip(b.L / b.k, np.interp(b.L[:, 0] / b.k, *cut))]; L = [r for r in L if r[0] > hem + .02]; e = np.interp(hem, *cut); L.append((hem, .102, -.006, .036 + e, .052 + e, .050 + e)); return legs(b, L, HIPS(b, .012), amp, waist, ank=ank)
def shorts(b, hem=.52, e=.022, waist=1.035, amp=.005):
    L = [(y, cx, cz, *(np.array([a, bb, c]) + (.010 + (e - .010) * np.interp(y, [hem, .85], [1, .1])))) for y, cx, cz, a, bb, c in b.L / b.k if y > hem + .03]; i = np.argsort(b.L[:, 0]); q = [np.interp(hem, b.L[i, 0] / b.k, b.L[i, j] / b.k) for j in range(1, 6)]; L.append((hem, q[0], q[1], q[2] + e, q[3] + e, q[4] + e)); g = legs(b, L, HIPS(b, .012), amp, waist); k = b.k
    return lambda p: smax(g(p), -np.maximum(b.leg(p) - .007 * k, p[..., 1] - (hem + .03) * k), .002 * k)
def lower(b, f, mat, tris, kind='sneaker', bare=None, y0=.0):
    k = b.k; up, sole = shoe(b, boot=kind == 'boot', slim=kind == 'flat'); w = b.w_leg; P = [('legs', f, bx(b, .30, y0, 1.06, .20), .0062 * k, tris, mat, w)] if f else []
    if bare: P.append(('bare', lambda p: smax(b.leg(p), p[..., 1] - bare * k, .003), bx(b, .24, .015, bare + .02, .14), .0056 * k, (620, 170, 44), 'skin', w))
    P += [('shoe', up, bx(b, .22, -.01, .19, .26), .0042 * k, (640, 130, 20), 'boot' if kind == 'boot' else 'shoe' if kind != 'flat' else 'flat', b.w_foot), ('sole', sole, bx(b, .22, -.01, .06, .26), .0042 * k, (260, 70, 12), 'sole' if kind != 'boot' else 'soleb', b.w_foot)]; return P
def skirt(b, hem=.50, w=.215, top_=1.05):
    k = b.k; T = rows(k, (hem, .0, w, w * .78, w * .84), (.62, .0, w * .97, w * .72, w * .82), (.78, -.002, .204, .134, .158), (.88, -.005, .196, .114, .150), (.95, -.006, .188, .112, .140), (1.02, -.008, .166, .106, .112), (1.08, -.011, .150, .100, .100))
    H0 = rows(k, *HIPS(b, .012))
    def f(p):
        y = p[..., 1] / k; an = np.arctan2(p[..., 0], p[..., 2] + 1e-6); d = loft(p, T, 2.1, .004 * k) - k * (.013 * sm(.95, hem, y) * np.sin(an * 9 + 2.2 * N1(p * 5)) + fold(p, .003, (12, 6, 12))); hp = smin(loft(p, H0, 2.4, .02 * k), b.seat(p, .010 * k), .035 * k) - .008 * k + .03 * k * sm(.93, 1.06, y); return smax(smin(d, smax(hp, .82 * k - p[..., 1], .05), .06 * k), -np.maximum(d + .012 * k, p[..., 1] - (hem + .035) * k), .002)
    return f
# ---- hair and hats, in the head's frame (h: metres at head scale 1)
def skull(p): h = HD.BASE; a = np.stack([np.abs(p[..., 0]), p[..., 1], p[..., 2]], -1); d = smin(ell(p, (0, .028, -.010), (.0745, .088, .099)), ell(p, (0, .030, .030), (.066, .068, .062)), .03); T = np.array([(-.110, 0, .040, .030, .035, .045), (-.070, 0, .030, .052, .0490, .050), (-.045, 0, .026, .0605, .0525, .050), (.010, 0, .022, .0690, .0570, .05), (.040, 0, .02, .066, .058, .045)]); d = smin(d, loft(p, T, 2.25, .012), .022); return smin(d, cap(p, (0, -.03, -.03), (0, -.13, -.03), .056), .02)
def hairline(p, front=.066, temple=.012, burn=-.022, nape=-.066, recede=0., arch=5.):
    """> 0 where hair grows, in metres from its edge"""
    a = np.abs(p[..., 0]); y, z = p[..., 1], p[..., 2]; fr = front - arch * np.minimum(a, .062) ** 2 + recede * np.exp(-((a - .036) / .018) ** 2) * .030; lo = np.interp(z, [-.075, -.040, -.020, .004, .018], [nape, nape, -.030, burn, burn + .004]); side = lo + (fr - lo) * sm(.016, .040 - temple * .5, z); return y - side
def hair(p, th, line, noise=.003, f=(60, 14, 60), edge=.030, e=.8):
    """thin where it leaves the skin, a flap of 8 mm lies on the skin before the hairline: people.js cuts it into strands"""
    g = hairline(p, **line); t = .0019 + (np.maximum(th(p), .0022) - .0019) * sm(-.004, edge, g) ** e - .030 * sm(-.0065, -.017, g); return skull(p) - t - noise * sm(.004, .03, g) * (N1(p * V(*f)) + .6 * N2(p * V(*f) * 2.1))
part = lambda q, x=.034, w=.006: np.exp(-((q[..., 0] - x) / w) ** 2) * sm(.045, .07, q[..., 1]) * sm(-.06, -.02, q[..., 2])
L_SHORT, L_SIDE, L_BUZZ, L_BALD, L_CURL, L_BOB, L_LONG, L_PONY = dict(front=.076, arch=5.5), dict(front=.075, recede=.25, arch=5.5), dict(recede=.6), dict(front=.3), dict(front=.062, burn=-.030, nape=-.072), dict(front=.080, burn=-.05, arch=10.), dict(front=.082, burn=-.05, arch=12.), dict(front=.077, burn=-.020, nape=-.050, arch=7.)
def h_short(p): c = N1(p * V(55, 30, 30)); return hair(p, lambda q: .0065 + .012 * sm(.03, .10, q[..., 1]) + .006 * sm(.00, .07, q[..., 2]) * sm(.055, .09, q[..., 1]) + .005 * c * sm(.05, .09, q[..., 1]), L_SHORT, .0025, (60, 40, 40), .046, 1.)
def h_side(p): return hair(p, lambda q: .009 + .017 * sm(.02, .09, q[..., 1]) + .007 * sm(.02, .07, q[..., 2]) * sm(.05, .09, q[..., 1]) * sm(.045, -.02, q[..., 0]) - .010 * part(q), L_SIDE, .004, (14, 30, 60), .044, 1.)
def h_buzz(p): return hair(p, lambda q: np.full(q.shape[:-1], .0045, F), L_BUZZ, .0008, (150, 150, 150), .020)
def h_bald(p): g = lambda q: .009 * sm(.056, .030, q[..., 1] - .1 * q[..., 2]) - .012 * sm(.046, .060, q[..., 1] - .1 * q[..., 2]); return hair(p, g, L_BALD, .002, (50, 20, 50), .012)
def h_curl(p): c = N1(p * 78) * .60 + N2(p * 125) * .42 + N1(p * 38 + 3) * .40; return hair(p, lambda q: .021 + .015 * sm(.03, .1, q[..., 1]) - .004 * sm(-.02, -.06, q[..., 1]) + .0105 * c, L_CURL, 0, edge=.024, e=.6)
def h_bob(p):
    d = hair(p, lambda q: .015 + .010 * sm(.03, .1, q[..., 1]) - .008 * part(q, -.030), L_BOB, .003, (70, 9, 70), .044); a = np.abs(p[..., 0]); y, z = p[..., 1], p[..., 2]; sh = loft(p, [(-.128, 0, -.030, .070, .036, .064), (-.105, 0, -.028, .086, .050, .080), (-.06, 0, -.022, .0925, .054, .087), (-.01, 0, -.018, .090, .052, .091), (.03, 0, -.016, .084, .050, .087), (.07, 0, -.012, .070, .050, .075)], 2.15, .016); sh = smax(sh, -np.maximum(np.maximum(a - .0615, -(z + .020)), y - .03), .012); sh = smax(sh, z - .028 - .10 * np.maximum(-y - .02, 0), .014); return smin(d, sh - .0030 * N1(p * V(85, 7, 85)) - .0016 * N2(p * V(190, 9, 190)), .024)
def h_long(p):
    d = hair(p, lambda q: .013 + .010 * sm(.03, .1, q[..., 1]) - .008 * part(q, .022), L_LONG, .003, (70, 8, 70), .044); a = np.abs(p[..., 0]); y, z = p[..., 1], p[..., 2]; sh = loft(p, [(-.300, 0, -.094, .056, .012, .014), (-.24, 0, -.090, .082, .022, .027), (-.17, 0, -.070, .090, .036, .040), (-.10, 0, -.040, .089, .052, .068), (-.04, 0, -.024, .089, .054, .084), (.02, 0, -.018, .086, .052, .088), (.07, 0, -.012, .068, .048, .074)], 2.25, .010); sh = smax(sh, -np.maximum(np.maximum(a - .0610, -(z + .035 - .2 * np.minimum(y + .1, 0))), y - .03), .012); return smin(d, sh - .0050 * N1(p * V(62, 5, 62)) - .0024 * N2(p * V(150, 8, 150)), .024)
def h_pony(p):
    d = hair(p, lambda q: .0065 + .006 * sm(.04, .1, q[..., 1]), L_PONY, .0018, (60, 60, 12), .034); t = smin(cap(p, (0, .050, -.085), (0, .056, -.126), .016, .014), smin(cap(p, (0, .060, -.130), (0, -.02, -.156), .017, .026), cap(p, (0, -.02, -.156), (.006, -.165, -.138), .026, .007), .02), .012); return smin(d, t - .0045 * N1(p * V(75, 6, 75)) - .002 * N2(p * V(170, 8, 170)), .008)
# metres to the nearest end of the hair: the forehead, the nape or the tips
def h_edge(n):
    L = dict(short=L_SHORT, side=L_SIDE, buzz=L_BUZZ, bald=L_BALD, curl=L_CURL, bob=L_BOB, long=L_LONG, pony=L_PONY)[n]
    def f(p):
        g = hairline(p, **L) + .008; y, z = p[..., 1], p[..., 2]; off = skull(p)
        if n == 'bald': g = np.minimum(g, .057 - (y - .1 * z))
        if n == 'bob': g = np.where((off > .010) & (y < .035), np.maximum(y + .128, .004) * .8, g)
        if n == 'long': g = np.where((off > .010) & (y < .035), np.maximum(y + .300, .004) * .45, g)
        if n == 'pony': g = np.where(z < -.112, np.maximum(y + .172, .004) * .5, g)
        return np.clip(g, 0, .05)
    return f
fuzz = lambda f, o=.0026: (lambda p: f(p) - o)
def cap_(p):
    d = np.maximum(skull(p) - .0100 - .0045 * sm(.05, .09, p[..., 1]), -(p[..., 1] - .038 - .18 * (p[..., 2] + .02) * (p[..., 2] < 0) - .02 * np.maximum(p[..., 2], 0))); d = smax(d, -(skull(p) - .004), .002); x, y, z = p[..., 0], p[..., 1], p[..., 2]; c = .056 - 5.2 * x * x - .22 * (z - .08); br = smax(np.abs(y - c) - .0022, np.maximum(np.hypot(x / .078, (z - .072) / .098) - 1, 0) * .08 + (np.hypot(x / .078, (z - .072) / .098) - 1) * .04, .003); br = np.maximum(br, .055 - z); return smin(smin(d, br, .004), ell(p, (0, .132, -.010), (.008, .005, .008)), .004)
def under(h): return lambda p: smax(h(p), skull(p) - .0085 - .25 * np.maximum(.034 - p[..., 1], 0), .004)      # what is left of the hair under a hat
def sunhat(p): d = np.maximum(skull(p) - .021 - .010 * sm(.05, .11, p[..., 1]), .040 - p[..., 1]); r = np.hypot(p[..., 0] / .92, p[..., 2]); y = .044 - .30 * np.maximum(r - .10, 0) + .010 * np.sin(np.arctan2(p[..., 0], p[..., 2]) * 3); return smin(smax(d, -(skull(p) - .006), .002), smax(np.abs(p[..., 1] - y) - .0025, np.maximum(r - .178, .080 - r), .002), .006)
def shades(p): a = np.stack([np.abs(p[..., 0]), p[..., 1], p[..., 2]], -1); l = smax(ell(a, (.032, -.004, .088), (.0250, .0195, .05)), np.abs(p[..., 2] - .0935 + 9 * np.maximum(a[..., 0] - .03, 0) ** 2 + .10 * a[..., 0]) - .0016, .001); return smin(smin(l, cap(a, (0, .003, .0955), (.012, .004, .094), .0022), .002), cap(a, (.056, .004, .084), (.079, .002, -.004), .0018), .002)
HB = ((-.115, -.33, -.19), (.115, .16, .20))
def inhead(b, f): return lambda p: f((p - b.hc.astype(F)) / b.hs) * b.hs
def headpart(b, name, f, tris, mat, box_=HB, h=.0032, w=None): return (name, inhead(b, f), tuple(np.array(q) * b.hs + b.hc for q in box_), h * b.hs, tris, mat, w or b.bone('head'))
def w_long(b):                                 # long hair lies on the back
    def w(P): y = (P[:, 1] - b.hc[1]) / b.hs; return np.full(len(P), 4), np.full(len(P), 2), .85 * sm(-.10, -.20, y)
    return w
def face(b, h):
    nk = dict(m=1., f=.80, k=.80)[b.kind]; H = HD.head(HD.HEADS[h]); k = b.k
    def f(p): q = (p - b.hc.astype(F)) / b.hs; d = smin(H(q), HD.neck(q, None, nk), .02) * b.hs; return smin(d, smax(b.torso(p) if b.kind != 'f' else smin(b.torso(p), b.chestf(p), .04 * k), 1.36 * k - p[..., 1], .01), .03 * k)
    return [('head', f, ((-.17 * k, 1.38 * k, -.15), (.17 * k, float(b.hc[1]) + .13 * b.hs, .16)), .0029 * b.hs, (3300, 620, 90), 'face_' + h, b.w_torso)]
HAIR = dict(short=(h_short, (1500, 260, 48)), side=(h_side, (1500, 260, 48)), buzz=(h_buzz, (900, 200, 44)), bald=(h_bald, (800, 160, 40)), curl=(h_curl, (2600, 420, 56)), bob=(h_bob, (1700, 300, 56)), long=(h_long, (2000, 340, 60)), pony=(h_pony, (1500, 280, 56)))
def pieces():
    o = {}; m, f, k = B['m'], B['f'], B['k']
    for b in (m, f, k):
        for h in HD.HEADS:
            if h[0] == b.kind: o[f'{b.kind}_head{h[1]}'] = face(b, h)
        for n in dict(m=('short', 'side', 'buzz', 'bald'), f=('pony', 'long', 'bob', 'curl'), k=('short', 'side', 'pony', 'long'))[b.kind]: g, t = HAIR[n]; w = w_long(b) if n == 'long' else None; o[f'{b.kind}_{n}'] = [headpart(b, 'hair', g, t, 'hair_' + n, w=w)] + ([headpart(b, 'fuzz', fuzz(g), (t[0] * 6 // 10, 0, 0), 'hair_' + n, w=w)] if n not in ('buzz', 'bald') else [])
        for n in dict(m=('short', 'bald'), f=('pony', 'long'), k=('short', 'pony'))[b.kind]: g, t = HAIR[n]; o[f'{b.kind}_{n}_u'] = [headpart(b, 'hair', under(g), t, 'hair_' + n, w=w_long(b) if n == 'long' else None)]
        
        for ps, t in dict(rest=(1500, 200, 30), fist=(1300, 180, 26), cup=(1500, 200, 30)).items():
            for s_, q in ((1, 'l'), (-1, 'r')): X0, X1 = sorted((s_ * .16 * b.k, s_ * .50 * b.k)); o[f'{b.kind}_h{ps[0]}{q}'] = [('hand', lambda p, b=b, ps=ps: b.handf(p, ps), ((X0, .66 * b.k, -.16 * b.k), (X1, .94 * b.k, .20 * b.k)), .0024 * b.k, t, 'skin', b.w_arm)]
        o[b.kind + '_cap'] = [headpart(b, 'cap', cap_, (1300, 240, 60), 'cap', h=.0024)]; o[b.kind + '_shades'] = [headpart(b, 'shades', shades, (260, 70, 12), 'glass', ((-.09, -.04, -.02), (.09, .03, .115)), .0016)]
    for b in (m, f): o[b.kind + '_sunhat'] = [headpart(b, 'hat', sunhat, (900, 240, 70), 'straw', ((-.21, -.05, -.22), (.21, .16, .22)), .0034)]
    o['m_tee'] = upper(m, top(m, TEE, .215, (.018, .024), neckc=NECK, wave=.0025), bx(m, .36, .83, 1.54), (2300, 640, 150), 'tee', .215); o['m_shirt'] = upper(m, top(m, SHIRT, .265, (.018, .024), neckc=NECK, amp=.005, rib=False), bx(m, .38, .79, 1.54), (2600, 560, 130), 'shirt', .265, [('collar', collar(m), bx(m, .12, 1.42, 1.58, .14), .0036, (420, 110, 14), 'shirt', m.w_torso)])
    o['m_shirtl'] = upper(m, top(m, SHIRT, .545, (.017, .015), neckc=NECK, amp=.005, rib=False), bx(m, .46, .79, 1.54), (3000, 640, 150), 'shirt', .56, [('collar', collar(m), bx(m, .12, 1.42, 1.58, .14), .0036, (420, 110, 14), 'shirt', m.w_torso)])
    hd = lambda b: ('hood', lambda p: smin(ell(p, V(0, 1.468, -.105) * b.k, V(.110, .060, .050) * b.k), smax(ell(p, V(0, 1.492, -.030) * b.k, V(.108, .034, .098) * b.k), -ell(p, V(0, 1.520, .000) * b.k, V(.074, .062, .078) * b.k), .01), .03) - fold(p, .004), bx(b, .16, 1.36, 1.58, .2), .005, (620, 150, 24), 'hoodie', b.w_torso)
    o['m_hoodie'] = upper(m, top(m, HOOD, .545, (.026, .022), neckc=NECK, rib=False, amp=.007), bx(m, .48, .86, 1.55), (3000, 640, 150), 'hoodie', .56, [hd(m)])
    J = ([0, .15, .35, .50, .70, .95], [.030, .028, .020, .014, .012, .010]); o['m_jeans'] = lower(m, trousers(m, J, .0085), 'jeans', (2300, 520, 130)); o['m_work'] = lower(m, trousers(m, ([0, .15, .35, .5, .7, .95], [.040, .038, .030, .024, .018, .012]), .010), 'jeans', (2300, 520, 130), 'boot'); o['m_shorts'] = lower(m, shorts(m), 'shorts', (1500, 380, 100), bare=.60, y0=.48)
    o['f_tee'] = upper(f, top(f, FTEE, .15, (.012, .018), neckc=FNECK, wave=.003), bx(f, .34, .85, 1.54), (2300, 640, 150), 'tee', .15); o['f_blouse'] = upper(f, top(f, BLOUSE, .035, (.010, .014), neckc=FNECK, rib=False, wave=.007), bx(f, .30, .88, 1.54), (2100, 480, 120), 'blouse', .04); o['f_cardi'] = upper(f, top(f, CARD, .53, (.012, .012), neckc=VN, wave=.006, open_=True, e=.013), bx(f, .46, .78, 1.54), (2900, 620, 150), 'cardi', .54, [('inner', top(f, ((.995, -.008, .168, .108, .116), *FTEE[2:]), .03, (.0, .0), neckc=FNECK, wave=.0, amp=.001, e=-.016), bx(f, .22, .85, 1.50), .0062, (900, 200, 40), 'inner', f.w_torso)])
    o['f_hoodie'] = upper(f, top(f, HOOD, .535, (.022, .020), neckc=NECK, rib=False, amp=.007), bx(f, .48, .86, 1.55), (3000, 640, 150), 'hoodie', .55, [hd(f)])
    o['f_jeans'] = lower(f, trousers(f, ([0, .15, .35, .95], [.012, .010, .007, .009]), .005, ank=.5), 'jeans', (2100, 500, 130)); o['f_slacks'] = lower(f, trousers(f, ([0, .15, .5, .95], [.050, .044, .024, .012]), .007, ank=.4), 'jeans', (2100, 500, 130), 'flat'); o['f_shorts'] = lower(f, shorts(f, .66, .016), 'shorts', (1300, 340, 100), bare=.74, y0=.62)
    dt = top(f, BLOUSE, .06, (.010, .014), neckc=FNECK, wave=.002); sk = skirt(f); wd = lambda P: tuple(np.where(P[:, 1] / f.k > 1.0, a, b_) for a, b_ in zip(f.w_upper(P), f.w_skirt(P)))
    o['f_dress'] = [('dress', lambda p: smin(smax(dt(p), 1.00 * f.k - p[..., 1], .02), sk(p), .035), bx(f, .30, .47, 1.54, .24), .0062, (3000, 640, 150), 'dress', wd)] + upper(f, dt, None, None, None, .06)[1:]; o['f_legs'] = lower(f, None, None, None, 'flat', bare=.565)
    o['k_tee'] = upper(k, top(k, KTEE, .19, (.018, .030), neckc=NECK, wave=.005), bx(k, .36, .80, 1.54), (1700, 420, 110), 'tee', .19); o['k_shorts'] = lower(k, shorts(k, .53, .026), 'shorts', (1200, 340, 90), bare=.60, y0=.49); o['k_jeans'] = lower(k, trousers(k, ([0, .15, .5, .95], [.022, .020, .014, .010]), .007), 'jeans', (1700, 420, 110)); return o
