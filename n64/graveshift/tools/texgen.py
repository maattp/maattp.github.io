#!/usr/bin/env python3
"""Paints every texture, icon and font. Output: PNGs whose suffix is the RDP format, plus font metrics."""
import math, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
INTER = '/usr/share/fonts/opentype/inter/'
BLACK, BOLD, SEMI, MED = INTER+'InterDisplay-Black.otf', INTER+'InterDisplay-ExtraBold.otf', INTER+'InterDisplay-Bold.otf', INTER+'Inter-SemiBold.otf'


def noise(w, h, cells, seed=0, octaves=4, p=.5, ch=None):
    """Tileable value noise, 0..1."""
    r = np.random.default_rng(seed); out = np.zeros((h, w)); a = 1; tot = 0
    cx, cy = cells, ch or max(1, round(cells*h/w))
    for _ in range(octaves):
        g = r.random((cy, cx)); x = np.arange(w)/w*cx; y = np.arange(h)/h*cy
        x0, y0 = x.astype(int), y.astype(int); fx, fy = x-x0, y-y0
        fx, fy = fx*fx*(3-2*fx), (fy*fy*(3-2*fy))[:, None]
        g0 = g[y0 % cy][:, x0 % cx]*(1-fx)+g[y0 % cy][:, (x0+1) % cx]*fx
        g1 = g[(y0+1) % cy][:, x0 % cx]*(1-fx)+g[(y0+1) % cy][:, (x0+1) % cx]*fx
        out += a*(g0*(1-fy)+g1*fy); tot += a; a *= p; cx = min(cx*2, w); cy = min(cy*2, h)
    return out/tot


def C(*c): return np.array(c, float)
def mix(a, b, t): t = np.asarray(t)[..., None]; return a*(1-t)+b*t
def save(n, a, mode): Image.fromarray(np.uint8(np.clip(np.round(a), 0, 255)), mode).save(f'{OUT}/{n}.png')
def gray(n, a): save(n, a, 'L')
def ia(n, i, a): save(n, np.dstack([i, a]), 'LA')


def ci4(name, rgb, alpha=None, dither=9):
    """16 colours (one kept for transparency when alpha is given), ordered dither so it stays stable when filtered."""
    k = 15 if alpha is not None else 16
    im = np.clip(rgb, 0, 255); px = im[alpha > 127] if alpha is not None else im.reshape(-1, 3)
    pal = Image.fromarray(np.uint8(px.reshape(1, -1, 3)), 'RGB').quantize(k, Image.MEDIANCUT, kmeans=3)
    p = np.array(pal.getpalette()[:k*3], float); p = np.pad(p, (0, k*3-len(p))).reshape(-1, 3)
    b = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]])/16-.47; h, w = im.shape[:2]
    a = im+np.tile(b, (h//4+1, w//4+1))[:h, :w, None]*dither
    idx = ((a[:, :, None]-p[None, None])**2).sum(3).argmin(2)
    out = p[idx]
    if alpha is not None:
        save(name+'.ci4', np.dstack([out, np.where(alpha > 127, 255, 0)]), 'RGBA')
    else:
        save(name+'.ci4', out, 'RGB')


def bevel_grid(w, h, cw, ch, off=0, gap=1):
    """(edge shading, joint mask, cell id) for bricks/tiles. off = shift of every other row."""
    y, x = np.mgrid[0:h, 0:w]; row = y//ch; xs = (x+row % 2*off) % w; col = xs//cw
    u, v = xs % cw, y % ch; joint = (u >= cw-gap) | (v >= ch-gap)
    e = np.where(u == 0, 1., 0)+np.where(v == 0, 1., 0)-np.where(u == cw-gap-1, .8, 0)-np.where(v == ch-gap-1, .8, 0)
    return e, joint, row*97+col


def cellrand(ids, seed): return np.random.default_rng(seed).random(20000)[ids % 20000]


# ------------------------------------------------------------------ world surfaces, 64x32 with mipmaps (32 texels = 1 m)
W, H = 64, 32
def grime(seed, k=5): return noise(W, H, k, seed, 4)

e, j, i = bevel_grid(W, H, 16, 8, 8); n = grime(1); r = cellrand(i, 2)
c = mix(C(168, 88, 62), C(206, 122, 84), r)*(.82+.36*n)[..., None]+e[..., None]*14
c = np.where(j[..., None], C(150, 132, 116)*(.8+.3*n)[..., None], c); ci4('brick', c)

n = grime(4, 4); s = noise(W, H, 2, 5, 3)
c = mix(C(206, 190, 150), C(230, 217, 180), n); c = mix(c, C(166, 142, 104), np.clip(s*2.6-1.55, 0, .7)); ci4('plaster', c)

e, j, i = bevel_grid(W, H, 8, 8); n = grime(7); r = cellrand(i, 8)
c = mix(C(48, 116, 104), C(78, 150, 132), r*.7+n*.3)+e[..., None]*18
c = np.where(j[..., None], C(150, 158, 140), c); ci4('tile', c)

def checker(name, a, b, seed, cell=16):
    y, x = np.mgrid[0:H, 0:W]; q = ((x//cell+y//cell) % 2); n = grime(seed); f = grime(seed+1, 9)
    c = np.where(q[..., None] > 0, a, b)*(.78+.40*n)[..., None]
    ed = (x % cell == 0) | (y % cell == 0); c = np.where(ed[..., None], c*.72, c)
    ci4(name, mix(c, C(120, 100, 76), np.clip(f*2-1.15, 0, .5)))
checker('floorhall', C(214, 200, 168), C(126, 92, 70), 10)
checker('floorcafe', C(226, 220, 206), C(178, 54, 48), 13, 16)

n = grime(16, 6); f = noise(W, H, 24, 17, 2); c = mix(C(136, 130, 122), C(182, 174, 160), n*.75+f*.25)
y, x = np.mgrid[0:H, 0:W]; c = np.where(((x == 0) | (y == 0))[..., None], c*.70, c); ci4('concrete', c)

def planks(name, a, b, seed, pw=8, vert=False):
    h, w = (W, H) if vert else (H, W); y, x = np.mgrid[0:h, 0:w]; row = y//pw
    g = np.vstack([np.roll(noise(w, pw, 3, seed+k, 4, .6, 4), k*13, 1) for k in range(h//pw)])
    r = cellrand(row, seed)[...]; c = mix(a, b, g*.8+r*.35-.1); c = np.where((y % pw == pw-1)[..., None], c*.45, c); c = np.where((y % pw == 0)[..., None], c*1.13, c)
    cut = (x == (row*23+7) % w); c = np.where(cut[..., None], c*.55, c)
    if vert: c = c.transpose(1, 0, 2)
    ci4(name, c)
planks('planks', C(122, 82, 50), C(188, 138, 88), 20)
planks('panel', C(120, 66, 40), C(170, 100, 58), 30, 16, True)

y, x = np.mgrid[0:H, 0:W]; k = np.sin(x/8*2*np.pi)*.5+.5; n = grime(40, 4); ru = noise(W, H, 6, 41, 4, .6)
c = mix(C(98, 116, 122), C(176, 192, 192), k)*(.86+.24*n)[..., None]; c = mix(c, C(158, 90, 52), np.clip(ru*3-1.75, 0, .85)); ci4('corrug', c)

n = noise(W, H, 16, 44, 3, .7); m = grime(45, 4); c = mix(C(116, 106, 96), C(178, 164, 146), n*.75+m*.35-.05); ci4('gravel', c, dither=14)
n = noise(W, H, 14, 47, 3, .7); m = grime(48, 3); c = mix(C(86, 104, 48), C(150, 158, 76), n); c = mix(c, C(150, 118, 76), np.clip(m*2.4-1.1, 0, .8)); ci4('grass', c, dither=14)

y, x = np.mgrid[0:H, 0:W]; dm = (((x+y) % 16 < 3) & ((x//8+y//8) % 2 == 0)) | (((x-y) % 16 < 3) & ((x//8+y//8) % 2 == 1)); n = grime(50)
c = mix(C(104, 108, 112), C(138, 142, 144), n); c = np.where(dm[..., None], c*1.30, c); c = np.where(np.roll(dm, 1, 0)[..., None] & ~dm[..., None], c*.72, c); ci4('steel', c)

e, j, i = bevel_grid(W, H, 32, 16, 0); n = noise(W, H, 28, 52, 2); g = grime(53, 3)
c = mix(C(186, 180, 162), C(222, 216, 198), n*.6+g*.4); c = np.where(j[..., None], C(120, 114, 100), c)+e[..., None]*8; ci4('ceil', c)

e, j, i = bevel_grid(W, H, 32, 32, 0); n = grime(56); g = noise(W, H, 8, 57, 4, .6); y, x = np.mgrid[0:H, 0:W]
c = mix(C(72, 92, 104), C(98, 120, 130), n); riv = ((x % 8 == 4) & ((y == 2) | (y == 28))); c = np.where(riv[..., None], c*1.5, c)+e[..., None]*16
c = np.where(j[..., None], c*.5, c); c = mix(c, C(150, 86, 50), np.clip(g*3-1.95, 0, .8)); ci4('metal', c)

# hedge / tree line backdrop: 64x32, 4 m wide
n = noise(W, H, 10, 60, 4, .6); b = noise(W, H, 20, 61, 2); yy = np.arange(H)[:, None]/H
c = mix(C(44, 58, 40), C(124, 126, 62), n*.7+b*.45-.15)*(1.18-.6*yy)[..., None]; ci4('hedge', c)

# ------------------------------------------------------------------ feature textures, 64x64 without mipmaps
def canvas(w, h, bg, s=8): im = Image.new('RGB', (w*s, h*s), tuple(int(v) for v in bg)); return im, ImageDraw.Draw(im), s
def shrink(im, w, h): return np.asarray(im.resize((w, h), Image.LANCZOS), float)
def text(d, xy, t, size, fill, font=BLACK, anchor='mm', squeeze=1): d.text(xy, t, font=ImageFont.truetype(font, size), fill=fill, anchor=anchor)

# carriage outside: 2 m x 2.6 m panel with a window
im, d, s = canvas(64, 64, (132, 40, 34)); q = lambda *a: [int(v*s) for v in a]
d.rectangle(q(0, 0, 64, 6), fill=(212, 196, 150)); d.rectangle(q(0, 34, 64, 37), fill=(226, 196, 112)); d.rectangle(q(0, 58, 64, 64), fill=(56, 46, 44))
d.rounded_rectangle(q(8, 10, 56, 32), 4*s, fill=(226, 200, 130)); d.rounded_rectangle(q(10, 12, 54, 30), 3*s, fill=(70, 74, 92)); d.polygon(q(16, 30, 30, 12, 40, 12, 26, 30), fill=(128, 128, 140)); d.rectangle(q(31, 12, 33, 30), fill=(196, 166, 100))
c = shrink(im, 64, 64)*(.86+.28*noise(64, 64, 6, 70))[..., None]; ci4('train', c)
im, d, s = canvas(64, 64, (150, 104, 62)); d.rectangle(q(0, 0, 64, 5), fill=(226, 210, 170)); d.rectangle(q(0, 34, 64, 36), fill=(92, 58, 34))
d.rounded_rectangle(q(8, 9, 56, 31), 3*s, fill=(96, 60, 36)); d.rounded_rectangle(q(10, 11, 54, 29), 2*s, fill=(250, 190, 110)); d.rectangle(q(31, 11, 33, 29), fill=(96, 60, 36))
for k in range(8): d.line(q(k*8, 37, k*8, 62), fill=(112, 74, 44), width=s)
d.rectangle(q(0, 60, 64, 64), fill=(70, 48, 34)); ci4('trainin', shrink(im, 64, 64)*(.88+.24*noise(64, 64, 6, 71))[..., None])

# crate
im, d, s = canvas(32, 32, (166, 118, 70))
for k in range(4): d.line(q(0, k*8, 32, k*8), fill=(96, 64, 36), width=s//2)
d.polygon(q(3, 7, 7, 3, 29, 25, 25, 29), fill=(196, 146, 90)); d.line(q(3, 7, 25, 29), fill=(90, 60, 34), width=s//2); d.line(q(7, 3, 29, 25), fill=(90, 60, 34), width=s//2)
for b in ((0, 0, 32, 4), (0, 28, 32, 32), (0, 0, 4, 32), (28, 0, 32, 32)): d.rectangle(q(*b), fill=(190, 142, 88), outline=(92, 60, 34), width=s//3)
ci4('crate', shrink(im, 32, 32)*(.82+.36*noise(32, 32, 8, 74))[..., None])

# tall windows with the sunset behind them (emissive), 2 m x 2 m
yy = np.linspace(0, 1, 64)[:, None]; g = noise(64, 64, 5, 75)
c = mix(C(255, 222, 150), C(255, 164, 88), np.broadcast_to(yy, (64, 64)))*(.86+.2*g)[..., None]
y, x = np.mgrid[0:64, 0:64]; bar = (x % 21 < 2) | (y % 21 < 2) | (x > 61) | (y > 61); c = np.where(bar[..., None], C(70, 52, 44), c); ci4('window', c)

# posters and notices, four 32x32 panels
im, d, s = canvas(64, 64, (228, 214, 178))
d.rectangle(q(0, 0, 32, 32), fill=(38, 92, 118)); d.ellipse(q(14, 4, 28, 18), fill=(246, 196, 92)); d.polygon(q(0, 26, 10, 12, 18, 22, 24, 15, 32, 26), fill=(24, 54, 72)); d.rectangle(q(0, 25, 32, 32), fill=(236, 226, 196)); text(d, (16*s, 28.7*s), 'COAST LINE', 5*s, (38, 60, 80))
d.rectangle(q(32, 0, 64, 32), fill=(190, 44, 38)); text(d, (48*s, 10*s), 'STAY', 12*s, (250, 236, 200)); text(d, (48*s, 21*s), 'INSIDE', 9*s, (250, 236, 200)); d.rectangle(q(35, 27, 61, 29), fill=(250, 236, 200))
d.rectangle(q(0, 32, 32, 64), fill=(236, 226, 200))
for k in range(7): d.rectangle(q(3, 41+k*3, 3+[22, 26, 18, 25, 21, 26, 14][k], 42+k*3), fill=(110, 100, 90))
d.rectangle(q(0, 32, 32, 39), fill=(40, 48, 60)); text(d, (16*s, 35.6*s), 'TIMETABLE', 5*s, (240, 230, 200))
d.rectangle(q(32, 32, 64, 64), fill=(244, 190, 60)); d.polygon(q(48, 36, 61, 58, 35, 58), fill=(30, 28, 26)); text(d, (48*s, 51*s), '!', 15*s, (244, 190, 60))
ci4('posters', shrink(im, 64, 64)*(.84+.3*noise(64, 64, 7, 76))[..., None])

# station signs 64x32
im, d, s = canvas(64, 32, (24, 58, 84)); d.rectangle(q(1.5, 1.5, 62.5, 30.5), outline=(240, 232, 210), width=s); text(d, (32*s, 12.5*s), 'HARLOW', 15*s, (246, 240, 222)); text(d, (32*s, 24*s), 'JUNCTION', 9*s, (244, 196, 92)); ci4('sign', shrink(im, 64, 32))

# perk machines: 32x64 fronts
PERK = [('IRON', 'HIDE', (196, 44, 36), (255, 214, 150)), ('QUICK', 'HANDS', (40, 150, 74), (226, 255, 190)), ('TWIN', 'TAP', (214, 142, 30), (255, 244, 190)), ('SECOND', 'WIND', (46, 116, 196), (210, 238, 255)), ('LONG', 'STRIDE', (150, 60, 170), (250, 214, 255))]
def perkicon(d, k, cx, cy, r, col):
    P = lambda *a: [(cx+x*r, cy+y*r) for x, y in a]
    if k == 0: d.polygon(P((-.8, -.8), (0, -1), (.8, -.8), (.75, .2), (0, 1), (-.75, .2)), fill=col)
    if k == 1: d.arc([cx-r*.8, cy-r*.8, cx+r*.8, cy+r*.8], -60, 230, fill=col, width=int(r*.38)); d.polygon(P((.0, -1.1), (.85, -.7), (.1, -.2)), fill=col)
    if k == 2:
        for o in (-.45, .45): d.rounded_rectangle([cx+(o-.27)*r, cy-r*.35, cx+(o+.27)*r, cy+r*.9], int(r*.08), fill=col); d.pieslice([cx+(o-.27)*r, cy-r*.95, cx+(o+.27)*r, cy+r*.2], 180, 360, fill=col)
    if k == 3: d.rectangle([cx-r*.28, cy-r*.9, cx+r*.28, cy+r*.9], fill=col); d.rectangle([cx-r*.9, cy-r*.28, cx+r*.9, cy+r*.28], fill=col)
    if k == 4: d.polygon(P((-.9, .9), (-.1, 0), (-.9, -.9), (-.2, -.9), (.6, 0), (-.2, .9)), fill=col); d.polygon(P((0, .9), (.7, 0), (0, -.9), (.45, -.9), (1.1, 0), (.45, .9)), fill=col)
for k, (a, b, col, hi) in enumerate(PERK):
    im, d, s = canvas(32, 64, tuple(int(v*.55) for v in col)); d.rounded_rectangle(q(1.5, 1.5, 30.5, 62.5), 2*s, fill=col)
    d.rectangle(q(3, 3, 29, 20), fill=(28, 24, 28)); text(d, (16*s, 8*s), a, int(5.6*s if len(a) > 5 else 7*s), hi); text(d, (16*s, 15.2*s), b, int(5.6*s if len(b) > 5 else 7*s), hi)
    d.ellipse(q(6, 23, 26, 43), fill=hi); perkicon(d, k, 16*s, 33*s, 6.6*s, col); d.rounded_rectangle(q(5, 47, 27, 58), s, fill=(24, 22, 26)); d.rectangle(q(7, 49, 25, 51), fill=(120, 116, 110))
    ci4(f'perk{k}', shrink(im, 32, 64)*(.9+.2*noise(32, 64, 6, 80+k))[..., None])

# overcharger front and mystery crate side
im, d, s = canvas(64, 64, (54, 60, 72)); d.rectangle(q(2, 2, 62, 62), fill=(74, 84, 98)); d.rectangle(q(6, 8, 58, 40), fill=(16, 26, 34)); text(d, (32*s, 17*s), 'OVER', 14*s, (110, 246, 232)); text(d, (32*s, 31*s), 'CHARGE', 12*s, (110, 246, 232))
for k in range(8): d.polygon(q(2+k*8, 62, 6+k*8, 52, 10+k*8, 52, 6+k*8, 62), fill=(240, 184, 48))
for k in range(5): d.ellipse(q(9+k*10, 43, 14+k*10, 48), fill=(240, 90, 60) if k % 2 else (110, 246, 232))
ci4('charger', shrink(im, 64, 64)*(.9+.2*noise(64, 64, 6, 86))[..., None])
im, d, s = canvas(64, 32, (104, 62, 34))
for k in range(4): d.line(q(0, 8*k, 64, 8*k), fill=(62, 36, 20), width=s//2)
for b in ((0, 0, 4, 32), (60, 0, 64, 32), (0, 0, 64, 3), (0, 29, 64, 32)): d.rectangle(q(*b), fill=(190, 150, 74))
for k in (16, 32, 48): text(d, (k*s, 16.5*s), '?', 20*s, (255, 226, 110))
ci4('mystery', shrink(im, 64, 32))
# roll-up shutter with hazard band for closed doors
im, d, s = canvas(64, 64, (126, 124, 118))
for k in range(16): d.rectangle(q(0, k*4, 64, k*4+1), fill=(84, 82, 80)); d.rectangle(q(0, k*4+1, 64, k*4+2), fill=(168, 166, 158))
for k in range(-1, 9): d.polygon(q(k*8, 38, k*8+4, 38, k*8+10, 26, k*8+6, 26), fill=(240, 184, 48))
ci4('shutter', shrink(im, 64, 64)*(.8+.38*noise(64, 64, 5, 88))[..., None])

# ------------------------------------------------------------------ zombies: 64x64 head (wrapped round, face in the middle), 64x64 body
def head(name, skin, dark, hair, seed, kind):
    n = noise(64, 64, 9, seed, 4, .6); f = noise(64, 64, 24, seed+1, 2)
    im = Image.fromarray(np.uint8(np.clip(mix(C(*dark), C(*skin), .25+n*.85), 0, 255))).resize((512, 512), Image.BICUBIC); d = ImageDraw.Draw(im); s = 8
    def e(x, y, a, b, c): d.ellipse(q2(x-a, y-b, x+a, y+b), fill=c)
    q2 = lambda *a: [int(v*8) for v in a]
    sh = tuple(int(v*.42) for v in dark)
    for sx in (-1, 1):
        e(32+sx*5.6, 29, 4.4, 4.1, sh); e(32+sx*5.4, 29.4, 2.3, 1.9, (255, 226, 110)); e(32+sx*5.4, 29.4, 1.0, 1.3, (255, 255, 220))
        d.line(q2(32+sx*2, 26.6, 32+sx*10, 24.6), fill=tuple(int(v*.6) for v in dark), width=10)
        d.line(q2(32+sx*9.5, 34, 32+sx*7, 42), fill=tuple(int(v*.72) for v in dark), width=12)
        e(32+sx*18, 31, 2.2, 4, tuple(int(v*.8) for v in dark))
    e(32, 36, 2.3, 1.6, sh); d.line(q2(32, 28, 31.4, 34), fill=tuple(int(min(255, v*1.12)) for v in skin), width=12)
    d.rounded_rectangle(q2(25.4, 40, 38.6, 48.5), 24, fill=(52, 14, 14))
    for k in range(6): d.rectangle(q2(26.4+k*2.05, 40.4, 27.9+k*2.05, 42.5+(k*7 % 3)*.4), fill=(224, 210, 160)); d.rectangle(q2(26.6+k*2.05, 46.2-(k*5 % 3)*.4, 28+k*2.05, 48), fill=(206, 190, 140))
    d.polygon(q2(26, 48, 38, 48, 36, 58, 33, 55, 30, 61, 28, 54), fill=(122, 20, 18)); d.polygon(q2(40, 26, 46, 30, 43, 40, 39, 36), fill=(136, 34, 28)); d.line(q2(40, 28, 44, 38), fill=(196, 74, 56), width=8)
    a = np.asarray(im.resize((64, 64), Image.LANCZOS), float); y, x = np.mgrid[0:64, 0:64]; far = np.abs(x-32)/32.
    line = 17+3*np.sin(x*.9)+(far > .52)*(12+20*(far-.52)); hm = y < line-(1.5 if kind else 9)*(far < .4)
    if kind == 2: hm = y < -1
    a = np.where(hm[..., None], C(*hair)*(.6+.7*f)[..., None], a); a = np.where((y > 57)[..., None], a*.75, a); ci4(name, a, dither=6)
head('zhead0', (166, 178, 132), (92, 104, 78), (70, 54, 40), 100, 1)
head('zhead1', (178, 164, 140), (108, 92, 78), (120, 112, 100), 104, 0)
head('zhead2', (150, 170, 150), (78, 98, 92), (40, 36, 40), 108, 2)

def body(name, shirt, trim, pants, skin, seed, kind):
    """u: 0-32 torso front, 32-64 torso back (v 0-32); v 32-64: u 0-20 sleeve/arm skin, 20-32 hand, 32-64 trousers and shoes"""
    n = noise(64, 64, 8, seed, 4, .55); im = Image.new('RGB', (512, 512), shirt); d = ImageDraw.Draw(im); Q = lambda *a: [int(v*8) for v in a]
    sk = skin; dk = tuple(int(v*.6) for v in shirt)
    if kind == 0:     # commuter: open jacket, shirt, tie
        d.polygon(Q(11, 0, 21, 0, 17.5, 17, 14.5, 17), fill=(222, 214, 196)); d.polygon(Q(15, 1, 17, 1, 18, 13, 16, 16, 14, 13), fill=trim); d.line(Q(16, 17, 16, 32), fill=dk, width=8); d.line(Q(10, 0, 14.5, 17), fill=dk, width=10); d.line(Q(22, 0, 17.5, 17), fill=dk, width=10)
    if kind == 1:     # track worker: hi-vis vest
        d.rectangle(Q(0, 0, 64, 32), fill=shirt)
        for x in (6, 22, 38, 54): d.rectangle(Q(x, 0, x+4, 32), fill=trim)
        d.rectangle(Q(0, 17, 64, 21), fill=trim); d.line(Q(16, 0, 16, 32), fill=dk, width=10)
    if kind == 2:     # porter: waistcoat, buttons
        d.rectangle(Q(0, 0, 64, 32), fill=shirt); d.polygon(Q(9, 0, 23, 0, 16, 12), fill=(206, 196, 176)); d.rectangle(Q(14.6, 0, 17.4, 6), fill=trim)
        for k in range(4): d.ellipse(Q(18.5, 14+k*4.4, 20.3, 15.8+k*4.4), fill=trim)
        d.line(Q(16, 12, 16, 32), fill=dk, width=8)
    d.rectangle(Q(0, 29, 64, 32), fill=(46, 34, 28)); d.rectangle(Q(14, 29, 18, 32), fill=(190, 160, 90))
    d.rectangle(Q(0, 32, 32, 64), fill=shirt if kind != 1 else (70, 82, 104)); d.polygon(Q(0, 45, 5, 48, 9, 43, 14, 49, 20, 44, 20, 64, 0, 64), fill=sk); d.rectangle(Q(20, 32, 32, 64), fill=sk)
    for k in range(3): d.line(Q(22+k*3, 48, 22+k*3, 62), fill=tuple(int(v*.6) for v in sk), width=8)
    d.rectangle(Q(32, 32, 64, 64), fill=pants); d.line(Q(48, 32, 48, 57), fill=tuple(int(v*.72) for v in pants), width=8); d.rectangle(Q(32, 57, 64, 64), fill=(48, 38, 34)); d.polygon(Q(36, 44, 44, 42, 43, 49, 38, 50), fill=sk)
    r = np.random.default_rng(seed)
    for _ in range(9):
        x, y = r.random()*60, r.random()*26; z = 1.5+r.random()*3.4
        for _k in range(4): dx, dy = r.normal(0, 1.6, 2); d.ellipse(Q(x+dx-z*.6, y+dy-z*.5, x+dx+z*.6, y+dy+z*.6), fill=(112, 24, 20))
    for px, py in ((6, 10), (24, 22), (46, 8)): d.polygon(Q(px-3, py, px, py-3, px+4, py+1, px+1, py+4), fill=sk); d.line(Q(px-2, py+1, px+3, py), fill=(130, 40, 34), width=6)
    a = np.asarray(im.resize((64, 64), Image.LANCZOS), float)*(.70+.56*n)[..., None]; ci4(name, a, dither=6)
body('zbody0', (92, 100, 128), (170, 44, 40), (76, 74, 92), (152, 164, 122), 120, 0)
body('zbody1', (236, 128, 40), (232, 226, 170), (74, 86, 112), (170, 156, 132), 124, 1)
body('zbody2', (130, 48, 48), (226, 186, 92), (92, 80, 70), (142, 162, 142), 128, 2)

# ------------------------------------------------------------------ the players: armoured guards in two colours, on the same layouts
def guard(k, main, light, glow):
    dark = tuple(int(v*.55) for v in main); cloth = (62, 64, 74); cl2 = (44, 46, 54); metal = (150, 152, 158); n = noise(64, 64, 9, 150+k, 3, .5)
    im = Image.new('RGB', (512, 512), main); d = ImageDraw.Draw(im); Q = lambda *a: [int(v*8) for v in a]
    for o in (0, 32):       # chest and back plates, belt with pouches
        d.rectangle(Q(o, 20.5, o+32, 32), fill=cloth); d.rectangle(Q(o, 27, o+32, 30), fill=(40, 34, 30)); [d.rounded_rectangle(Q(o+x, 25, o+x+5, 31), 8, fill=(84, 78, 66)) for x in (3, 9, 18, 24)]
        d.polygon(Q(o+4, 1, o+13, 1, o+15, 4, o+17, 4, o+19, 1, o+28, 1, o+30, 14, o+26, 20, o+6, 20, o+2, 14), fill=light); d.polygon(Q(o+5, 2, o+12.5, 2, o+14.5, 5, o+17.5, 5, o+19.5, 2, o+27, 2, o+28.8, 13.6, o+25, 19, o+7, 19, o+3.2, 13.6), fill=main)
        d.line(Q(o+4, 12, o+28, 12), fill=dark, width=8); d.line(Q(o+16, 5, o+16, 19), fill=dark, width=6)
    d.rounded_rectangle(Q(20, 6, 26, 10), 8, fill=glow); d.rectangle(Q(36, 6, 60, 9), fill=light); d.rectangle(Q(36, 14, 60, 15), fill=dark); d.ellipse(Q(45, 15.5, 51, 20), fill=glow)
    d.rectangle(Q(0, 32, 20, 64), fill=cloth); d.rectangle(Q(0, 49, 20, 60), fill=main); d.rectangle(Q(0, 53, 20, 54), fill=dark); d.rectangle(Q(0, 32, 20, 37), fill=main)
    d.rectangle(Q(20, 32, 32, 46), fill=light); d.rectangle(Q(21, 33.5, 31, 44), fill=main); d.rectangle(Q(21, 37, 31, 38.5), fill=dark); d.rectangle(Q(20, 46, 32, 64), fill=cl2); [d.line(Q(23+j*2.4, 52, 23+j*2.4, 62), fill=(24, 24, 30), width=5) for j in range(3)]
    d.rectangle(Q(32, 32, 64, 64), fill=cloth); d.rectangle(Q(38, 33.5, 58, 40), fill=main); d.rounded_rectangle(Q(40, 42, 56, 48), 12, fill=light); d.rectangle(Q(38, 49.5, 58, 56), fill=main); d.rectangle(Q(47.4, 49.5, 48.6, 56), fill=dark); d.rectangle(Q(32, 57.5, 64, 64), fill=cl2); d.rectangle(Q(32, 62.4, 64, 64), fill=(22, 22, 26))
    a = np.asarray(im.resize((64, 64), Image.LANCZOS), float)*(.82+.34*n)[..., None]; ci4(f'sbody{k}', a, dither=4)
    im = Image.new('RGB', (512, 512), main); d = ImageDraw.Draw(im); d.rectangle(Q(0, 56, 64, 64), fill=cl2); d.rectangle(Q(29, 0, 35, 22), fill=light); d.rectangle(Q(0, 46, 64, 47), fill=dark)
    d.polygon(Q(13, 25, 51, 25, 53, 34, 46, 42, 37, 44, 27, 44, 18, 42, 11, 34), fill=dark); d.polygon(Q(14.5, 26.5, 49.5, 26.5, 51, 33.5, 45, 40.5, 37, 42.5, 27, 42.5, 19, 40.5, 13, 33.5), fill=glow)
    d.polygon(Q(16, 27.5, 48, 27.5, 49, 31, 15, 31), fill=tuple(min(255, int(v*.35+168)) for v in glow)); d.polygon(Q(20, 37, 44, 37, 42, 41.5, 22, 41.5), fill=tuple(int(v*.55) for v in glow))
    [d.rectangle(Q(24+j*4.4, 49, 26.6+j*4.4, 55), fill=(30, 30, 36)) for j in range(4)]; d.rectangle(Q(0, 22, 9, 36), fill=metal); d.rectangle(Q(55, 22, 64, 36), fill=metal)
    ci4(f'shead{k}', np.asarray(im.resize((64, 64), Image.LANCZOS), float)*(.86+.26*n)[..., None], dither=3)
guard(0, (206, 66, 40), (244, 150, 84), (255, 206, 92)); guard(1, (48, 98, 196), (128, 184, 244), (120, 240, 236))

# ------------------------------------------------------------------ effects
y, x = np.mgrid[0:32, 0:32]; rr = np.hypot(x-15.5, y-15.5)/16; n = noise(32, 32, 6, 140, 4, .6); th = np.arctan2(y-15.5, x-15.5)
gray('glow.i8', 255*np.clip(1-rr, 0, 1)**2.2)
ia('puff.ia8', 150+105*n, 255*np.clip((1-rr)*2.0-(n-.45)*1.5, 0, 1)*.9)
star = np.clip(1.15-rr*(1.05+1.5*np.abs(np.sin(th*2.5+.4))**1.4), 0, 1); ia('flash.ia8', 175+80*np.clip(1.5-rr*2.2, 0, 1), 255*np.clip(star*1.9, 0, 1))
h_ = np.clip(1.2-rr*3.4, 0, 1); ia('hole.ia8', np.where(rr < .22, 10, 70+60*n), 255*np.clip(h_*1.8+np.clip(.75-rr-n*.45, 0, 1)*.8, 0, 1))
bl = np.zeros((32, 32)); r = np.random.default_rng(5)
for _ in range(26):
    a_, q_ = r.random()*6.28, r.random()**.8*.72; z = (.26-.22*q_)*r.uniform(.6, 1.2); bl = np.maximum(bl, np.clip(1.4-np.hypot(x-15.5-math.cos(a_)*q_*16, y-15.5-math.sin(a_)*q_*16)/16/z, 0, 1))
ia('splat.ia8', 120+110*n, 255*np.clip(bl*1.6, 0, 1))
v = np.linspace(-1, 1, 16)[:, None]; u = np.linspace(0, 1, 32)[None]; gray('tracer.i4', 255*np.clip(1-np.abs(v), 0, 1)**1.5*u**.7)
gray('shadow.i4', 255*np.clip(1.15-rr*1.2, 0, 1)**1.3)
y, x = np.mgrid[0:32, 0:32]; gray('vig.i4', 255*np.clip(1-(y+.5)/32, 0, 1)**1.6*(.75+.5*noise(32, 32, 5, 150)))
# polished metal reflection, sampled by normal: bright horizon band, warm ground
y, x = np.mgrid[0:32, 0:32]; v = (y-15.5)/16; band = np.exp(-((v+.18)/.16)**2); g = np.clip(.10+.95*band+.35*np.clip(-v-.35, 0, 1)+.16*np.clip(v, 0, 1)+.12*np.sin(x*.5), 0, 1); gray('chrome.i4', 255*g)
# clouds for the sky dome 64x64 I4, tiles sideways
n = noise(64, 64, 3, 160, 5, .55, 9); v = np.linspace(0, 1, 64)[:, None]; gray('clouds.i4', 255*np.clip((n-.43)*3.2, 0, 1)*np.clip(v*5, 0, 1)*np.clip((1-v)*5, 0, 1))
# far skyline: hills, pines, chimneys, 64x32 alpha strip
im = Image.new('L', (512, 256), 0); d = ImageDraw.Draw(im); r = np.random.default_rng(9)
pts = [(0, 256)]+[(k*8, 150+22*math.sin(k*8/512*6.283*2)+10*math.sin(k*8/512*6.283*5+1)) for k in range(65)]+[(512, 256)]; d.polygon(pts, fill=255)
for _ in range(20): x0 = r.integers(0, 512); hh = r.integers(60, 105); b0 = 176; [d.polygon([(x0+o-hh*.22, b0), (x0+o+hh*.22, b0), (x0+o, b0-hh)], fill=255) for o in (0, 512, -512)]
d.rectangle((300, 60, 318, 200), fill=255); d.rectangle((340, 104, 400, 200), fill=255); gray('skyline.i4', np.asarray(im.resize((64, 32), Image.LANCZOS), float))

# ------------------------------------------------------------------ HUD icons: one 128x32 IA4 sheet: 5 perks, 5 power-ups (16x16 each), grenade, skull
S = 16; sheet = Image.new('LA', (128*S, 32*S), (0, 0)); d = ImageDraw.Draw(sheet)
def icon(k, f):
    t = Image.new('L', (16*S, 16*S), 0); f(ImageDraw.Draw(t)); a = t.filter(ImageFilter.MaxFilter(17)).filter(ImageFilter.MaxFilter(17))
    sheet.paste(Image.merge('LA', (t, a)), ((k % 8)*16*S, (k//8)*16*S))
for k in range(5): icon(k, lambda d, k=k: perkicon(d, k, 8*S, 8*S, 5.6*S, 255))
def rr_(d, a, r=0): d.rounded_rectangle([v*S for v in a], r*S, fill=255)
def ammo(d):
    for k in range(3): rr_(d, (3+k*3.6, 6, 5.6+k*3.6, 13)); d.pieslice([(3+k*3.6)*S, 2.4*S, (5.6+k*3.6)*S, 9*S], 180, 360, fill=255)
def skull(d): d.ellipse([3*S, 2*S, 13*S, 11*S], fill=255); rr_(d, (5, 9, 11, 14)); d.ellipse([4.6*S, 5.6*S, 7.4*S, 8.6*S], fill=0); d.ellipse([8.6*S, 5.6*S, 11.4*S, 8.6*S], fill=0); [d.rectangle([x*S, 12*S, (x+.5)*S, 14*S], fill=0) for x in (6.6, 8.8)]
def x2(d): d.text((8*S, 8*S), '2X', font=ImageFont.truetype(BLACK, 11*S), fill=255, anchor='mm')
def nuke(d):
    for k in range(3): d.pieslice([2.4*S, 2.4*S, 13.6*S, 13.6*S], 60+k*120, 120+k*120, fill=255)
    d.ellipse([6*S, 6*S, 10*S, 10*S], fill=0); d.ellipse([6.8*S, 6.8*S, 9.2*S, 9.2*S], fill=255)
def hammer(d): d.polygon([(v[0]*S, v[1]*S) for v in ((3, 5), (7, 2), (12, 6), (10, 8), (8.6, 7), (5, 13.6), (3, 12), (6.6, 6.2), (5, 6.5))], fill=255)
def gren(d): d.ellipse([4*S, 5.5*S, 12*S, 14*S], fill=255); rr_(d, (6.4, 2.6, 9.6, 6)); d.arc([8*S, 1.8*S, 13*S, 7*S], 200, 60, fill=255, width=S)
def bolt(d): d.polygon([(v[0]*S, v[1]*S) for v in ((9.5, 2), (4, 9), (7.4, 9), (6, 14), (12, 6.6), (8.6, 6.6))], fill=255)
for k, f in enumerate((ammo, skull, x2, nuke, hammer, gren, bolt)): icon(5+k, f)
a = np.asarray(sheet.resize((128, 32), Image.LANCZOS), float); ia('icons.ia4', a[..., 0]/np.maximum(a[..., 1], 1)*255, np.where(a[..., 1] > 110, 255, 0))

# logo 160x56 with a crack through the letters
def logo():
    s = 6; w, h = 192, 64; im = Image.new('L', (w*s, h*s), 0); d = ImageDraw.Draw(im)
    t = Image.new('L', (w*s*4//3, h*s), 0); dt = ImageDraw.Draw(t); dt.text((w*s*2//3, 19*s), 'GRAVE', font=ImageFont.truetype(BLACK, 40*s), fill=255, anchor='mm'); dt.text((w*s*2//3, 48*s), 'SHIFT', font=ImageFont.truetype(BLACK, 40*s), fill=255, anchor='mm')
    im = t.resize((w*s, h*s)); g = noise(w, h, 14, 170, 5, .6); g2 = noise(w, h, 40, 171, 2)
    a = np.asarray(im.resize((w, h), Image.LANCZOS), float)/255; a = a*np.clip((g*.7+g2*.3-.24)*9, 0, 1); out = np.asarray(Image.fromarray(np.uint8(a*255)).filter(ImageFilter.MaxFilter(3)), float)/255
    y = np.linspace(0, 1, h)[:, None, None]; col = C(255, 226, 150)*(1-y)+C(226, 62, 34)*y
    save('logo.rgba16', np.dstack([col*a[..., None], np.where(out > .4, 255, 0)]), 'RGBA')
logo()

# ------------------------------------------------------------------ fonts: IA4 pages of at most 4 KB, glyphs squeezed to 3/4 so they look right on a 16:9 screen
def font(name, path, px, chars, pw, ph, out, squeeze=.75):
    s = 8; f = ImageFont.truetype(path, px*s); gl = []; page = []; asc = int(px*.74)+2; gh = asc+max(2, int(px*.2))
    cur = np.zeros((ph, pw, 2)); X = Y = 0
    for c in chars:
        adv = f.getlength(c)/s*squeeze; w = max(1, math.ceil(adv))+2
        im = Image.new('L', (int(w/squeeze*s)+1, gh*s), 0); ImageDraw.Draw(im).text((1/squeeze*s, (asc-1)*s), c, font=f, fill=255, anchor='ls')
        a = np.asarray(im.resize((w, gh), Image.LANCZOS), float); o = np.pad(a, 1); o = np.maximum.reduce([o[1+dy:1+dy+gh, 1+dx:1+dx+w] for dy in (-1, 0, 1) for dx in (-1, 0, 1)])
        if X+w > pw: X = 0; Y += gh
        if Y+gh > ph: page.append(cur); cur = np.zeros((ph, pw, 2)); X = Y = 0
        cur[Y:Y+gh, X:X+w, 0] = a; cur[Y:Y+gh, X:X+w, 1] = np.where(o > 84, 255, 0); gl.append((ord(c), len(page), X, Y, w, round((adv+(.9 if px < 14 else .6))*16))); X += w
    page.append(cur)
    for k, p in enumerate(page): ia(f'{name}{k}.ia4', p[..., 0], p[..., 1])
    out.append(f'static const Glyph {name}_g[] = {{' + ','.join('{%d,%d,%d,%d,%d,%d}' % g for g in gl)+'};\n'+f'#define {name.upper()}_PAGES {len(page)}\n#define {name.upper()}_H {gh}\n#define {name.upper()}_ASC {asc-1}\n')
out = ['// generated by texgen.py\n']
caps = ''.join(chr(c) for c in range(33, 96) if chr(c) not in '@\\^`')
font('fsmall', MED, 11.5, caps, 128, 64, out, .86)
font('fmed', BLACK, 17, caps, 256, 32, out)
font('fbig', BLACK, 32, '0123456789', 128, 64, out)
open(OUT+'/font_gen.h', 'w').writelines(out)
