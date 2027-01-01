#!/usr/bin/env python3
"""Every picture, model and letter in the game: writes src/gen.c and src/gen.h. tools/gen.py --sheet OUT.png draws the pictures for a look."""
import math, random, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
random.seed(4); np.random.seed(4)
H = ['// Made by tools/gen.py', '#pragma once', '#include <stdint.h>']; C = ['// Made by tools/gen.py', '#include "gen.h"']; SHEET = []


def arr(name, data, ty='uint8_t', al=16):
    data = [int(x) for x in data]; H.append(f'extern const {ty} {name}[{len(data)}];')
    C.append(f'const {ty} {name}[{len(data)}] __attribute__((aligned({al}))) = {{{",".join(map(str, data))}}};')


def c16(c): return (int(c[0])*31+127)//255 << 11 | (int(c[1])*31+127)//255 << 6 | (int(c[2])*31+127)//255 << 1 | 1


# ---------------------------------------------------------------- textures, 16 colours each, with half-size copies for the distance
def noise(w, h, n=1, seed=0):
    r = np.random.RandomState(seed).rand(h, w); o = np.zeros((h, w))
    for a in range(-n, n+1):
        for b in range(-n, n+1): o += np.roll(r, (a, b), (0, 1))
    return (o-o.min())/(o.max()-o.min())


def ci4(name, rgb, levels):
    im = Image.fromarray(np.clip(rgb, 0, 255).astype('uint8')); SHEET.append((name, im)); q = im.quantize(16, method=Image.MEDIANCUT, dither=Image.NONE); pal = np.array(q.getpalette()[:48]+[0]*48)[:48].reshape(16, 3)
    arr(name+'_p', [c16(c) for c in pal], 'uint16_t', 16); w, h = im.size
    for l in range(levels):
        s = np.asarray(im.resize((w >> l, h >> l), Image.BOX), float).reshape(-1, 1, 3); k = ((s-pal[None])**2).sum(2).argmin(1); arr(f'{name}_{l}', k[::2]*16+k[1::2])


def lerp(a, b, t): return np.asarray(a, float)*(1-t[..., None])+np.asarray(b, float)*t[..., None]


Y, X = np.mgrid[0:64, 0:64]; U, V = X+.5, Y+.5
# roads: half the width, mirrored about the middle: the edge on the left, the centre line on the right
def road(a, b, kerb=((230, 40, 44), (245, 245, 245)), line=(250, 250, 250), dash=(250, 250, 250), seed=1, style=''):
    n = noise(64, 64, 1, seed)*.7+noise(64, 64, 0, seed+9)*.3
    if style == '': n = (n+np.roll(n, 3, 0)+np.roll(n, 7, 0))/3; n = (n-n.min())/(n.max()-n.min())
    im = lerp(a, b, n); wear = np.exp(-((U-38)/8)**2); im *= (1-.10*wear)[..., None]
    if style == 'plank': g = (V % 8 < 1) | ((U+(V//8 % 2)*16) % 32 < 1); im *= np.where(g, .62, .9+.2*((V//8*7+(U+(V//8 % 2)*16)//32*3) % 5)/5)[..., None]
    if style == 'stone': o = (V//16 % 2)*8; g = (V % 16 < 1.5) | ((U+o) % 16 < 1.5); im *= np.where(g, .55, .82+.3*((V//16*5+(U+o)//16*3) % 7)/7)[..., None]
    if style == 'plate': g = (V % 32 < 1.5) | (U % 32 < 1.5); im *= np.where(g, .5, 1)[..., None]; r = ((U % 32-5)**2+(V % 32-5)**2 < 5) | ((U % 32-27)**2+(V % 32-27)**2 < 5); im[r] = (190, 180, 170)
    if style == 'glass':
        hues = [(255, 92, 120), (255, 170, 80), (255, 236, 110), (110, 240, 150), (90, 200, 255), (170, 130, 255)]; k = np.clip((U/64*6).astype(int), 0, 5); im = np.array(hues, float)[k]; im = im*(.80+.2*((U+V) % 32 < 16))[..., None]; im[(V % 32 < 1.5)] = (255, 255, 255)
    if dash: im[(U > 61) & (V % 64 < 34)] = dash
    if line: im[(U > 7) & (U < 10)] = line
    if kerb: m = U < 7; im[m] = np.where(((V % 32) < 16)[..., None], kerb[0], kerb[1])[m]
    return im


ROADS = [road((86, 88, 98), (122, 124, 134)), road((206, 170, 116), (236, 206, 150), ((250, 250, 250), (40, 150, 220)), None, None, 2), road((150, 84, 52), (190, 116, 74), ((90, 50, 36), (236, 190, 120)), None, (236, 200, 140), 3),
         road((44, 42, 66), (70, 68, 98), ((255, 40, 170), (60, 20, 90)), (80, 240, 255), (80, 240, 255), 4), road((170, 192, 220), (214, 230, 246), ((230, 60, 50), (250, 250, 255)), (120, 160, 210), None, 5), road((140, 134, 112), (176, 168, 140), ((96, 110, 70), (120, 130, 84)), None, None, 6, 'stone'),
         road((92, 84, 88), (124, 112, 112), ((250, 190, 20), (30, 26, 30)), None, None, 7, 'plate'), road((0, 0, 0), (1, 1, 1), ((255, 255, 255), (150, 200, 255)), None, None, 8, 'glass')]
for i, r in enumerate(ROADS): ci4(f'tx_road{i}', r, 3)


def small(f): a = f.reshape(32, 2, 32, 2, 3).mean((1, 3)); return a


def mottled(a, b, seed, n=1, tuft=None, d=.0):
    m = noise(32, 32, n, seed)*.75+noise(32, 32, 0, seed+3)*.25; im = lerp(a, b, m)
    if tuft is not None: r = np.random.RandomState(seed).rand(32, 32) < d; im[r] = tuft; im[np.roll(r, 1, 0)] = np.array(tuft)*.8
    return im


VERGE = [mottled((66, 150, 48), (120, 196, 70), 11, 1, (150, 220, 90), .03), mottled((236, 208, 146), (252, 232, 180), 12), mottled((198, 120, 74), (226, 152, 98), 13, 1, (160, 90, 60), .03), mottled((70, 68, 92), (92, 90, 118), 14, 0), mottled((226, 236, 248), (252, 254, 255), 15, 2), mottled((44, 112, 46), (86, 152, 58), 16, 1, (130, 180, 70), .05),
         mottled((52, 42, 46), (84, 66, 66), 17, 1, (255, 120, 30), .02), mottled((236, 242, 255), (255, 255, 255), 18, 2)]
for i, r in enumerate(VERGE): ci4(f'tx_verge{i}', r, 2)
y, x = np.mgrid[0:32, 0:32]
def water(a, b, c, seed): n = noise(32, 32, 2, seed); im = lerp(a, b, n); im[(np.abs(n-.55) < .035)] = c; return im
g3 = np.zeros((32, 32, 3)); g3[:] = (20, 18, 40); g3[(x % 16 < 2) | (y % 16 < 2)] = (70, 50, 130); r = np.random.RandomState(3).rand(32, 32) < .05; g3[r] = (255, 190, 80); r = np.random.RandomState(4).rand(32, 32) < .03; g3[r] = (90, 220, 255)
GROUND = [mottled((92, 168, 60), (134, 200, 78), 21, 3), water((20, 130, 200), (50, 180, 226), (190, 240, 250), 22), mottled((222, 150, 96), (238, 178, 118), 23, 3), g3, mottled((214, 228, 244), (246, 250, 255), 24, 3), water((36, 104, 92), (60, 140, 112), (150, 210, 170), 25), water((190, 40, 10), (255, 130, 20), (255, 236, 120), 26), water((196, 220, 250), (255, 255, 255), (255, 255, 255), 27)]
for i, r in enumerate(GROUND): ci4(f'tx_ground{i}', r, 1)


def strata(a, b, seed, bands=5, moss=None):
    n = noise(32, 32, 1, seed); s = ((y+n*5) % (32/bands))/(32/bands); im = lerp(a, b, np.clip(.35+.5*s+.3*(n-.5), 0, 1))
    if moss is not None: m = n > .62; im[m] = moss
    return im


def lava(): im = strata((46, 34, 40), (104, 76, 74), 37, 5); n = noise(32, 32, 2, 37); im[np.abs(n-.52) < .028] = (255, 120, 30); return im
def corn():          # row 0 is at the ground: dark stalks, leaves and yellow ears, and pale tassels along the top
    r = np.random.RandomState(9); im = np.zeros((32, 32, 3)); im[:] = (34, 74, 28)
    for c in range(0, 32, 2): g = .75+.5*r.rand(); im[:, c] = np.clip(np.array((84, 150, 46))*g, 0, 255)
    for _ in range(70): a, b, d = r.randint(0, 32), r.randint(2, 25), r.choice((-1, 1)); q = np.array((110, 186, 58))*(.7+.5*r.rand()); [im.__setitem__((b+k, (a+d*k) % 32), np.clip(q, 0, 255)) for k in range(4)]
    for c in range(1, 32, 5): b = r.randint(9, 17); im[b:b+6, c] = (255, 214, 70); im[b:b+5, (c+1) % 32] = (226, 168, 40)
    for c in range(32): h = r.randint(2, 6); im[32-h:, c] = np.array((246, 214, 120))*(.8+.2*r.rand())
    return im


CLIFF = [corn(), strata((170, 140, 104), (222, 192, 146), 32), strata((150, 70, 44), (222, 126, 80), 33, 6), g3*.0+np.where(((x % 8 < 5) & (y % 8 < 5))[..., None], np.where((np.random.RandomState(5).rand(4, 4).repeat(8, 0).repeat(8, 1) > .45)[..., None], (255, 214, 120), (60, 70, 120)), (36, 32, 62)), strata((120, 150, 190), (236, 246, 255), 35, 3),
         strata((90, 92, 74), (140, 138, 108), 36, 4, (70, 130, 60)), lava(), strata((200, 210, 255), (255, 255, 255), 38, 3)]
for i, r in enumerate(CLIFF): ci4(f'tx_cliff{i}', r, 2)


def barrier(i):
    im = np.zeros((32, 32, 3))
    if i == 0: im[:] = mottled((40, 110, 40), (90, 170, 60), 41, 1); im[:4] *= 1.25; im[28:] = (110, 80, 50)                                                  # hedge
    elif i == 1: im[:] = (196, 140, 84); im *= (.75+.35*np.abs(((x % 8)-3.5)/4))[..., None]; im[(y % 16 > 5) & (y % 16 < 9)] = (236, 214, 160)                   # bamboo
    elif i == 2: im[:] = (150, 96, 60); im[(y % 11 < 8)] = (190, 130, 84); im[(y % 11 < 8) & (x % 16 < 1)] = (110, 70, 44); im[(x % 32 > 13) & (x % 32 < 18)] = (120, 78, 50)   # boards
    elif i == 3: im[:] = (34, 30, 60); im[(y > 4) & (y < 9)] = (255, 50, 180); im[(y > 20) & (y < 25)] = (70, 230, 255); im[x % 16 < 1] = (80, 74, 120)
    elif i == 4: im[:] = mottled((200, 216, 240), (250, 252, 255), 44, 2); im[y > 20] *= .82; k = (y > 9) & (y < 17); im[k] = np.where(((x % 16) < 8)[..., None], (226, 50, 50), (250, 250, 250))[k]
    elif i == 5: o = (y//8 % 2)*8; im[:] = lerp((110, 108, 88), (160, 156, 124), noise(32, 32, 1, 45)); im[(y % 8 < 1) | ((x+o) % 16 < 1)] = (70, 72, 56); im[(noise(32, 32, 1, 46) > .7)] = (80, 130, 60)
    elif i == 6: im[:] = (70, 62, 66); k = (y > 6) & (y < 24); im[k] = np.where((((x+y) % 16) < 8)[..., None], (250, 190, 20), (30, 26, 30))[k]
    else: im[:] = np.where((((x+y) % 32) < 16)[..., None], (255, 255, 255), (150, 190, 255)); im[:3] = (255, 230, 130); im[29:] = (255, 230, 130)
    return im


for i in range(8): ci4(f'tx_wall{i}', barrier(i), 2)
b = np.zeros((32, 32, 3))
for q in range(32):
    for p in range(32): d = (q+abs(p-15.5)*.9) % 16; b[q, p] = (255, 224, 60) if d < 6 else (255, 130, 20) if d < 8 else (150, 40, 20)
ci4('tx_boost', b, 1)
ck = np.where((((x//8)+(y//8)) % 2 == 0)[..., None], (250, 250, 250), (20, 20, 26)).astype(float); ci4('tx_check', ck, 1)
# ramps of the arenas: nothing else there is white and blue. Row 0 is uphill
b = np.zeros((32, 32, 3))
for q in range(32):
    for p in range(32): d = (q-abs(p-15.5)*1.15) % 32; b[q, p] = (20, 96, 250) if 3 <= d < 17 and 4 <= p < 28 else (255, 250, 236) if 2 <= p < 30 else (20, 60, 170)
ci4('tx_ramp', b, 1)
# the floor of the arenas
fl = []
for a, c, ln in (((150, 160, 176), (176, 186, 200), (255, 210, 60)), ((150, 196, 230), (196, 226, 246), (255, 255, 255)), ((60, 56, 88), (80, 76, 112), (255, 60, 180))):
    t = np.where((((x//16)+(y//16)) % 2 == 0)[..., None], a, c).astype(float); t *= (.94+.12*noise(32, 32, 0, 50))[..., None]; t[(x < 1) | (y < 1)] = ln; fl.append(t)
for i, t in enumerate(fl): ci4(f'tx_floor{i}', t, 1)
# item box face
im = Image.new('RGB', (128, 128), (255, 255, 255)); d = ImageDraw.Draw(im); hv = [(255, 90, 90), (255, 190, 60), (110, 230, 110), (80, 170, 255), (190, 110, 255)]
for q in range(128): k = q/128*4; a, c = hv[int(k)], hv[int(k)+1]; d.line([(0, q), (128, q)], fill=tuple(int(a[j]+(c[j]-a[j])*(k % 1)) for j in range(3)))
d.rectangle([0, 0, 127, 127], outline=(255, 255, 255), width=10); F = '/usr/share/fonts/opentype/inter/InterDisplay-%s.otf'; f = ImageFont.truetype(F % 'Black', 110); d.text((64, 62), '?', (255, 255, 255), font=f, anchor='mm', stroke_width=7, stroke_fill=(60, 30, 110)); ci4('tx_box', np.asarray(im.resize((32, 32), Image.LANCZOS), float), 1)

yy, xx = np.mgrid[0:32, 0:32]; r = np.hypot(xx-15.5, yy-15.5)/15.5


def i4(name, a): a = np.clip(np.round(a), 0, 15).astype(int).reshape(-1); arr(name, a[::2]*16+a[1::2])


i4('tx_glow', 15*np.clip(1-r, 0, 1)**1.3); i4('tx_shadow', 15*np.clip((1-r)*2.2, 0, 1))
an = np.arctan2(yy-15.5, xx-15.5); ed = .60+.13*np.sin(an*5+.6)+.09*np.sin(an*8+2); sp = np.clip((ed-r)*14, 0, 1)          # a splat of paint: crisp edge, arms and a few drops
for px_, py_, pr_ in ((3.5, 6, 2.1), (27.5, 4.5, 1.8), (28.5, 24, 2.3), (6, 27, 1.7), (16, 1.9, 1.3)): sp = np.maximum(sp, np.clip((pr_-np.hypot(xx-px_, yy-py_))*1.2, 0, 1))
i4('tx_splat', 15*sp)
n = noise(32, 32, 2, 60); i4('tx_smoke', 15*np.clip((1-r)*1.9+(n-.5)*.9*(r < .95), 0, 1)*(r < 1))


def rgba16(name, im):
    SHEET.append((name, im.convert('RGBA'))); a = np.asarray(im.convert('RGBA')).reshape(-1, 4); o = []
    for p in a: v = c16(p) if p[3] > 127 else 0; o += [v >> 8, v & 255]
    arr(name, o)


# ---------------------------------------------------------------- icons, drawn four times too big
S = 8


class Ic:
    def __init__(s): s.im = Image.new('RGBA', (32*S, 32*S), (0, 0, 0, 0)); s.d = ImageDraw.Draw(s.im)
    def sc(s, p): return [tuple(v*S for v in q) for q in p]
    def poly(s, p, c, o=None, w=1.3): s.d.polygon(s.sc(p), fill=c); (s.d.line(s.sc(p+[p[0], p[1]]), fill=o, width=int(w*S), joint='curve') if o else None); return s
    def ell(s, x0, y0, x1, y1, c, o=None, w=1.3): s.d.ellipse([v*S for v in (x0, y0, x1, y1)], fill=c, outline=o, width=int(w*S)); return s
    def rr(s, x0, y0, x1, y1, r, c, o=None, w=1.3): s.d.rounded_rectangle([v*S for v in (x0, y0, x1, y1)], r*S, fill=c, outline=o, width=int(w*S)); return s
    def line(s, p, c, w): s.d.line(s.sc(p), fill=c, width=int(w*S), joint='curve'); return s
    def out(s, name):
        a = s.im.split()[3].filter(ImageFilter.MaxFilter(2*S+1)); base = Image.new('RGBA', s.im.size, (18, 16, 34, 255)); base.putalpha(a); base.alpha_composite(s.im); rgba16(name, base.resize((32, 32), Image.BOX))


K = (18, 16, 34)
def can(i, x, y0, k=1.): i.rr(x-4*k, y0, x+4*k, y0+17*k, 2*k, (40, 130, 250)); i.d.rectangle([(x-4*k)*S, (y0+4.6*k)*S, (x+4*k)*S, (y0+12.6*k)*S], fill=(240, 248, 255)); i.rr(x-2*k, y0-2.5*k, x+2*k, y0+1, .8*k, (200, 205, 215)); i.poly([(x, y0+5.2*k), (x+2.9*k, y0+9*k), (x+1.9*k, y0+12*k), (x-1.9*k, y0+12*k), (x-2.9*k, y0+9*k), (x-1.3*k, y0+8*k)], (255, 110, 20)); i.poly([(x, y0+8.6*k), (x+1.2*k, y0+10.6*k), (x, y0+12*k), (x-1.2*k, y0+10.6*k)], (255, 245, 150))
def hub(i, x, y, r): i.ell(x-r, y-r, x+r, y+r, (60, 200, 110)); i.ell(x-r*.72, y-r*.72, x+r*.72, y+r*.72, (220, 228, 236)); [i.line([(x, y), (x+math.cos(a)*r*.68, y+math.sin(a)*r*.68)], (110, 120, 136), r*.22) for a in [k*2*math.pi/5-1.57 for k in range(5)]]; i.ell(x-r*.24, y-r*.24, x+r*.24, y+r*.24, (255, 200, 60))
def bolt(i, pts, c): i.poly(pts, c)
def hornet(i, body, crown=False):
    i.ell(5, 8, 15, 16, (200, 235, 255)); i.ell(14, 5, 23, 15, (225, 245, 255)); i.ell(6, 12, 27, 25, body); [i.d.rectangle([q*S, 12.9*S, (q+2.4)*S, 24*S], fill=K) for q in (10, 15)]; i.poly([(6.5, 16), (2, 19), (6.5, 21)], K); i.ell(20, 14, 25, 19, (255, 255, 255)); i.ell(22.4, 15.5, 24.6, 18, K)
    if crown: i.poly([(16, 12), (15, 4), (18.5, 8), (21, 2.5), (23.5, 8), (27, 4), (26, 12)], (255, 214, 40))


icons = []
def boost():          # a fat can flying up to the right on its flame
    i = Ic(); i.poly([(9.5, 19), (22.5, 19), (20.5, 25), (22, 26), (16, 34), (10, 26), (11.5, 25)], (255, 120, 20)); i.poly([(12.5, 19), (19.5, 19), (16, 29)], (255, 240, 120)); i.rr(8, 2.5, 24, 20, 3.5, (40, 130, 250)); i.d.rectangle([8*S, 7.5*S, 24*S, 15*S], fill=(240, 248, 255)); i.poly([(16, 6.6), (21, 11.6), (18, 11.6), (18, 16), (14, 16), (14, 11.6), (11, 11.6)], (255, 90, 30)); i.rr(12, -.5, 20, 3, 1, (200, 205, 215)); i.im = i.im.rotate(-28, Image.BICUBIC, center=(16*S, 16*S)); i.d = ImageDraw.Draw(i.im); return i
b_ = boost(); three = Ic(); [three.im.alpha_composite(b_.im.resize((int(19*S), int(19*S)), Image.BICUBIC), (int(x*S), int(y*S))) for x, y in ((6.5, 0), (-1+1, 12.5), (13, 12.5))]; icons += [b_, three]          # three cans, not one
i = Ic(); i.ell(0, 16, 32, 32, (200, 150, 255)); i.ell(2.6, 18.4, 29.4, 30, (34, 26, 50)); i.ell(6, 20, 13, 23.4, (170, 120, 250)); i.ell(19, 24.5, 25, 27.6, (80, 210, 230)); i.poly([(16, 0), (23, 11), (9, 11)], (200, 150, 255)); i.ell(8, 6, 24, 21, (200, 150, 255)); i.poly([(16, 3.6), (20.8, 11), (11.2, 11)], (34, 26, 50)); i.ell(10.2, 8, 21.8, 19, (34, 26, 50)); i.ell(12, 11.4, 15, 15.6, (235, 220, 255)); icons.append(i)
i = Ic(); hub(i, 16, 16, 12); icons.append(i); i = Ic(); hub(i, 9.5, 20, 7); hub(i, 22.5, 20, 7); hub(i, 16, 10.5, 7.5); icons.append(i); i = Ic(); hornet(i, (255, 80, 50)); icons.append(i)
i = Ic(); i.ell(5, 6, 27, 31, (226, 60, 44)); i.rr(8, 6, 24, 31, 2, (226, 60, 44)); i.d.rectangle([6.4*S, 10.4*S, 25.6*S, 12.6*S], fill=(255, 210, 60)); i.d.rectangle([6.4*S, 25*S, 25.6*S, 27.2*S], fill=(255, 210, 60)); i.poly([(13.6, 13.6), (18.4, 13.6), (17.4, 20), (14.6, 20)], (255, 255, 255)); i.ell(14, 20.8, 18, 24.2, (255, 255, 255)); i.line([(16, 6), (18, 3), (22, 2.5)], (150, 120, 80), 1.6); i.ell(20, .5, 26, 6.5, (255, 160, 40)); i.ell(21.4, 1.9, 24.6, 5.1, (255, 245, 160)); icons.append(i)
i = Ic(); i.ell(1.5, 1.5, 30.5, 30.5, (120, 210, 250)); i.ell(4, 4, 28, 28, (190, 236, 255)); i.poly([(16, 6.5), (24, 9), (23.4, 17.5), (16, 25.5), (8.6, 17.5), (8, 9)], (40, 110, 220)); i.poly([(16, 9.5), (21.4, 11.2), (21, 16.8), (16, 22)], (120, 190, 255)); i.ell(6.5, 5.5, 11, 9, (255, 255, 255)); icons.append(i)
i = Ic(); [(i.poly([(15+math.sin(t-.28)*6, 14-math.cos(t-.28)*6), (15+math.sin(t)*l, 14-math.cos(t)*l), (15+math.sin(t+.28)*6, 14-math.cos(t+.28)*6)], (255, 50, 150)), i.ell(15+math.sin(t)*l-w, 14-math.cos(t)*l-w, 15+math.sin(t)*l+w, 14-math.cos(t)*l+w, (255, 50, 150))) for t, l, w in ((.2, 11, 2.3), (1.1, 12.5, 2), (2.0, 11, 2.4), (4.1, 12, 2.2), (4.9, 11.5, 1.9), (5.6, 12, 2.1))]; i.ell(6.5, 6, 23.5, 22, (255, 50, 150)); i.rr(11, 18, 14.4, 31, 1.7, (255, 50, 150)); i.rr(17, 18, 20, 27, 1.5, (255, 50, 150)); i.ell(9.5, 8.5, 14.5, 12, (255, 190, 225)); i.ell(25, 23, 30, 28, (255, 215, 40)); i.ell(3, 25, 7, 29, (40, 210, 255)); icons.append(i)
i = Ic(); i.poly([(12, 13), (26, 5), (26, 27), (12, 19)], (250, 196, 40)); i.ell(23.5, 5, 28.5, 27, (200, 140, 20)); i.rr(4, 12, 13, 20, 2, (224, 70, 60)); i.rr(7, 20, 11, 27, 1.5, (120, 126, 140)); icons.append(i)
star_ = lambda r0, r1, cy=16.5: [(16+math.sin(k*math.pi/5)*(r0 if k % 2 == 0 else r1), cy-math.cos(k*math.pi/5)*(r0 if k % 2 == 0 else r1)) for k in range(10)]
i = Ic(); i.poly(star_(15.5, 7.2), (255, 206, 30)); i.poly(star_(10.5, 5), (255, 240, 130)); i.ell(12.3, 13, 14.5, 18.5, K); i.ell(17.5, 13, 19.7, 18.5, K); icons.append(i)
i = Ic(); i.poly([(19, 1), (5, 18), (14, 18), (10.5, 31), (27, 12.5), (17.5, 12.5), (23, 1)], (255, 222, 50)); i.poly([(18, 5), (10, 15.8), (15.4, 15.8), (19, 5)], (255, 250, 200)); icons.append(i)
i = Ic(); hornet(i, (70, 110, 255), True); icons.append(i)
i = Ic(); i.poly([(16, 1), (22, 9), (22, 22), (10, 22), (10, 9)], (240, 244, 250)); i.poly([(16, 1), (22, 9), (10, 9)], (230, 56, 50)); i.poly([(10, 15), (4.5, 24), (10, 22)], (230, 56, 50)); i.poly([(22, 15), (27.5, 24), (22, 22)], (230, 56, 50)); i.ell(13, 10.5, 19, 16.5, (90, 200, 255)); i.poly([(11.5, 23), (16, 31), (20.5, 23)], (255, 170, 40)); icons.append(i)
for k, i in enumerate(icons): i.out(f'ic_{k+1}')
H.append('#define ICONS {0, '+', '.join(f'ic_{k+1}' for k in range(len(icons)))+'}')
# a nut with wings
i = Ic(); i.poly([(16, 5), (25.5, 10.5), (25.5, 21.5), (16, 27), (6.5, 21.5), (6.5, 10.5)], (255, 200, 40)); i.poly([(16, 7.5), (23.3, 11.7), (23.3, 20.2), (16, 24.5), (8.7, 20.2), (8.7, 11.7)], (255, 232, 120)); i.ell(11, 11, 21, 21, K); i.ell(12.6, 12.6, 19.4, 19.4, (0, 0, 0, 0)); i.im.putalpha(ImageChops.subtract(i.im.split()[3], Ic().ell(12.6, 12.6, 19.4, 19.4, (255, 255, 255, 255)).im.split()[3])); i.out('ic_nut')
i = Ic(); i.ell(7, 2, 25, 23, (255, 255, 255)); i.ell(10, 5, 16, 11, (230, 240, 255)); i.poly([(14, 22.5), (18, 22.5), (16, 26)], (255, 255, 255)); i.line([(16, 26), (15, 31)], (230, 230, 230), 1); i.out('ic_balloon')
# wrong way / drone / cup
def cup(c, n): i = Ic(); i.ell(3, 5, 12, 16, (0, 0, 0, 0), c, 2); i.ell(20, 5, 29, 16, (0, 0, 0, 0), c, 2); i.poly([(8, 3), (24, 3), (22.5, 15), (18, 20), (14, 20), (9.5, 15)], c); i.rr(14.5, 19, 17.5, 25, .5, c); i.rr(9, 24.5, 23, 29, 1, c); i.poly([(11, 5), (14, 5), (14, 14), (12, 12)], (255, 255, 255)); i.out(n)
cup((255, 206, 50), 'ic_cup0'); cup((206, 216, 230), 'ic_cup1'); cup((216, 140, 80), 'ic_cup2')

DRV = [dict(n='fox', a=(238, 120, 40), b=(255, 244, 230), c=(60, 34, 30), suit=(40, 110, 220), p=(240, 120, 30), q=(250, 250, 250)), dict(n='frog', a=(90, 200, 70), b=(220, 246, 160), c=(30, 60, 30), suit=(250, 210, 50), p=(70, 190, 80), q=(250, 220, 60)), dict(n='panda', a=(248, 248, 250), b=(248, 248, 250), c=(34, 32, 42), suit=(220, 50, 60), p=(44, 42, 54), q=(230, 60, 70)), dict(n='penguin', a=(40, 60, 130), b=(250, 250, 255), c=(255, 160, 40), suit=(90, 210, 240), p=(70, 190, 240), q=(255, 255, 255)),
       dict(n='bear', a=(140, 88, 52), b=(214, 166, 116), c=(50, 30, 24), suit=(40, 150, 80), p=(150, 40, 46), q=(240, 190, 70)), dict(n='cat', a=(180, 130, 230), b=(250, 236, 250), c=(70, 40, 90), suit=(255, 90, 160), p=(250, 90, 170), q=(120, 70, 200)), dict(n='robot', a=(170, 182, 200), b=(80, 240, 255), c=(40, 46, 60), suit=(90, 100, 120), p=(120, 130, 150), q=(60, 230, 255)), dict(n='duck', a=(255, 218, 60), b=(255, 218, 60), c=(255, 130, 30), suit=(250, 250, 250), p=(255, 210, 40), q=(50, 90, 200))]
for k, d_ in enumerate(DRV):
    i = Ic(); A, B_, C_ = d_['a'], d_['b'], d_['c']; nm = d_['n']
    def eyes(y_, dx=5, r_=3, w=(255, 255, 255)): [(i.ell(16+s*dx-r_, y_-r_, 16+s*dx+r_, y_+r_, w), i.ell(16+s*dx*.85-r_*.55, y_-r_*.5, 16+s*dx*.85+r_*.55, y_+r_*.75, K)) for s in (-1, 1)]
    if nm == 'fox': [i.poly([(16+s*12, 2), (16+s*13, 15), (16+s*4, 9)], A) for s in (-1, 1)]; i.ell(4, 7, 28, 28, A); i.poly([(5, 18), (16, 16), (27, 18), (22, 26), (16, 29), (10, 26)], B_); eyes(15, 5.5); i.ell(13.5, 22.5, 18.5, 26, K)
    elif nm == 'frog': [i.ell(16+s*7.5-5, 3, 16+s*7.5+5, 13, A) for s in (-1, 1)]; i.ell(3, 8, 29, 28, A); eyes(8, 7.5, 3.3); i.ell(6, 17, 26, 27, B_); i.line([(8, 20), (16, 23), (24, 20)], C_, 1.3)
    elif nm == 'panda': [i.ell(16+s*10-4.5, 2, 16+s*10+4.5, 11, C_) for s in (-1, 1)]; i.ell(4, 5, 28, 28, A); [i.ell(16+s*5.7-4, 11, 16+s*5.7+4, 20, C_) for s in (-1, 1)]; eyes(15, 5, 2.1); i.ell(13.5, 20, 18.5, 23.5, C_)
    elif nm == 'penguin': i.ell(4, 3, 28, 29, A); i.ell(7, 10, 17, 27, B_); i.ell(15, 10, 25, 27, B_); eyes(14, 4.5, 2.8); i.poly([(11.5, 18), (20.5, 18), (16, 24)], C_)
    elif nm == 'bear': [i.ell(16+s*10-4, 2.5, 16+s*10+4, 10.5, A) for s in (-1, 1)]; i.ell(4, 5, 28, 28, A); i.ell(9, 16, 23, 27, B_); eyes(13, 5.3, 2.6); i.ell(13, 17, 19, 21, C_)
    elif nm == 'cat': [i.poly([(16+s*12, 2), (16+s*12.5, 14), (16+s*3.5, 8)], A) for s in (-1, 1)]; i.ell(4, 6, 28, 28, A); i.ell(9.5, 17, 22.5, 27, B_); eyes(14, 5.4, 3, (190, 255, 170)); i.poly([(14, 19), (18, 19), (16, 21.5)], (255, 110, 150))
    elif nm == 'robot': i.line([(16, 8), (16, 2)], C_, 1.6); i.ell(13.7, .5, 18.3, 5, (255, 80, 80)); i.rr(4, 7, 28, 28, 4, A); i.rr(7, 11, 25, 19, 3, C_); [i.ell(16+s*4.5-2.2, 12.8, 16+s*4.5+2.2, 17.2, B_) for s in (-1, 1)]; [i.d.rectangle([(9+q*3.2)*S, 22*S, (11+q*3.2)*S, 25*S], fill=C_) for q in range(5)]
    else: i.poly([(14, 6), (16, 0), (19, 6)], A); i.ell(4, 4, 28, 28, A); eyes(12, 5, 3); i.ell(7, 17, 25, 25.5, C_); i.line([(9, 21), (23, 21)], (200, 80, 10), 1)
    i.out(f'face_{k}')
H.append('#define FACES {'+', '.join(f'face_{k}' for k in range(8))+'}')

# ---------------------------------------------------------------- letters: IA8 pages that each fit texture memory, squeezed for a 16:9 screen
def font(name, px, chars, ol, pw=64, face='BlackItalic', sq=.78):
    S = 4; f = ImageFont.truetype(F % face, px*S); asc = int(px*1.0)+ol; h = int(px*1.24)+ol*2 if any(c in chars for c in 'Q,') and len(chars) > 20 else int(px*.98)+ol*2; top = int(px*.18)
    page, X, Y, G = [Image.new('LA', (pw, 4096//pw), 0)], 0, 0, {}
    dw = max(f.getlength(c) for c in '0123456789')/S*sq          # all digits as wide as the widest, each in the middle of its place: a running clock must not shake
    for k in chars:
        c = 'c' if k == '^' else k          # the fonts have capitals only; ^ is the small c of 150cc
        w = f.getlength(c)/S*sq; dx = (dw-w)/2 if c.isdigit() else 0; w += dx*2; bw = int(math.ceil(w+px*.16))+ol*2; W = bw*S; im = Image.new('L', (int(W/sq)+8, h*S), 0); d = ImageDraw.Draw(im); d.text((ol*S/sq+px*S*.04+dx*S/sq, (ol-top)*S), c, 255, font=f)
        im = im.resize((W, h*S), Image.LANCZOS).crop((0, 0, W, h*S)); o = im.filter(ImageFilter.MaxFilter(2*ol*S-1)) if ol else im
        im = np.asarray(im.resize((bw, h), Image.BOX), float); o = np.asarray(o.resize((bw, h), Image.BOX), float)
        if X+bw > pw: X = 0; Y += h
        if Y+h > 4096//pw: page.append(Image.new('LA', (pw, 4096//pw), 0)); X = Y = 0
        i = np.where(o > 0, np.clip(im/np.maximum(o, 1)*255, 0, 255), 0); page[-1].paste(Image.fromarray(np.dstack([i, o]).astype('uint8'), 'LA'), (X, Y)); G[k] = (len(page)-1, X, Y, bw, max(1, round(w))); X += bw
    raw = b''.join(bytes((np.round(np.asarray(p)[:, :, 0]/17.).astype(int)*16+np.round(np.asarray(p)[:, :, 1]/17.).astype(int)).astype('uint8').tobytes()) for p in page); arr(f'fp_{name}', raw)
    arr(f'fg_{name}', [v for k in range(32, 96) for v in G.get(chr(k), (255, 0, 0, 0, round(px*.26)))]); H.append(f'enum {{ {name}_H = {h}, {name}_PAGES = {len(page)}, {name}_OL = {ol}, {name}_W = {pw} }};')


AZ = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.,:/%+-!?()\'&<>'
font('small', 10, AZ, 1, face='Bold', sq=.84); font('med', 15, AZ+'^', 1); font('num', 20, '0123456789:.-/', 1); font('big', 34, 'WINGUT64GO!FISH0123456789STNDRLAPCEVY', 2)

# ---------------------------------------------------------------- models. +z forward, +y up, +x left; metres. Faces wind anticlockwise from outside; each has a colour class
PAINT, ACC, BLACK, GREY, LIGHT, WHITE, SKIN, BELLY, MARK, SEAT, SUIT, GLASS, LAMP, TAIL, RIM, GLOW = range(16)


class M:
    def __init__(s): s.t = []
    def tri(s, a, b, c, k): s.t.append((np.array(a, float), np.array(b, float), np.array(c, float), k)); return s
    def quad(s, a, b, c, d, k): s.tri(a, b, c, k); s.tri(a, c, d, k); return s
    def add(s, m, off=(0, 0, 0), sc=1, flipx=False):
        for a, b, c, k in m.t:
            f = lambda p: np.array((-p[0] if flipx else p[0], p[1], p[2]))*sc+np.array(off, float)
            s.t.append((f(a), f(c), f(b), k) if flipx else (f(a), f(b), f(c), k))
        return s
    def rot(s, ax, a):
        c_, s_ = math.cos(a), math.sin(a); R = {'x': [[1, 0, 0], [0, c_, -s_], [0, s_, c_]], 'y': [[c_, 0, s_], [0, 1, 0], [-s_, 0, c_]], 'z': [[c_, -s_, 0], [s_, c_, 0], [0, 0, 1]]}[ax]; s.t = [(np.dot(R, a_), np.dot(R, b), np.dot(R, c), k) for a_, b, c, k in s.t]; return s
    def rings(s, rs, k, cap0=True, cap1=True, ks=None):
        """rs: rings of points, each ring anticlockwise seen from the far end (+ direction of travel)"""
        n = len(rs[0])
        for j in range(len(rs)-1):
            for i in range(n): a, b, c, d = rs[j][i], rs[j][(i+1) % n], rs[j+1][(i+1) % n], rs[j+1][i]; kk = ks(j, i) if ks else k; s.tri(a, b, c, kk) if np.linalg.norm(np.subtract(a, b)) > 1e-6 else None; s.tri(a, c, d, kk) if np.linalg.norm(np.subtract(c, d)) > 1e-6 else None
        for r, on, fl in ((rs[0], cap0, True), (rs[-1], cap1, False)):
            if on:
                for i in range(1, n-1): s.tri(r[0], r[i+1], r[i], on if on is not True else k) if fl else s.tri(r[0], r[i], r[i+1], on if on is not True else k)
        return s
    def loft(s, secs, k, ks=None, cap0=True, cap1=True):
        """secs, back to front: (z, half width, bottom, top, top half width)"""
        rs = [[(w, y0, z), (w, y0+(y1-y0)*.55, z), (wt, y1, z), (-wt, y1, z), (-w, y0+(y1-y0)*.55, z), (-w, y0, z)] for z, w, y0, y1, wt in secs]; return s.rings(rs, k, cap0, cap1, ks)
    def box(s, c, h, k, top=None): x, y, z = c; a, b, d = h; t = top or 1; rs = [[(x+a, y-b, z-d), (x+a*t, y+b, z-d), (x-a*t, y+b, z-d), (x-a, y-b, z-d)], [(x+a, y-b, z+d), (x+a*t, y+b, z+d), (x-a*t, y+b, z+d), (x-a, y-b, z+d)]]; return s.rings(rs, k)
    def ball(s, c, r, k, seg=8, ring=5, ks=None):
        r = (r, r, r) if np.isscalar(r) else r; rs = []
        for j in range(ring+1): p = math.pi*j/ring-math.pi/2; rs.append([(c[0]+r[0]*math.cos(p)*math.cos(a), c[1]+r[1]*math.sin(p), c[2]-r[2]*math.cos(p)*math.sin(a)) for a in [2*math.pi*(i+.5)/seg for i in range(seg)]])
        rs = [[tuple(np.round(q, 5)) for q in g] for g in rs]; return s.rings(rs, k, False, False, (lambda j, i: ks((j+.5)/ring, (i+1)/seg)) if ks else None)
    def cyl(s, c, r, h, ax, k, seg=8, r2=None, capk=None):
        r2 = r if r2 is None else r2; m = M(); rs = [[(q*math.cos(a), q*math.sin(a), z) for a in [2*math.pi*(i+.5)/seg for i in range(seg)]] for q, z in ((r, -h), (r2, h))]; m.rings(rs, k, capk if capk is not None else True, (capk if capk is not None else True) if r2 > .001 else False)
        if ax == 'x': m.rot('y', math.pi/2)
        if ax == 'y': m.rot('x', -math.pi/2)
        return s.add(m, c)
    def cone(s, a, b, r, k, seg=4):
        a, b = np.array(a, float), np.array(b, float); d = b-a; d /= np.linalg.norm(d); u = np.cross(d, (0, 0, 1) if abs(d[2]) < .9 else (0, 1, 0)); u /= np.linalg.norm(u); v = np.cross(d, u); p = [a+r*(math.cos(q)*u+math.sin(q)*v) for q in [2*math.pi*(i+.5)/seg for i in range(seg)]]
        for i in range(seg): s.tri(p[i], p[(i+1) % seg], b, k)
        return s


def eye(m, x, y, z, r, tilt=0):
    for sx in (1, -1):
        c = np.array((sx*x, y, z)); n = np.array((sx*.35, .05, 1.)); n /= np.linalg.norm(n); u = np.cross((0, 1, 0), n); u /= np.linalg.norm(u); v = np.cross(n, u); p = [c+r*(math.cos(a)*u+1.25*math.sin(a)*v) for a in [2*math.pi*(i+.5)/6 for i in range(6)]]
        for i in range(1, 5): m.tri(p[0], p[i], p[i+1], WHITE)
        c = c+n*.012-u*sx*r*.2; q = [c+r*.55*(math.cos(a)*u+1.3*math.sin(a)*v) for a in (.785, 2.356, 3.927, 5.498)]; m.quad(*q, BLACK)


def head(d, q):         # q 2 near, 1 middle, 0 far; origin at the neck
    m = M(); sg, rg = ((8, 5), (6, 4), (5, 3))[2-q] if q else (4, 3); n = DRV[d]['n']
    if n == 'fox':
        m.ball((0, .36, 0), (.38, .34, .36), SKIN, sg, rg); m.cone((0, .28, .22), (0, .22, .62), .2, BELLY, 4+q)
        for s in (1, -1): m.cone((s*.24, .58, -.02), (s*.3, 1.0, -.02), .15, SKIN, 4 if q else 3)
        if q == 2: m.ball((0, .24, .6), .05, MARK, 4, 2)
    elif n == 'frog':
        m.ball((0, .3, 0), (.44, .28, .4), SKIN, sg, rg, (lambda j, i: BELLY if j < .45 and .5 < i <= 1 else SKIN))
        for s in (1, -1): m.ball((s*.22, .58, .1), .15, SKIN, 6 if q == 2 else 4, 3 if q else 2)
    elif n in ('panda', 'bear'):
        r = .41 if n == 'bear' else .4; m.ball((0, .37, 0), (r, .36, .37), SKIN, sg, rg)
        for s in (1, -1): m.ball((s*.3, .7, 0), (.13, .13, .08), MARK if n == 'panda' else SKIN, 6 if q == 2 else 4, 3 if q == 2 else 2)
        if q: m.ball((0, .26, .32), (.17, .13, .14), BELLY, 6 if q == 2 else 4, 3)
        if q == 2: m.ball((0, .32, .46), .05, MARK, 4, 2)
        if q and n == 'panda': [m.ball((s*.15, .42, .29), (.1, .12, .07), MARK, 5, 2) for s in (1, -1)]
    elif n == 'penguin':
        m.ball((0, .38, 0), (.36, .4, .36), SKIN, sg, rg, (lambda j, i: BELLY if j < .75 and .5 < i < 1 else SKIN)); m.cone((0, .3, .3), (0, .26, .6), .12, MARK, 4)
    elif n == 'cat':
        m.ball((0, .36, 0), (.4, .33, .35), SKIN, sg, rg)
        for s in (1, -1): m.cone((s*.24, .55, 0), (s*.32, .96, 0), .14, SKIN, 4 if q else 3)
        if q: m.ball((0, .25, .3), (.15, .11, .1), BELLY, 6 if q == 2 else 4, 3)
    elif n == 'robot':
        m.box((0, .34, 0), (.34, .28, .3), SKIN, .86); m.cyl((0, .74, 0), .025, .12, 'y', GREY, 3) if q else None; m.ball((0, .9, 0), .08, TAIL, 5 if q == 2 else 4, 3 if q == 2 else 2); m.box((0, .4, .28), (.25, .09, .05), GLASS)
        for s in (1, -1): m.cyl((s*.36, .36, 0), .1, .05, 'x', GREY, 6) if q == 2 else None
    else:
        m.ball((0, .38, 0), (.38, .36, .36), SKIN, sg, rg); m.ball((0, .28, .4), (.2, .05, .2), MARK, 6 if q == 2 else 4, 2 if q < 2 else 3); m.cone((0, .7, -.05), (0, .95, -.14), .1, SKIN, 3)
    if q == 2 and n != 'robot': eye(m, *{'frog': (.22, .62, .25), 'panda': (.14, .43, .37), 'duck': (.15, .48, .33), 'penguin': (.13, .47, .33), 'bear': (.15, .46, .34), 'fox': (.15, .44, .33), 'cat': (.16, .43, .33)}[n], .075 if n != 'panda' else .05)
    return m


def torso(q):
    m = M(); m.loft([(-.2, .24, 0, .5, .15), (.14, .25, 0, .46, .15)], SUIT, cap0=True, cap1=True)
    if q == 2:
        for s in (1, -1): a = np.array((s*.24, .38, .02)); b = np.array((s*.16, .3, .5)); m.add(M().cone(a, b, .1, SUIT, 4)); m.ball((s*.15, .31, .46), .075, SKIN, 4, 2)
        m.cyl((0, .33, .5), .17, .02, 'z', BLACK, 6)
    return m


# karts: seat (y, z), wheels (x, z, radius, half width) front and rear
def wheel(r, w, q):
    if q == 2: m = M(); rs = [[(x_, rr*math.cos(a), rr*math.sin(a)) for a in [2*math.pi*(i+.5)/8 for i in range(8)]] for x_, rr in ((-w, r*.92), (w*.7, r), (w, r*.66))]; m.rings(rs, BLACK, True, False); rs = [[(w, r*.66*math.cos(a), r*.66*math.sin(a)) for a in [2*math.pi*(i+.5)/8 for i in range(8)]]]; c = (w*1.25, 0, 0); [m.tri(rs[0][i], rs[0][(i+1) % 8], c, RIM if i % 2 else LIGHT) for i in range(8)]; return m
    return M().cyl((0, 0, 0), r, w, 'x', BLACK, 6 if q else 4, capk=RIM)


KARTS = []
def kart(b, q):
    m = M(); L = lambda secs, k, ks=None, **a: m.loft(secs, k, ks, **a); hi = q == 2; lo = q == 0
    if b == 0:          # Wingnut GT: the classic, with the wing nut on its tail
        W = (.62, .74, .29, .13, .68, -.66, .34, .17); seat = (.34, -.18)
        L([(-.95, .36, .16, .5, .28), (-.5, .46, .14, .52, .36), (.1, .44, .12, .34, .36), (.62, .34, .13, .36, .22), (1.12, .2, .16, .24, .12)], PAINT, (lambda j, i: ACC if i == 2 and j >= 2 else PAINT))
        if not lo: [m.loft([(-.42, .14, .12, .34, .1), (.34, .14, .12, .3, .1)], ACC) if False else m.add(M().loft([(-.42, .13, .12, .36, .09), (.36, .12, .12, .28, .08)], ACC), (s*.55, 0, 0)) for s in (1, -1)]; m.box((0, .16, 1.1), (.46, .035, .12), ACC)
        m.box((0, .8, -.92), (.5, .04, .14), ACC)
        for s in (1, -1): m.cone((s*.16, .52, -.86), (s*.52, 1.12, -.94), .14, LIGHT, 4); m.add(M().cyl((0, 0, 0), .08, .16, 'z', GREY, 6 if hi else 4, .1, GLOW), (s*.22, .36, -1.02)) if hi else None
        if hi: m.box((0, .62, -.9), (.05, .16, .06), GREY); m.box((0, .5, -.42), (.26, .2, .06), SEAT)
    elif b == 1:        # Bumble: round and bouncy, striped
        W = (.56, .6, .28, .14, .58, -.58, .32, .17); seat = (.42, -.12)
        m.ball((0, .36, 0), (.54, .32, .98), PAINT, 8 if hi else 6 if q else 4, 5 if hi else 4 if q else 3, None)
        if not lo:
            for z, w in ((-.62, .47), (.62, .47)): m.cyl((0, .36, z), w, .07, 'z', BLACK, 8 if hi else 6)
            [m.ball((s*.28, .42, .78), .12, LAMP, 5, 3) for s in (1, -1)]; [m.ball((s*.3, .5, -.72), (.3, .04, .2), GLASS, 4, 2) for s in (1, -1)]
        if hi: [m.cone((s*.12, .56, .7), (s*.26, .96, .96), .035, BLACK, 3) for s in (1, -1)]; m.cone((0, .38, -.9), (0, .4, -1.3), .13, GREY, 5); m.box((0, .62, -.42), (.24, .18, .06), SEAT)
    elif b == 2:        # Arrowhead: long nose, wings front and rear
        W = (.66, .82, .28, .12, .66, -.72, .34, .2); seat = (.28, -.22)
        L([(-1.02, .2, .16, .4, .14), (-.5, .34, .13, .56, .2), (.05, .32, .12, .38, .26), (.7, .16, .16, .32, .1), (1.34, .07, .17, .24, .05)], PAINT, (lambda j, i: ACC if i == 2 else PAINT))
        m.box((0, .14, 1.2), (.58, .03, .14), ACC); m.box((0, .84, -1.0), (.48, .035, .16), ACC)
        for s in (1, -1):
            m.box((s*.48, .7, -1.0), (.02, .2, .18), PAINT) if not lo else None
            if not lo: m.add(M().loft([(-.56, .15, .12, .42, .1), (.24, .1, .14, .3, .07)], PAINT), (s*.44, 0, 0)); m.box((s*.58, .2, 1.2), (.02, .09, .16), PAINT)
        if hi: m.box((0, .62, -.52), (.11, .16, .1), BLACK); m.box((0, .6, -1.02), (.04, .2, .05), GREY); m.add(M().cyl((0, 0, 0), .07, .12, 'z', GREY, 6, .09, GLOW), (0, .34, -1.1))
    elif b == 3:        # Mudslinger: cage and big tyres
        W = (.64, .7, .4, .18, .66, -.66, .42, .2); seat = (.46, -.16)
        L([(-.84, .34, .28, .56, .32), (-.1, .42, .24, .52, .4), (.5, .38, .26, .56, .3), (.98, .26, .32, .48, .2)], PAINT, (lambda j, i: ACC if i == 2 and j == 2 else PAINT))
        if not lo:
            for s in (1, -1):
                for a, c in (((s*.38, .5, -.6), (s*.3, 1.42, -.5)), ((s*.38, .5, .46), (s*.3, 1.42, .02))): a, c = np.array(a), np.array(c); m.add(M().cone(a, c+(c-a)*.35, .055, GREY, 3)) if False else m.quad(a+(0, 0, -.035), a+(0, 0, .035), c+(0, 0, .035), c+(0, 0, -.035), GREY) and m.quad(c+(0, 0, -.035), c+(0, 0, .035), a+(0, 0, .035), a+(0, 0, -.035), GREY)
            m.box((0, 1.43, -.24), (.33, .025, .3), ACC); m.box((0, .36, 1.06), (.34, .05, .05), GREY)
        if hi: [m.ball((s*.2, 1.53, .02), .085, LAMP, 5, 3) for s in (1, -1)]; m.cyl((0, .66, -.86), .24, .09, 'z', BLACK, 7, capk=RIM); m.box((0, .68, -.5), (.24, .18, .05), SEAT)
    elif b == 4:        # Hot Rod: an engine with seats
        W = (.6, .8, .27, .11, .84, -.66, .42, .23); seat = (.34, -.38)
        L([(-.92, .36, .16, .54, .28), (-.3, .42, .14, .5, .34), (.14, .32, .14, .38, .26), (1.0, .2, .16, .34, .15)], PAINT, (lambda j, i: ACC if i in (0, 4) and j < 2 else PAINT)); m.box((0, .26, 1.02), (.24, .15, .03), LIGHT)
        m.box((0, .5, .42), (.17, .12, .26), GREY); m.box((0, .7, .42), (.1, .1, .16), LIGHT)
        if not lo: [m.add(M().cyl((0, 0, 0), .05, .3, 'z', LIGHT, 4, capk=GLOW).rot('x', .25), (s*.34, .42, .22)) for s in (1, -1)]
        if hi: [m.ball((s*.3, .4, .96), .09, LAMP, 5, 3) for s in (1, -1)]; m.box((0, .56, -.66), (.26, .2, .06), SEAT); [m.cone((s*.2, .44, .3+.12*z), (s*.34, .54, .3+.12*z), .04, LIGHT, 3) for s in (1, -1) for z in (0, 1, 2)]
    else:               # Skyjack: a little aeroplane without much wing
        W = (.56, .62, .25, .1, .6, -.5, .27, .12); seat = (.36, -.1)
        L([(-1.16, .08, .32, .5, .06), (-.5, .3, .18, .5, .22), (.2, .38, .14, .44, .3), (.86, .32, .16, .5, .24), (1.02, .22, .22, .44, .16)], PAINT, (lambda j, i: ACC if j == 3 else PAINT))
        m.cone((0, .5, -.8), (0, 1.1, -1.24), .16, ACC, 4); m.box((0, .44, -1.06), (.42, .025, .13), ACC)
        for s in (1, -1): m.box((s*.66, .36, .1), (.3, .03, .2), ACC)
        if not lo: m.cone((0, .33, 1.0), (0, .33, 1.24), .1, GREY, 5); m.box((0, .33, 1.12), (.42, .035, .012), LIGHT)
        if hi: m.box((0, .54, .24), (.2, .09, .02), GLASS); m.box((0, .56, -.34), (.22, .16, .05), SEAT); [m.ball((s*.92, .38, .1), .05, TAIL if s > 0 else LAMP, 4, 2) for s in (1, -1)]
    if q < 2:
        fx, rx, fr, fw, fz, rz, rr, rw = W
        for s in (1, -1): m.add(wheel(fr, fw, q), (s*fx, fr, fz), 1, s < 0); m.add(wheel(rr, rw, q), (s*rx, rr, rz), 1, s < 0)
    return m, W, seat


def normals(t):
    fn = []
    for a, b, c, k in t: n = np.cross(b-a, c-a); l = np.linalg.norm(n); fn.append(n/l if l > 1e-9 else np.array((0, 1., 0)))
    at = {}
    for i, (a, b, c, k) in enumerate(t):
        for p in (a, b, c): at.setdefault(tuple(np.round(p, 3)), []).append(i)
    return fn, at


sys.path.insert(0, __file__.rsplit('/', 1)[0] if '/' in __file__ else '.')
import meshlib
TRI = {}


# A mesh is also kept in parts for one way of looking at it each, with only the triangles that can show from there: half of them face away, and many more are
# hidden inside. The last part is always the whole mesh, for odd angles. AROUND: 8 ways around it. EITHER_SIDE: a wheel from outside and from inside. DEV: how much the angle differs across the mesh when the camera is close.
import ctypes, os, subprocess, tempfile
VD = tempfile.mkdtemp(); subprocess.check_call(['gcc', '-O2', '-shared', '-fPIC', '-o', VD+'/vis.so', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'vis.c'), '-lm']); VIS = ctypes.CDLL(VD+'/vis.so').vis
def seen_from(t, hide, dirs, ppm):
    a = np.array([[p for v_ in q[:3] for p in v_] for q in list(t)+list(hide)], np.float32); d = np.array(dirs, np.float32); o = np.zeros(len(t), np.uint8); p = lambda x: x.ctypes.data_as(ctypes.c_void_p)
    VIS(p(a), len(a), len(t), p(d), len(d), ctypes.c_float(ppm), p(o)); return o
D2R = math.pi/180
def around(dev):
    for k in range(8): yield [(math.sin(a*D2R)*math.cos(e*D2R), math.sin(e*D2R), math.cos(a*D2R)*math.cos(e*D2R)) for a in np.linspace(k*45-22.5-dev, k*45+22.5+dev, 7) for e in np.linspace(-12-dev, 46+dev, 7)]
def either_side(dev):
    for o in (1, -1): yield [(o*math.sin(e*D2R), math.cos(a*D2R)*math.cos(e*D2R), math.sin(a*D2R)*math.cos(e*D2R)) for a in np.linspace(0, 360, 24, False) for e in np.linspace(-dev, 84, 9)]


def emit(name, m, scale=256, ways=None, hide=(), ppm=60):
    """Batches of at most 58 corners and their strips. A corner: x y z normal class"""
    t = [q for q in m.t if np.linalg.norm(np.cross(q[1]-q[0], q[2]-q[0])) > 1e-7]; fn, at = normals(t); P = meshlib.Part(0); use = [seen_from(t, hide, d, ppm) for d in ways] if ways else []; ixs = []
    for i, (a, b, c, k) in enumerate(t):
        ix = []
        for p in (a, b, c):
            n = sum((fn[j] for j in at[tuple(np.round(p, 3))] if np.dot(fn[j], fn[i]) > .45), np.zeros(3)); ix.append(P.v(np.array(p)*scale, (0, 0), (k, 0, 0, 255), n))
        ixs.append(ix); P.tri(*ix)
    vi, ids, bt, sec = [], [], [], []
    for u in use+[None]:
        Q = meshlib.Part(0); Q.verts = P.verts; [Q.tri(*x) for i, x in enumerate(ixs) if u is None or u[i]]; sec += [len(bt)//4, 0, len(Q.tris)]
        for verts, bufs in meshlib.batches(Q):
            for q, b in enumerate(bufs): bt += [len(vi) if q == 0 else 0, len(verts) if q == 0 else 0, len(ids), len(b)]; ids += b; sec[-2] += 1
            vi += [P.index[v] for v in verts]
    vs = [x for v in P.verts for x in (v[0], v[1], v[2], v[9], v[5])]
    TRI[name] = len(P.tris); arr(f'{name}_v', [v if v < 32768 else v-65536 for v in vs], 'int16_t', 8); arr(f'{name}_n', vi, 'uint16_t', 8); arr(f'{name}_i', ids, 'uint16_t', 8); arr(f'{name}_b', bt, 'uint16_t', 8); arr(f'{name}_s', sec, 'uint16_t', 8); C.append(f'const Mesh {name} = {{{name}_v, {name}_n, {name}_i, {name}_b, {name}_s, {len(sec)//3-1}}};'); H.append(f'extern const Mesh {name};')
    if use: PART[name] = (len(P.tris), sum(int(u.sum()) for u in use)/len(use))
PART = {}


H.append('typedef struct { const int16_t *v; const uint16_t *n, *i, *b, *s; uint8_t ways; } Mesh;        // v: corners; n: which corners go in a batch; b: first of n, how many, first index, indices; s: first batch, batches, triangles of each part')
W8 = []
def sitting(seat, q): m = torso(q); return M().add(m, (0, seat[0], seat[1])).t if q < 2 else ()
for b_ in range(6):
    for q in range(3): m, W, seat = kart(b_, q); emit(f'md_kart{b_}_{q}', m, ways=around((5, 12, 15)[q]), hide=sitting(seat, q), ppm=(36, 50, 70)[q])
    emit(f'md_wheelf{b_}', wheel(W[2], W[3], 2), ways=either_side(-1), ppm=90); emit(f'md_wheelr{b_}', wheel(W[6], W[7], 2), ways=either_side(-1), ppm=90); W8.append('{'+', '.join(f'{v}f' for v in W+seat)+'}')
H.append('typedef struct { float fx, rx, fr, fw, fz, rz, rr, rw, sy, sz; } KartGeo; extern const KartGeo KGEO[6];'); C.append('const KartGeo KGEO[6] = {'+', '.join(W8)+'};')
emit('md_torso', torso(2), ways=around(16), ppm=70)
for d_ in range(8):
    emit(f'md_head{d_}', head(d_, 2), ways=around(7), ppm=90)
    for q in (1, 0): m = torso(q); m.add(head(d_, q), (0, .46, 0)); emit(f'md_drv{d_}_{q}', m, ways=around((5, 12)[q]), ppm=(40, 60)[q])
for n_, f_ in (('KART_MESH', lambda: '{'+', '.join('{'+', '.join(f'&md_kart{b}_{q}' for q in (2, 1, 0))+'}' for b in range(6))+'}'), ('WHEEL_MESH', lambda: '{'+', '.join(f'{{&md_wheelf{b}, &md_wheelr{b}}}' for b in range(6))+'}'), ('HEAD_MESH', lambda: '{'+', '.join(f'&md_head{d}' for d in range(8))+'}'), ('DRV_MESH', lambda: '{'+', '.join(f'{{&md_drv{d}_1, &md_drv{d}_0}}' for d in range(8))+'}')): H.append(f'#define {n_} {f_()}')
cols = lambda d: [d['p'], d['q'], (34, 32, 38), (110, 116, 128), (214, 220, 230), (250, 250, 250), d['a'], d['b'], d['c'], (60, 54, 66), d['suit'], (90, 200, 240), (255, 244, 180), (255, 60, 50), (236, 196, 70), (255, 150, 40)]
H.append('extern const uint8_t DPAL[9][16][3];'); wp = [(236, 60, 50), (255, 214, 60), (34, 32, 38), (110, 116, 128), (214, 220, 230), (250, 250, 250), (60, 200, 110), (70, 110, 255), (136, 92, 50), (90, 60, 40), (255, 110, 30), (120, 210, 250), (255, 244, 180), (200, 40, 60), (200, 140, 255), (255, 150, 40)]
C.append('const uint8_t DPAL[9][16][3] = {'+', '.join('{'+', '.join('{%d, %d, %d}' % tuple(c) for c in p)+'}' for p in [cols(d) for d in DRV]+[wp])+'};')
# loose things, in the last palette: 0 red 1 yellow 2 black 3 grey 4 light 5 white 6 green 7 blue 8 brown 9 dark brown 10 orange 11 sky 12 cream 13 crimson 14 lilac 15 glow
m = M(); m.quad((1.5, .42, .5), (0, .55, .75), (0, .3, -.6), (1.7, .22, -.5), PAINT); m = M()
for s in (1, -1):          # the glider, both sides of its cloth
    for a, b, k in (((0, 1.85, .95), (.9, 1.72, .6), PAINT), ((.9, 1.72, .6), (1.9, 1.42, .05), ACC)):
        c_ = lambda p, z: (p[0]*s, p[1]-.12, p[2]+z); q_ = [(a[0]*s, a[1], a[2]), (b[0]*s, b[1], b[2]), c_(b, -1.05), c_(a, -1.45)]; q_ = q_ if s < 0 else q_[::-1]; m.quad(*q_, k); m.quad(*q_[::-1], WHITE)
    m.quad((s*.3, .5, .1), (s*.34, .5, .1), (s*.5, 1.75, .3), (s*.45, 1.75, .3), GREY); m.quad((s*.45, 1.75, .3), (s*.5, 1.75, .3), (s*.34, .5, .1), (s*.3, .5, .1), GREY)
emit('md_glider', m)
m = M(); m.cyl((0, 0, 0), .62, .14, 'y', 6, 8, .5, 4); m.cyl((0, .16, 0), .18, .05, 'y', 1, 6); emit('md_hub', m)
m = M(); P_ = [(math.cos(k*math.pi/4)*(1.2 if k & 1 else .98), math.sin(k*math.pi/4)*(1.2 if k & 1 else .98)) for k in range(8)]; [m.quad((0, h, 0), (P_[(k+1) % 8][0]*f, h, P_[(k+1) % 8][1]*f), (P_[k][0]*f, h, P_[k][1]*f), (0, h, 0), c) for f, h, c in ((1, .02, 14), (.8, .07, 2)) for k in range(8)]; m.quad((-.5, .12, .1), (-.1, .12, .45), (.05, .12, .3), (-.3, .12, 0), 11); m.quad((.15, .12, -.45), (.3, .12, -.2), (.5, .12, -.3), (.35, .12, -.5), 14); emit('md_grease', m)
def horn(c, big): m = M(); m.ball((0, 0, 0), (.36, .34, .6), c, 7, 5, lambda j, i: c); [m.cyl((0, 0, z), .375, .06, 'z', 2, 7) for z in (-.22, .08)]; m.cone((0, 0, -.5), (0, 0, -.9), .1, 2, 3); [m.ball((s*.2, .1, .46), .1, 5, 4, 2) for s in (1, -1)]; [(m.quad((s*.1, .3, .2), (s*.8, .62, .1), (s*.8, .62, -.3), (s*.1, .3, -.2), 11), m.quad((s*.1, .3, -.2), (s*.8, .62, -.3), (s*.8, .62, .1), (s*.1, .3, .2), 11)) for s in (1, -1)]; big and [m.cone((.22*math.cos(a), .3, .2+.22*math.sin(a)), (.3*math.cos(a), .75, .2+.3*math.sin(a)), .1, 1, 3) for a in (0, 1.57, 3.14, 4.71)]; return m
emit('md_hornet', horn(0, False)); emit('md_king', horn(7, True))
m = M(); m.cyl((0, 0, 0), .5, .6, 'y', 0, 8, capk=4); m.cyl((0, .3, 0), .53, .06, 'y', 1, 8); m.cyl((0, -.3, 0), .53, .06, 'y', 1, 8); emit('md_barrel', m)
m = M(); m.ball((0, 0, 0), (.42, .54, .42), PAINT, 6, 4); emit('md_balloon', m)
m = M(); m.box((0, .46, 0), (.5, .2, .9), PAINT); m.box((0, .2, .62), (.72, .2, .2), BLACK); m.box((0, .24, -.6), (.8, .24, .22), BLACK); m.box((0, .7, -.2), (.24, .24, .2), SUIT); m.ball((0, 1.16, -.18), (.36, .36, .34), SKIN, 5, 3); emit('md_tiny', m, ways=around(4), ppm=30)      # a kart a long way off
m = M(); m.box((0, 0, 0), (.5, .16, .5), 4); [m.cyl((x_, .22, z_), .42, .03, 'y', 3, 6) for x_ in (-.75, .75) for z_ in (-.75, .75)]; [m.box((x_*.5, .05, 0), (.45, .05, .07), 2) for x_ in (-1, 1)]; m.ball((0, -.1, .48), .14, 11, 5, 3); emit('md_drone', m)
# hazards by theme: cow, crab, tumbleweed, taxi, snowman, boulder, fireball, star
m = M(); m.ball((0, 1.0, 0), (.95, .5, .5), 5, 7, 5, lambda j, i: 2 if (int(j*5)*3+int(i*7)*5) % 4 == 0 else 5); m.ball((1.05, 1.3, 0), (.34, .28, .25), 5, 6, 4); m.ball((1.34, 1.22, 0), (.14, .16, .2), 12, 5, 3); [m.box((x_*.6, .3, z_*.28), (.1, .32, .09), 2) for x_ in (-1, 1) for z_ in (-1, 1)]; emit('md_haz0', m)
m = M(); m.ball((0, .6, 0), (.95, .42, .7), 0, 8, 4); [m.ball((s*1.1, .85, .5), (.34, .3, .3), 13, 5, 3) for s in (1, -1)]; [(m.cone((s*.25, .9, .45), (s*.28, 1.5, .5), .06, 13, 3), m.ball((s*.28, 1.35, .5), .14, 5, 5, 3)) for s in (1, -1)]; [m.cone((s*.7, .5, z_), (s*1.35, 0, z_*1.4), .12, 13, 3) for s in (1, -1) for z_ in (-.4, 0)]; emit('md_haz1', m)
m = M(); m.ball((0, 1.1, 0), 1.1, 8, 8, 5, lambda j, i: 8 if (int(j*5)+int(i*8)) % 2 else 12); emit('md_haz2', m)
m = M(); m.loft([(-1.6, .8, .3, .9, .75), (1.6, .8, .3, .85, .75)], 1); m.loft([(-.9, .72, .9, 1.45, .55), (.5, .72, .9, 1.4, .55)], 11); m.box((0, 1.5, -.2), (.3, .1, .14), 5); [m.cyl((s*.8, .32, z_), .32, .1, 'x', 2, 7, capk=4) for s in (1, -1) for z_ in (-1, 1)]; [m.ball((s*.5, .6, 1.6), .14, 12, 4, 2) for s in (1, -1)]; m.rot('y', math.pi/2); emit('md_haz3', m)
m = M(); m.ball((0, .7, 0), .85, 5, 8, 5); m.ball((0, 1.75, 0), .58, 5, 7, 5); m.cone((0, 1.78, .5), (0, 1.72, 1.1), .1, 10, 4); m.cyl((0, 2.35, 0), .36, .22, 'y', 2, 7); m.cyl((0, 2.16, 0), .56, .03, 'y', 2, 7); m.cyl((0, 1.35, 0), .5, .09, 'y', 0, 7); [m.ball((s*.2, 1.9, .5), .07, 2, 4, 2) for s in (1, -1)]; emit('md_haz4', m)
m = M(); random.seed(8); m.ball((0, 1.25, 0), 1.3, 14, 8, 6, lambda j, i: 14 if (int(j*6)*2+int(i*8)) % 3 else 3); emit('md_haz5', m)
m = M(); m.ball((0, 1.0, 0), .95, 10, 7, 5, lambda j, i: 1 if j > .5 else 10); [m.cone((.5*math.cos(a), 1.5, .5*math.sin(a)), (.5*math.cos(a), 2.5, .5*math.sin(a)), .35, 0, 3) for a in (0, 2.1, 4.2)]; emit('md_haz6', m)
m = M(); pts = [((1.3 if i % 2 == 0 else .6)*math.sin(i*math.pi/5), 1.3+(1.3 if i % 2 == 0 else .6)*math.cos(i*math.pi/5)) for i in range(10)]
for z_, sg in ((.45, 1), (-.45, -1)):
    for i in range(10): a, b = pts[i], pts[(i+1) % 10]; p = [(a[0], a[1], 0), (b[0], b[1], 0)]; m.tri(p[1] if sg > 0 else p[0], p[0] if sg > 0 else p[1], (0, 1.3, z_), 1)
emit('md_haz7', m); H.append('#define HAZ_MESH {'+', '.join(f'&md_haz{k}' for k in range(8))+'}')

if len(sys.argv) > 2 and sys.argv[1] == '--sheet':
    sh = Image.new('RGB', (1100, 700), (90, 90, 110)); X0 = Y0 = 4
    for n_, im in SHEET:
        im = im.resize((96, 96), Image.NEAREST); X0, Y0 = (4, Y0+100) if X0+100 > 1100 else (X0, Y0); sh.paste(im, (X0, Y0), im if im.mode == 'RGBA' else None); X0 += 100
    sh.save(sys.argv[2])
open('src/gen.h', 'w').write('\n'.join(H)+'\n'); open('src/gen.c', 'w').write('\n'.join(C)+'\n'); print('triangles', TRI)
print('parts:', ', '.join(f'{k[3:]} {a}>{b:.0f}' for k, (a, b) in PART.items()))
