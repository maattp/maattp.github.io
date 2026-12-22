"""Heads. Local frame: metres, origin between the eyes' line and the ears, y up, z out of the face. Everything is drawn from proportions, no likeness of anybody."""
from sdf import *
#            jaw: width of the jaw  brow  nose: length, width  lip fullness  cheek  chin  eye size  age 0..1  fem 0..1  child 0..1
BASE = dict(jaw=1., brow=1., nl=1., nw=1., lip=1., cheek=1., chin=1., eye=1., age=.3, fem=0., child=0., fat=0., seed=1)
HEADS = dict(
    m0=dict(BASE, seed=1, age=.25), m1=dict(BASE, seed=2, jaw=1.06, nl=1.10, nw=1.12, age=.6, fat=.5, brow=1.2, lip=.85), m2=dict(BASE, seed=3, jaw=.97, nl=1.18, nw=1.15, age=1., lip=.65, cheek=1.1, chin=1.1, eye=.92),
    f0=dict(BASE, seed=4, jaw=.88, brow=.25, nl=.86, nw=.86, lip=1.35, chin=.85, eye=1.10, age=.15, fem=1.), f1=dict(BASE, seed=5, jaw=.93, brow=.35, nl=.95, nw=.95, lip=1.15, chin=.9, eye=1.04, age=.55, fem=1., fat=.55), f2=dict(BASE, seed=6, jaw=.92, brow=.4, nl=1.05, nw=1.02, lip=.75, chin=.95, eye=.95, age=1., fem=1., fat=.2),
    k0=dict(BASE, seed=7, jaw=.90, brow=.1, nl=.66, nw=.80, lip=1.1, chin=.7, eye=1.16, age=0., fem=.5, child=1., fat=.35))
EX, EY, EZ = .0315, -.002, .0715                # eyeball
def head(h):
    j, ch, fat, ag, fem = h['jaw'], h['child'], h['fat'], h['age'], h['fem']; jy = 1 - .10 * ch - .03 * fem; old = max(0, ag - .45) / .55       # a child's lower face is short
    def f(p):
        a = np.stack([np.abs(p[..., 0]), p[..., 1], p[..., 2]], -1); w = 1 + .06 * fat
        d = ell(p, (0, .028, -.010), (.0745, .088, .099)); d = smin(d, ell(p, (0, .030, .028), (.066, .068, .0625)), .03)           # skull, forehead
        T = np.array([(-.117 * jy, 0, .050, .013 * j, .024, .03), (-.110 * jy, 0, .046, .027 * j * w, .034, .040), (-.092 * jy, 0, .040, .0440 * j * w, .0425, .045), (-.070 * jy, 0, .034, .0570 * (.4 + .6 * j) * w, .0490, .046), (-.045, 0, .030, .0645 * w, .0520, .045), (-.020, 0, .026, .0675, .0550, .045), (.010, 0, .024, .0685, .0565, .045), (.040, 0, .02, .066, .058, .045)])
        d = smin(d, loft(p, T, 2.12, .012), .024)
        d = smin(d, ell(a, (.0455 * j, -.066 * jy, .006), (.0125, .020, .022)), .03)                                    # angle of the jaw
        d = smin(d, ell(a, (.0445, -.0225, .0555), (.0205 * h['cheek'], .0150, .0215)), .030)                            # cheekbone
        d = smin(d, ell(a, (.0345, -.050 * jy, .0510), np.array([.0215, .0270, .0205]) * (1 + .10 * fat + .05 * fem + .08 * ch - .06 * old * (1 - fat))), .036)      # the soft of the cheek
        if fat: d = smin(d, ell(p, (0, -.106 * jy, .026), (.034, .012 + .012 * fat, .036)), .035)
        if old: d = smin(d, ell(a, (.0375, -.0905 * jy, .0400), np.array([.0135, .0125, .0170]) * (.75 + .3 * old)), .022); d = smin(d, smin(cap(a, (.0075, -.116 * jy, .046), (.012, -.168, .010), .0060, .0070), cap(p, (0, -.112 * jy, .052), (0, -.150, .018), .010, .010), .012), .016)      # jowls, loose skin at the throat
        d = smin(d, ell(a, (.026, .0190, .0705), (.027, .0075, .0118 + .0030 * h['brow'])), .016)
        d = smax(d, -ell(a, (EX + .001, EY + .0015, .0960), (.0185, .0122, .0125)), .015)                                     # socket
        d = smin(d, ell(p, (0, .004, .0790), (.0082, .012, .0090)), .012)                                               # root of the nose
        nl, nw = h['nl'], h['nw']; ty, tz = -.0325 - .0024 * (nl - 1) * 5, .0845 + .0110 * nl
        d = smin(d, cap(p, (0, .000, .0735), (0, ty - .002, .0790), .0080 * nw, .0118 * nw), .010); d = smin(d, cap(p, (0, .004, .0818), (0, ty + .006, tz - .0045), .0054 * nw, .0068 * nw), .010); d = smin(d, ell(p, (0, ty, tz - .0010), (.0084 * nw, .0076, .0084)), .008); d = smin(d, ell(a, (.0104 * nw, ty - .0040, tz - .0130), (.0058 * nw, .0060, .0088)), .0065); d = smin(d, ell(p, (0, ty - .009, tz - .016), (.005, .005, .010)), .007)
        my = MY(h); lp = h['lip']; bow = .0010 * (a[..., 0] / .02) ** 2
        d = smin(d, ell(p, (0, my - .001, .0690), (.028, .0185, .0165)), .016); u = np.stack([a[..., 0], p[..., 1] - bow, p[..., 2]], -1)
        d = smin(d, smin(ell(u, (.0058, my + .0036, .0836), (.0165, .0034 + .0011 * lp, .0052 + .0012 * lp)), ell(np.stack([p[..., 0], u[..., 1], p[..., 2]], -1), (0, my - .0050, .0826), (.0165, .0042 + .0015 * lp, .0058 + .0013 * lp)), .0016), .0055)
        d = smax(d, -cap(u, (0, my - .0004, .0930), (.0200, my - .0004, .0855), .0006), .0075); d = smax(d, -ell(p, (0, my - .0160, .0905), (.014, .0040, .0050)), .010)
        d = smin(d, ell(p, (0, -.0985 * jy, .0690), (.0170 * h['chin'], .0120, .0125)), .020)
        if old:
            d = smax(d, -cap(a, (.0185, -.038, .0950 + .0060 * (1 - old)), (.0335, -.063, .0820 + .0060 * (1 - old)), .0002 + .0004 * old), .0130)                  # fold beside the mouth
            d = smin(d, ell(a, (EX + .001, EY - .0155, .0765), (.0125, .0042, .0062)), .0060)                   # bags under the eyes
        d = smin(d, ell(a, (EX, EY, EZ), (.0134, .0128 , .0136)), .0055)     # eye with its lids
        # ear: a flat dish leaning back
        R = rot('y', -24) @ rot('x', -12); q = ((a - V(.0750, -.012, -.006)) @ R) / (1 + .10 * old); er = ell(q, (0, 0, 0), (.0055, .0305, .0175)); er = smin(er, ell(q, (0, -.021, .001), (.0055, .0105, .0085)), .008); er = smax(er, -ell(q, (.006, .004, .002), (.0052, .0200, .0100)), .004); return smin(d, er, .006)
    return f
MY = lambda h: -.0665 * (1 - .06 * h['child'])      # height of the mouth
def neck(p, h, w=1., H=(0, 0, 0)):              # from the skull to the collar bones, in the head's frame
    return loft(p, [(-.250, 0, -.040, .070 * w, .050, .045), (-.205, 0, -.034, .062 * w, .050, .050), (-.165, 0, -.024, .0565 * w, .050, .050), (-.120, 0, -.016, .0555 * w, .050, .052), (-.07, 0, -.012, .055 * w, .045, .055), (-.02, 0, -.01, .050 * w, .04, .055)], 2.1, .01)
# ---- what is painted on the face, by place: shade, redness, hair, height, and the beard. x (from the middle outwards), y: arrays in metres. The eyes are drawn by people.js (EYE below)
g_ = lambda u, s: np.exp(-(u / s) ** 2)
def paint(h, x, y, rng=None):
    a = np.abs(x); ch, ag, fem = h['child'], h['age'], h['fem']; old = max(0, ag - .45) / .55; mid = max(0, ag - .2) / .8; g = g_; N = Noise(h['seed']); n = lambda kx, ky=None: N(np.stack([a * kx + 7, y * (ky or kx) + 3, np.full_like(x, h['seed'] * 1.7)], -1)); Z = np.zeros_like(x)
    pore = n(700) * .5 + n(1100) * .5; S = 1 + .020 * n(60) + .016 * n(260) + .012 * pore; G = .10 + .05 * n(38) + .03 * n(170); H = .5 + .035 * pore; B = Z.copy()
    G += (.17 + .06 * fem) * g(np.hypot((a - .043) / 1.5, y + .036), .022) + .20 * g(np.hypot(x, (y - NT(h)) / 1.2), .012) + .06 * g(np.hypot(x, y + .098), .02); G += .20 * sm(.066, .076, a); S *= 1 + .03 * g(np.hypot(x / 1.6, y - .045), .025)
    line = lambda d, s, v, hh=0: (S.__imul__(1 - v * g(d, s)), H.__isub__(hh * g(d, s * 1.4)))
    es = h['eye']; ex = a - EX; u = ex / (.0145 * es); v = y - EY; S *= 1 - (.05 + .13 * mid) * g(np.hypot(ex / 1.6, v + .0125), .0055); G += .10 * g(np.hypot(ex / 1.7, v), .010); S *= 1 - .07 * g(np.hypot((a - .0150), y - .002), .006)
    # brows: short hairs, leaning outwards
    t = (a - .0115) / .041; tc = np.clip(t, 0, 1); by = .0195 + .0040 * np.sin(tc * 2.3) - .0062 * tc ** 2.2 + .0014 * fem - .0012 * old; bw = (.0037 - .0013 * fem - .0012 * ch + .0004 * h['brow']) * (1 - .55 * tc ** 1.5); q = (y - by) * 1.0; hairs = np.sin((a * 1.0 - q * (1.6 - 2.6 * tc)) * 5200 + 3 * n(300)) * .5 + .5; B += np.clip(1.25 * g(q, np.maximum(bw, .0008)) - .10, 0, 1) * sm(-.05, .14, t) * sm(1.05, .80, t) * (.86 - .34 * ch - .16 * fem - .10 * old) * (.50 + .50 * hairs)
    # nose, mouth
    nw = h['nw']; ty = NT(h); S *= 1 - .46 * g(np.hypot((a - .0060 * nw) / 1.35, (y - ty + .0094)), .0026); S *= 1 - .10 * g(np.hypot(a - .0150 * nw, y - ty + .004), .0030); my = MY(h); lp = h['lip']; lw = .0240; cu = .0018 * np.clip(a / lw, 0, 1.2) ** 2; m = y - my + .0006 - cu
    ut = (.0068 + .0013 * lp) * np.clip(1 - (a / lw) ** 2.2, 0, 1) * (1 - .20 * g(a, .0035)); lt = -(.0078 + .0020 * lp) * np.clip(1 - (a / (lw * .93)) ** 2.4, 0, 1); L = sm(-.0006, .0012, np.minimum(ut * lp ** .5 - m, m - lt * lp ** .4)) * (a < lw)
    G = G * (1 - L) + L * (.52 + .16 * fem - .10 * old); S *= 1 - .10 * L * (m > 0); S *= 1 + .05 * g(np.hypot(x / 2, m + .0045), .0022); H += L * .05 * np.sin(a * 5200 + 2 * n(300)); S *= 1 - .50 * g(m, .0009) * sm(lw * 1.05, lw * .80, a); S *= 1 - .14 * g(np.hypot(a - lw, m), .0022); S *= 1 - .06 * g(np.hypot(x / 2.2, m + .0155), .004)
    if mid:      # age: lines, bags, spots
        w = n(90) * .0018; k = mid ** 1.3
        for y0, s in ((.056, .7), (.0465, 1.), (.037, .9), (.0285, .6)): f = sm(.046, .020, a) * s * k * (.6 + .4 * n(50, 300)); S *= 1 - .20 * f * g(y - y0 - w - 5 * x * x, .0009); H -= .30 * f * g(y - y0 - w - 5 * x * x, .0014)
        px, py = a - .0180, y + .039; t2 = np.clip((px * .0125 + py * -.030) / (.0125 ** 2 + .030 ** 2), 0, 1); q = np.hypot(px - .0125 * t2 - .002 * np.sin(t2 * 3.1), py + .030 * t2); S *= 1 - .26 * k * g(q, .0013); H -= .35 * k * g(q, .0022)
        for r in (-1.3, -.45, .4, 1.2): q = (v - .0016 * r) - r * (a - .0475) * .42 - w * .5; f = k * sm(.0465, .0500, a) * sm(.065, .055, a); S *= 1 - .22 * f * g(q, .0007); H -= .30 * f * g(q, .0011)
        for r in (0, 1): q = v + (.0092 + .0050 * r) * es - .0045 * u * u * (1 - .3 * r); f = k * (1 - .4 * r) * sm(1.25, .8, np.abs(u)); S *= 1 - .20 * f * g(q, .0008); H -= .25 * f * g(q, .0013)
        if old:
            q = np.abs(a - .0275 - .10 * (-.074 - y)); f = old * sm(-.074, -.080, y) * sm(-.100, -.092, y); S *= 1 - .20 * f * g(q, .0012); H -= .3 * f * g(q, .002)            # corners of the mouth down to the jaw
            for r in range(9): f = old * sm(.0225, .012, a) * sm(.0035, .0055, m) * sm(.013, .010, m); q = np.abs(np.modf(a * 260 + .5)[0] - .5); S *= 1 - .012 * f * (q > .40)      # over the lip
            H += .028 * old * (1 - np.abs(n(330, 200)) * 2) * sm(.02, .05, a); S *= 1 - .13 * old * SPOTS(a, y, h['seed'])
    if fem > .4 and ch > .5: S *= 1 - .09 * sm(.45, .7, n(500)) * g(np.hypot((a - .025) / 1.6, y + .028), .016)          # freckles
    jaw = sm(-.034, -.056, y + .42 * np.clip(a - .034, 0, 1) - .006 * n(80)); beard = 0 if fem else (jaw * (1 - L) * sm(.080, .062, a) + .9 * g(np.hypot(x / 2.5, m - .0118), .0058) * (1 - L)).clip(0, 1) * (.55 + .45 * (n(900, 340) * .5 + .5))
    return S.clip(0, 1.9), G.clip(0, 1), B.clip(0, 1), H.clip(0, 1), beard if not fem else Z
def SPOTS(x, y, seed):
    r = np.random.default_rng(seed + 40); o = np.zeros_like(x)
    for _ in range(26): cx, cy, q = r.uniform(.02, .085), r.choice([r.uniform(.03, .11), r.uniform(-.06, -.005)]), r.uniform(.0010, .0032); o = np.maximum(o, sm(1.25, .6, np.hypot((x - cx) / r.uniform(.8, 1.3), y - cy) / q) * r.uniform(.3, 1))
    return o
NT = lambda h: -.0325 - .0024 * (h['nl'] - 1) * 5
def EYE(h): es, ag = h['eye'], h['age']; old = max(0, ag - .45) / .55; return [round(float(v), 5) for v in (.0145 * es, .0056 * es * (1 - .20 * old), .0044 * es * (1 - .08 * old), .0035 * h['fem'] + .0012 - .0040 * old, .7 * h['fem'], MY(h), ag, h['child'])]       # half width, up, down, slant of the outer corner, lashes, mouth
def eyes(h, x, y, c, skin, iris=(.07, .12, .16)):      # the same as in people.js, for the preview
    W, up, lo, sl, la = EYE(h)[:5]; ex = np.abs(x) - EX; u = ex / W; v = y - EY - sl * u * .5 * W / .0145; U_ = up * np.clip(1 - np.abs(u + .08) ** 2.4, 0, 1); L_ = -lo * np.clip(1 - np.abs(u - .10) ** 2.1, 0, 1); inn = sm(-.0004, .0004, np.minimum(U_ - v, v - L_)) * (np.abs(u) < 1.0); r = np.hypot(ex + .0004, v - .0004); I = sm(.0063, .0056, r); P = sm(.0024, .0019, r); e = np.array([.60, .56, .52]) * (1 - .25 * np.abs(u) ** 2)[..., None]; ic = np.asarray(iris) * (1.25 - .85 * sm(.0044, .0060, r))[..., None]; e = e * (1 - I[..., None]) + ic * I[..., None]; e = e * (1 - .97 * P[..., None]); e = e * (1 - .45 * sm(.0030, .0, U_ - v))[..., None]; e = e + sm(.0011, .0006, np.hypot(ex - .0016, v - .0024))[..., None] * .8
    c = c * (1 - inn[..., None]) + e * inn[..., None]; lash = g_(v - U_ - .0002, .0008 + .0005 * la) * sm(1.12, 1.0, np.abs(u)) * (.55 + .35 * la); c = c * (1 - lash[..., None]); return c * (1 - (.20 * g_(v - U_ - .0036, .0010) * sm(1.15, .7, np.abs(u)) + .16 * g_(v - L_ + .0002, .0007) * sm(1.0, .8, np.abs(u))))[..., None]
def tint(h, x, y, skin=(.60, .37, .26), hair=(.045, .025, .014), stubble=.25):
    S, G, B, H, beard = paint(h, x, y); sk = np.asarray(skin); red = sk * np.array([1.0, .60, .56]); c = sk * (1 - G[..., None]) + red * G[..., None]; q = np.clip(B + beard * stubble, 0, 1)[..., None]; c = (c * (1 - q) + np.asarray(hair) * q) * S[..., None]; return eyes(h, x, y, c, sk)
if __name__ == '__main__':
    import sys, cv2, time
    rows = []; SK = (.60, .37, .26)
    for k in sys.argv[1:] or HEADS:
        h = HEADS[k]; hf = head(h); f = lambda p: smin(hf(p), neck(p, h, .82 if h['fem'] else 1), .02); t = time.time(); P, T = mesh(f, (-.11, -.22, -.13), (.11, .135, .13), .0026); n0 = len(T); P, T = simplify(P, T, 5200); N = grad(f, P, .0008); r = []
        def C(p, n): c = tint(h, p[:, 0], p[:, 1], hair=(.3, .29, .27) if h['age'] > .9 else (.045, .025, .014)); k = sm(.1, .4, n[:, 2])[:, None] * sm(0, .02, p[:, 2])[:, None]; return c * k + np.array(SK) * .97 * (1 - k)
        for yaw in (0, 35, 90): r.append(raster(P, N, C, T, rot('y', yaw), (0, -.03, 0), 1700, 360, 500))
        rows.append(np.concatenate(r, 1)); print(k, n0, len(T), round(time.time() - t, 1))
    if len(rows) % 2: rows.append(np.zeros_like(rows[0]))
    cv2.imwrite('../shots-people/heads.png', (np.concatenate([np.concatenate(rows[i:i + 2], 1) for i in range(0, len(rows), 2)], 0)[..., ::-1] * 255).astype(np.uint8))
