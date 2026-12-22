"""Things people carry and push, and a dog. Modelled where they are in the pose, then moved back to the hand's rest place."""
from parts import *
import clips as CL
def inhand(b, clip, side, pose, f, box_, h, tris, mat):
    CL.J = CL.b.J; a, _ = CL.CLIPS[clip](); Q, off = a[0]; R, P = CL.fk(Q, off); i = ID['handL' if side > 0 else 'handR']; c = P[i] + CL.qr(R[i], b.gripat(pose, side)); M = np.array([CL.qr(R[i], e) for e in np.eye(3)])
    def after(p, n): return ((p + c - P[i]) @ M.T * 1. + b.J[i]).astype(F), (n @ M.T).astype(F)
    return ('prop', f, box_, h, tris, mat, b.bone('handL' if side > 0 else 'handR'), after)
cyl = lambda p, r0, r1, y0, y1, r=.002: smax(np.hypot(p[..., 0], p[..., 2]) - (r0 + (r1 - r0) * np.clip((p[..., 1] - y0) / (y1 - y0), 0, 1)), np.maximum(y0 - p[..., 1], p[..., 1] - y1), r)
def cup(p): return cyl(p, .029, .037, -.055, .060)
def lid(p): return smin(cyl(p, .0395, .038, .058, .067), cyl(p, .034, .032, .065, .075), .002)
def phone(p): return box(p @ rot('x', 38) - V(0, .015, .005), (0, 0, 0), (.036, .075, .0045), .004)
def phonec(p): return box(p - V(0, .0, 0), (0, 0, 0), (.0045, .075, .036), .004)
def bag(p): y = p[..., 1]; d = loft(p, [(-.40, 0, 0, .050, .115, .115), (-.36, 0, 0, .062, .130, .130), (-.20, 0, 0, .055, .125, .125), (-.10, 0, 0, .028, .085, .085), (-.03, 0, 0, .010, .032, .032), (.012, 0, 0, .007, .020, .020)], 2.6, .012); return d - .009 * N1(p * V(24, 13, 24)) * sm(0, -.15, y)
def canopy(p): r = np.hypot(p[..., 0], p[..., 2]); an = np.arctan2(p[..., 0], p[..., 2]); y = .86 - .22 * (r / .54) ** 2 - .035 * (r / .54) ** 2 * (1 - np.abs(np.cos(an * 4))) ; return smax(np.abs(p[..., 1] - y) - .0085, r - .54 * (1 - .05 * (1 - np.abs(np.cos(an * 4)))), .003)
def shaft(p): return smin(cap(p, (0, -.10, 0), (0, .90, 0), .0065), cap(p, (0, -.12, 0), (0, -.03, 0), .0125, .011), .004)
def pack(b): k = b.k; return lambda p: box(p, V(0, 1.24, -.215) * k, V(.135, .20, .075) * k, .055 * k) - fold(p, .004)
def straps(b):                                  # over the shoulders and back under the arms, as thick as it takes to stay above a loose shirt
    k = b.k; body = lambda p: smin(smin(b.torso(p), b.shoulders(p), .05 * k), b.chestf(p), .055 * k)
    def f(p): a = np.abs(p[..., 0]) / k; y, z = p[..., 1] / k, p[..., 2] / k; c = np.where(z > -.02, .086 + .80 * np.maximum(1.33 - y, 0) ** 1.25, .088); d = smax(body(p) - (.0285 + .004 * sm(1.40, 1.47, y)) * k, (np.abs(a - c) - .0215) * k, .0025 * k); return np.maximum(smax(d, (1.155 - y) * k, .003), .014 * k - body(p))
    return f
def mower(p):
    a = np.stack([np.abs(p[..., 0]), p[..., 1], p[..., 2]], -1); q = p - V(0, 0, 1.22); aq = a - V(0, 0, 1.22); d = smax(loft(np.stack([q[..., 0], q[..., 1], q[..., 2]], -1), [(.075, 0, 0, .27, .28, .30), (.15, 0, 0, .265, .27, .29), (.19, 0, 0, .20, .20, .22)], 3.2, .02), .075 - p[..., 1], .004); return d
def mowdark(p):
    a = np.stack([np.abs(p[..., 0]), p[..., 1], p[..., 2]], -1); w = np.minimum(smax(np.hypot(p[..., 1] - .095, p[..., 2] - 1.45) - .095, np.abs(a[..., 0] - .285) - .022, .008), smax(np.hypot(p[..., 1] - .105, p[..., 2] - .97) - .105, np.abs(a[..., 0] - .285) - .022, .008)); e = box(p, (0, .27, 1.22), (.105, .075, .12), .03); e = np.minimum(e, cyl(p - V(0, 0, 1.22), .085, .075, .33, .385, .01)); e = np.minimum(e, box(p, (.12, .24, 1.28), (.05, .04, .045), .015)); hb = np.minimum(np.minimum(cap(a, (.215, .20, 1.00), (.215, .98, .44), .0125), cap(a, (0, 1.0, .425), (.20, 1.0, .425), .0125)), cap(a, (.215, .98, .44), (.20, 1.0, .425), .0125)); return np.minimum(np.minimum(w, e), hb)
def mowbag(p): return loft(p - V(0, 0, .74), [(.13, 0, .02, .17, .13, .16), (.22, 0, 0, .21, .17, .22), (.38, 0, 0, .20, .15, .24), (.43, 0, -.01, .15, .10, .18)], 3.4, .03) - .004 * N1(p * 18)
# ---- the dog, on the same bones: spine, neck and head, arms for the forelegs, legs for the hind ones
class Dog:
    kind = 'd'; k = 1.
    def __init__(s): L = lambda *v: [np.array(v, float), np.array([-v[0], *v[1:]], float)]; q = [L(.078, .44, .17), L(.084, .30, .115), L(.082, .085, .135), L(.072, .455, -.265), L(.088, .300, -.185), L(.080, .150, -.325), L(.080, .035, -.300)]; s.J = np.array([[0, .50, -.26], [0, .52, -.10], [0, .52, .10], [0, .56, .24], [0, .715, .36]] + [q[i][0] for i in (0, 1, 2)] + [q[i][1] for i in (0, 1, 2)] + [q[i][0] for i in (3, 4, 5, 6)] + [q[i][1] for i in (3, 4, 5, 6)])
    def field(s, p):
        a = np.stack([np.abs(p[..., 0]), p[..., 1], p[..., 2]], -1); q = np.stack([p[..., 0], p[..., 2], p[..., 1]], -1)      # body: loft along z, y is depth
        d = loft(q, [(-.385, 0, .50, .035, .035, .05), (-.34, 0, .485, .085, .075, .085), (-.24, 0, .480, .100, .088, .100), (-.10, 0, .480, .092, .082, .085), (.03, 0, .465, .108, .098, .118), (.14, 0, .455, .118, .110, .135), (.22, 0, .47, .098, .105, .110), (.27, 0, .49, .05, .08, .06)], 2.1, .03)
        d = smin(d, cap(p, (0, .53, .19), (0, .70, .335), .088, .062), .05); d = smin(d, ell(p, (0, .728, .375), (.064, .058, .078)), .03); d = smin(d, cap(p, (0, .708, .425), (0, .690, .520), .036, .026), .03); d = smin(d, cap(p, (0, .682, .43), (0, .672, .505), .022, .016), .012); d = smin(d, smax(ell(a, (.066, .712, .355), (.013, .052, .032), rot('z', 10)), -9 * a[..., 0] * 0 - 1, .001), .008); d = smin(d, ell(a, (.03, .738, .425), (.014, .010, .014)), .01)
        F_ = [(.078, .44, .165), (.084, .30, .115), (.082, .085, .135), (.082, .028, .155)]; H_ = [(.070, .455, -.265), (.088, .300, -.200), (.080, .150, -.325), (.080, .035, -.300)]
        d = smin(d, smin(smin(cap(a, F_[0], F_[1], .062, .036), cap(a, F_[1], F_[2], .034, .021), .015), cap(a, F_[2], F_[3], .021, .020), .01), .03); d = smin(d, ell(a, (.082, .024, .160), (.028, .024, .040)), .012); d = smin(d, smin(smin(cap(a, H_[0], H_[1], .078, .046), cap(a, H_[1], H_[2], .042, .024), .02), cap(a, H_[2], H_[3], .024, .021), .012), .03); d = smin(d, ell(a, (.080, .024, -.285), (.027, .024, .038)), .012)
        return smin(d, smin(cap(p, (0, .53, -.36), (0, .56, -.50), .026, .021), cap(p, (0, .56, -.50), (0, .66, -.64), .021, .010), .02), .02) - .003 * N1(p * V(50, 50, 20))
    def w(s, P):
        n = len(P); y, z = P[:, 1], P[:, 2]; L = P[:, 0] > 0; A = np.zeros(n, int); B = np.ones(n, int); W = sm(-.22, -.05, z); m = z > -.02; A[m], B[m], W[m] = 1, 2, sm(-.02, .10, z[m]); u = z * .6 + y; m = u > .66; A[m], B[m], W[m] = 2, 3, sm(.66, .74, u[m]); m = u > .84; A[m], B[m], W[m] = 3, 4, sm(.84, .93, u[m])
        fl = (z > 0) & (y < .43) & (np.abs(P[:, 0]) > .03) & (u < .60); I = np.where(L, 5, 8); A[fl], B[fl], W[fl] = 2, I[fl], sm(.43, .34, y[fl]); q = fl & (y < .335); A[q], B[q], W[q] = I[q], I[q] + 1, sm(.335, .265, y[q]); q = fl & (y < .11); A[q], B[q], W[q] = I[q] + 1, I[q] + 2, sm(.11, .06, y[q])
        hl = (z < -.10) & (y < .47) & (np.abs(P[:, 0]) > .025) & ~((z < -.40) & (y > .4)); I = np.where(L, 11, 15); A[hl], B[hl], W[hl] = 0, I[hl], sm(.47, .38, y[hl]) * sm(.02, .06, np.abs(P[hl, 0])); q = hl & (y < .345); A[q], B[q], W[q] = I[q], I[q] + 1, sm(.345, .265, y[q]); q = hl & (y < .19); A[q], B[q], W[q] = I[q] + 1, I[q] + 2, sm(.185, .12, y[q]); return A, B, W
    def fat(s, P): return np.zeros(len(P))
D = Dog()
def collar_(p): q = p - V(0, .615, .262); ax = V(0, .76, .65); t = q @ ax; r = np.linalg.norm(q - t[..., None] * ax, axis=-1); return smax(np.abs(r - .083) - .005, np.abs(t) - .013, .002)
def dogwalk(stride=.78, st=.52, lift=.055, still_=False):
    J = CL.J = D.J; Fr = []
    for i in range(CL.NF):
        t = i / CL.NF; Q = CL.base(); g = 2 * np.pi; s2 = 0 if still_ else np.sin(2 * g * t); c = 0 if still_ else np.cos(g * t); off = np.array([0, .006 * s2 - .008, 0]); Q[0] = CL.E(1.2 * s2, 3 * c); Q[1] = CL.E(-1 * s2, -3 * c); Q[2] = CL.E(0, -2 * c); Q[3] = CL.E(3 * s2 + (2 * np.sin(g * t) if still_ else 0), 3 * c + (12 * np.sin(g * t) if still_ else 0)); Q[4] = CL.E(-3 * s2)
        for up, end, ph, sd in ((5, 7, t, 1), (8, 10, t + .5, -1), (11, 13, t + .46, 1), (15, 17, t + .96, -1)):
            ph %= 1; hind = up > 10
            if still_: z, y, pit = 0, 0, 0
            elif ph < st: z = stride * (st / 2 - ph); y = 0; pit = 28 * CL.ss(.7 * st, st, ph)
            else: u = (ph - st) / (1 - st); z = stride * (-st / 2 + st * CL.ss(0, 1, u)) ; y = lift * np.sin(np.pi * u) ** 1.2; pit = 28 + 30 * np.sin(np.pi * min(1, u * 1.4)) - 28 * CL.ss(0, 1, u)
            tg = J[end] + np.array([0, y + .02 * CL.ss(0, 30, pit), z]); W = CL.limb(Q, off, up, tg, np.array([sd * .05, 0, 1. if hind else -1.])); Q[end] = CL.qm(CL.qc(W), CL.qa('x', pit * (.6 if hind else 1)))
        Fr.append((Q, off))
    CL.J = CL.b.J; return Fr, 0 if still_ else stride
CL.CLIPS['dwalk'] = dogwalk; CL.CLIPS['dstand'] = lambda: dogwalk(still_=True)
def props():
    o = {}
    for b in (B['m'], B['f'], B['k']):
        n = b.kind + '_'; H = lambda c, s, f, r, h, t, m: inhand(b, c, s, 'cup' if c in ('cup', 'phone', 'call') else 'fist', f, ((-r[0], r[1], -r[0]), (r[0], r[2], r[0])), h, t, m)
        for s, q in ((1, 'l'), (-1, 'r')):
            if b.kind != 'k': o[n + 'cup' + q] = [H('cup', s, cup, (.06, -.07, .08), .003, (150, 60, 12), 'white'), H('cup', s, lid, (.06, .04, .08), .003, (150, 50, 10), 'dark')]; o[n + 'phone' + q] = [H('phone', s, phone, (.1, -.09, .12), .003, (60, 24, 12), 'dark')]; o[n + 'call' + q] = [H('call', s, phonec, (.1, -.09, .12), .003, (60, 24, 12), 'dark')]; o[n + 'brolly' + q] = [H('brolly', s, canopy, (.58, .55, .92), .0085, (900, 260, 90), 'cap'), H('brolly', s, shaft, (.03, -.15, .93), .0042, (160, 60, 14), 'dark')]
            o[n + 'bag' + q] = [H('bag', s, bag, (.17, -.43, .03), .006, (420, 120, 28), 'bagp')]
        o[n + 'pack'] = [('pack', pack(b), bx(b, .2, .98, 1.50, .34), .006, (500, 150, 40), 'cap', b.bone('chest')), ('straps', straps(b), bx(b, .2, 1.10, 1.60, .24), .0042 * b.k, (1000, 220, 40), 'dark', b.w_torso)]
    b = B['m']; root = lambda P: (np.full(len(P), 19), np.full(len(P), 19), np.zeros(len(P), F)); o['mower'] = [('deck', mower, ((-.32, .05, .88), (.32, .22, 1.55)), .007, (600, 180, 50), 'mower', root), ('dark', mowdark, ((-.33, -.01, .38), (.33, 1.03, 1.58)), .007, (2200, 700, 150), 'dark', root), ('bag', mowbag, ((-.25, .1, .48), (.25, .46, .92)), .008, (300, 100, 30), 'dark', root)]
    o['dog'] = [('dog', D.field, ((-.16, -.01, -.68), (.16, .82, .57)), .0055, (3200, 900, 220), 'coat', D.w), ('collar', collar_, ((-.11, .5, .15), (.11, .73, .38)), .004, (160, 60, 12), 'cap', lambda P: (np.full(len(P), 3), np.full(len(P), 3), np.zeros(len(P), F)))]; return o
