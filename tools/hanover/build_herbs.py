"""Herb, crop and litter atlas: 8 x 4 cells of 256 px. Out: apps/hanover/tex/herb.webp (colour + coverage). Same CC0 scans as build_foliage.py, the rest drawn.
0 umbel 1 ferny leaf 2 chicory 3 daisy 4 dandelion 5 dandelion leaf 6 clover 7 goldenrod | 8 milkweed leaf 9 milkweed flower 10 fern 11 soybean 12 wheat 13 straw 14 tassel 15 seed heads
16 dock leaf 17 nettle 18 maple seedling 19 litter 20 corn leaf 21 cattail 22 bramble 23 long grass | 24 leafy weed 25 mown hay 26 goldenrod stem 27 clover flower 28 bale side 29 bale end 30 moss 31 ripe grass"""
import build_foliage as F, numpy as np, cv2, os
from PIL import Image
from scipy.ndimage import gaussian_filter
F.C = C = 256; F.SS = SS = 4; N = C * SS; r = F.rng = np.random.default_rng(5); Cell = F.Cell
def stroke(k, p, w0, w1, col, v=.12):
    p = np.array(p, float); n = len(p); g = np.array(col) * r.uniform(1 - v, 1 + v)
    for i in range(n - 1): w = max(1, int(round((w0 + (w1 - w0) * i / max(1, n - 2)) * SS))); a, b = (np.int32(q * N * 16).tolist() for q in (p[i], p[i + 1])); cv2.line(k.c, a, b, tuple(map(float, g)), w, cv2.LINE_AA, 4); cv2.line(k.a, a, b, 1., w, cv2.LINE_AA, 4)
def arc(x, y, a, l, bend, n=9):
    q = [np.array([x, y])]
    for i in range(n): a += bend / n; q.append(q[-1] + l / n * np.array([np.sin(a), -np.cos(a)]))
    return q
def disc(k, x, y, rx, col, ry=None): c = tuple(map(float, np.array(col) * r.uniform(.88, 1.1))); m = (int(x * N), int(y * N)); s = (max(1, int(rx * N)), max(1, int((ry or rx) * N))); cv2.ellipse(k.c, m, s, 0, 0, 360, c, -1, cv2.LINE_AA); cv2.ellipse(k.a, m, s, 0, 0, 360, 1., -1, cv2.LINE_AA)
def umbel(col, nb, spread):
    k = Cell()
    for i in range(nb):
        a, d = i * 2.4, np.sqrt((i + .5) / nb) * spread; x, y = .5 + np.cos(a) * d, .5 + np.sin(a) * d; stroke(k, [(.5, .5), (x, y)], 1.2, 1, (.40, .48, .25))
        for j in range(16): b, e = r.random() * 6.283, np.sqrt(r.random()) * .062; disc(k, x + np.cos(b) * e, y + np.sin(b) * e, .0125, np.array(col) * r.uniform(.82, 1.06))
    return k
def rays(col, n, l, w, ctr, cr, tip=None):
    k = Cell()
    for i in range(n): a = i * 6.283 / n + r.normal(0, .05); q = np.array([.5, .5]) + l * r.uniform(.9, 1.05) * np.array([np.cos(a), np.sin(a)]); stroke(k, [(.5, .5), (.5 + (q[0] - .5) * .6, .5 + (q[1] - .5) * .6), tuple(q)], w, w * .75, col)
    disc(k, .5, .5, cr, ctr); return k
def scan(name, i, col, d='Diffuse', a='Alpha', **o): c, al, *_ = F.pieces(name, d, a)[i]; return F.leafmap(*F.upright(c, al), col, **o)
def one(L, size=.96): k = Cell(); k.leaf(L, .5, .985, 0, size); return k
def tuft(n, h, w, col, bend=.7, w0=2.6, dry=0., seed=None, base=.18):
    k = Cell()
    for i in range(n):
        x = .5 + r.normal(0, base); a = r.normal(0, .16) + (x - .5) * .5; c = np.array(col) * r.uniform(.72, 1.15); c = np.array((.55, .48, .27)) * r.uniform(.8, 1.1) if r.random() < dry else c; q = arc(np.clip(x, .06, .94), .99, a, h * r.uniform(.6, 1.05), r.normal(0, bend)); q = [np.clip(p, .02, .995) for p in q]; stroke(k, q, w0 * w, .8, c)
        if seed and r.random() < seed[0]:
            for p, z in zip(q[-3:], q[-2:]): stroke(k, [p, z], seed[1], seed[1] * .8, seed[2])
    return k
def cells():
    lf = lambda c: F.ribbon('shrub_01', 'Diffuse', 'Alpha', int(r.integers(1, 4)), c); o = {}
    o[0] = umbel((.86, .87, .82), 30, .42); k = Cell()
    def fr(p, a, l, d):
        q = arc(*p, a, l, r.normal(0, .2), 8); stroke(k, q, 2.2 - d * .5, 1, (.24, .36, .14))
        if d < 3: [fr(q[i], a + s * r.uniform(.6, .95), l * (.50 - .035 * i), d + 1) for i in range(2, 8) for s in (-1, 1)]
    fr((.5, .98), 0, .9, 0); o[1] = k; o[2] = rays((.42, .50, .86), 17, .44, 6.5, (.30, .34, .70), .05); o[3] = rays((.90, .90, .86), 21, .44, 5.5, (.86, .62, .08), .12)
    d = F.pieces('dandelion_01'); y = [p for p in d if (p[0][p[1] > .5].mean(0) @ [1, .6, -1.4]) > .55 and .55 < (p[1] > .5).mean() < .95 and abs(p[1].shape[0] - p[1].shape[1]) < 40]; c, a, *_ = y[0]; k = Cell(); m = cv2.resize(np.dstack([c, a]), (int(N * .9),) * 2); b = int(N * .05); al = m[..., 3:]; k.c[b:b + len(m), b:b + len(m)] = m[..., :3] * al; k.a[b:b + len(m), b:b + len(m)] = al[..., 0]; o[4] = k
    g = [p for p in d if (p[0][p[1] > .5].mean(0) @ [-1, 1.25, -.4]) > .06 and max(p[1].shape) / min(p[1].shape) > 2.2]; o[5] = one(F.leafmap(*F.upright(*g[0][:2]), (.24, .38, .11)))
    k = Cell()
    for i in range(34):
        x, y2 = r.uniform(.1, .9, 2); s = r.uniform(.045, .075); [disc(k, x + np.cos(t) * s * .8, y2 + np.sin(t) * s * .8, s * .62, np.array((.23, .38, .15)) * r.uniform(.75, 1.15)) for t in np.arange(3) * 2.09 + r.random() * 6]
    o[6] = k; k = Cell(); stroke(k, [(.5, .99), (.5, .1)], 2.4, 1.2, (.30, .40, .16))
    for i in range(18):
        s = (-1) ** i; y2 = .70 - i * .034; q = arc(.5, y2, s * 1.0, .40 * (1 - i / 24), -s * .9, 8); stroke(k, q, 1.5, 1, (.32, .42, .15))
        for p in q[1:]: [disc(k, *(p + r.normal(0, .011, 2)), .012, np.array((.62, .56, .14)) * r.uniform(.75, 1.12)) for _ in range(9)]
    o[7] = k; o[8] = one(scan('weed_plant_02', 2, (.33, .43, .22), keep=.6)); o[9] = umbel((.74, .48, .56), 26, .34)
    c, a, *_ = F.pieces('fern_02')[0]; h, w = a.shape; L = (c, a); up = F.upright(c, a); o[10] = one(F.leafmap(*up, (.20, .34, .10), keep=.9)); k = Cell(); big = F.ribbon('shrub_03', 'Diffuse', 'Alpha', 0, (.22, .37, .12))
    for i in range(26):
        a0 = r.uniform(-1.5, 1.5); f = (i + 1) / 26; l = (.16 + .66 * f) * (1 - abs(a0) * .22); q = arc(.5 + r.normal(0, .05), .98, a0 * .55, l, a0 * .3); stroke(k, q, 1.8, 1.3, (.30, .39, .19)); e = q[-1]; s = r.uniform(.115, .16); v = r.uniform(.72, 1.12) * (.6 + .45 * f)
        for t in (-1.35, 1.35, 0): k.leaf(big, e[0], e[1], a0 + t, s, tuple(r.normal(0, .45, 2)), v)
    o[11] = k; k = Cell()                                                    # ripe wheat: bent ears on straw
    for i in range(26):
        x = r.uniform(.07, .93); q = arc(x, .995, r.normal(0, .05), r.uniform(.66, .86), r.normal(0, .25), 8); v = r.uniform(.72, 1.1); stroke(k, q, 1.7, 1.2, np.array((.70, .57, .30)) * v)
        a0 = np.arctan2(q[-1][0] - q[-2][0], -(q[-1][1] - q[-2][1])); e = arc(*q[-1], a0, .125, r.normal(0, .9), 9)
        for z, p in enumerate(e): disc(k, *(p + r.normal(0, .002, 2)), .0125 - .0006 * z, np.array((.78, .61, .30)) * r.uniform(.8, 1.12) * v, .014); (stroke(k, [p, p + np.array([r.normal(0, .022), -.05])], 1, .7, np.array((.80, .68, .40)) * v) if z > 2 else None)
        if r.random() < .5: stroke(k, arc(*q[3], r.choice([-1, 1]) * .9, .2, 1.6, 7), 2.2, 1, np.array((.66, .55, .32)) * v)
    o[12] = k; o[13] = tuft(60, .42, 1.0, (.74, .62, .36), .5, 1.8); k = Cell(); stroke(k, [(.5, .99), (.5, .08)], 2.6, 1.4, (.62, .60, .34))
    for i in range(15): s = (-1) ** i; stroke(k, arc(.5, .60 - i * .03, s * r.uniform(.25, .75), r.uniform(.22, .40), s * r.uniform(.1, .9), 9), 2.6, 1.4, np.array((.60, .55, .31)) * r.uniform(.8, 1.1))
    o[14] = k; o[15] = tuft(20, .92, .7, (.40, .46, .22), .45, 1.8, .25, (.85, 5.5, (.56, .52, .33)), .2); o[16] = one(scan('weed_plant_02', 1, (.24, .37, .13))); o[17] = one(scan('nettle_plant', 1, (.21, .35, .11)))
    k = Cell(); mp = [F.maple((.27, .42, .13), .42, 1., s) for s in (3, 4)]
    for i, (t, s) in enumerate(((0, .52), (2.5, .5), (-2.4, .48), (1.3, .44), (-1.25, .44))): k.leaf(mp[i % 2], .5, .5, t, s, tuple(r.normal(0, .3, 2)), r.uniform(.85, 1.1))
    o[18] = k; k = Cell(); lv = [F.maple((.33, .25, .165), .42, 1., s) for s in (6, 7)] + [lf((.36, .28, .19)), lf((.29, .21, .135))]
    for i in range(46): k.leaf(lv[int(r.integers(4))], *r.uniform(.2, .8, 2), r.random() * 6.283, r.uniform(.17, .27), tuple(r.normal(0, .5, 2)), r.uniform(.6, 1.15), 1 + r.normal(0, .05, 3))
    o[19] = k; k = Cell(); x = np.linspace(0, 1, N)[None]; y1 = np.linspace(0, 1, N)[:, None]; hw = .5 * np.minimum(1, .55 + (1 - y1) * 0 + y1 * 0 + .45 * np.sin(np.clip(1 - y1, 0, 1) * 3.0)) * np.clip(y1 * 5, 0, 1) ** .75; u = np.abs(x - .5); k.a = np.clip((hw * (1 + .04 * np.sin(y1 * 60)) - u) * N * .3, 0, 1).astype('f4'); ve = .5 + .5 * np.sin(x * 190); k.c = (np.array((.21, .37, .10))[None, None] * (1 + .10 * ve + .34 * np.exp(-(u / .022) ** 2) + gaussian_filter(r.normal(size=(N, N)), (40, 3)) * 1.6)[..., None] * k.a[..., None]).astype('f4'); o[20] = k
    k = Cell(); stroke(k, [(.5, .99), (.5, .16)], 7, 6, (.38, .46, .22)); stroke(k, [(.5, .20), (.5, .02)], 4, 2, (.60, .52, .30)); k2 = r.uniform; [disc(k, .5 + r.normal(0, .004), y2, .105, np.array((.215, .14, .08)) * k2(.85, 1.12), .03) for y2 in np.linspace(.24, .62, 60)]; o[21] = k
    nt = [F.ribbon('nettle_plant', 'Diffuse', 'Alpha', i, (.23, .36, .12)) for i in (0, 1, 3)]; k = F.Cell.__new__(F.Cell); o[22] = raw(nt, 60, .19, 7); o[23] = tuft(42, .90, 1., (.31, .43, .15), .9, 3.0, .14, (.3, 4.5, (.52, .47, .28)), .17); o[24] = raw([lf((.27, .42, .14)) for _ in range(3)], 55, .20, 6)
    o[25] = tuft(70, .5, .9, (.52, .55, .28), 2.2, 2.0, .35); wl = [F.ribbon('shrub_02', 'Diffuse', 'Alpha', i, (.27, .39, .14)) for i in (1, 2, 3)]; k = Cell(); stroke(k, [(.5, .99), (.5, .04)], 3, 2, (.34, .40, .18)); [k.leaf(wl[i % 3], .5, .95 - i * .021, (-1) ** i * r.uniform(.7, 1.25), .40 * (1 - i / 75), tuple(r.normal(0, .4, 2)), r.uniform(.75, 1.1)) for i in range(43)]; o[26] = k
    k = Cell(); [disc(k, .5 + np.cos(a0) * d2 * .36, .42 + np.sin(a0) * d2 * .30, .035, np.array((.86, .84, .80)) * (1.05 - .3 * d2) , .06) for a0, d2 in zip(r.random(120) * 6.283, np.sqrt(r.random(120)))]; stroke(k, [(.5, .99), (.5, .7)], 3, 3, (.32, .42, .18)); o[27] = k
    st = np.ones((N, N, 3), 'f4') * np.array((.62, .52, .31)); [cv2.line(st, tuple(map(int, p)), tuple(map(int, p + np.array([r.normal(0, 210), r.normal(0, 26)]))), tuple(map(float, np.array((.66, .56, .33)) * r.uniform(.5, 1.25))), 4, cv2.LINE_AA) for p in r.uniform(0, N, (5200, 2))]; k = Cell(); k.c = st.astype('f4'); k.a[:] = 1; o[28] = k
    st = np.ones((N, N, 3), 'f4') * np.array((.50, .41, .24)); [cv2.ellipse(st, (N // 2, N // 2), (int(d2), int(d2 * r.uniform(.97, 1.03))), 0, a0, a0 + r.uniform(10, 50), tuple(map(float, np.array((.66, .56, .33)) * r.uniform(.45, 1.25))), 4, cv2.LINE_AA) for a0, d2 in zip(r.uniform(0, 360, 5000), np.sqrt(r.random(5000)) * N * .7)]; k = Cell(); k.c = st.astype('f4'); k.a[:] = 1; o[29] = k
    k = Cell(); n1 = gaussian_filter(r.normal(size=(N, N)), 4) * 14; k.c = (np.array((.20, .30, .09))[None, None] * (1 + n1 * .3)[..., None]).astype('f4'); d2 = np.hypot(x - .5, y1 - .5) + gaussian_filter(r.normal(size=(N, N)), 30) * 6; k.a = np.clip((.42 - d2) * 60, 0, 1).astype('f4'); k.c *= k.a[..., None]; o[30] = k
    o[31] = tuft(34, .93, .8, (.60, .54, .32), .5, 2.0, .5, (.8, 5.5, (.62, .52, .32)), .2); return o
def raw(leaves, n, size, sides): return F.spray(leaves, n, size, sides)
def rows():
    """Six repeating strips, 512 x 256 each, 3 m long: corn, soybeans, wheat from the side, then the same three from above."""
    W, H, S = 512, 256, 3; out = []; lf = F.ribbon('shrub_03', 'Diffuse', 'Alpha', 0, (.22, .37, .12))
    class K: pass
    def new(): k = K(); k.c = np.zeros((H * S, W * S, 3), 'f4'); k.a = np.zeros((H * S, W * S), 'f4'); return k
    def ln(k, p, w0, w1, col):
        p = np.array(p, float); n = len(p); c = tuple(map(float, np.clip(col, 0, 1)))
        for i in range(n - 1):
            w = max(1, int(w0 + (w1 - w0) * i / max(1, n - 2)))
            for o in (-W * S, 0, W * S): a, b = ((int((q[0] + o) * 16), int(q[1] * 16)) for q in (p[i], p[i + 1])); cv2.line(k.c, a, b, c, w, cv2.LINE_AA, 4); cv2.line(k.a, a, b, 1., w, cv2.LINE_AA, 4)
    def curve(x, y, a, l, bend, n=8):
        q = [np.array([x, y], float)]
        for i in range(n): a += bend / n; q.append(q[-1] + l / n * np.array([np.sin(a), -np.cos(a)]))
        return q
    px = W * S / 3.; py = H * S                                            # px per metre along, card height in px
    k = new()                                                              # corn: 2.2 m card
    for d in (.55, .8, 1.):
        for i in range(17):
            x = (i + r.uniform(-.25, .25)) * W * S / 17; m = py / 2.2; h = r.uniform(1.72, 1.98) * m; g = np.array((.215, .37, .105)) * d * r.uniform(.88, 1.1); ln(k, [(x, py), (x + r.normal(0, 8), py - h)], 9, 5, g * 1.12)
            for j in range(9): y = py - h * (.16 + .095 * j); sd = (-1) ** (j + i); ln(k, curve(x, y, sd * r.uniform(.35, .6), r.uniform(.5, .75) * m * .85, sd * r.uniform(1.2, 2.1)), 15, 3, g * (.62 + .055 * j) * r.uniform(.85, 1.15))
            if r.random() < .4: [ln(k, curve(x, py - h, r.normal(0, .45), .30 * m, r.normal(0, .5), 5), 4, 2, np.array((.40, .43, .20)) * d) for _ in range(6)]
    out.append(k); k = new()
    def leaf(k, x, y, a, s, col, bl=.62):
        q = np.array([[0, .5], [.34, .22], [.36, -.08], [0, -.5], [-.36, -.08], [-.34, .22]]) * s; R = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]]); q = q @ R.T
        for o in (-W * S, 0, W * S): P = np.int32((q + [x + o, y]) * 16); c = tuple(map(float, col)); cv2.fillPoly(k.c, [P], c, cv2.LINE_AA, 4); cv2.fillPoly(k.a, [P], 1., cv2.LINE_AA, 4)
    for i in range(1500): t = np.sqrt(r.random()); y = py * (.98 - .9 * t * (1 - .12 * np.sin(i * 9.1) ** 2)); leaf(k, r.random() * W * S, y, r.normal(0, .7), r.uniform(55, 88), np.array((.20, .355, .105)) * (.42 + .72 * t) * r.uniform(.82, 1.18))
    out.append(k); k = new()
    for i in range(420):
        x = r.random() * W * S; h = r.uniform(.74, .93) * py; v = r.uniform(.6, 1.12); q = curve(x, py, r.normal(0, .06), h, r.normal(0, .18), 6); ln(k, q, 4, 3, np.array((.66, .53, .27)) * v); a = np.arctan2(q[-1][0] - q[-2][0], -(q[-1][1] - q[-2][1])); ln(k, curve(*q[-1], a, .10 * py, r.normal(0, 1), 4), 11, 7, np.array((.78, .60, .29)) * v)
    out.append(k)
    for t in range(3):
        k = new()
        if t == 0:
            for i in range(150): x = r.random() * W * S; a = r.random() * 6.283; ln(k, curve(x, py * r.normal(.5, .10), a, r.uniform(150, 290), r.normal(0, .8)), 34, 6, np.array((.225, .39, .115)) * r.uniform(.6, 1.18))
        if t == 1: [leaf(k, r.random() * W * S, np.clip(r.normal(.5, .2), .04, .96) * py, r.random() * 6.283, r.uniform(60, 95), np.array((.205, .365, .11)) * r.uniform(.62, 1.18)) for _ in range(1500)]
        if t == 2: [ln(k, curve(r.random() * W * S, r.random() * py, r.normal(1.2, .6), r.uniform(40, 80), r.normal(0, .6), 4), 10, 6, np.array((.78, .61, .30)) * r.uniform(.6, 1.12)) for _ in range(1500)]
        out.append(k)
    im = [np.dstack([cv2.resize(k.c, (W, H), interpolation=cv2.INTER_AREA) / np.maximum(cv2.resize(k.a, (W, H), interpolation=cv2.INTER_AREA), .02)[..., None], cv2.resize(k.a, (W, H), interpolation=cv2.INTER_AREA)]) for k in out]
    for a in im: m = a[..., 3] > .1; bg = a[m][:, :3].mean(0); a[~m, :3] = bg
    return Image.fromarray((np.clip(np.vstack(im), 0, 1) * 255 + .5).astype('u1'))
if __name__ == '__main__':
    k = rows(); k.save(f'{F.OUT}/croprow.webp', quality=86, method=6, exact=True); print('croprow', os.path.getsize(f'{F.OUT}/croprow.webp') // 1024, 'KB'); b = Image.new('RGB', k.size, (140, 130, 190)); b.paste(k, mask=k.split()[3]); b.save(f'{F.HERE}/shots-plants/row.jpg')
    o = cells(); im = np.zeros((4 * C, 8 * C, 4), 'f4')
    for i, k in o.items():
        if isinstance(k, tuple): c, a = k[0], k[1]
        elif i in (28, 29): c, a = cv2.resize(k.c, (C, C), interpolation=cv2.INTER_AREA), np.ones((C, C))
        else:
            if i != 20 and i not in (5, 8, 10, 16, 17): k.c = k.c if i in (4, 11, 18, 19, 26, 30) else k.c * 1.0
            c, a, *_ = k.done()
        im[i // 8 * C:(i // 8 + 1) * C, i % 8 * C:(i % 8 + 1) * C] = np.dstack([c, a])
    out = Image.fromarray((np.clip(im, 0, 1) * 255 + .5).astype('u1')); out.save(f'{F.OUT}/herb.webp', quality=88, method=6, exact=True); print('herb', os.path.getsize(f'{F.OUT}/herb.webp') // 1024, 'KB'); b = Image.new('RGB', out.size, (140, 130, 190)); b.paste(out, mask=out.split()[3]); b.save(f'{F.HERE}/shots-plants/herb.jpg')
